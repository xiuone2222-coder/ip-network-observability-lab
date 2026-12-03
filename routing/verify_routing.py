#!/usr/bin/env python3
"""Verify the diamond topology. Run as root on the Containerlab VM."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time


LAB = "ip-obs-diamond"
ROUTERS = ("r1", "r2", "r3", "r4")
TARGET = "10.250.104.2"
PRIMARY = "10.250.11.2"
BACKUP = "10.250.12.2"
INTERVAL = 0.2


def command(*args, check=True):
    result = subprocess.run(args, text=True, capture_output=True, check=False, timeout=8)
    if check and result.returncode:
        raise RuntimeError(f"{' '.join(args)}: {result.stderr.strip()}")
    return result


def docker_name(node):
    return f"clab-{LAB}-{node}"


def namespaces():
    nodes = (*ROUTERS, "client-a", "client-b")
    inspection = json.loads(command("docker", "inspect", *map(docker_name, nodes)).stdout)
    host_namespace = Path("/proc/self/ns/net").stat().st_ino
    result = {}
    for node, details in zip(nodes, inspection):
        pid = details["State"]["Pid"]
        if (
            details["Config"]["Labels"].get("containerlab") != LAB
            or details["HostConfig"]["PortBindings"]
            or not details["State"]["Running"]
            or Path(f"/proc/{pid}/ns/net").stat().st_ino == host_namespace
        ):
            raise RuntimeError(f"Unexpected namespace or port publishing for {node}")
        result[node] = str(pid)
    return result


def net(pid, *args, check=True):
    return command("nsenter", "--net", "--target", pid, "--", *args, check=check)


def frr(node, show):
    return json.loads(command("docker", "exec", docker_name(node), "vtysh", "-c", show).stdout)


def sessions():
    summary = {}
    for router in ROUTERS:
        ospf = frr(router, "show ip ospf neighbor json")["neighbors"]
        bgp = frr(router, "show bgp ipv4 unicast summary json")["peers"]
        summary[router] = {
            "full_ospf_neighbors": sorted(peer for peer, entries in ospf.items()
                                          if any(entry["nbrState"].startswith("Full") for entry in entries)),
            "established_bgp_peers": sorted(peer for peer, state in bgp.items() if state["state"] == "Established"),
        }
    return summary


def route(pid):
    answer = net(pid, "ip", "-j", "route", "get", TARGET, check=False)
    return json.loads(answer.stdout)[0] if answer.returncode == 0 else {}


def observe(pids, expected_next_hop, start):
    probes = []
    consecutive = 0
    while time.monotonic() - start < 55:
        sample_start = time.monotonic()
        hop = route(pids["r1"]).get("gateway")
        ping = net(pids["client-a"], "ping", "-n", "-c", "1", "-W", "0.16", TARGET, check=False)
        success = ping.returncode == 0
        probes.append({"elapsed_s": round(time.monotonic() - start, 3), "next_hop": hop, "ping_received": success})
        consecutive = consecutive + 1 if success and hop == expected_next_hop else 0
        if consecutive == 3:
            return {"first_confirmed_ping_s": probes[-3]["elapsed_s"], "probes": probes}
        time.sleep(max(0, INTERVAL - (time.monotonic() - sample_start)))
    raise RuntimeError(f"Traffic did not stabilize through {expected_next_hop}. Last samples: {probes[-6:]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    pids = namespaces()
    for node, address, gateway, remote_network in (
        ("client-a", "10.250.101.2/24", "10.250.101.1", "10.250.104.0/24"),
        ("client-b", "10.250.104.2/24", "10.250.104.1", "10.250.101.0/24"),
    ):
        net(pids[node], "ip", "link", "set", "dev", "eth1", "up")
        net(pids[node], "ip", "address", "replace", address, "dev", "eth1")
        net(pids[node], "ip", "route", "replace", remote_network, "via", gateway)

    baseline = sessions()
    for node, state in baseline.items():
        if len(state["full_ospf_neighbors"]) != 2 or len(state["established_bgp_peers"]) != 3:
            raise RuntimeError(f"Routing protocol convergence is incomplete on {node}: {state}")
    r1_frr_route = frr("r1", "show ip route 10.250.104.0/24 json")["10.250.104.0/24"]
    underlay_route = frr("r1", "show ip route 10.250.255.4/32 json")["10.250.255.4/32"]
    if not any(item["protocol"] == "bgp" and item["installed"] for item in r1_frr_route):
        raise RuntimeError("The client network was not installed from iBGP")
    if not any(item["protocol"] == "ospf" and item["installed"] for item in underlay_route):
        raise RuntimeError("The remote router loopback was not installed from OSPF")
    print("OSPF: 2 Full neighbors per router. iBGP: 3 Established peers per router.", flush=True)
    print("r1 learned 10.250.255.4/32 through OSPF and 10.250.104.0/24 through iBGP.", flush=True)

    primary = route(pids["r1"])
    if primary.get("gateway") != PRIMARY or primary.get("dev") != "eth1":
        raise RuntimeError(f"Wrong baseline route: {primary}")
    print("Baseline route: r1 eth1 via 10.250.11.2 (r2).", flush=True)
    baseline_probe = net(pids["client-a"], "ping", "-n", "-c", "3", "-W", "1", TARGET).stdout
    print(baseline_probe.strip(), flush=True)

    try:
        start = time.monotonic()
        net(pids["r1"], "ip", "link", "set", "dev", "eth1", "down")
        failover = observe(pids, BACKUP, start)
        backup = route(pids["r1"])
        if backup.get("dev") != "eth2":
            raise RuntimeError(f"Wrong backup egress interface: {backup}")
        print(f"Link down: r1 eth2 via {BACKUP} (r3). First confirmed reply: {failover['first_confirmed_ping_s']:.3f} s.", flush=True)
    finally:
        start = time.monotonic()
        net(pids["r1"], "ip", "link", "set", "dev", "eth1", "up")

    failback = observe(pids, PRIMARY, start)
    restored = route(pids["r1"])
    print(f"Link restored: r1 {restored['dev']} via {restored['gateway']}. First confirmed reply on the primary path: "
          f"{failback['first_confirmed_ping_s']:.3f} s.", flush=True)
    print(f"ICMP sampling period target: {INTERVAL * 1000:.0f} ms. Three consecutive replies confirmed each path.", flush=True)
    result = {
        "checked_utc": datetime.now(timezone.utc).isoformat(),
        "lab": LAB,
        "management_network_internal": True,
        "sessions": baseline,
        "primary_route": primary,
        "backup_route": backup,
        "restored_route": restored,
        "probe_period_target_s": INTERVAL,
        "baseline_ping": baseline_probe,
        "failover": failover,
        "failback": failback,
    }
    network = json.loads(command("docker", "network", "inspect", "ip_obs_diamond_mgmt").stdout)[0]
    if not network["Internal"]:
        raise RuntimeError("The management network must be internal")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Verified at {result['checked_utc']}", flush=True)


if __name__ == "__main__":
    main()
