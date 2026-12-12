#!/usr/bin/env python3
"""Apply cleaning steps from a JSON config and log every change (CAP task 3.5).

Never modifies the input file. Writes the cleaned data and a cleaning log
(markdown + CSV) with rows/values affected per step.

Supported ops (see templates/cleaning_config.json):
  strip_whitespace, rename, na_values, to_datetime, to_numeric, replace_values,
  lowercase, drop_duplicates, filter (pandas query), fill_missing (mean|median|mode|value),
  drop_missing, drop_columns, clip (lower/upper)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd

from _common import load_json, read_table, write_table


def _cols(df, step):
    cols = step.get("columns")
    if cols is None and "column" in step:
        cols = [step["column"]]
    if cols is None:
        cols = list(df.columns)
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise KeyError(f"columns not found: {missing}")
    return cols


def apply_step(df: pd.DataFrame, step: dict) -> tuple[pd.DataFrame, str]:
    op = step["op"]
    before = len(df)
    if op == "strip_whitespace":
        changed = 0
        for c in df.select_dtypes(include=["object", "string"]).columns:
            new = df[c].where(df[c].isna(), df[c].astype(str).str.strip())
            changed += int((new != df[c]).sum() - (new.isna() & df[c].isna()).sum())
            df[c] = new
        return df, f"{changed} values trimmed"
    if op == "rename":
        df = df.rename(columns=step["columns"])
        return df, f"renamed {step['columns']}"
    if op == "na_values":
        vals = {str(v).strip().lower() for v in step["values"]}
        n = 0
        for c in df.select_dtypes(include=["object", "string"]).columns:
            mask = df[c].astype(str).str.strip().str.lower().isin(vals) & df[c].notna()
            n += int(mask.sum())
            df.loc[mask, c] = pd.NA
        return df, f"{n} placeholder values set to missing"
    if op == "to_datetime":
        msgs = []
        for c in _cols(df, step):
            before_na = df[c].isna().sum()
            df[c] = pd.to_datetime(df[c], errors="coerce", dayfirst=step.get("dayfirst", False), format=step.get("format", "mixed"))
            msgs.append(f"{c}: {int(df[c].isna().sum() - before_na)} unparseable -> missing")
        return df, "; ".join(msgs)
    if op == "to_numeric":
        msgs = []
        for c in _cols(df, step):
            s = df[c]
            if not pd.api.types.is_numeric_dtype(s):
                s = s.astype(str).str.replace(" ", "", regex=False).str.replace(" ", "", regex=False)
                if step.get("decimal") == ",":
                    s = s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
                else:
                    s = s.str.replace(",", "", regex=False)
                s = s.replace({"nan": None, "<NA>": None, "None": None})
            before_na = df[c].isna().sum()
            df[c] = pd.to_numeric(s, errors="coerce")
            msgs.append(f"{c}: {int(df[c].isna().sum() - before_na)} unparseable -> missing")
        return df, "; ".join(msgs)
    if op == "replace_values":
        c = step["column"]
        mask = df[c].isin(step["mapping"].keys())
        df[c] = df[c].replace(step["mapping"])
        return df, f"{int(mask.sum())} values replaced in {c}"
    if op == "lowercase":
        for c in _cols(df, step):
            df[c] = df[c].where(df[c].isna(), df[c].astype(str).str.lower())
        return df, f"lowercased {_cols(df, step)}"
    if op == "drop_duplicates":
        df = df.drop_duplicates(subset=step.get("subset"), keep=step.get("keep", "first"))
        return df, f"{before - len(df)} duplicate rows dropped"
    if op == "filter":
        df = df.query(step["query"], engine="python")
        return df, f"{before - len(df)} rows removed by `{step['query']}`"
    if op == "fill_missing":
        c = step["column"]
        n = int(df[c].isna().sum())
        strat = step.get("strategy", "value")
        val = {"mean": lambda: df[c].mean(), "median": lambda: df[c].median(),
               "mode": lambda: df[c].mode().iloc[0], "value": lambda: step["value"]}[strat]()
        df[c] = df[c].fillna(val)
        return df, f"{n} missing in {c} filled with {strat} ({val})"
    if op == "drop_missing":
        df = df.dropna(subset=step.get("subset"))
        return df, f"{before - len(df)} rows with missing {step.get('subset') or 'any'} dropped"
    if op == "drop_columns":
        df = df.drop(columns=step["columns"])
        return df, f"dropped columns {step['columns']}"
    if op == "clip":
        c = step["column"]
        lo, hi = step.get("lower"), step.get("upper")
        n = int(((df[c] < lo) if lo is not None else False).sum() + ((df[c] > hi) if hi is not None else False).sum())
        df[c] = df[c].clip(lower=lo, upper=hi)
        return df, f"{n} values clipped in {c} to [{lo}, {hi}]"
    raise ValueError(f"unknown op: {op}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--config", required=True)
    ap.add_argument("--sheet")
    ap.add_argument("--out", required=True, help="Output data file (.csv, .xlsx or .parquet)")
    ap.add_argument("--log", help="Log path (default: <out>_cleaning_log.md)")
    args = ap.parse_args()

    df = read_table(args.path, sheet=args.sheet)
    cfg = load_json(args.config)
    log = [{"step": 0, "op": "load", "rows_before": None, "rows_after": len(df), "detail": f"{args.path}"}]
    for i, step in enumerate(cfg["steps"], 1):
        before = len(df)
        try:
            df, detail = apply_step(df, step)
        except Exception as e:  # noqa: BLE001
            detail = f"SKIPPED: {e}"
        log.append({"step": i, "op": step["op"], "rows_before": before, "rows_after": len(df), "detail": detail})
        print(f"[{i}] {step['op']}: {detail}")

    write_table(df, args.out)
    log_path = Path(args.log or Path(args.out).with_suffix("")).with_suffix("")
    log_df = pd.DataFrame(log)
    log_df.to_csv(str(log_path) + "_cleaning_log.csv", index=False, encoding="utf-8-sig")
    md = ["# Cleaning log", "", f"Input: `{args.path}` -> Output: `{args.out}`", "",
          "| # | Operation | Rows before | Rows after | Detail |", "|---|---|---|---|---|"]
    md += [f"| {r['step']} | {r['op']} | {r['rows_before'] if r['rows_before'] is not None else ''} | {r['rows_after']} | {r['detail']} |" for r in log]
    Path(str(log_path) + "_cleaning_log.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Saved {args.out} ({len(df):,} rows) and {log_path}_cleaning_log.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
