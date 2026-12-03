# 实拍图库 / Live screenshots

[中文首页](../README.md) · [English README](../README.en.md) · [全部 PNG / All PNGs](screenshots/live/)

从运行中的实验系统截取。点击图片查看原图。 / Captured from the running lab systems. Select an image to open it at full size.

[监控与告警 / Monitoring](#monitoring) · [路由 / Routing](#routing) · [Kubernetes 与 GitOps](#kubernetes-and-gitops) · [OpenStack](#openstack)

## Monitoring

| Grafana 容器监控 / Container telemetry | Grafana 主机面板 / Host dashboard |
| --- | --- |
| [![cAdvisor 采集状态、容器内存和 CPU / cAdvisor scrape status, memory, and CPU](screenshots/live/01-grafana-dockprom-live.png)](screenshots/live/01-grafana-dockprom-live.png) | [![Ubuntu 主机的负载、内存和 CPU / Ubuntu host load, memory, and CPU](screenshots/live/17-grafana-docker-host-live.png)](screenshots/live/17-grafana-docker-host-live.png) |

| Prometheus 采集目标 / Scrape targets | PromQL 主机 CPU 查询 / Host CPU query |
| --- | --- |
| [![四个监控目标的采集状态 / Scrape status for four targets](screenshots/live/02-prometheus-targets-live.png)](screenshots/live/02-prometheus-targets-live.png) | [![Node Exporter 的 CPU 利用率曲线 / CPU utilization from Node Exporter](screenshots/live/16-prometheus-promql-cpu-live.png)](screenshots/live/16-prometheus-promql-cpu-live.png) |

| Windows 告警触发 / Alert firing | Windows 告警恢复 / Alert cleared |
| --- | --- |
| [![Exporter 停止后告警触发 / Alert fires after the exporter stops](screenshots/live/09-prometheus-windows-firing-live.png)](screenshots/live/09-prometheus-windows-firing-live.png) | [![Exporter 重启后告警解除 / Alert clears after the exporter restarts](screenshots/live/10-prometheus-windows-recovered-live.png)](screenshots/live/10-prometheus-windows-recovered-live.png) |

## Routing

**Containerlab 菱形拓扑 / Containerlab diamond topology**

[![四台路由器与两端客户端 / Four routers and two clients](screenshots/live/07-containerlab-network-topology-live.png)](screenshots/live/07-containerlab-network-topology-live.png)

## Kubernetes and GitOps

| Argo CD 资源树 / Resource tree | Argo CD 工作负载 / Workload list |
| --- | --- |
| [![应用为 Healthy 和 Synced / Application shown as Healthy and Synced](screenshots/live/03-argocd-resource-tree-live.png)](screenshots/live/03-argocd-resource-tree-live.png) | [![Service、Deployment、ReplicaSet 和 Pod / Kubernetes workload resources](screenshots/live/11-argocd-workload-list-live.png)](screenshots/live/11-argocd-workload-list-live.png) |

**Guestbook 写入与回读 / Guestbook write and read-back**

[![刷新后仍可读到写入 Redis 的留言 / The Redis-backed message is still visible after reload](screenshots/live/04-kubernetes-guestbook-live.png)](screenshots/live/04-kubernetes-guestbook-live.png)

## OpenStack

| Horizon 实例列表 / Instance list | CirrOS 实例详情 / Instance details |
| --- | --- |
| [![CirrOS 实例为 Active 和 Running / CirrOS shown as Active and Running](screenshots/live/08-openstack-instances-live.png)](screenshots/live/08-openstack-instances-live.png) | [![实例规格与私有地址 / Instance flavor and private IP](screenshots/live/13-openstack-instance-detail-live.png)](screenshots/live/13-openstack-instance-detail-live.png) |

| Neutron 私有子网 / Private subnet | Horizon 网络拓扑 / Network topology |
| --- | --- |
| [![192.168.239.0/24 实验子网 / 192.168.239.0/24 lab subnet](screenshots/live/12-openstack-private-network-live.png)](screenshots/live/12-openstack-private-network-live.png) | [![实例连接到实验私有网络 / Instance attached to the lab private network](screenshots/live/14-openstack-network-topology-live.png)](screenshots/live/14-openstack-network-topology-live.png) |
