# Setup guide

**Recommended: TigerGraph cloud (free tier).** Nothing to install except Python, which makes it a good fit for a locked-down work laptop. A local Docker route is at the bottom.

> **Data rule:** use only the synthetic data in this repo on a free personal workspace. Never load real company or client data into it.

## 1. Get a cloud workspace

1. Open https://savanna.tgcloud.io and sign up (use a personal email if this is a personal account).
2. Create a **free** workspace. Wait until its status is *Ready* (a few minutes).
3. Open the workspace and find its **connection details**: the host looks like `https://xxxxxxxx.i.tgcloud.io`. Note your database **username** and **password** (the console shows or lets you set them; the exact screen names change, so look under the workspace's *Connect* or *Access Management* area).
4. Check your office network can reach it: open the host URL in a browser. If it is blocked, you need IT to allow `*.tgcloud.io`, or work from home.

Free workspaces pause when idle. If a script cannot connect, resume the workspace in the console first.

## 2. Configure the project

```powershell
cd fraudgraph-core
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and set `TG_HOST`, `TG_USERNAME` and `TG_PASSWORD` (or `TG_SECRET`). `.env` is git-ignored, so your credentials stay off GitHub. Never paste them into a file that is committed.

## 3. Build it

```powershell
python scripts/generate_data.py     # creates data/*.csv and data/ground_truth.json
python scripts/cloud_setup.py       # schema, queries (several minutes to install), data, then a count check
python scripts/run_queries.py       # runs every query and prints what it should find
```

You can run one step at a time: `python scripts/cloud_setup.py --step schema` (or `queries`, or `data`).

Then open the workspace's **GraphStudio** from the console to see the graph visually.

## No-script alternative (fully manual, good for learning the UI)

1. In the workspace, open the **GSQL editor** (inside GraphStudio / Insights, wording varies) and run `gsql/schema.gsql`.
2. Run each file in `gsql/queries/`, then `gsql/install_queries.gsql`.
3. In GraphStudio, use **Map Data to Graph**, upload each CSV from `data/`, map columns to vertices and edges, then **Load Data**.

## Troubleshooting

- **Connection refused / timeout:** workspace is paused or the office firewall blocks `tgcloud.io`.
- **401 / authentication errors:** wrong username, password or secret. Check `.env` for stray spaces.
- **`schema` step says a type already exists:** the schema was created on an earlier run. Drop the graph in the GSQL editor (`DROP GRAPH FraudGraph`) and the vertex/edge types, or just continue with `--step queries`.
- **Query install error:** the message names the query and line. Fix that file, then re-run `--step queries`. Please open an issue or ask for help with the exact message; the GSQL in this repo is a first draft.
- **Count mismatch in the data step:** re-run `--step data`. Upserts are idempotent, so re-running is safe.
- **`ModuleNotFoundError: pyTigerGraph`:** activate the virtual environment and run `pip install -r requirements.txt`.
- **Scripts work but a driver call fails with a port error:** cloud workspaces use port 443. Keep `TG_CLOUD=1`.

## Optional: local Docker instead

Needs Docker Desktop with WSL2 and 6-8 GB of free RAM, and on larger companies a paid Docker licence. Not recommended on a work laptop.

```powershell
python scripts/generate_data.py
./scripts/setup.ps1        # starts TigerGraph, installs schema + queries, loads data with the loading job
./scripts/run_queries.ps1  # runs queries over REST
```

Or use the Python scripts against local TigerGraph by setting `TG_HOST=http://localhost` and `TG_CLOUD=0` in `.env`. GraphStudio is at http://localhost:14240.
