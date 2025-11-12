import os, sys, tempfile, io
import streamlit as st
import pandas as pd
import yaml

st.set_page_config(page_title="Breakout Dashboard (Stocks + DEX)", layout="wide")
st.title("Breakout Dashboard — Stocks + Crypto (v7)")

# --- Helpers ---
def load_cfg(path="config.yaml"):
    if not os.path.exists(path): return {}
    with open(path, "r") as f: return yaml.safe_load(f) or {}

def save_cfg(cfg, path):
    with open(path, "w") as f: yaml.safe_dump(cfg, f)

def run_module(modname, argv):
    # Import module by filename in project root
    sys.path.append(".")
    mod = __import__(modname.replace(".py",""))
    sys_argv_old = sys.argv[:]
    sys.argv = [modname] + argv
    try:
        mod.main()
    except Exception as e:
        st.error(f"{modname} error: {e}")
    finally:
        sys.argv = sys_argv_old

# --- Load existing config.yaml if present ---
cfg = load_cfg()

# ---------- Sidebar: Global Settings ----------
st.sidebar.header("Global")
top_n = st.sidebar.number_input("Top N (for reports/Discord)", 1, 20, int(((cfg.get("alerts") or {}).get("top_n") or 5)))
discord_url = st.sidebar.text_input("Discord Webhook URL", (cfg.get("alerts") or {}).get("discord", {}).get("webhook_url",""))
use_finnhub = st.sidebar.checkbox("Use Finnhub", value=(cfg.get("providers") or {}).get("finnhub", False))
use_polygon = st.sidebar.checkbox("Use Polygon", value=(cfg.get("providers") or {}).get("polygon", False))
finnhub_key = st.sidebar.text_input("FINNHUB_API_KEY (env)", value=os.environ.get("FINNHUB_API_KEY",""))
polygon_key = st.sidebar.text_input("POLYGON_API_KEY (env)", value=os.environ.get("POLYGON_API_KEY",""))

if finnhub_key: os.environ["FINNHUB_API_KEY"] = finnhub_key
if polygon_key: os.environ["POLYGON_API_KEY"] = polygon_key

# ---------- Tabs ----------
tab1, tab2, tab3, tab4 = st.tabs(["📈 Stocks (Adaptive)", "🪙 DEX (Crypto)", "🧾 Combined Report", "📊 Backtest"])

# ---------- Tab 1: Stocks (Adaptive) ----------
with tab1:
    st.subheader("Stock Screener (Adaptive Relaxation)")
    col1, col2, col3 = st.columns(3)

    price_min = col1.number_input("Min Price ($)", value=float(((cfg.get("filters") or {}).get("price_min") or 0.20)), step=0.01, format="%.2f")
    price_max = col1.number_input("Max Price ($)", value=float(((cfg.get("filters") or {}).get("price_max") or 5.00)), step=0.01, format="%.2f")
    min_avg_vol = col1.number_input("Min Avg Vol (10D)", value=int(((cfg.get("filters") or {}).get("min_avg_vol") or 1000000)), step=100000)

    rvol_min = col2.number_input("Min RVOL", value=float(((cfg.get("filters") or {}).get("rvol_min") or 2.0)), step=0.1)
    surge = col2.number_input("Min Surge vs 20D Vol", value=float(((cfg.get("filters") or {}).get("volume_surge_ratio") or 1.5)), step=0.1)
    adx_min = col2.number_input("Min ADX(14)", value=float(((cfg.get("filters") or {}).get("adx_min") or 18.0)), step=1.0)

    rr_min = col3.number_input("Min R/R (~1.2 ≈ 20%)", value=float(((cfg.get("filters") or {}).get("rr_min") or 1.2)), step=0.05)
    dist_52w_max = col3.number_input("Max Dist to 52W High (%)", value=float(((cfg.get("filters") or {}).get("dist_52w_max") or 3.0)), step=0.5)
    include_otc = col3.checkbox("Include OTC (extra_symbols.csv)", value=bool(((cfg.get("filters") or {}).get("include_otc") or False)))

    col4, col5, col6 = st.columns(3)
    require_trend = col4.checkbox("Require SMA50>SMA200", value=bool(((cfg.get("filters") or {}).get("require_trend") or True)))
    weekly_trend = col4.checkbox("Require Weekly Uptrend", value=bool(((cfg.get("filters") or {}).get("weekly_trend") or True)))
    require_pattern = col4.checkbox("Require Pattern", value=bool(((cfg.get("filters") or {}).get("require_pattern") or True)))

    rsi_min = col5.number_input("RSI Min", value=float(((cfg.get("filters") or {}).get("rsi_min") or 40.0)), step=1.0)
    rsi_max = col5.number_input("RSI Max", value=float(((cfg.get("filters") or {}).get("rsi_max") or 75.0)), step=1.0)
    catalyst_days = col5.number_input("Catalyst lookback days", value=int(((cfg.get("filters") or {}).get("catalyst_days_back") or 3)), step=1, min_value=0)

    cat_kw = col6.text_input("Catalyst keywords (comma)", value=",".join(((cfg.get("filters") or {}).get("catalyst_keywords") or ["fda","phase","trial","clinical","data","partnership","acquisition","license","uplist","offering","strategic"])))
    earnings_req = col6.checkbox("Require earnings headlines", value=bool(((cfg.get("filters") or {}).get("earnings_filter") or False)))

    st.markdown("---")
    st.subheader("Adaptive Settings")
    colA, colB = st.columns(2)
    min_cands = colA.number_input("Min candidates", 1, 100, int(((cfg.get("relaxation") or {}).get("min_candidates") or 5)))
    max_pass = colB.number_input("Max relax passes", 0, 20, int(((cfg.get("relaxation") or {}).get("max_passes") or 8)))

    if st.button("Run Adaptive Stock Screener", type="primary"):
        new_cfg = {
            "filters": {
                "price_min": float(price_min),
                "price_max": float(price_max),
                "min_avg_vol": int(min_avg_vol),
                "rvol_min": float(rvol_min),
                "dist_52w_max": float(dist_52w_max),
                "rsi_min": float(rsi_min),
                "rsi_max": float(rsi_max),
                "require_trend": bool(require_trend),
                "include_otc": bool(include_otc),
                "catalyst_days_back": int(catalyst_days),
                "catalyst_keywords": [x.strip() for x in cat_kw.split(",") if x.strip()],
                "earnings_filter": bool(earnings_req),
                "volume_surge_ratio": float(surge),
                "adx_min": float(adx_min),
                "weekly_trend": bool(weekly_trend),
                "require_pattern": bool(require_pattern),
                "rr_min": float(rr_min),
            },
            "providers": {
                "finnhub": bool(use_finnhub),
                "polygon": bool(use_polygon),
            },
            "alerts": {
                "enabled": bool(bool(discord_url)),
                "top_n": int(top_n),
                "discord": {"webhook_url": discord_url},
            },
            "relaxation": {
                "min_candidates": int(min_cands),
                "max_passes": int(max_pass),
            }
        }
        save_cfg(new_cfg, "config.yaml")
        with st.spinner("Running adaptive screener…"):
            run_module("adaptive_stock_screener.py", [])
        if os.path.exists("penny_breakout_candidates.csv"):
            df = pd.read_csv("penny_breakout_candidates.csv")
            st.success(f"Found {len(df)} stock candidates.")
            st.dataframe(df, use_container_width=True)
            st.download_button("Download Stocks CSV", df.to_csv(index=False), "penny_breakout_candidates.csv")

# ---------- Tab 2: DEX (Crypto) ----------
with tab2:
    st.subheader("DEX Scanner (DexScreener)")
    dex = (cfg.get("dex_filters") or {})
    col1, col2, col3, col4 = st.columns(4)
    liq = col1.number_input("Min Liquidity USD", value=float(dex.get("min_liquidity_usd", 50000.0)), step=5000.0)
    vol = col2.number_input("Min Volume 24h USD", value=float(dex.get("min_volume24_usd", 200000.0)), step=10000.0)
    chg = col3.number_input("Min Change 24h %", value=float(dex.get("min_change24_pct", 20.0)), step=1.0)
    age = col4.number_input("Max Age (days)", value=int(dex.get("max_age_days", 14)), step=1)

    if st.button("Run DEX Scanner", type="primary"):
        # Save config and run
        new_cfg = load_cfg()
        new_cfg["dex_filters"] = {
            "min_liquidity_usd": float(liq),
            "min_volume24_usd": float(vol),
            "min_change24_pct": float(chg),
            "max_age_days": int(age),
        }
        # keep alerts
        new_cfg["alerts"] = new_cfg.get("alerts", {"enabled": bool(discord_url), "top_n": int(top_n), "discord": {"webhook_url": discord_url}})
        save_cfg(new_cfg, "config.yaml")
        with st.spinner("Scanning DEX…"):
            run_module("dex_scanner.py", [])
        if os.path.exists("dex_breakout_candidates.csv"):
            df = pd.read_csv("dex_breakout_candidates.csv")
            st.success(f"Found {len(df)} DEX candidates.")
            st.dataframe(df, use_container_width=True)
            st.download_button("Download DEX CSV", df.to_csv(index=False), "dex_breakout_candidates.csv")

# ---------- Tab 3: Combined Report ----------
with tab3:
    st.subheader("Combined Stocks + Crypto Report")
    st.write("Sends a concise summary to Discord (if webhook set).")
    if st.button("Generate & Send Combined Report"):
        with st.spinner("Building combined report…"):
            run_module("combined_report.py", [])
        st.success("Done. Check terminal and Discord (if configured).")

# ---------- Tab 4: Backtest ----------
with tab4:
    st.subheader("Historical Backtest ≥20%")
    col1, col2, col3, col4 = st.columns(4)
    symbols = col1.text_input("Symbols (comma)", value="AAPL,TSLA,AMD")
    start = col2.text_input("Start (YYYY-MM-DD)", value="2024-01-01")
    end = col3.text_input("End (YYYY-MM-DD)", value="2025-11-01")
    fwd = col4.number_input("Forward days", 1, 20, 5)
    weekly = st.checkbox("Require weekly uptrend", value=True)

    if st.button("Run Backtest", type="primary"):
        argv = ["--symbols", symbols, "--start", start, "--end", end, "--fwd", str(int(fwd))]
        if weekly: argv.append("--weekly")
        with st.spinner("Running backtest…"):
            run_module("backtest_historical.py", argv)
        if os.path.exists("backtest_breakout_hits.csv"):
            df = pd.read_csv("backtest_breakout_hits.csv")
            st.success(f"Signals: {len(df)}")
            st.dataframe(df.head(1000), use_container_width=True)
            st.download_button("Download Backtest CSV", df.to_csv(index=False), "backtest_breakout_hits.csv")
