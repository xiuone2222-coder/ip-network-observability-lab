# IP Network Observability Lab

A local system integration lab for metric collection, fault detection, and recovery. The runnable milestone uses the native Windows build of Prometheus and a small Python exporter.

Prometheus scraped the custom gauge, detected an exporter outage, entered `pending` and then `firing`, and cleared the alert after the exporter restarted. The lab records each observation through the Prometheus API.

[中文说明](docs/README.zh-CN.md) · [Verification record](evidence/verification.md) · [Network automation roadmap](docs/network-automation.md)

## Architecture

```mermaid
flowchart LR
  A["Python exporter /metrics<br/>127.0.0.1:29108"] -->|"Prometheus scrapes every 3 s"| B["Prometheus<br/>127.0.0.1:29090"]
  B --> C["up and integration_lab_ready"]
  B --> D["IntegrationLabTargetDown<br/>up == 0 for 12 s"]
```

## Run the verification

Requirements are Python 3.10+ and a native [Prometheus binary](https://prometheus.io/download/). Put the binary in a directory of your choice. Run from the repository root in PowerShell.

```powershell
python scripts/smoke_test.py --prometheus "C:\tools\prometheus\prometheus.exe" --output evidence/verification.local.json
```

Replace the example binary path with your installation path. The probe uses loopback ports 29090 and 29108, stops both lab processes on exit, and writes the optional result as JSON. It uses the standard Python library.

## Watch the steps manually

1. Run `python exporter.py` in one terminal.
2. In a second terminal at the repository root, run `prometheus.exe --config.file=prometheus.yml --storage.tsdb.path=./data --web.listen-address=127.0.0.1:29090` using the executable's full path if needed.
3. Open `http://127.0.0.1:29090/targets` and `http://127.0.0.1:29090/alerts`. Query `integration_lab_ready` or `up{job="windows_lab"}` in the query view.
4. Stop the exporter with Ctrl+C, observe the rule, restart the exporter, and verify recovery.

## Scope

| Component | Status |
| --- | --- |
| Python exporter and Prometheus scrape | Verified on Windows |
| Alert-rule evaluation and recovery | Verified on Windows |
| Containerlab / FRRouting, Netmiko / Nornir, Batfish | Planned |
| Dockprom, Grafana dashboard, Alertmanager delivery | Planned |
| Argo CD and Robot Framework | Planned |

This is a personal lab built around open-source tools. See the [Prometheus rules documentation](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) for the alert lifecycle.

