import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, build_opener


ROOT = Path(__file__).resolve().parents[1]
PROMETHEUS_PORT = 29090
EXPORTER_PORT = 29108
RULE = "IntegrationLabTargetDown"
HTTP = build_opener(ProxyHandler({}))


def prometheus_api(route, params=None):
    query = "?" + urlencode(params) if params else ""
    address = f"http://127.0.0.1:{PROMETHEUS_PORT}/api/v1/{route}{query}"
    try:
        with HTTP.open(address, timeout=1) as response:
            payload = json.load(response)
            return payload["data"] if payload["status"] == "success" else None
    except (URLError, TimeoutError, ConnectionError):
        return None


def read_metric(expression):
    response = prometheus_api("query", {"query": expression})
    if response and len(response["result"]) == 1:
        return response["result"][0]["value"][1]
    return None


def read_alert():
    response = prometheus_api("alerts")
    if response is None:
        return None
    return next(
        (alert["state"] for alert in response["alerts"] if alert["labels"].get("alertname") == RULE),
        "inactive",
    )


def current_state():
    return read_metric('up{job="windows_lab"}'), read_alert()


def await_state(expected, timeout=35):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        actual = current_state()
        if actual == expected:
            return
        time.sleep(0.35)
    raise RuntimeError(f"Expected {expected}; last state was {actual}.")


def stop_process(process):
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def check_port(port):
    with socket.socket() as test:
        if test.connect_ex(("127.0.0.1", port)) == 0:
            raise RuntimeError(f"Local port {port} is occupied. Stop the process using it and retry.")


def main():
    parser = argparse.ArgumentParser(description="Exercise the local Prometheus scrape and alert lifecycle.")
    parser.add_argument("--prometheus", type=Path, required=True, help="Path to prometheus or prometheus.exe")
    parser.add_argument("--output", type=Path, help="Optional path for the verified JSON evidence")
    args = parser.parse_args()
    binary = args.prometheus.resolve(strict=True)
    for port in (PROMETHEUS_PORT, EXPORTER_PORT):
        check_port(port)
    version = subprocess.check_output([str(binary), "--version"], text=True).splitlines()[0].strip()
    start = time.monotonic()
    evidence = {"started_utc": datetime.now(timezone.utc).isoformat(), "prometheus": version, "phases": []}

    def record(phase, up, alert, custom_metric=None):
        data = {"phase": phase, "elapsed_s": round(time.monotonic() - start, 1), "up": int(up), "alert": alert}
        if custom_metric is not None:
            data["integration_lab_ready"] = int(custom_metric)
        evidence["phases"].append(data)
        print(f"{phase}: up={up}, alert={alert}", flush=True)

    def start_exporter(log):
        return subprocess.Popen([sys.executable, "-u", str(ROOT / "exporter.py")], stdout=log, stderr=log)

    def run_checks(log, data_dir):
        exporter = None
        prometheus = None
        try:
            exporter = start_exporter(log)
            prometheus = subprocess.Popen(
                [
                    str(binary), "--config.file=prometheus.yml",
                    f"--storage.tsdb.path={data_dir}",
                    f"--web.listen-address=127.0.0.1:{PROMETHEUS_PORT}",
                    "--log.level=warn",
                ],
                cwd=ROOT, stdout=log, stderr=log,
            )
            await_state(("1", "inactive"))
            custom = read_metric('integration_lab_ready{job="windows_lab"}')
            if custom != "1":
                raise RuntimeError(f"Expected the exported gauge to equal 1, got {custom}.")
            record("healthy", "1", "inactive", custom)
            stop_process(exporter)

            await_state(("0", "pending"))
            record("exporter_stopped", "0", "pending")
            await_state(("0", "firing"))
            record("failure_persisted", "0", "firing")
            exporter = start_exporter(log)

            await_state(("1", "inactive"))
            custom = read_metric('integration_lab_ready{job="windows_lab"}')
            if custom != "1":
                raise RuntimeError("The exporter gauge did not recover.")
            record("exporter_restarted", "1", "inactive", custom)
        finally:
            stop_process(exporter)
            stop_process(prometheus)

    with tempfile.TemporaryDirectory(prefix="observe-lab-") as directory:
        root = Path(directory)
        try:
            with (root / "process.log").open("wb") as log:
                run_checks(log, root / "tsdb")
        except RuntimeError as error:
            print((root / "process.log").read_text(encoding="utf-8", errors="replace"), file=sys.stderr)
            raise SystemExit(str(error)) from error

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
