# Calls each installed query through the REST API and prints the JSON.
# Reads the planted fraud accounts from data/ground_truth.json so results are checkable.
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$truth = Get-Content "$root/data/ground_truth.json" | ConvertFrom-Json
$base = "http://localhost:9000/query/FraudGraph"

function Invoke-Q($name, $qs = "") {
    Write-Host "`n=== $name $qs" -ForegroundColor Cyan
    (Invoke-RestMethod "$base/${name}?$qs") | ConvertTo-Json -Depth 8
}

Invoke-Q "device_hubs" "min_accounts=3"
Invoke-Q "fan_in_mules" "min_senders=8"
Invoke-Q "account_risk_scores" "top_k=10"
Invoke-Q "device_rings" "min_size=3"
Invoke-Q "transfer_cycle" "start_acct=$($truth.transfer_cycle.accounts[0])&max_depth=5"
Invoke-Q "trace_funds" "source=$($truth.mule.mule_account)&max_hops=2"
Invoke-Q "shared_device_peers" "acct=$($truth.device_ring.accounts[0])"
Invoke-Q "account_profile" "acct=$($truth.mule.mule_account)"

Write-Host "`nExpected: ring $($truth.device_ring.accounts -join ', ')"
Write-Host "          mule $($truth.mule.mule_account), cycle $($truth.transfer_cycle.accounts -join ', ')"
