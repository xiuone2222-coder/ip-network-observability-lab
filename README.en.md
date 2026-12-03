# IP Network Operations and Observability Lab

[简体中文](README.md) · **English**

A Windows and Ubuntu system integration lab covering routing and access control, monitoring, Kubernetes delivery, and OpenStack private networking. The checks use live network traffic, HTTP requests, and screenshots from the running systems.

[Monitoring and recovery](#monitoring-and-recovery) · [Routing and access control](#routing-and-access-control) · [Kubernetes and GitOps](#kubernetes-and-gitops) · [OpenStack](#openstack) · [Windows quick start](#windows-quick-start)

## Verified experiments

| Exercise | Observed result |
| --- | --- |
| Monitoring and alerting | Stopping the Python exporter produced `PENDING → FIRING`. Restarting it returned the alert to `INACTIVE`. A webhook received both notifications. |
| Routing and policy | Four FRRouting routers established OSPF adjacencies and iBGP sessions. A primary-link outage switched the next hop to the backup path. Batfish and live traffic gave the same policy result. |
| Application delivery | Helm upgraded and rolled back the demo. Argo CD reconciled two Git commits, the HTTP response changed from v1 to v2, and both Robot Framework checks passed. |
| Cloud infrastructure | The OpenStack CirrOS instance reached `ACTIVE` and received `192.168.239.130` on a Neutron private subnet. |

## Monitoring and recovery

### Windows service monitoring

The Python exporter exposes `integration_lab_ready` at `/metrics`. Prometheus scrapes and evaluates rules every 3 seconds. The lab alerts when `up{job="windows_lab"} == 0` persists for 12 seconds, and Alertmanager sends state changes to a test webhook.

| Action | Prometheus observation |
| --- | --- |
| Start the exporter | `up = 1`, the readiness metric is `1`, and the alert is `INACTIVE` |
| Stop the exporter | `up = 0`, then the alert moves from `PENDING` to `FIRING` |
| Restart the exporter | `up` returns to `1`, the alert becomes `INACTIVE`, and the webhook receives `resolved` |

| Outage | Recovery |
| --- | --- |
| ![Prometheus shows FIRING after the exporter stops](evidence/screenshots/live/09-prometheus-windows-firing-live.png) | ![Prometheus shows INACTIVE after the exporter restarts](evidence/screenshots/live/10-prometheus-windows-recovered-live.png) |

### Ubuntu container and host metrics

Dockprom runs Prometheus, Grafana, cAdvisor, and Node Exporter. The Prometheus targets view showed cAdvisor, Node Exporter, Prometheus, and Pushgateway all `UP`. Grafana showed sample container memory and CPU time alongside Ubuntu host CPU, memory, and load. A separate PromQL query used Node Exporter idle CPU time to plot host CPU utilization.

| Container metrics | Ubuntu host metrics |
| --- | --- |
| ![Grafana shows cAdvisor scrape status, container memory, and CPU time](evidence/screenshots/live/01-grafana-dockprom-live.png) | ![Grafana shows Ubuntu host CPU, memory, and load](evidence/screenshots/live/17-grafana-docker-host-live.png) |

| Scrape targets | Live PromQL query |
| --- | --- |
| ![Prometheus shows four healthy targets](evidence/screenshots/live/02-prometheus-targets-live.png) | ![Prometheus shows CPU utilization calculated with PromQL](evidence/screenshots/live/16-prometheus-promql-cpu-live.png) |

## Routing and access control

The Containerlab topology uses four FRRouting routers and two clients in a diamond. The exercise checks OSPF adjacencies and iBGP sessions, disables the primary link, then records each next hop and ping result. With a target probe interval of about 200 ms, the first successful ping via the backup path occurred at **0.228 s** in this run. The primary next hop returned after the link came back.

Netmiko and Nornir collect administrative and operational interface states over SSH before, during, and after the outage. Batfish serves as a separate access-control check. Its offline result matched live traffic. **ICMP was allowed and TCP port 18080 was denied**. Removing the temporary rule restored TCP connectivity.

![Live Containerlab topology showing four routers, the backup path, and two clients](evidence/screenshots/live/07-containerlab-network-topology-live.png)

## Kubernetes and GitOps

The MicroK8s Guestbook exercise writes a message, reads it back from Redis, reloads the frontend, and verifies rollback. A separate K3s cluster hosts two application delivery exercises.

| Check | Method and result |
| --- | --- |
| Helm upgrade and rollback | Change the response in the chart, upgrade the release, then roll back and verify the response returns to `integration-gitops-v1`. |
| Argo CD synchronization | Commit two revisions of the same chart, check `Synced` and `Healthy`, and observe the HTTP response change from `integration-gitops-v1` to `integration-gitops-v2`. |
| Automated regression checks | Robot Framework verified the new response and checked that a missing resource returns `404`. Both tests passed. |

| Argo CD sync status | Kubernetes workloads |
| --- | --- |
| ![Argo CD shows Healthy and Synced](evidence/screenshots/live/03-argocd-resource-tree-live.png) | ![Argo CD shows the Deployment, Service, and Pod](evidence/screenshots/live/11-argocd-workload-list-live.png) |

![Live Kubernetes Guestbook showing the Redis-backed message after reload](evidence/screenshots/live/04-kubernetes-guestbook-live.png)

## OpenStack

DevStack runs OpenStack 2026.1 in a dedicated Ubuntu 24.04 VM. The validation checks Keystone token issuance and the Nova compute service, creates a Neutron private network and the `192.168.239.0/24` subnet, then launches an instance from the CirrOS image in Glance.

The first launch returned `Host is not mapped to any cell`. After setup finished and the compute host was confirmed in `cell1`, the retry reached `ACTIVE`. Horizon showed `Running` and the private IP `192.168.239.130`.

| CirrOS instance | Neutron private network |
| --- | --- |
| ![Horizon shows the CirrOS instance Active and Running with a private IP](evidence/screenshots/live/08-openstack-instances-live.png) | ![Horizon shows the private network and the 192.168.239.0/24 subnet](evidence/screenshots/live/12-openstack-private-network-live.png) |

| Instance details | Network topology |
| --- | --- |
| ![Horizon shows the instance flavor and private IP](evidence/screenshots/live/13-openstack-instance-detail-live.png) | ![Horizon shows the instance attached to the private lab network](evidence/screenshots/live/14-openstack-network-topology-live.png) |

## Windows quick start

Install Python 3.10+ and the Windows Prometheus binary. Replace the example path with your installation path and run the command from the repository root.

```powershell
python scripts/smoke_test.py --prometheus "C:\tools\prometheus\prometheus.exe" --output evidence/verification.local.json
```

The probe uses loopback ports `29090` and `29108`, records the scrape and alert lifecycle as JSON, and stops its lab processes on exit.

For a manual demo, run `python exporter.py` in one terminal and the following command in another. Specify the full executable path if `prometheus.exe` is outside `PATH`.

```powershell
prometheus.exe --config.file=prometheus.yml --storage.tsdb.path=./data --web.listen-address=127.0.0.1:29090
```

Open `http://127.0.0.1:29090/alerts`. Press Ctrl+C in the first terminal to simulate the outage, then restart the exporter after the alert fires and watch it clear.

[Raw verification records](evidence/) · [Full screenshot gallery](evidence/live-screens.md) · [Routing runbook](docs/network-automation.md) · [GitOps runbook](gitops/README.md) · [DevStack runbook](devstack/README.en.md) · [Companion 5G core lab](https://github.com/xiuone2222-coder/5g-core-integration-lab/blob/main/README.en.md)
