#!/usr/bin/env python3
"""Evaluate the two client-to-client flows against an offline ACL snapshot."""

import json
from pathlib import Path

from pybatfish.client.session import Session
from pybatfish.datamodel import HeaderConstraints


def main():
    session = Session(host="127.0.0.1")
    session.set_network("ip-obs-policy")
    session.init_snapshot(str(Path(__file__).parent), name="client-access", overwrite=True)
    status = session.q.fileParseStatus().answer().frame()
    if not any("PASSED" in str(value) for value in status["Status"]):
        raise RuntimeError(f"Snapshot did not parse: {status.to_string()}")
    comparisons = []
    for protocol, port, expected in (("ICMP", None, "PERMIT"), ("TCP", "18080", "DENY")):
        header = HeaderConstraints(
            srcIps="10.250.101.2", dstIps="10.250.104.2", ipProtocols=[protocol], dstPorts=port
        )
        table = session.q.testFilters(nodes="policy-r4", filters="LAB_IN", headers=header).answer().frame()
        actions = sorted(set(map(str, table["Action"])))
        if actions != [expected]:
            raise RuntimeError(f"{protocol} expected {expected}, reported {actions}")
        print(f"Batfish LAB_IN {protocol}{'/' + port if port else ''}: {actions[0]}")
        comparisons.append({"protocol": protocol, "destination_port": port, "action": actions[0]})
    print(json.dumps({"snapshot": "client-access", "filter": "LAB_IN", "modeled_flows": comparisons}))


if __name__ == "__main__":
    main()
