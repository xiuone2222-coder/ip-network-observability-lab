# IP 网络运维与监控实验

**简体中文** · [English](README.en.md)

在 Windows 和 Ubuntu 上搭建的系统集成实验，涵盖路由切换、监控告警、Kubernetes 应用交付和 OpenStack 私有网络。实验记录包含实际验收结果和复现入口。

[实拍图库 · 14 张](evidence/live-screens.md) · [Windows 快速复现](#windows-快速复现) · [实验与验收](#实验与验收) · [配套 5G 核心网实验](https://github.com/xiuone2222-coder/5g-core-integration-lab)

[![Grafana 实拍，显示 Ubuntu 主机的 CPU、内存和负载](evidence/screenshots/live/17-grafana-docker-host-live.png)](evidence/live-screens.md#monitoring)

## 实验与验收

| 实验 | 实测结果 | 复现及证据 |
| --- | --- | --- |
| Prometheus 和 Alertmanager | 停止 Windows 上的 exporter 后，告警变为 `FIRING`。重启后告警清除，Webhook 收到触发和恢复通知。 | [复现步骤](#windows-快速复现) · [通知记录](evidence/alert-delivery.json) · [触发](evidence/screenshots/live/09-prometheus-windows-firing-live.png) · [恢复](evidence/screenshots/live/10-prometheus-windows-recovered-live.png) |
| Containerlab、FRRouting 和网络自动化 | 四台路由器建立 OSPF 和 iBGP 邻居关系，主链路故障后切到备用路径。本轮首次确认备用路径 Ping 成功的采样点为 **0.228 秒**。Netmiko 和 Nornir 通过 SSH 采集了设备接口。 | [组网说明](docs/network-automation.md) · [路由记录](evidence/routing-verification.json) · [接口清单](evidence/router-interface-audit.csv) · [拓扑图](evidence/screenshots/live/07-containerlab-network-topology-live.png) |
| Batfish 策略核对 | 离线 ACL 分析与现场流量测试一致，ICMP 放行、TCP 18080 拒绝，撤销临时规则后 TCP 恢复。 | [验收记录](evidence/batfish-verification.json) |
| Grafana、Dockprom 和 cAdvisor | 查询 Windows 上的 Prometheus 数据源。Ubuntu 的 Dockprom 抓取了四个健康目标，Grafana 展示了容器内存和 CPU 指标。 | [Windows 记录](evidence/grafana-verification.json) · [Ubuntu 记录](evidence/dockprom-verification.json) · [实拍图表](evidence/screenshots/live/01-grafana-dockprom-live.png) |
| MicroK8s、K3s 和 GitOps | Guestbook 完成 Redis 写入与回读，并验证应用回滚。Helm 完成升级和回滚，Argo CD 将 HTTP 响应从 v1 更新到 v2，两项 Robot Framework 验收通过。 | [Guestbook 记录](evidence/guestbook-verification.json) · [GitOps 复现](gitops/README.md) · [验收记录](evidence/gitops-verification.json) · [Argo CD 实拍](evidence/screenshots/live/03-argocd-resource-tree-live.png) |
| DevStack 和 OpenStack | Keystone 通过鉴权，Nova 计算服务为 `up`。CirrOS 实例为 `ACTIVE`，在 Neutron 私有子网内取得 `192.168.239.130`。 | [复现步骤](devstack/README.md) · [验收记录](evidence/devstack-verification.json) · [Horizon 实拍](evidence/screenshots/live/08-openstack-instances-live.png) |

## Windows 快速复现

安装 Python 3.10+ 和 Windows 版 Prometheus。在仓库根目录运行以下 PowerShell 命令，并把示例路径替换为实际路径。[下载 Prometheus](https://prometheus.io/download/)

```powershell
python scripts/smoke_test.py --prometheus "C:\tools\prometheus\prometheus.exe" --output evidence/verification.local.json
```

脚本使用本机端口 `29090` 和 `29108`，检测采集、告警触发与恢复，并将观察结果写入 JSON。运行结束后会关闭脚本启动的实验进程。[Windows 验收说明](evidence/verification.md)

手动观察时，在一个终端运行 `python exporter.py`，在另一个终端执行以下命令。若 `prometheus.exe` 未加入 `PATH`，请使用其完整路径。

```powershell
prometheus.exe --config.file=prometheus.yml --storage.tsdb.path=./data --web.listen-address=127.0.0.1:29090
```

在 `http://127.0.0.1:29090` 打开 `/targets` 或 `/alerts`，查询 `up{job="windows_lab"}`。在 exporter 的终端按 Ctrl+C 模拟故障，然后重启 exporter 并观察告警解除。[采集与告警术语](docs/README.zh-CN.md)
