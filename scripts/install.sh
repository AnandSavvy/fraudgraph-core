#!/bin/bash
# Runs INSIDE the TigerGraph container. Creates the schema, installs the loading job
# and queries, loads the CSVs, and installs everything for fast execution.
#   docker exec -it fraudgraph-tg bash /home/tigergraph/gsql/../scripts/install.sh
# (the setup script scripts/setup.ps1 does this for you on Windows)
set -e
cd /home/tigergraph/gsql

echo "==> 1/5 Creating schema";       gsql schema.gsql
echo "==> 2/5 Creating loading job";  gsql load_job.gsql
echo "==> 3/5 Creating queries";      for f in queries/*.gsql; do echo "    $f"; gsql "$f"; done
echo "==> 4/5 Loading data";          gsql load_data.gsql
echo "==> 5/5 Installing queries";    gsql install_queries.gsql
echo "Done. Open http://localhost:14240 (GraphStudio) or run queries with scripts/run_queries.ps1"
