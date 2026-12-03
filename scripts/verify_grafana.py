import argparse
from base64 import b64encode
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

from smoke_test import EXPORTER_PORT, PROMETHEUS_PORT, ROOT, await_state, check_port, stop_process


GRAFANA_PORT = 29030
SOURCE_UID = "lab-prometheus"
DASHBOARD_UID = "integration-observability"
TITLE = "Local service health"
EXPRESSIONS = ('up{job="windows_lab"}', 'integration_lab_ready{job="windows_lab"}')
HTTP = build_opener(ProxyHandler({}))


def dashboard_definition():
    panels = []
    for index, (title, expression) in enumerate(zip(("Prometheus scrape health", "Exporter readiness"), EXPRESSIONS)):
        panels.append({
            "id": index + 1, "type": "timeseries", "title": title,
            "gridPos": {"x": index * 12, "y": 0, "w": 12, "h": 9},
            "datasource": {"type": "prometheus", "uid": SOURCE_UID},
            "targets": [{"refId": "A", "expr": expression, "range": True}],
        })
    return {
        "uid": DASHBOARD_UID, "title": TITLE, "schemaVersion": 39,
        "editable": True, "time": {"from": "now-5m", "to": "now"}, "panels": panels,
    }


def provision(directory):
    config = directory / "provisioning"
    for name in ("datasources", "dashboards"):
        (config / name).mkdir(parents=True)
    (config / "datasources" / "lab.yml").write_text(
        f"""apiVersion: 1
datasources:
  - name: Lab Prometheus
    type: prometheus
    uid: {SOURCE_UID}
    access: proxy
    url: http://127.0.0.1:{PROMETHEUS_PORT}
    isDefault: true
""", encoding="utf-8"
    )
    dashboards = directory / "dashboard-files"
    dashboards.mkdir()
    content = json.dumps(dashboard_definition(), indent=2) + "\n"
    (dashboards / "overview.json").write_text(content, encoding="utf-8")
    (config / "dashboards" / "lab.yml").write_text(
        f"""apiVersion: 1
providers:
  - name: integration-lab
    type: file
    options:
      path: {json.dumps(dashboards.as_posix())}
""", encoding="utf-8"
    )
    return config, content


def verify(prometheus, grafana, directory, log):
    provision_path, dashboard = provision(directory)
    for name in ("grafana-data", "grafana-logs", "plugins"):
        (directory / name).mkdir()
    password = secrets.token_urlsafe(24)
    auth = "Basic " + b64encode(f"admin:{password}".encode()).decode()
    env = dict(os.environ, GF_SERVER_HTTP_ADDR="127.0.0.1", GF_SERVER_HTTP_PORT=str(GRAFANA_PORT),
               GF_PATHS_DATA=str(directory / "grafana-data"), GF_PATHS_LOGS=str(directory / "grafana-logs"),
               GF_PATHS_PROVISIONING=str(provision_path), GF_PATHS_PLUGINS=str(directory / "plugins"),
               GF_SECURITY_ADMIN_PASSWORD=password, GF_ANALYTICS_REPORTING_ENABLED="false",
               GF_ANALYTICS_CHECK_FOR_UPDATES="false", GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES="false",
               GF_LOG_LEVEL="warn")

    def get(path, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        headers = {"Authorization": auth, "Content-Type": "application/json"}
        request = Request(f"http://127.0.0.1:{GRAFANA_PORT}{path}", data=data, headers=headers)
        try:
            with HTTP.open(request, timeout=4) as response:
                return json.load(response)
        except (URLError, TimeoutError, ConnectionError):
            return None

    exporter, server, display = None, None, None
    try:
        exporter = subprocess.Popen([sys.executable, "-u", str(ROOT / "exporter.py")], stdout=log, stderr=log)
        server = subprocess.Popen(
            [str(prometheus), "--config.file=prometheus.yml", f"--storage.tsdb.path={directory / 'tsdb'}",
             f"--web.listen-address=127.0.0.1:{PROMETHEUS_PORT}", "--log.level=warn"],
            cwd=ROOT, stdout=log, stderr=log,
        )
        await_state(("1", "inactive"))
        home = grafana.parents[1]
        display = subprocess.Popen([str(grafana), "server", "--homepath", str(home)],
                                   cwd=home, stdout=log, stderr=log, env=env)
        deadline = time.monotonic() + 75
        panel_ids = []
        while time.monotonic() < deadline:
            if display.poll() is not None:
                raise RuntimeError(f"Grafana stopped with exit code {display.returncode}.")
            health = get("/api/health")
            record = get(f"/api/dashboards/uid/{DASHBOARD_UID}")
            if health and health.get("database") == "ok" and record:
                panel_ids = [panel["id"] for panel in record["dashboard"]["panels"]]
                if panel_ids == [1, 2]:
                    break
            time.sleep(0.7)
        else:
            raise RuntimeError("Grafana did not expose the provisioned dashboard before the deadline.")

        queried = get("/api/ds/query", {
            "from": "now-3m", "to": "now",
            "queries": [
                {"refId": str(index + 1), "datasource": {"type": "prometheus", "uid": SOURCE_UID},
                 "expr": expression, "instant": True, "range": False, "intervalMs": 1000, "maxDataPoints": 200}
                for index, expression in enumerate(EXPRESSIONS)
            ],
        })
        if not queried:
            raise RuntimeError("Grafana did not return data from the Prometheus source.")
        observations = []
        for index, expression in enumerate(EXPRESSIONS):
            result = queried.get("results", {}).get(str(index + 1), {})
            for frame in result.get("frames", []):
                for field, values in zip(frame["schema"]["fields"], frame["data"]["values"]):
                    if field.get("type") == "number" and 1 in values:
                        observations.append({"expression": expression, "value": 1})
                        break
                else:
                    continue
                break
        if [item["expression"] for item in observations] != list(EXPRESSIONS):
            raise RuntimeError("Grafana did not return the expected healthy samples for both panels.")
        return dashboard, {
            "checked_utc": datetime.now(timezone.utc).isoformat(),
            "grafana_version": health.get("version"),
            "dashboard": record["dashboard"]["title"],
            "panel_ids": panel_ids,
            "prometheus_observations": observations,
        }
    finally:
        stop_process(display)
        stop_process(server)
        stop_process(exporter)


def main():
    parser = argparse.ArgumentParser(description="Provision and verify Grafana against the real lab Prometheus.")
    parser.add_argument("--prometheus", type=Path, required=True)
    parser.add_argument("--grafana", type=Path, required=True)
    parser.add_argument("--dashboard-output", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    for port in (GRAFANA_PORT, PROMETHEUS_PORT, EXPORTER_PORT):
        check_port(port)
    with tempfile.TemporaryDirectory(prefix="grafana-lab-") as directory:
        folder = Path(directory)
        try:
            with (folder / "process.log").open("wb") as log:
                dashboard, report = verify(args.prometheus.resolve(), args.grafana.resolve(), folder, log)
        except RuntimeError as error:
            print((folder / "process.log").read_text(encoding="utf-8", errors="replace"), file=sys.stderr)
            raise SystemExit(str(error)) from error
    for target, content in ((args.dashboard_output, dashboard), (args.output, json.dumps(report, indent=2) + "\n")):
        if target:
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_text(content, encoding="utf-8")
    print(f"Grafana {report['grafana_version']} loaded both dashboard panels.")
    for item in report["prometheus_observations"]:
        print(f"Grafana query: {item['expression']} = {item['value']}")


if __name__ == "__main__":
    main()
