
Param(
    [string]$Start = "2024-01-01",
    [string]$End = "2025-11-01",
    [string]$Symbols = "AAPL,TSLA,AMD",
    [int]$Fwd = 5,
    [switch]$Weekly
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$Venv = Join-Path $ProjectRoot ".venv"
$Py = Join-Path $Venv "Scripts\python.exe"

if (-not (Test-Path $Py)) { python -m venv $Venv }

& $Py -m pip install --upgrade pip
& $Py -m pip install -r (Join-Path $ProjectRoot "requirements.txt")

Write-Host "==> Adaptive stock screener…"
& $Py (Join-Path $ProjectRoot "adaptive_stock_screener.py")

Write-Host "==> Report with charts (stocks)…"
& $Py (Join-Path $ProjectRoot "report.py")

Write-Host "==> DEX (crypto) scanner…"
& $Py (Join-Path $ProjectRoot "dex_scanner.py")

Write-Host "==> Combined text report to Discord (optional)…"
& $Py (Join-Path $ProjectRoot "combined_report.py")

Write-Host "==> Historical backtest…"
$btArgs = @("--symbols", $Symbols, "--start", $Start, "--end", $End, "--fwd", $Fwd)
if ($Weekly) { $btArgs += "--weekly" }
& $Py (Join-Path $ProjectRoot "backtest_historical.py") @btArgs

Write-Host "✅ Done. Outputs:"
Write-Host "  - penny_breakout_candidates.csv (stocks)"
Write-Host "  - dex_breakout_candidates.csv (crypto)"
Write-Host "  - report_imgs\\ (charts)"
Write-Host "  - backtest_breakout_hits.csv"
