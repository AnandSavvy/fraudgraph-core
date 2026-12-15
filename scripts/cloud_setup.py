#!/usr/bin/env python3
"""Set up FraudGraph on a TigerGraph cloud workspace from your own computer.

    python scripts/generate_data.py          # once, creates data/*.csv
    python scripts/cloud_setup.py            # schema + queries + data
    python scripts/cloud_setup.py --step data   # or run one step at a time

Steps (run in this order by default):
  schema   create vertex/edge types and the FraudGraph graph      (gsql/schema.gsql)
  queries  create + install the 8 GSQL queries                    (gsql/queries/*.gsql)
  data     upsert the CSV rows over the REST API in batches

Why upsert instead of a loading job? A loading job reads files that live ON the
TigerGraph server. A cloud workspace cannot see files on your laptop, so we push
rows through the REST API instead. gsql/load_job.gsql is still the pattern you
will use on a server with data access (S3, local disk), so it stays in the repo.
"""
import argparse
import csv
import sys
import time

from tg_common import GRAPH, ROOT, connect, run_gsql

BATCH = 2000


def read_csv(name):
    path = ROOT / "data" / name
    if not path.exists():
        sys.exit(f"{path} not found. Run: python scripts/generate_data.py")
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def batches(rows, size=BATCH):
    for i in range(0, len(rows), size):
        yield rows[i:i + size]


# (vertex type, csv file, id column, attribute builder)
VERTICES = [
    ("Customer", "customers.csv", "customer_id",
     lambda r: {"name": r["name"], "country": r["country"], "risk_flag": r["risk_flag"] == "true"}),
    ("Account", "accounts.csv", "account_id",
     lambda r: {"opened_date": r["opened_date"], "status": r["status"]}),
    ("Device", "devices.csv", "device_id", lambda r: {"device_type": r["device_type"]}),
    ("IP", "ips.csv", "ip_address", lambda r: {"country": r["country"]}),
    ("Merchant", "merchants.csv", "merchant_id",
     lambda r: {"name": r["name"], "category": r["category"]}),
]

# (source type, edge type, target type, csv file, source column, target column, attribute builder)
EDGES = [
    ("Customer", "OWNS", "Account", "owns.csv", "customer_id", "account_id", lambda r: {}),
    ("Account", "USES_DEVICE", "Device", "uses_device.csv", "account_id", "device_id", lambda r: {}),
    ("Account", "LOGGED_FROM", "IP", "logged_from.csv", "account_id", "ip_address", lambda r: {}),
    ("Account", "TRANSFER", "Account", "transfers.csv", "from_account", "to_account",
     lambda r: {"txn_id": r["txn_id"], "amount": float(r["amount"]), "ts": r["ts"]}),
    ("Account", "PAYS", "Merchant", "payments.csv", "account_id", "merchant_id",
     lambda r: {"txn_id": r["txn_id"], "amount": float(r["amount"]), "ts": r["ts"]}),
]


def step_schema():
    print("== Creating schema")
    conn = connect()
    run_gsql(conn, (ROOT / "gsql" / "schema.gsql").read_text(encoding="utf-8"), "schema.gsql")


def step_queries():
    print("== Creating and installing queries (installing takes a few minutes)")
    conn = connect(GRAPH)
    for path in sorted((ROOT / "gsql" / "queries").glob("*.gsql")):
        run_gsql(conn, path.read_text(encoding="utf-8"), path.name)
    run_gsql(conn, (ROOT / "gsql" / "install_queries.gsql").read_text(encoding="utf-8"),
             "INSTALL QUERY ALL")


def step_data():
    print("== Loading data")
    conn = connect(GRAPH)
    for vtype, fname, id_col, attrs in VERTICES:
        rows = read_csv(fname)
        for chunk in batches(rows):
            conn.upsertVertices(vtype, [(r[id_col], attrs(r)) for r in chunk])
        print(f"  {vtype:<9} {len(rows):>6} rows from {fname}")
    for src_t, etype, tgt_t, fname, src_col, tgt_col, attrs in EDGES:
        rows = read_csv(fname)
        for chunk in batches(rows):
            conn.upsertEdges(src_t, etype, tgt_t, [(r[src_col], r[tgt_col], attrs(r)) for r in chunk])
        print(f"  {etype:<11} {len(rows):>6} rows from {fname}")
    verify(conn)


def verify(conn):
    """Compare what the server holds against the CSV row counts."""
    print("== Verifying counts (server vs CSV)")
    ok = True
    for vtype, fname, *_ in VERTICES:
        got, want = conn.getVertexCount(vtype, realtime=True), len(read_csv(fname))
        ok &= got == want
        print(f"  {vtype:<9} server={got:<6} csv={want:<6} {'OK' if got == want else 'MISMATCH'}")
    for _, etype, _, fname, *_ in EDGES:
        got, want = conn.getEdgeCount(etype).get(etype, 0), len(read_csv(fname))   # returns {edge_type: count}
        ok &= got == want
        print(f"  {etype:<11} server={got:<6} csv={want:<6} {'OK' if got == want else 'MISMATCH'}")
    if not ok:
        sys.exit("Some counts do not match. See docs/SETUP.md troubleshooting.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--step", choices=["schema", "queries", "data", "all"], default="all")
    args = p.parse_args()
    start = time.time()
    if args.step in ("schema", "all"):
        step_schema()
    if args.step in ("queries", "all"):
        step_queries()
    if args.step in ("data", "all"):
        step_data()
    print(f"Done in {time.time() - start:.0f}s. Next: python scripts/run_queries.py")


if __name__ == "__main__":
    main()
