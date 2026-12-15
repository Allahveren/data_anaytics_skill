#!/usr/bin/env python3
"""Monitoring check for CAP Stage 7 (tasks 7.1-7.2).

Compares a new data extract (--current) with the reference data (--baseline):
  - KPI values vs thresholds and % change (config "kpis")
  - Population Stability Index (PSI) drift for numeric and categorical columns
  - missing-rate and schema changes
Writes monitor_report.md and monitor_result.json. Exit 0 green, 1 amber, 2 red.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

from _common import dump_json, load_json, read_table


def psi(base: pd.Series, cur: pd.Series, bins: int = 10) -> float:
    base, cur = base.dropna(), cur.dropna()
    if base.empty or cur.empty:
        return float("nan")
    if pd.api.types.is_numeric_dtype(base) and base.nunique() > bins:
        edges = np.unique(np.quantile(base, np.linspace(0, 1, bins + 1)))
        edges[0], edges[-1] = -np.inf, np.inf
        b = pd.cut(base, edges).value_counts(normalize=True, sort=False)
        c = pd.cut(cur, edges).value_counts(normalize=True, sort=False)
    else:
        b = base.astype(str).value_counts(normalize=True)
        c = cur.astype(str).value_counts(normalize=True)
        idx = b.index.union(c.index)
        b, c = b.reindex(idx, fill_value=0), c.reindex(idx, fill_value=0)
    b, c = b.clip(lower=1e-4), c.clip(lower=1e-4)
    return float(((c - b) * np.log(c / b)).sum())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--current", required=True)
    ap.add_argument("--config", required=True, help="monitor_config.json")
    ap.add_argument("--out", default="monitoring")
    args = ap.parse_args()

    cfg = load_json(args.config)
    base, cur = read_table(args.baseline), read_table(args.current)
    level = 0
    rows = []

    missing_cols = sorted(set(base.columns) - set(cur.columns))
    new_cols = sorted(set(cur.columns) - set(base.columns))
    if missing_cols:
        level = 2
        rows.append(("Schema", "missing columns", ", ".join(missing_cols), "RED"))
    if new_cols:
        rows.append(("Schema", "new columns", ", ".join(new_cols), "AMBER"))
        level = max(level, 1)

    for k in cfg.get("kpis", []):
        col, agg = k["column"], k.get("agg", "sum")
        if col not in cur:
            continue
        bv, cv = getattr(base[col], agg)(), getattr(cur[col], agg)()
        ch = (cv - bv) / bv * 100 if bv else float("nan")
        status = "GREEN"
        if (k.get("min") is not None and cv < k["min"]) or (k.get("max") is not None and cv > k["max"]):
            status = "RED"
        elif k.get("max_change_pct") is not None and abs(ch) > k["max_change_pct"]:
            status = "AMBER"
        level = max(level, {"GREEN": 0, "AMBER": 1, "RED": 2}[status])
        ch_txt = f"{ch:+.1f}%" if bv else "n/a"
        rows.append((f"KPI {k['name']}", f"{agg}({col})", f"{bv:,.2f} -> {cv:,.2f} ({ch_txt})", status))

    for c in cfg.get("drift_columns", []):
        if c not in base or c not in cur:
            continue
        v = psi(base[c], cur[c], cfg.get("psi_bins", 10))
        status = "GREEN" if v < cfg.get("psi_warn", 0.1) else ("AMBER" if v < cfg.get("psi_alert", 0.25) else "RED")
        level = max(level, {"GREEN": 0, "AMBER": 1, "RED": 2}[status])
        rows.append((f"Drift {c}", "PSI", f"{v:.3f}", status))

    mx = cfg.get("max_missing_rate", 0.05)
    for c in cur.columns:
        r = cur[c].isna().mean()
        if r > mx:
            rb = base[c].isna().mean() if c in base else float("nan")
            rows.append((f"Missing {c}", "missing rate", f"{rb:.1%} -> {r:.1%}", "AMBER"))
            level = max(level, 1)

    overall = ["GREEN", "AMBER", "RED"][level]
    md = ["# Monitoring report", "", f"- Baseline: `{args.baseline}` ({len(base):,} rows)",
          f"- Current: `{args.current}` ({len(cur):,} rows)", f"- Overall status: **{overall}**", "",
          "| Check | Measure | Value | Status |", "|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows]
    md += ["", "PSI guide: < 0.1 stable, 0.1-0.25 moderate shift, > 0.25 significant shift (consider recalibration, 7.2)."]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "monitor_report.md").write_text("\n".join(md), encoding="utf-8")
    dump_json({"overall": overall, "checks": [dict(zip(("check", "measure", "value", "status"), r)) for r in rows]},
              out / "monitor_result.json")
    print("\n".join(md))
    return level


if __name__ == "__main__":
    sys.exit(main())
