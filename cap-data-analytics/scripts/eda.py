#!/usr/bin/env python3
"""Exploratory data analysis charts and tables (CAP task 3.6).

Produces in --out: numeric distributions, top categories, time trend of a metric,
correlation table and an eda_summary.md listing the files and key observations.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

from _common import read_table, require


def looks_like_date(s: pd.Series) -> bool:
    if pd.api.types.is_datetime64_any_dtype(s):
        return True
    sample = s.dropna().astype(str).head(200)
    if sample.empty or not sample.str.contains(r"\d[./-]\d").mean() > 0.9:
        return False
    return pd.to_datetime(sample, errors="coerce", format="mixed", dayfirst=True).notna().mean() > 0.9


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path")
    ap.add_argument("--sheet")
    ap.add_argument("--date-col", help="Date column for trend charts")
    ap.add_argument("--metric", help="Numeric metric for trend and segment charts")
    ap.add_argument("--freq", default="M", help="Trend frequency: D, W, M, Q (default M)")
    ap.add_argument("--max-cats", type=int, default=12)
    ap.add_argument("--out", default="eda")
    args = ap.parse_args()

    require("matplotlib", "charts")
    from _charts import plt, save
    p = plt()

    df = read_table(args.path, sheet=args.sheet)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    notes, files = [], []

    num = df.select_dtypes(include=np.number)
    for c in num.columns[:20]:
        x = num[c].dropna()
        if x.nunique() <= 2:
            continue
        fig, ax = p.subplots(figsize=(6, 3.2))
        ax.hist(x, bins=min(40, max(10, int(np.sqrt(len(x))))), color="#2F6DB5", alpha=0.85)
        ax.set_title(f"Distribution: {c}", loc="left", fontweight="bold")
        files.append(save(fig, out / f"dist_{c}.png"))
        skew = x.skew()
        if abs(skew) > 1:
            notes.append(f"`{c}` is strongly skewed (skew={skew:.2f}); consider median/log scale.")

    cats = [c for c in df.columns if (pd.api.types.is_object_dtype(df[c]) or pd.api.types.is_string_dtype(df[c]))
            and c != args.date_col and 1 < df[c].nunique() <= 200 and not looks_like_date(df[c])]
    for c in cats[:10]:
        if args.metric and args.metric in df:
            vc = df.groupby(c)[args.metric].sum().sort_values(ascending=False).head(args.max_cats)
            label = f"{args.metric} by {c}"
        else:
            vc = df[c].value_counts().head(args.max_cats)
            label = f"Rows by {c}"
        fig, ax = p.subplots(figsize=(7, max(2.5, 0.35 * len(vc) + 1)))
        ax.barh(vc.index.astype(str)[::-1], vc.values[::-1], color="#2F6DB5")
        ax.set_title(label, loc="left", fontweight="bold")
        ax.grid(axis="y", alpha=0)
        files.append(save(fig, out / f"cat_{c}.png"))
        share = vc.iloc[0] / vc.sum() if vc.sum() else 0
        if share > 0.5:
            notes.append(f"`{c}`: '{vc.index[0]}' dominates ({share:.0%} of shown total).")

    if args.date_col and args.metric:
        d = df[[args.date_col, args.metric]].copy()
        d[args.date_col] = pd.to_datetime(d[args.date_col], errors="coerce")
        freq = {"M": "MS", "Q": "QS"}.get(args.freq, args.freq)
        ts = d.dropna().set_index(args.date_col)[args.metric].resample(freq).sum()
        ts.to_csv(out / "trend.csv", encoding="utf-8-sig")
        fig, ax = p.subplots(figsize=(8, 3.5))
        ax.plot(ts.index, ts.values, marker="o", color="#2F6DB5")
        ax.set_title(f"{args.metric} over time ({args.freq})", loc="left", fontweight="bold")
        files.append(save(fig, out / "trend.png"))
        if len(ts) >= 2 and ts.iloc[-2]:
            ch = ts.iloc[-1] / ts.iloc[-2] - 1
            notes.append(f"Last period vs previous: {ch:+.1%} (check if the last period is complete).")

    if num.shape[1] >= 2:
        corr = num.corr(numeric_only=True).round(3)
        corr.to_csv(out / "correlations.csv", encoding="utf-8-sig")
        pairs = corr.where(np.triu(np.ones(corr.shape, dtype=bool), 1)).stack()
        strong = pairs[pairs.abs() >= 0.7]
        for (a, b), v in strong.items():
            notes.append(f"Strong correlation `{a}` ~ `{b}`: {v:.2f} (correlation, not causation).")

    summary = ["# EDA summary", "", f"Source: `{args.path}` · rows {len(df):,}", "", "## Observations", ""]
    summary += [f"- {n}" for n in notes] or ["- No automatic observations; review charts."]
    summary += ["", "## Files", ""] + [f"- {f}" for f in files]
    (out / "eda_summary.md").write_text("\n".join(summary), encoding="utf-8")
    print("\n".join(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
