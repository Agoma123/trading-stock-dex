"""
Adaptive Stock Screener wrapper:
- Calls penny_breakout_screener.py logic but progressively relaxes thresholds until it finds candidates.
- You can set a target minimum number of candidates and max relaxation passes.
"""
import os, subprocess, json, copy, yaml, sys

RELAX_PLAN = [
    {"rvol_min": 1.8},
    {"volume_surge_ratio": 1.3},
    {"adx_min": 15.0},
    {"dist_52w_max": 5.0},
    {"require_pattern": False},
    {"rr_min": 1.1},
    {"rsi_min": 35.0, "rsi_max": 80.0},
    {"weekly_trend": False},
    {"require_trend": False},
]

def load_yaml(path):
    with open(path, "r") as f:
        return yaml.safe_load(f) or {}

def save_yaml(obj, path):
    with open(path, "w") as f:
        yaml.safe_dump(obj, f)

def run_screener(config_path):
    cmd = [sys.executable, "penny_breakout_screener.py", "--config", config_path, "--intraday"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode, proc.stdout + "\n" + proc.stderr

def count_rows(csv_path):
    try:
        import pandas as pd
        df = pd.read_csv(csv_path)
        return len(df.index)
    except Exception:
        return 0

def main():
    cfg_path = "config.yaml"
    if not os.path.exists(cfg_path):
        print("config.yaml not found.")
        sys.exit(1)
    base = load_yaml(cfg_path)
    relax = (base.get("relaxation") or {})
    target = int(relax.get("min_candidates", 5))
    max_pass = int(relax.get("max_passes", 8))

    work = copy.deepcopy(base)
    tmp = "_tmp_config.yaml"
    passes = 0
    while passes <= max_pass:
        save_yaml(work, tmp)
        rc, out = run_screener(tmp)
        rows = count_rows("penny_breakout_candidates.csv")
        if rows >= target:
            print(f"✅ Found {rows} candidates after {passes} relaxation pass(es).")
            break
        print(f"Pass {passes}: only {rows} candidates — relaxing…")
        if passes < len(RELAX_PLAN):
            for k,v in RELAX_PLAN[passes].items():
                work["filters"][k] = v
        passes += 1
    # cleanup tmp
    if os.path.exists(tmp):
        os.remove(tmp)

if __name__ == "__main__":
    main()
