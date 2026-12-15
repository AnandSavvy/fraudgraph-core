# One-command setup on Windows: generate data, start TigerGraph, install everything.
# Prereqs: Docker Desktop running, Python 3.9+.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

Write-Host "==> Generating sample data"
python scripts/generate_data.py

Write-Host "==> Starting TigerGraph (first start can take several minutes)"
docker compose up -d

Write-Host "==> Waiting for TigerGraph to be ready"
for ($i = 0; $i -lt 60; $i++) {
    try {
        $r = Invoke-RestMethod http://localhost:9000/echo -TimeoutSec 3
        if ($r) { break }
    } catch { Start-Sleep -Seconds 10 }
}

Write-Host "==> Installing schema, queries and loading data"
docker cp scripts/install.sh fraudgraph-tg:/home/tigergraph/install.sh
docker exec -u tigergraph fraudgraph-tg bash /home/tigergraph/install.sh
