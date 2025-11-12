"""
DEX Breakout Scanner (DexScreener API) — v7.1
Robust to schema variants for 24h change / volume / liquidity fields.
"""
import os, time, math, datetime as dt
import requests
import pandas as pd
import yaml

DEX_API = "https://api.dexscreener.com/latest/dex/"
HOT_ENDPOINTS = [
    "pairs/ethereum",
    "pairs/arbitrum",
    "pairs/base",
    "pairs/solana",
    "pairs/bsc",
    "pairs/polygon",
    "pairs/avalanche",
]

DEFAULTS = {
    "min_liquidity_usd": 50000.0,
    "min_volume24_usd": 200000.0,
    "min_change24_pct": 20.0,
    "max_age_days": 14,
    "max_pairs": 2000,
}

def load_cfg(path="config.yaml"):
    if not os.path.exists(path): return {}
    with open(path, "r") as f: return yaml.safe_load(f) or {}

def fetch_endpoint(path):
    try:
        r = requests.get(DEX_API + path, timeout=25)
        r.raise_for_status()
        return r.json().get("pairs", []) or []
    except Exception:
        return []

def is_recent(ts_ms, max_age_days):
    if not ts_ms or max_age_days <= 0: return True
    try:
        created = dt.datetime.utcfromtimestamp(int(ts_ms)/1000)
        return (dt.datetime.utcnow() - created).days <= max_age_days
    except Exception:
        return True

def get_change24(p: dict) -> float:
    # Try nested dict first
    pc = p.get("priceChange")
    if isinstance(pc, dict):
        val = pc.get("h24")
        if val is not None:
            try: return float(val)
            except: pass
    # Alternate flat keys commonly seen
    for k in ("priceChange24h","change24h","priceChangeH24","change24"):
        if k in p and p.get(k) is not None:
            try: return float(p.get(k))
            except: pass
    return 0.0

def get_volume24_usd(p: dict) -> float:
    v = p.get("volume")
    if isinstance(v, dict):
        val = v.get("h24")
        if val is not None:
            try: return float(val)
            except: pass
    # Fall back to common flat keys
    for k in ("volume24hUsd","volumeUsd24h","volume24h"):
        if k in p and p.get(k) is not None:
            try: return float(p.get(k))
            except: pass
    return 0.0

def get_liquidity_usd(p: dict) -> float:
    l = p.get("liquidity")
    if isinstance(l, dict):
        val = l.get("usd")
        if val is not None:
            try: return float(val)
            except: pass
    # Fall back to common flat keys
    for k in ("liquidityUsd","liquidityUSD","liqUsd"):
        if k in p and p.get(k) is not None:
            try: return float(p.get(k))
            except: pass
    return 0.0

def scan_dex(cfg):
    f = (cfg.get("dex_filters") or {})
    pars = {**DEFAULTS, **f}
    rows = []
    for ep in HOT_ENDPOINTS:
        pairs = fetch_endpoint(ep)
        for p in pairs:
            try:
                price = float(p.get("priceUsd") or 0.0)
                chg24 = get_change24(p)
                vol24 = get_volume24_usd(p)
                liq = get_liquidity_usd(p)
                age_ok = is_recent(p.get("pairCreatedAt"), pars["max_age_days"])
                if liq >= pars["min_liquidity_usd"] and vol24 >= pars["min_volume24_usd"] and chg24 >= pars["min_change24_pct"] and age_ok:
                    rows.append({
                        "asset_type": "CRYPTO",
                        "chain": p.get("chainId"),
                        "dex": p.get("dexId"),
                        "pair_address": p.get("pairAddress"),
                        "base": (p.get("baseToken") or {}).get("symbol"),
                        "quote": (p.get("quoteToken") or {}).get("symbol"),
                        "price_usd": price,
                        "change24_pct": chg24,
                        "volume24_usd": vol24,
                        "liquidity_usd": liq,
                        "pair_url": p.get("url"),
                        "created_at_ms": p.get("pairCreatedAt"),
                    })
            except Exception:
                # Skip malformed items, keep scanning
                continue
        time.sleep(0.25)
        if len(rows) >= pars["max_pairs"]:
            break

    df = pd.DataFrame(rows)
    if df.empty:
        print("No DEX candidates met the criteria. Try relaxing dex_filters in config.yaml.")
        return df
    df = df.sort_values(["change24_pct","volume24_usd"], ascending=[False, False])
    out = "dex_breakout_candidates.csv"
    df.to_csv(out, index=False)
    print(f"Saved {len(df)} DEX candidates -> {out}")
    return df

def main():
    cfg = load_cfg()
    scan_dex(cfg)

if __name__ == "__main__":
    main()
