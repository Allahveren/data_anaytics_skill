"""Shared helpers for the cap-data-analytics scripts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd


def read_table(path: str | Path, sheet: str | int | None = None, **kwargs) -> pd.DataFrame:
    """Read CSV/TSV/Excel/Parquet/JSON into a DataFrame."""
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix in (".xlsx", ".xlsm", ".xls"):
        return pd.read_excel(p, sheet_name=0 if sheet is None else sheet, **kwargs)
    if suffix == ".parquet":
        return pd.read_parquet(p, **kwargs)
    if suffix == ".json":
        return pd.read_json(p, **kwargs)
    if suffix in (".tsv", ".tab"):
        return pd.read_csv(p, sep="\t", **kwargs)
    # CSV: sniff delimiter and fall back on common encodings
    for enc in ("utf-8-sig", "utf-8", "cp1254", "latin-1"):
        try:
            return pd.read_csv(p, sep=None, engine="python", encoding=enc, **kwargs)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Could not decode {p}")


def write_table(df: pd.DataFrame, path: str | Path) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    suffix = p.suffix.lower()
    if suffix in (".xlsx", ".xlsm"):
        df.to_excel(p, index=False)
    elif suffix == ".parquet":
        df.to_parquet(p, index=False)
    else:
        df.to_csv(p, index=False, encoding="utf-8-sig")


def load_json(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump_json(obj, path: str | Path) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=str)


def require(module: str, purpose: str):
    """Import a module or exit with a clear install hint."""
    try:
        return __import__(module)
    except ImportError:
        pip_name = {"sklearn": "scikit-learn"}.get(module, module)
        sys.exit(f"Missing package '{pip_name}' (needed for {purpose}). Install: pip install {pip_name}")


def parse_period(text: str) -> tuple[pd.Timestamp, pd.Timestamp]:
    """'2026-04-01:2026-06-30' -> (start, end) inclusive of the end day."""
    start, end = text.split(":")
    return pd.Timestamp(start), pd.Timestamp(end) + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
