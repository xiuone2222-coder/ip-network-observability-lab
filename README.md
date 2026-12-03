# IP 网络运维与监控实验

**简体中文** · [English](README.en.md)

这套系统集成实验在 Windows 和 Ubuntu 上搭建，包含路由与访问控制、监控告警、Kubernetes 应用交付和 OpenStack 私有网络。验收使用真实网络流量、HTTP 请求和运行中界面。

[监控与故障恢复](#监控与故障恢复) · [路由与访问控制](#路由与访问控制) · [Kubernetes 与 GitOps](#kubernetes-与-gitops) · [OpenStack](#openstack) · [Windows 快速复现](#windows-快速复现)

## 实验与验收

| 实验 | 实测结果 |
| --- | --- |
| 监控告警 | 停止 Python exporter 后看到 `PENDING → FIRING`，恢复后回到 `INACTIVE`。Webhook 收到触发与恢复通知。 |
| 路由与策略 | 四台 FRRouting 路由器建立 OSPF 和 iBGP 邻居关系，主链路故障时切换到备用下一跳。Batfish 离线结论和现场流量测试一致。 |
| 应用交付 | Helm 升级与回滚成功，Argo CD 同步两次 Git 提交，HTTP 响应从 v1 更新为 v2，两项 Robot Framework 用例通过。 |
| 云基础设施 | OpenStack 的 CirrOS 实例为 `ACTIVE`，在 Neutron 私有子网内取得 `192.168.239.130`。 |

## 监控与故障恢复

### Windows 服务监控

Python exporter 通过 `/metrics` 提供应用就绪指标 `integration_lab_ready`。Prometheus 每 3 秒采集并评估规则，使用 `up` 判断采集是否成功。实验规则设置为 `up{job="windows_lab"} == 0` 连续满足 12 秒触发，Alertmanager 将状态变化发送到测试 Webhook。

| 操作 | Prometheus 观察 |
| --- | --- |
| 启动 exporter | `up = 1`，应用就绪指标为 `1`，告警为 `INACTIVE` |
| 停止 exporter | `up = 0`，告警先进入 `PENDING`，持续失败后进入 `FIRING` |
| 重启 exporter | `up` 回到 `1`，告警恢复为 `INACTIVE`，Webhook 收到 `resolved` |

| 故障触发 | 重启后恢复 |
| --- | --- |
| ![停止 exporter 后，Prometheus 显示 FIRING](evidence/screenshots/live/09-prometheus-windows-firing-live.png) | ![重启 exporter 后，Prometheus 显示 INACTIVE](evidence/screenshots/live/10-prometheus-windows-recovered-live.png) |

### Ubuntu 容器与主机监控

用 Dockprom 运行 Prometheus、Grafana、cAdvisor 和 Node Exporter。Prometheus 页面显示 cAdvisor、Node Exporter、Prometheus 和 Pushgateway 共四个目标为 `UP`。Grafana 展示了样本容器的内存和 CPU 时间，以及 Ubuntu 主机的 CPU、内存和负载。另用 PromQL 查询 Node Exporter 的空闲 CPU 时间，得到主机 CPU 利用率曲线。

| 容器监控 | Ubuntu 主机监控 |
| --- | --- |
| ![Grafana 显示 cAdvisor 采集状态、容器内存和 CPU 时间](evidence/screenshots/live/01-grafana-dockprom-live.png) | ![Grafana 显示 Ubuntu 主机的 CPU、内存和负载](evidence/screenshots/live/17-grafana-docker-host-live.png) |

| 采集目标 | PromQL 实时查询 |
| --- | --- |
| ![Prometheus 显示四个健康的采集目标](evidence/screenshots/live/02-prometheus-targets-live.png) | ![Prometheus 显示通过 PromQL 计算的 Linux CPU 利用率曲线](evidence/screenshots/live/16-prometheus-promql-cpu-live.png) |

## 路由与访问控制

在 Containerlab 中用四台 FRRouting 路由器和两台客户端搭建菱形拓扑。先检查 OSPF 邻接状态和 iBGP 会话，再停用主链路并同时记录下一跳和 Ping 结果。该轮实验使用约 200 ms 的探测间隔，在停用主链路后 **0.228 秒**首次确认备用路径上的 Ping 成功。恢复链路后再次观察到主路径下一跳。

用 Netmiko 和 Nornir 通过 SSH 读取接口的管理状态和运行状态，对比故障前、故障中和恢复后的记录。另用 Batfish 对照访问控制策略，离线分析和现场测试均显示 **ICMP 放行、TCP 18080 拒绝**。撤销现场临时规则后，TCP 连通性恢复。

![Containerlab 实拍，显示四台路由器、备用路径和两端客户端](evidence/screenshots/live/07-containerlab-network-topology-live.png)

## Kubernetes 与 GitOps

把 Guestbook 部署在 MicroK8s 上，实际提交消息，检查 Redis 回读和页面刷新，并验证应用回滚。另在独立 K3s 集群中运行两组交付实验。

| 验收点 | 实际做法与结果 |
| --- | --- |
| Helm 升级与回滚 | 修改 Chart 的响应配置并升级，随后回滚，确认 HTTP 响应回到 `integration-gitops-v1`。 |
| Argo CD 同步 | 提交同一个 Chart 的两个版本，检查应用状态为 `Synced` 和 `Healthy`，HTTP 响应从 `integration-gitops-v1` 变为 `integration-gitops-v2`。 |
| 自动回归 | Robot Framework 检查新版本的 HTTP 响应，以及访问不存在资源时返回 `404`，两项通过。 |

| Argo CD 同步状态 | Kubernetes 工作负载 |
| --- | --- |
| ![Argo CD 实际显示 Healthy 和 Synced](evidence/screenshots/live/03-argocd-resource-tree-live.png) | ![Argo CD 实际显示 Deployment、Service 和 Pod](evidence/screenshots/live/11-argocd-workload-list-live.png) |

![Kubernetes Guestbook 实拍，刷新后仍能读到写入 Redis 的留言](evidence/screenshots/live/04-kubernetes-guestbook-live.png)

## OpenStack

在独立 Ubuntu 24.04 虚拟机中用 DevStack 部署 OpenStack 2026.1。先检查 Keystone 能签发令牌、Nova 计算服务为 `up`，再创建 Neutron 私有网络与 `192.168.239.0/24` 子网，用 Glance 中的 CirrOS 镜像启动实例。

第一次创建实例时，Nova 返回 `Host is not mapped to any cell`。待安装结束，确认计算节点已在 `cell1` 登记后重试，实例进入 `ACTIVE`，Horizon 显示运行状态为 `Running`，私有地址为 `192.168.239.130`。

| CirrOS 实例 | Neutron 私有网络 |
| --- | --- |
| ![Horizon 显示 CirrOS 实例 Active、Running 和私有地址](evidence/screenshots/live/08-openstack-instances-live.png) | ![Horizon 显示私有网络和 192.168.239.0/24 实验子网](evidence/screenshots/live/12-openstack-private-network-live.png) |

| 实例规格与地址 | 实例和私有网络的连线 |
| --- | --- |
| ![Horizon 实例详情，显示实例规格和私有 IP](evidence/screenshots/live/13-openstack-instance-detail-live.png) | ![Horizon 网络拓扑，显示实例连接到实验私有网络](evidence/screenshots/live/14-openstack-network-topology-live.png) |

## Windows 快速复现

安装 Python 3.10+ 和 Windows 版 Prometheus。把命令中的示例路径替换为实际路径，在本仓库根目录运行。

```powershell
python scripts/smoke_test.py --prometheus "C:\tools\prometheus\prometheus.exe" --output evidence/verification.local.json
```

脚本使用本机端口 `29090` 和 `29108`，将采集、告警触发与恢复写入 JSON，结束后关闭脚本启动的进程。

手动演示时，在第一个终端运行 `python exporter.py`，在第二个终端运行以下命令。若 `prometheus.exe` 未加入 `PATH`，请使用其完整路径。

```powershell
prometheus.exe --config.file=prometheus.yml --storage.tsdb.path=./data --web.listen-address=127.0.0.1:29090
```

打开 `http://127.0.0.1:29090/alerts`。在第一个终端按 Ctrl+C 模拟故障，看到告警触发后重启 exporter，观察状态恢复。

[原始验收记录](evidence/) · [完整实拍图库](evidence/live-screens.md) · [路由复现](docs/network-automation.md) · [GitOps 复现](gitops/README.md) · [DevStack 复现](devstack/README.md) · [配套 5G 核心网实验](https://github.com/xiuone2222-coder/5g-core-integration-lab)
