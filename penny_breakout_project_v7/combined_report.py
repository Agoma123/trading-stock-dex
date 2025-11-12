"""
Combined Report:
- Reads penny_breakout_candidates.csv (stocks) and dex_breakout_candidates.csv (crypto)
- Produces a merged top list and pushes to Discord with simple text summary
- Uses report.py for stock charts; crypto is text summary with pair links.
"""
import os, pandas as pd, yaml
from alerts_ext import send_discord_text

def load_cfg(path="config.yaml"):
    if not os.path.exists(path): return {}
    import yaml
    with open(path,"r") as f: return yaml.safe_load(f) or {}

def main():
    cfg = load_cfg()
    alerts = cfg.get("alerts") or {}
    webhook = (alerts.get("discord") or {}).get("webhook_url","")
    lines = ["**Combined Breakout Report (Stocks + Crypto)**"]

    if os.path.exists("penny_breakout_candidates.csv"):
        try:
            s = pd.read_csv("penny_breakout_candidates.csv")
            s = s.head(int(alerts.get("top_n",5)))
            lines.append("__Stocks__")
            for _, r in s.iterrows():
                lines.append(f"- {r['symbol']}  RVOL {r.get('rvol',float('nan')):.2f}  ADX {r.get('adx14',float('nan')):.1f}  RR~{r.get('rr_ratio',float('nan')):.2f}")
        except Exception as e:
            lines.append(f"(Stocks) Error: {e}")
    else:
        lines.append("_No stock candidates CSV found._")

    if os.path.exists("dex_breakout_candidates.csv"):
        try:
            d = pd.read_csv("dex_breakout_candidates.csv")
            d = d.head(int(alerts.get("top_n",5)))
            lines.append("__Crypto (DEX)__")
            for _, r in d.iterrows():
                lines.append(f"- {r['base']}/{r['quote']}  {r['chain']}  +{r['change24_pct']:.1f}%  Vol ${r['volume24_usd']:.0f}  Liq ${r['liquidity_usd']:.0f}")
        except Exception as e:
            lines.append(f"(DEX) Error: {e}")
    else:
        lines.append("_No dex candidates CSV found._")

    msg = "\n".join(lines)
    print(msg)
    if webhook:
        ok, info = send_discord_text(webhook, msg)
        print("Discord:", ok, info)

if __name__ == "__main__":
    main()
