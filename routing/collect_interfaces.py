#!/usr/bin/env python3
"""Read eth1 on two FRRouting nodes with Nornir and Netmiko over SSH."""

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from nornir import InitNornir
from nornir_netmiko.tasks import netmiko_send_command


ROUTERS = {"r1": "172.31.240.11", "r4": "172.31.240.14"}


def interface_data(router, transcript):
    start = re.search(r'(?m)^[ \t]*\{\s*"eth1"\s*:', transcript)
    if start is None:
        raise ValueError(f"{router} did not return eth1 as JSON: {transcript[:250]!r}")
    interface, _ = json.JSONDecoder().raw_decode(transcript[start.start():].lstrip())
    return interface["eth1"]


def collect(args):
    with TemporaryDirectory() as directory:
        inventory_dir = Path(directory)
        hosts = {
            name: {"hostname": address, "username": "admin", "platform": "terminal_server"}
            for name, address in ROUTERS.items()
        }
        defaults = {
            "connection_options": {"netmiko": {"extras": {
                "use_keys": True,
                "key_file": str(args.key.resolve(strict=True)),
                "allow_agent": False,
                "ssh_strict": True,
                "system_host_keys": False,
                "alt_host_keys": True,
                "alt_key_file": str(args.known_hosts.resolve(strict=True)),
                "conn_timeout": 5,
                "auth_timeout": 5,
            }}}
        }
        inventory = {
            "host_file": hosts,
            "group_file": {},
            "defaults_file": defaults,
        }
        options = {}
        for option, data in inventory.items():
            file = inventory_dir / f"{option}.yaml"
            file.write_text(json.dumps(data), encoding="utf-8")
            options[option] = str(file)
        runner = InitNornir(
            inventory={"plugin": "SimpleInventory", "options": options},
            runner={"plugin": "threaded", "options": {"num_workers": 2}},
            logging={"enabled": False},
        )
        try:
            result = runner.run(
                task=netmiko_send_command,
                command_string="show interface eth1 json",
                expect_string=r"(?m)^\}[ \t]*\n[ \t]*r[14][#>][ \t]*$",
                auto_find_prompt=False,
                strip_prompt=False,
                read_timeout=15,
            )
            result.raise_on_error()
            return {name: interface_data(name, result[name][0].result) for name in ROUTERS}
        finally:
            runner.close_connections(on_good=True, on_failed=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--known-hosts", required=True, type=Path)
    parser.add_argument("--phase", required=True, choices=("baseline", "fault", "recovered"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    interfaces = collect(args)
    checked = datetime.now(timezone.utc).isoformat()
    records = []
    for node, interface in interfaces.items():
        expected = "down" if node == "r1" and args.phase == "fault" else "up"
        administrative = interface["administrativeStatus"].lower()
        operational = interface.get("operationalStatus", "not_reported").lower()
        is_disabled = expected == "down" and operational == "not_reported" and "LOWER_UP" not in interface["flags"]
        if administrative != expected or (operational != expected and not is_disabled):
            raise RuntimeError(f"{args.phase} {node} eth1 expected {expected}, reported {administrative}/{operational}")
        records.append({
            "checked_utc": checked,
            "phase": args.phase,
            "router": node,
            "interface": "eth1",
            "administrative_status": administrative,
            "operational_status": operational,
        })
        print(f"{args.phase:10}  {node} eth1  admin={administrative}  oper={operational}  {checked}", flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    main()
