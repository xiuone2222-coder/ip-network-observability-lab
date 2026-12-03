# IP Network Observability Lab

A Windows and Ubuntu system integration lab covering routing, network automation, monitoring, and application delivery. On Ubuntu, it verifies OSPF and iBGP failover, compares Batfish ACL analysis with live traffic, and checks Helm rollback and Argo CD deployment from Git.

On Windows, Prometheus scraped a Python exporter, detected its outage, and cleared the alert after restart. Alertmanager delivered both the firing and resolved notifications. The lab records those events through the Prometheus API and a test webhook.

[中文说明](docs/README.zh-CN.md) · [Live screenshots](evidence/live-screens.md) · [Verification record](evidence/verification.md) · [Network automation roadmap](docs/network-automation.md)

[![Live Grafana dashboard showing Linux host CPU, memory, and load](evidence/screenshots/live/17-grafana-docker-host-live.png)](evidence/live-screens.md)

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
| Containerlab / FRRouting, OSPF, iBGP and link failover | [Verified on Ubuntu](evidence/routing-verification.json) · [Screenshot](evidence/screenshots/containerlab-routing.png) |
| Netmiko / Nornir interface inventory over SSH | [Verified on Ubuntu](evidence/router-interface-audit.csv) · [Screenshot](evidence/screenshots/router-ssh.png) |
| Batfish offline ACL and live policy comparison | [Verified on Ubuntu](evidence/batfish-verification.json) · [Screenshot](evidence/screenshots/batfish-policy.png) |
| Grafana dashboard provisioned and queried | [Verified on Windows](evidence/grafana-verification.json) |
| Alertmanager webhook delivery and recovery | [Verified on Windows](evidence/alert-delivery.json) |
| Kubernetes Guestbook deployment, Redis write/read, and rollback | [Verified on MicroK8s](evidence/guestbook-verification.json) |
| Dockprom and cAdvisor container telemetry | [Verified on Ubuntu](evidence/dockprom-verification.json) · [Grafana screenshot](evidence/screenshots/dockprom-grafana.png) |
| K3s, Helm, Argo CD and Robot Framework | [Verified on Ubuntu](evidence/gitops-verification.json) · [Screenshot](evidence/screenshots/k3s-gitops-robot.png) |
| DevStack, Neutron private subnet, and Nova CirrOS instance | [Reproduction steps](devstack/README.md) · [Verified on Ubuntu](evidence/devstack-verification.json) · [Live Horizon screenshot](evidence/screenshots/live/08-openstack-instances-live.png) |

This is a personal lab built around open-source tools. See the [Prometheus rules documentation](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) for the alert lifecycle.
