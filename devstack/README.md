# DevStack 云基础设施实验

**简体中文** · [English](README.en.md) · [项目首页](../README.md)

在独立 Ubuntu 24.04 虚拟机中部署 OpenStack 2026.1，通过命令行验证身份鉴权、计算节点、私有网络和实例启动。

| 组件 | 在这个实验中的作用 |
| --- | --- |
| Keystone | 登录 OpenStack 并给 API 请求签发令牌。 |
| Glance | 存放实例启动使用的 CirrOS 镜像。 |
| Neutron | 提供实例的私有网络、子网和地址分配。 |
| Nova | 调度实例并通知计算节点启动它。 |
| CirrOS | 用于验证虚拟机能启动的轻量 Linux 镜像。 |

## 安装

在专用实验虚拟机里用有 `sudo` 权限的普通用户运行。虚拟机可以使用 NAT。官方文档列出了 [单虚拟机部署步骤](https://docs.openstack.org/devstack/2026.1/guides/single-vm.html) 和 [DevStack 配置说明](https://docs.openstack.org/devstack/2026.1/configuration.html)。

```bash
sudo apt-get update
sudo apt-get install -y git jq
sudo install -d -o "$(id -un)" -g "$(id -gn)" /opt/stack
git clone --branch stable/2026.1 https://opendev.org/openstack/devstack.git /opt/stack/devstack
cd /opt/stack/devstack
git checkout da2f4d73f5ad74fc8ecfbe15bd7e20f6b0982dbb
```

在项目目录中创建 `local.conf`。将 `HOST_IP` 改为 Ubuntu 实验机的 IPv4 地址，将 `ADMIN_PASSWORD` 设为实验专用的随机字母数字串。

```ini
[[local|localrc]]
HOST_IP=REPLACE_WITH_GUEST_IPV4
ADMIN_PASSWORD=REPLACE_WITH_ALPHANUMERIC_LAB_PASSWORD
DATABASE_PASSWORD=$ADMIN_PASSWORD
RABBIT_PASSWORD=$ADMIN_PASSWORD
SERVICE_PASSWORD=$ADMIN_PASSWORD
LIBVIRT_TYPE=qemu
RECLONE=no
disable_service tempest horizon cinder c-api c-bak c-sch c-vol
DOWNLOAD_DEFAULT_IMAGES=False
IMAGE_URLS=https://download.cirros-cloud.net/0.6.3/cirros-0.6.3-x86_64-disk.img
```

```bash
chmod 600 local.conf
./stack.sh
```

## 验收

完成安装后，在本项目根目录运行。

```bash
bash devstack/verify.sh /opt/stack/devstack
```

脚本检查 Keystone 是否能签发令牌、Nova 计算服务是否为 `up`，并在 Neutron 中创建实验用的 `192.168.239.0/24` 私有子网。然后它用 Glance 里的 CirrOS 镜像启动实例，确认状态为 `ACTIVE` 且分配了子网内的地址。脚本会复用同名实验资源，便于重复检查。

实测实例进入 `ACTIVE`，在私有子网分配到 `192.168.239.130`。[验收记录](../evidence/devstack-verification.json) · [Horizon 实例页面](../evidence/screenshots/live/08-openstack-instances-live.png) · [Horizon 私有网络页面](../evidence/screenshots/live/12-openstack-private-network-live.png) · [运行结果摘要](../evidence/screenshots/devstack-cirros.png)

若过早创建实例时收到 `Host is not mapped to any cell`，等待 `stack.sh` 完成并检查宿主机已在 `cell1` 中登记，再重新创建实验实例。可以用 `nova-manage cell_v2 list_hosts` 检查登记情况。[Nova 管理命令](https://docs.openstack.org/nova/2026.1/cli/nova-manage.html#cell-v2-list-hosts)
