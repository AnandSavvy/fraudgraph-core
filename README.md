# FraudGraph Core

A beginner-friendly TigerGraph project: model a payment network as a graph and use **GSQL** to catch three classic fraud patterns. Part 1 of a series (next: enterprise ingestion from Oracle/Snowflake, a REST/reporting API, and a performance-tuning lab).

## What you'll learn

| Skill | Where |
|---|---|
| Graph schema design (vertices, edges, reverse edges, discriminators) | [`gsql/schema.gsql`](gsql/schema.gsql) |
| Loading jobs (CSV to graph) | [`gsql/load_job.gsql`](gsql/load_job.gsql) |
| GSQL: SELECT, accumulators, multi-hop, WHILE loops, components | [`gsql/queries/`](gsql/queries) |
| Coming from Neo4j? Cypher-to-GSQL translation | [`docs/CYPHER_vs_GSQL.md`](docs/CYPHER_vs_GSQL.md) |

## The graph

```
(Customer)-[OWNS]->(Account)-[USES_DEVICE]->(Device)
                     |  \-[LOGGED_FROM]->(IP)
                     |  \-[PAYS]->(Merchant)
                     \-[TRANSFER {amount, ts}]->(Account)
```

## Fraud patterns (planted in the sample data, so you can verify your queries)

| Pattern | Query | What it finds |
|---|---|---|
| Device ring | `q03_device_hubs`, `q08_device_rings` | 6 accounts of different customers sharing one device |
| Circular transfers | `q04_transfer_cycle` | money looping A to B to C to D back to A |
| Money mule | `q06_fan_in_mules` | one account receiving from 12 different senders in a day |

All queries: `q01` account profile, `q02` shared-device peers, `q03` device hubs, `q04` transfer cycle, `q05` trace funds, `q06` fan-in mules, `q07` rule-based risk score, `q08` device rings (hand-written connected components).

## Quick start (TigerGraph cloud, free tier)

Prerequisites: Python 3.9+ and a free workspace at https://savanna.tgcloud.io. No Docker needed. Full steps, including where to find your host and credentials, are in [`docs/SETUP.md`](docs/SETUP.md).

```powershell
pip install -r requirements.txt
copy .env.example .env              # then fill in TG_HOST, TG_USERNAME, TG_PASSWORD
python scripts/generate_data.py     # synthetic data with planted fraud
python scripts/cloud_setup.py       # schema, queries, data, then a count check
python scripts/run_queries.py       # runs every query and shows what it should find
```

Then open GraphStudio from your workspace and explore the graph visually. A local Docker setup (`docker-compose.yml`, `scripts/setup.ps1`) is also included as an option.

> Status: the Python scripts were checked against the pyTigerGraph API, but the GSQL and the end-to-end run are still being validated on a live workspace. If something fails, the error names the file and line.

## Exercises (do these to make the repo yours)

1. Generalize `transfer_cycle` to scan **all** accounts and list every cycle.
2. Add a `Transaction` vertex instead of the `TRANSFER` edge. What gets easier? What gets slower?
3. Add a time window to `fan_in_mules` (senders within 24 hours only).
4. Replace `q08` with the built-in `tg_wcc` algorithm from the GSQL graph algorithm library and compare.

## License

MIT
