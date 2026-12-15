#!/usr/bin/env python3
"""Generate synthetic payment data for FraudGraph, with fraud patterns planted on purpose.

Why plant fraud? Because then every GSQL query in this repo has a known right answer.
After generating, see data/ground_truth.json for exactly which accounts are fraudulent,
and check that your queries find them.

Planted patterns:
  1. DEVICE RING  - 6 accounts of different customers sharing one device and two IPs.
  2. TRANSFER CYCLE - 4 accounts passing ~9,000 around in a loop (A->B->C->D->A).
  3. MULE ACCOUNT - 1 account receiving from 12 different senders in 24h, then cashing out.

Usage:
    python scripts/generate_data.py                 # default size
    python scripts/generate_data.py --customers 5000 --seed 7
Only the standard library is used, so there is nothing to install.
"""
import argparse
import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

FMT = "%Y-%m-%d %H:%M:%S"
FIRST = ["Asha", "Ben", "Carla", "Dev", "Elena", "Femi", "Grace", "Hiro", "Isla", "Jon",
         "Kavya", "Liam", "Maya", "Noah", "Omar", "Priya", "Quinn", "Ravi", "Sofia", "Tariq"]
LAST = ["Shah", "Nguyen", "Garcia", "Smith", "Khan", "Rossi", "Kim", "Brown", "Patel", "Silva"]
COUNTRIES = ["US", "CA", "GB", "IN", "DE", "MX"]
DEVICE_TYPES = ["ios", "android", "web"]
CATEGORIES = ["grocery", "travel", "electronics", "gaming", "dining", "utilities", "crypto"]


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--customers", type=int, default=400)
    p.add_argument("--merchants", type=int, default=40)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "data"))
    args = p.parse_args()

    rng = random.Random(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    start = datetime(2026, 10, 1)

    def when(day_offset=None, extra_seconds=0):
        if day_offset is None:
            return (start + timedelta(seconds=rng.randint(0, 60 * 86400))).strftime(FMT)
        return (start + timedelta(days=day_offset, seconds=extra_seconds)).strftime(FMT)

    customers, accounts, owns = [], [], []
    uses_device, logged_from, devices = [], [], {}
    transfers, payments = [], []
    ip_pool = [f"10.{i // 250}.{i % 250}.{rng.randint(1, 250)}" for i in range(args.customers // 2)]
    ip_country = {ip: rng.choice(COUNTRIES) for ip in ip_pool}
    counters = {"cust": 0, "acct": 0, "dev": 0, "txn": 0, "pay": 0}

    def new_customer(flag=False):
        counters["cust"] += 1
        cid = f"C{counters['cust']:05d}"
        customers.append([cid, f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                          rng.choice(COUNTRIES), str(flag).lower()])
        return cid

    def new_account(cid):
        counters["acct"] += 1
        aid = f"A{counters['acct']:05d}"
        opened = (datetime(2022, 1, 1) + timedelta(days=rng.randint(0, 1400))).strftime(FMT)
        accounts.append([aid, opened, "ACTIVE"])
        owns.append([cid, aid])
        return aid

    def new_device():
        counters["dev"] += 1
        did = f"D{counters['dev']:05d}"
        devices[did] = rng.choice(DEVICE_TYPES)
        return did

    def add_transfer(src, dst, amount, ts):
        counters["txn"] += 1
        transfers.append([f"T{counters['txn']:07d}", src, dst, f"{amount:.2f}", ts])

    # ---- 1. normal population -------------------------------------------------
    normal_accounts, last_device = [], None
    for _ in range(args.customers):
        cid = new_customer(flag=rng.random() < 0.02)
        for _ in range(rng.choice([1, 1, 2])):
            aid = new_account(cid)
            normal_accounts.append(aid)
            # 5% of accounts share a "family" device with the previous account (harmless noise)
            dev = last_device if (last_device and rng.random() < 0.05) else new_device()
            last_device = dev
            uses_device.append([aid, dev])
            for ip in rng.sample(ip_pool, rng.choice([1, 2])):
                logged_from.append([aid, ip])

    for _ in range(len(normal_accounts) * 4):
        a, b = rng.sample(normal_accounts, 2)
        add_transfer(a, b, min(5000, max(5, rng.lognormvariate(5.0, 1.0))), when())

    merchants = [[f"M{i:03d}", f"Merchant {i}", rng.choice(CATEGORIES)] for i in range(1, args.merchants + 1)]
    for aid in normal_accounts:
        for _ in range(rng.randint(0, 5)):
            counters["pay"] += 1
            m = rng.choice(merchants)[0]
            payments.append([f"P{counters['pay']:07d}", aid, m,
                             f"{min(2000, max(3, rng.lognormvariate(3.5, 1.0))):.2f}", when()])

    truth = {}

    # ---- 2. planted: device ring ------------------------------------------------
    ring_dev = new_device()
    ring_ips = rng.sample(ip_pool, 2)
    ring = []
    for i in range(6):
        cid = new_customer(flag=(i < 2))   # two of the six owners are already flagged
        aid = new_account(cid)
        ring.append(aid)
        uses_device.append([aid, ring_dev])
        for ip in ring_ips:
            logged_from.append([aid, ip])
    truth["device_ring"] = {"device": ring_dev, "accounts": ring}

    # ---- 3. planted: transfer cycle --------------------------------------------
    cyc = []
    for _ in range(4):
        aid = new_account(new_customer())
        uses_device.append([aid, new_device()])
        logged_from.append([aid, rng.choice(ip_pool)])
        cyc.append(aid)
    for i, amt in enumerate([9500, 9400, 9300, 9200]):
        add_transfer(cyc[i], cyc[(i + 1) % 4], amt, when(30, i * 3600))
    truth["transfer_cycle"] = {"accounts": cyc, "order": "A->B->C->D->A"}

    # ---- 4. planted: mule account ----------------------------------------------
    mule = new_account(new_customer())
    cashout = new_account(new_customer())
    for acct in (mule, cashout):
        uses_device.append([acct, new_device()])
        logged_from.append([acct, rng.choice(ip_pool)])
    senders = rng.sample(normal_accounts, 12)
    total = 0.0
    for i, s in enumerate(senders):
        amt = rng.randint(400, 900)
        total += amt
        add_transfer(s, mule, amt, when(40, i * 1800))
    add_transfer(mule, cashout, total * 0.6, when(41, 3600))
    add_transfer(mule, cashout, total * 0.38, when(41, 7200))
    truth["mule"] = {"mule_account": mule, "cashout_account": cashout, "senders": senders}

    # ---- write files -------------------------------------------------------------
    write_csv(out / "customers.csv", ["customer_id", "name", "country", "risk_flag"], customers)
    write_csv(out / "accounts.csv", ["account_id", "opened_date", "status"], accounts)
    write_csv(out / "devices.csv", ["device_id", "device_type"], sorted(devices.items()))
    write_csv(out / "ips.csv", ["ip_address", "country"], sorted(ip_country.items()))
    write_csv(out / "merchants.csv", ["merchant_id", "name", "category"], merchants)
    write_csv(out / "owns.csv", ["customer_id", "account_id"], owns)
    write_csv(out / "uses_device.csv", ["account_id", "device_id"], uses_device)
    write_csv(out / "logged_from.csv", ["account_id", "ip_address"], logged_from)
    write_csv(out / "transfers.csv", ["txn_id", "from_account", "to_account", "amount", "ts"], transfers)
    write_csv(out / "payments.csv", ["txn_id", "account_id", "merchant_id", "amount", "ts"], payments)
    (out / "ground_truth.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")

    print(f"Wrote data to {out}")
    print(f"  customers={len(customers)} accounts={len(accounts)} devices={len(devices)} "
          f"ips={len(ip_country)} merchants={len(merchants)}")
    print(f"  transfers={len(transfers)} payments={len(payments)}")
    print("  planted: device ring, transfer cycle, mule account (see data/ground_truth.json)")


if __name__ == "__main__":
    main()
