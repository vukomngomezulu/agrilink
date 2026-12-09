# Read-only checks. Run from the AgriLink project directory.
$ErrorActionPreference = 'Stop'
if (-not (Test-Path '.env')) { throw 'Missing .env: copy your existing private .env to this project folder.' }
if (-not (Test-Path 'market_prices.csv')) { throw 'Missing market_prices.csv; the mandatory price rule needs it.' }
Write-Host 'Checking local gateway (8080)...'
try {
    $api = Invoke-RestMethod 'http://127.0.0.1:8080/api/' -TimeoutSec 10
    $api | ConvertTo-Json -Depth 3
} catch { throw "API gateway check failed: $($_.Exception.Message)" }
foreach ($path in @('/', '/buyer-app/', '/farmer-app/', '/transport-app/', '/admin-dashboard/')) {
    try {
        $r = Invoke-WebRequest -UseBasicParsing ('http://127.0.0.1:8080' + $path) -TimeoutSec 10
        Write-Host "$path -> $($r.StatusCode)"
    } catch { Write-Warning "$path -> $($_.Exception.Message)" }
}
