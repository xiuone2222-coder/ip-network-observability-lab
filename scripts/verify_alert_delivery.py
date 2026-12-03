import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
import tempfile
from threading import Thread
import time

from smoke_test import EXPORTER_PORT, PROMETHEUS_PORT, ROOT, RULE, await_state, check_port, stop_process


ALERTMANAGER_PORT = 29093
WEBHOOK_PORT = 29109
NOTIFICATIONS = Queue()


class DemoWebhook(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/alerts":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                raise ValueError("Unexpected body length")
            payload = json.loads(self.rfile.read(length))
            for alert in payload.get("alerts", []):
                if alert.get("labels", {}).get("alertname") == RULE:
                    NOTIFICATIONS.put(alert["status"])
        except (ValueError, KeyError, TypeError):
            self.send_error(400)
            return
        self.send_response(204)
        self.end_headers()

    def log_message(self, format, *args):
        return


def await_notification(expected, timeout=40):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        try:
            notification = NOTIFICATIONS.get(timeout=max(0.01, until - time.monotonic()))
        except Empty:
            break
        if notification == expected:
            return
    raise RuntimeError(f"No {expected} notification arrived at the local receiver.")


def main():
    parser = argparse.ArgumentParser(description="Verify local Alertmanager firing and recovery delivery.")
    parser.add_argument("--prometheus", type=Path, required=True)
    parser.add_argument("--alertmanager", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    prometheus_bin = args.prometheus.resolve(strict=True)
    alertmanager_bin = args.alertmanager.resolve(strict=True)
    for port in (PROMETHEUS_PORT, EXPORTER_PORT, ALERTMANAGER_PORT, WEBHOOK_PORT):
        check_port(port)
    version = subprocess.check_output(
        [str(alertmanager_bin), "--version"], stderr=subprocess.STDOUT, text=True
    ).splitlines()[0].strip()
    start = time.monotonic()
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "alertmanager": version, "notifications": []}

    def record(state):
        report["notifications"].append({"alert": RULE, "state": state, "elapsed_s": round(time.monotonic() - start, 1)})
        print(f"Local webhook received: {state}", flush=True)

    def verify(directory, log):
        config = directory / "prometheus.yml"
        alert_config = directory / "alertmanager.yml"
        original = (ROOT / "prometheus.yml").read_text(encoding="utf-8-sig")
        rule_path = json.dumps((ROOT / "alerts.yml").as_posix())
        original = original.replace("  - alerts.yml", f"  - {rule_path}")
        config.write_text(
            original + f'\nalerting:\n  alertmanagers:\n    - static_configs:\n        - targets: ["127.0.0.1:{ALERTMANAGER_PORT}"]\n',
            encoding="utf-8",
        )
        alert_config.write_text(
            f"""route:
  receiver: local-test
  group_by: [alertname]
  group_wait: 0s
  group_interval: 3s
  repeat_interval: 5m

receivers:
  - name: local-test
    webhook_configs:
      - url: http://127.0.0.1:{WEBHOOK_PORT}/alerts
        send_resolved: true
""",
            encoding="utf-8",
        )

        def start_exporter():
            return subprocess.Popen([sys.executable, "-u", str(ROOT / "exporter.py")], stdout=log, stderr=log)

        prom, manager, exporter = None, None, None
        with ThreadingHTTPServer(("127.0.0.1", WEBHOOK_PORT), DemoWebhook) as webhook:
            worker = Thread(target=webhook.serve_forever)
            worker.start()
            try:
                manager = subprocess.Popen(
                    [str(alertmanager_bin), f"--config.file={alert_config}",
                     f"--storage.path={directory / 'alert_state'}",
                     f"--web.listen-address=127.0.0.1:{ALERTMANAGER_PORT}",
                     "--cluster.listen-address=", "--log.level=warn"],
                    stdout=log, stderr=log,
                )
                exporter = start_exporter()
                prom = subprocess.Popen(
                    [str(prometheus_bin), f"--config.file={config}",
                     f"--storage.tsdb.path={directory / 'prom_data'}",
                     f"--web.listen-address=127.0.0.1:{PROMETHEUS_PORT}", "--log.level=warn"],
                    stdout=log, stderr=log,
                )
                await_state(("1", "inactive"))
                stop_process(exporter)
                await_state(("0", "firing"))
                await_notification("firing")
                record("firing")

                exporter = start_exporter()
                await_state(("1", "inactive"))
                await_notification("resolved")
                record("resolved")
            finally:
                stop_process(exporter)
                stop_process(prom)
                stop_process(manager)
                webhook.shutdown()
                worker.join(timeout=5)

    with tempfile.TemporaryDirectory(prefix="alert-delivery-") as directory:
        folder = Path(directory)
        try:
            with (folder / "process.log").open("wb") as log:
                verify(folder, log)
        except RuntimeError as error:
            print((folder / "process.log").read_text(encoding="utf-8", errors="replace"), file=sys.stderr)
            raise SystemExit(str(error)) from error

    if args.output:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
