#!/usr/bin/env python3
"""Run every installed FraudGraph query and compare with the planted fraud.

    python scripts/run_queries.py

Works against cloud or local TigerGraph (set TG_CLOUD=0 for a local server).
"""
import json
import sys

from tg_common import GRAPH, ROOT, connect


def show(title, result):
    print(f"\n=== {title}")
    print(json.dumps(result, indent=2)[:1500])


def main():
    truth_file = ROOT / "data" / "ground_truth.json"
    if not truth_file.exists():
        sys.exit("Run python scripts/generate_data.py first.")
    truth = json.loads(truth_file.read_text())
    conn = connect(GRAPH)
    run = conn.runInstalledQuery

    ring = truth["device_ring"]["accounts"]
    cycle = truth["transfer_cycle"]["accounts"]
    mule = truth["mule"]["mule_account"]

    show("device_hubs (expect the ring device)", run("device_hubs", {"min_accounts": 3}))
    show("fan_in_mules (expect the mule)", run("fan_in_mules", {"min_senders": 8}))
    show("account_risk_scores (ring members should rank high)", run("account_risk_scores", {"top_k": 10}))
    show("device_rings (expect the 6 ring accounts)", run("device_rings", {"min_size": 3}))
    show("transfer_cycle (expect cycle_found = true)",
         run("transfer_cycle", {"start_acct": cycle[0], "max_depth": 5}))
    show("trace_funds from the mule", run("trace_funds", {"source": mule, "max_hops": 2}))
    show("shared_device_peers of a ring member", run("shared_device_peers", {"acct": ring[0]}))
    show("account_profile of the mule", run("account_profile", {"acct": mule}))

    print("\nExpected answers from data/ground_truth.json")
    print(f"  ring accounts : {', '.join(ring)}")
    print(f"  cycle accounts: {', '.join(cycle)}")
    print(f"  mule account  : {mule}")


if __name__ == "__main__":
    main()
