# DevStack Private Network and Compute Lab

[简体中文](README.md) · **English** · [Project overview](../README.en.md)

Deploy OpenStack 2026.1 in a dedicated Ubuntu 24.04 VM and verify authentication, compute, private networking, and instance startup.

| Component | Role in this lab |
| --- | --- |
| Keystone | Issues tokens for authenticated OpenStack API requests. |
| Glance | Stores the CirrOS boot image. |
| Neutron | Provides the private network, subnet, and IP assignment. |
| Nova | Schedules and starts the CirrOS instance. |

## Install

Run these commands as a regular user with `sudo` access inside the dedicated VM. NAT is sufficient for the lab environment. [Official single-VM guide](https://docs.openstack.org/devstack/2026.1/guides/single-vm.html) · [DevStack configuration](https://docs.openstack.org/devstack/2026.1/configuration.html)

```bash
sudo apt-get update
sudo apt-get install -y git jq
sudo install -d -o "$(id -un)" -g "$(id -gn)" /opt/stack
git clone --branch stable/2026.1 https://opendev.org/openstack/devstack.git /opt/stack/devstack
cd /opt/stack/devstack
git checkout da2f4d73f5ad74fc8ecfbe15bd7e20f6b0982dbb
```

Create `local.conf` in the DevStack directory. Set `HOST_IP` to the guest IPv4 address and generate an alphanumeric password for this lab.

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

## Verify

After installation, run the verification script from the root of this portfolio repository.

```bash
bash devstack/verify.sh /opt/stack/devstack
```

The script checks token issuance and the Nova compute service, creates the Neutron private subnet `192.168.239.0/24`, and waits for a new CirrOS instance to become `ACTIVE` with a private IP. It reuses matching lab resources when run again.

The instance reached `ACTIVE` and received `192.168.239.130`. [Runtime record](../evidence/devstack-verification.json) · [Horizon instance view](../evidence/screenshots/live/08-openstack-instances-live.png) · [Horizon private network view](../evidence/screenshots/live/12-openstack-private-network-live.png)

If the instance reports `Host is not mapped to any cell`, finish the `stack.sh` run and confirm the compute host appears in `cell1` using `nova-manage cell_v2 list_hosts`. Then recreate the test instance. [Nova management commands](https://docs.openstack.org/nova/2026.1/cli/nova-manage.html#cell-v2-list-hosts)
