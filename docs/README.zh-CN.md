# IP 网络运维与监控实验

在 Windows 上用 Python 指标服务、Prometheus 和 Alertmanager 验证采集、故障告警与恢复通知。在 Ubuntu 上用 Containerlab 和 FRRouting 验证路由收敛，用 Batfish 对照访问控制策略，用 K3s、Helm 和 Argo CD 验证应用部署与回滚，并用 DevStack 验证创建私有网络与启动云实例。

| 观察 | 含义 |
| --- | --- |
| `integration_lab_ready = 1` | Python 服务自己提供的指标。 |
| `up = 1` | Prometheus 抓取成功。 |
| `up = 0` 且告警为 `pending` | 抓取失败，规则开始累计连续满足的时间。 |
| `firing` | 规则持续满足了配置中的 `for: 12s`。 |
| 恢复到 `up = 1` | 恢复抓取，告警状态解除。 |

[实拍界面](../evidence/live-screens.md) · [监控运行步骤](../README.md#run-the-verification) · [全项验收记录](../README.md#scope) · [容器路由与自动化](network-automation.md) · [Linux 容器监控](../monitoring/README.md#linux-docker-monitoring) · [K3s／GitOps](../gitops/README.md) · [DevStack](../devstack/README.md)
