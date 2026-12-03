# IP Network Automation

The routing experiment runs in Containerlab on Linux. Four FRRouting nodes form a diamond between two Linux clients. OSPF advertises router loopbacks and iBGP advertises client subnets across the fabric.

## Routing topology

```mermaid
flowchart LR
  A[Client A] --- R1[FRR edge A]
  R1 --- R2[FRR transit 1]
  R1 --- R3[FRR transit 2]
  R2 --- R4[FRR edge B]
  R3 --- R4
  R4 --- B[Client B]
```

The [lab topology](../routing/diamond.clab.yml) uses a dedicated Docker management bridge. Create it as an internal network before deployment. From the repository root on the lab VM, run the following commands. [Containerlab FRRouting documentation](https://containerlab.dev/manual/kinds/frr/)

```bash
sudo docker network create --driver bridge --internal --subnet 172.31.240.0/24 --label owner=ip-obs-diamond ip_obs_diamond_mgmt
sudo containerlab deploy -t routing/diamond.clab.yml
sudo docker exec clab-ip-obs-diamond-r1 vtysh -c 'show ip ospf neighbor'
sudo docker exec clab-ip-obs-diamond-r1 vtysh -c 'show bgp ipv4 unicast summary'
sudo python3 routing/verify_routing.py --output /tmp/routing-verification.json
```

Run the verifier after each router has two Full OSPF neighbors and three Established iBGP peers. The verifier configures the two lab clients, checks the installed routes, takes `r1:eth1` down, and brings it back up. It measures the first of three consecutive successful replies observed through the expected path. [Routing verification](../evidence/routing-verification.json) · [Screenshot](../evidence/screenshots/containerlab-routing.png)

## Interface inventory over SSH

Use the read-only [collector](../routing/collect_interfaces.py) with a lab client key authorized for `admin` on `r1` and `r4`, and a `known_hosts` file containing the host keys obtained from the two lab consoles. Run it on the Linux lab VM, which can reach the internal management subnet. Install Nornir 3.6.1, Netmiko 4.6.0 and `nornir-netmiko` 1.0.1 in the experiment's Python environment. For example, collect the baseline with the following command and repeat with the `fault` and `recovered` phases during the controlled link test.

```bash
python3 routing/collect_interfaces.py --key "$LAB_CLIENT_KEY" --known-hosts "$LAB_KNOWN_HOSTS" \
  --phase baseline --output /tmp/router-interfaces-baseline.csv
```

FRRouting reports `administrativeStatus: down` and omits the operational status for the disabled interface. The CSV records that omission as `not_reported`. The second router acts as a control with its interface up throughout. [CSV](../evidence/router-interface-audit.csv) · [Screenshot](../evidence/screenshots/router-ssh.png)

## Batfish policy verification

The [offline snapshot](../routing/batfish/configs/policy-r4.cfg) contains an IOS-format ACL for two synthetic clients. The verifier compared its result to a matching temporary rule on the destination client in the running Linux topology. ICMP stayed reachable and TCP port 18080 was rejected. The live rule counter incremented, and removing the rule restored HTTP. [Verification record](../evidence/batfish-verification.json) · [Screenshot](../evidence/screenshots/batfish-policy.png)

## Milestones

| Work | Acceptance check |
| --- | --- |
| FRR routing and convergence | Confirm neighbors, selected next hops, end-to-end traffic, and observed recovery. Record the probe interval. |
| Netmiko / Nornir | Read interface state on two owned lab nodes over SSH. Export a timestamped CSV and compare before/after state. |
| Batfish | Analyze supported configuration snapshots. Compare an allowed and a denied test path, then validate behavior in the live lab. |
| Dockprom, Grafana, Alertmanager | Display a container metric and collect evidence of alert delivery and recovery. |
| Argo CD and Robot Framework | Reconcile a change to an isolated Kubernetes demo and run a separate regression test. |

Record the configuration revision and evidence for each completed milestone. Keep real credentials and machine identifiers in local files.
