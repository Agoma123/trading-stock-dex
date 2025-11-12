# Version 7 — Crypto DEX + Adaptive Relaxation

New:
- **DEX scanner** (`dex_scanner.py`) using DexScreener public API, filters by 24h change, volume USD, liquidity USD, token age.
- **Adaptive stock screener** (`adaptive_stock_screener.py`) that progressively relaxes thresholds until it finds at least N candidates.
- **Combined report** (`combined_report.py`) to send a single stocks+crypto summary to Discord.
- **run_all_v7.ps1** orchestrates adaptive stocks → report → DEX → combined report → historical backtest.

Usage (PowerShell in VS Code):
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass  # if needed
.un_all_v7.ps1
```
Adjust `config.yaml`:
- `relaxation.min_candidates`, `relaxation.max_passes`
- `dex_filters.*`
- `alerts.discord.webhook_url` to enable Discord summaries
