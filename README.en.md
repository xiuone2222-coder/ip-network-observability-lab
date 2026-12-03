# IP Network Operations and Observability Lab

[简体中文](README.md) · **English**

A Windows and Ubuntu system integration lab covering routing failover, alerting, Kubernetes delivery, and OpenStack private networking. Runtime records document what each exercise verified.

[Live gallery · 14 screenshots](evidence/live-screens.md) · [Windows quick start](#windows-quick-start) · [Verified experiments](#verified-experiments) · [Companion 5G core lab](https://github.com/xiuone2222-coder/5g-core-integration-lab/blob/main/README.en.md)

[![Live Grafana dashboard showing Ubuntu host CPU, memory, and load](evidence/screenshots/live/17-grafana-docker-host-live.png)](evidence/live-screens.md#monitoring)

## Verified experiments

| Exercise | Observed result | Reproduction and evidence |
| --- | --- | --- |
| Prometheus and Alertmanager | Stopping the Python exporter on Windows put the alert in `FIRING`. Restarting it cleared the alert. A webhook received both notifications. | [Quick start](#windows-quick-start) · [Delivery record](evidence/alert-delivery.json) · [Firing](evidence/screenshots/live/09-prometheus-windows-firing-live.png) · [Recovered](evidence/screenshots/live/10-prometheus-windows-recovered-live.png) |
| Containerlab, FRRouting, and network automation | Four routers established OSPF adjacencies and iBGP sessions. When the primary link went down, the first successful ping via the backup path was observed at **0.228 s** in this run. Netmiko and Nornir collected interface data over SSH. | [Routing lab](docs/network-automation.md) · [Runtime record](evidence/routing-verification.json) · [Interface inventory](evidence/router-interface-audit.csv) · [Topology](evidence/screenshots/live/07-containerlab-network-topology-live.png) |
| Batfish policy validation | The offline ACL model and live traffic checks both allowed ICMP and denied TCP port 18080. TCP connectivity returned after the temporary rule was removed. | [Runtime record](evidence/batfish-verification.json) |
| Grafana, Dockprom, and cAdvisor | Grafana queried the Windows Prometheus data source. On Ubuntu, Dockprom scraped four healthy targets and Grafana displayed container memory and CPU metrics. | [Windows record](evidence/grafana-verification.json) · [Ubuntu record](evidence/dockprom-verification.json) · [Live dashboard](evidence/screenshots/live/01-grafana-dockprom-live.png) |
| MicroK8s, K3s, and GitOps | Guestbook wrote to Redis, read back its data, and passed an application rollback. Helm upgraded and rolled back the demo. Argo CD changed its HTTP response from v1 to v2 and both Robot Framework checks passed. | [Guestbook record](evidence/guestbook-verification.json) · [GitOps runbook](gitops/README.md) · [Runtime record](evidence/gitops-verification.json) · [Live Argo CD](evidence/screenshots/live/03-argocd-resource-tree-live.png) |
| DevStack and OpenStack | Keystone authentication passed and Nova compute reported `up`. A CirrOS instance reached `ACTIVE` at `192.168.239.130` on a Neutron private subnet. | [Reproduction steps](devstack/README.en.md) · [Runtime record](evidence/devstack-verification.json) · [Live Horizon](evidence/screenshots/live/08-openstack-instances-live.png) |

## Windows quick start

Install Python 3.10+ and the Windows Prometheus binary. Run this PowerShell command from the repository root and replace the example path with your installation path. [Download Prometheus](https://prometheus.io/download/)

```powershell
python scripts/smoke_test.py --prometheus "C:\tools\prometheus\prometheus.exe" --output evidence/verification.local.json
```

The probe uses loopback ports `29090` and `29108`, checks the scrape and alert lifecycle, writes a JSON record, and stops its lab processes at exit. [Windows verification notes](evidence/verification.md)

For a manual run, start `python exporter.py` in one terminal and the following command in another. Use the full path to `prometheus.exe` when it is outside `PATH`.

```powershell
prometheus.exe --config.file=prometheus.yml --storage.tsdb.path=./data --web.listen-address=127.0.0.1:29090
```

At `http://127.0.0.1:29090`, open `/targets` or `/alerts` and query `up{job="windows_lab"}`. Stop the exporter with Ctrl+C, observe the alert, then restart the exporter and watch the alert clear.
