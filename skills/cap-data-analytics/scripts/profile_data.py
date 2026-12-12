#!/usr/bin/env python3
"""Profile a dataset for CAP Stage 3 (tasks 3.2, 3.6).

Writes to --out:
  data_dictionary.csv   one row per column: type, missing, unique, examples, stats, flags
  quality_report.md     dataset-level quality summary and issues list
  profile.json          machine-readable version

Exit code: 0 clean, 1 issues found, 2 unusable input.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

from _common import dump_json, read_table

PLACEHOLDERS = {"", "-", "--", "n/a", "na", "null", "none", "nan", "?", "unknown", "#n/a", "yox", "boş"}
NUMERIC_PLACEHOLDERS = {-1, 0, 9999, 99999, 999999, -999}
NUM_TEXT_RE = re.compile(r"^\s*-?[\d\s.,]+\s*$")
DATE_TEXT_RE = re.compile(r"^\s*\d{1,4}[./-]\d{1,2}[./-]\d{1,4}([ T]\d{1,2}:\d{2}(:\d{2})?)?\s*$")


def infer_kind(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s):
        return "boolean"
    if pd.api.types.is_numeric_dtype(s):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "datetime"
    non_null = s.dropna().astype(str)
    if non_null.empty:
        return "empty"
    sample = non_null.sample(min(len(non_null), 500), random_state=0)
    if sample.str.match(DATE_TEXT_RE).mean() > 0.9:
        return "date_as_text"
    if sample.str.match(NUM_TEXT_RE).mean() > 0.9:
        return "numeric_as_text"
    parsed = pd.to_datetime(sample, errors="coerce", dayfirst=True, format="mixed")
    if parsed.notna().mean() > 0.9 and sample.str.contains(r"[-/.:]").mean() > 0.9:
        return "date_as_text"
    if s.nunique(dropna=True) <= max(20, 0.05 * len(s)):
        return "categorical"
    return "text"


def profile_column(name: str, s: pd.Series, n_rows: int) -> dict:
    kind = infer_kind(s)
    missing = int(s.isna().sum())
    info: dict = {
        "column": name,
        "dtype": str(s.dtype),
        "inferred_type": kind,
        "missing": missing,
        "missing_pct": round(100 * missing / n_rows, 2) if n_rows else 0,
        "unique": int(s.nunique(dropna=True)),
        "examples": "; ".join(map(str, s.dropna().unique()[:5])),
        "flags": [],
    }
    if kind == "numeric":
        x = s.dropna().astype(float)
        if len(x):
            q1, q3 = np.percentile(x, [25, 75])
            iqr = q3 - q1
            lo, hi = q1 - 3 * iqr, q3 + 3 * iqr
            outliers = int(((x < lo) | (x > hi)).sum()) if iqr > 0 else 0
            info.update(
                min=float(x.min()), p25=float(q1), median=float(x.median()), mean=float(x.mean()),
                p75=float(q3), max=float(x.max()), std=float(x.std()) if len(x) > 1 else 0.0,
                negatives=int((x < 0).sum()), zeros=int((x == 0).sum()), outliers_3iqr=outliers,
            )
            if outliers and outliers <= 0.05 * len(x):
                info["flags"].append(f"{outliers} extreme outliers (3xIQR) - investigate before removing")
            elif outliers:
                info["flags"].append(f"{outliers / len(x):.0%} of values beyond 3xIQR - multimodal or heavy-tailed; profile by segment")
            if info["negatives"]:
                info["flags"].append(f"{info['negatives']} negative values")
            ph = [v for v in NUMERIC_PLACEHOLDERS if v not in (0,) and (x == v).sum() > 0.01 * len(x)]
            if ph:
                info["flags"].append(f"possible placeholder values {ph}")
    elif kind == "datetime":
        x = s.dropna()
        if len(x):
            info.update(min=str(x.min()), max=str(x.max()))
            future = int((x > pd.Timestamp.now()).sum())
            if future:
                info["flags"].append(f"{future} dates in the future")
    else:
        txt = s.dropna().astype(str)
        ph = int(txt.str.strip().str.lower().isin(PLACEHOLDERS).sum())
        if ph:
            info["flags"].append(f"{ph} placeholder strings (N/A, -, null...)")
        ws = int((txt != txt.str.strip()).sum())
        if ws:
            info["flags"].append(f"{ws} values with leading/trailing spaces")
        if kind in ("categorical", "text"):
            norm = txt.str.strip().str.lower()
            variants = txt.nunique() - norm.nunique()
            if variants > 0:
                info["flags"].append(f"{variants} case/space variants of the same label")
            top = txt.value_counts().head(5)
            info["top_values"] = "; ".join(f"{k} ({v})" for k, v in top.items())
        if kind == "numeric_as_text":
            info["flags"].append("numbers stored as text (check decimal separator)")
        if kind == "date_as_text":
            info["flags"].append("dates stored as text")
    if missing:
        info["flags"].append(f"{info['missing_pct']}% missing")
    if info["unique"] == 1:
        info["flags"].append("constant column")
    if kind != "numeric" and info["unique"] == n_rows and n_rows > 20:
        info["flags"].append("unique per row (ID?)")
    lname = name.lower()
    if any(k in lname for k in ("email", "phone", "telefon", "passport", "fin", "name", "ad_soyad", "address", "unvan")):
        info["flags"].append("possible personal data - see ethics.md")
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", help="CSV, Excel, Parquet or JSON file")
    ap.add_argument("--sheet", help="Excel sheet name or index")
    ap.add_argument("--key", help="Comma-separated key columns to check for duplicates")
    ap.add_argument("--out", default="data_profile", help="Output folder")
    args = ap.parse_args()

    sheet = int(args.sheet) if args.sheet and args.sheet.isdigit() else args.sheet
    try:
        df = read_table(args.path, sheet=sheet)
    except Exception as e:  # noqa: BLE001
        print(f"Cannot read {args.path}: {e}", file=sys.stderr)
        return 2
    if df.empty:
        print("Dataset is empty", file=sys.stderr)
        return 2

    n = len(df)
    cols = [profile_column(str(c), df[c], n) for c in df.columns]
    dup_rows = int(df.duplicated().sum())
    dup_keys = None
    if args.key:
        keys = [k.strip() for k in args.key.split(",")]
        dup_keys = int(df.duplicated(subset=keys).sum())
    unnamed = [c for c in map(str, df.columns) if c.startswith("Unnamed")]

    issues = []
    if dup_rows:
        issues.append(f"{dup_rows} fully duplicated rows")
    if dup_keys:
        issues.append(f"{dup_keys} duplicated keys on ({args.key})")
    if unnamed:
        issues.append(f"{len(unnamed)} unnamed columns - header row may be wrong or there are merged cells")
    for c in cols:
        for f in c["flags"]:
            issues.append(f"`{c['column']}`: {f}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    dd = pd.DataFrame([{**c, "flags": " | ".join(c["flags"])} for c in cols])
    dd.to_csv(out / "data_dictionary.csv", index=False, encoding="utf-8-sig")
    dump_json({"rows": n, "columns": len(df.columns), "duplicate_rows": dup_rows,
               "duplicate_keys": dup_keys, "issues": issues, "columns_profile": cols}, out / "profile.json")

    completeness = 100 - 100 * df.isna().sum().sum() / (n * len(df.columns))
    lines = [
        f"# Data quality report: {Path(args.path).name}",
        "",
        f"- Rows: {n:,}  ·  Columns: {len(df.columns)}",
        f"- Overall completeness: {completeness:.1f}%",
        f"- Duplicate rows: {dup_rows}" + (f"  ·  Duplicate keys ({args.key}): {dup_keys}" if args.key else ""),
        "",
        "## Columns",
        "",
        "| Column | Type | Missing % | Unique | Flags |",
        "|---|---|---|---|---|",
    ]
    for c in cols:
        lines.append(f"| {c['column']} | {c['inferred_type']} | {c['missing_pct']} | {c['unique']} | {'; '.join(c['flags'])} |")
    lines += ["", "## Issues to review", ""]
    lines += [f"- {i}" for i in issues] or ["- None found"]
    (out / "quality_report.md").write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines))
    print(f"\nSaved: {out/'data_dictionary.csv'}, {out/'quality_report.md'}, {out/'profile.json'}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
