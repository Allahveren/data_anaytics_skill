#!/usr/bin/env python3
"""Automatic data-trap checks for a domain pack (CAP tasks 3.3, 3.8, 5.4). First pack: retail.

Runs the checks a retail analyst runs by habit before comparing two periods, and says which ones
can change the conclusion:

  partial_period      the last (or first) period has fewer days than a full one
  calendar_mix        the periods differ in number of days, weekend days or listed holidays
  like_for_like       stores (or other units) that sell in only one of the two periods
  returns             negative quantities or amounts (returns, corrections, sign errors)
  price_vs_volume     the change split into volume, price and mix effects
  censored_demand     sales on stock-out days (lost sales are not in the data)
  promo_share         share of the metric sold on promotion in each period
  outlier_days        single days that move the period total by more than a threshold
  duplicates          fully duplicated rows

Usage:
  domain_checks.py --domain retail --data clean.csv --date-col date --metric revenue \
      [--qty-col units] [--price-col price] [--unit-col store] [--item-col category] \
      [--stockout-col stockout] [--promo-col promo] [--holidays 2026-03-20,2026-03-21] \
      [--period-a 2026-04-01:2026-06-30 --period-b 2026-07-01:2026-09-30] [--out output/domain_checks]

Writes domain_checks.md (findings by severity) and domain_checks.json. Exit 0 always: it advises.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd

from _common import dump_json, parse_period, read_table

SEV_ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "OK": 3}


def add(results, check, severity, message, **data):
    results.append({"check": check, "severity": severity, "message": message, **data})


def retail(df: pd.DataFrame, a) -> list[dict]:
    R: list[dict] = []
    d = df.copy()
    d[a.date_col] = pd.to_datetime(d[a.date_col], errors="coerce", dayfirst=a.dayfirst)
    bad_dates = int(d[a.date_col].isna().sum())
    if bad_dates:
        add(R, "dates", "MEDIUM", f"{bad_dates} rows have an unreadable date and were left out of the checks.")
    d = d.dropna(subset=[a.date_col])
    m = a.metric

    # duplicates
    dup = int(df.duplicated().sum())
    add(R, "duplicates", ("HIGH" if dup / len(df) > 0.01 else "MEDIUM") if dup else "OK",
        f"{dup} fully duplicated rows ({dup / len(df):.1%})." if dup else "No fully duplicated rows.", rows=dup)

    # returns / negatives
    for col in [c for c in (m, a.qty_col) if c and c in d]:
        neg = d[d[col] < 0]
        if len(neg):
            add(R, "returns", "MEDIUM",
                f"{len(neg)} rows with negative {col} (sum {neg[col].sum():,.2f}). Decide: returns (keep, net metric), "
                f"or sign errors (fix). Check whether |{m}| = qty × price on these rows.", column=col, rows=len(neg))

    # periods
    if a.period_a and a.period_b:
        pa, pb = parse_period(a.period_a), parse_period(a.period_b)
    else:  # last two full calendar quarters present in the data
        q = d[a.date_col].dt.to_period("Q")
        qs = sorted(q.unique())
        if len(qs) < 2:
            q = d[a.date_col].dt.to_period("M")
            qs = sorted(q.unique())
        if len(qs) < 2:
            add(R, "periods", "LOW", "Fewer than two months in the data; period checks skipped.")
            return R
        qa, qb = qs[-2], qs[-1]
        pa = (qa.start_time, qa.end_time)
        pb = (qb.start_time, qb.end_time)
    A = d[(d[a.date_col] >= pa[0]) & (d[a.date_col] <= pa[1])]
    B = d[(d[a.date_col] >= pb[0]) & (d[a.date_col] <= pb[1])]
    label = f"A {pa[0]:%Y-%m-%d}..{pa[1]:%Y-%m-%d} vs B {pb[0]:%Y-%m-%d}..{pb[1]:%Y-%m-%d}"
    add(R, "periods", "OK", f"Compared periods: {label}. Rows A {len(A):,}, B {len(B):,}.")
    if A.empty or B.empty:
        add(R, "periods", "HIGH", "One of the periods has no rows.")
        return R

    # partial period
    for name, P, (s, e) in (("A", A, pa), ("B", B, pb)):
        cal_days = (e.normalize() - s.normalize()).days + 1
        seen = P[a.date_col].dt.normalize().nunique()
        last = P[a.date_col].max().normalize()
        if seen < cal_days * 0.97:
            sev = "HIGH" if last < e.normalize() - pd.Timedelta(days=2) else "MEDIUM"
            add(R, "partial_period", sev,
                f"Period {name} has data on {seen} of {cal_days} calendar days (last date {last:%Y-%m-%d}). "
                f"Compare per-day averages or the same days, never raw totals.", period=name, days=seen, of=cal_days)
    # calendar mix
    def cal(P, s, e):
        days = pd.date_range(s.normalize(), e.normalize(), freq="D")
        wk = int((days.dayofweek >= 5).sum())
        hol = len(set(days.strftime("%Y-%m-%d")) & set(a.holidays))
        return len(days), wk, hol
    na, wa, ha = cal(A, *pa)
    nb, wb, hb = cal(B, *pb)
    if (na, wa, ha) != (nb, wb, hb):
        dow = d.groupby(d[a.date_col].dt.dayofweek)[m].sum()
        weekend_share = dow.loc[dow.index >= 5].sum() / dow.sum() if dow.sum() else 0
        sev = "MEDIUM" if abs(na - nb) >= 2 or abs(wa - wb) >= 2 or ha != hb else "LOW"
        add(R, "calendar_mix", sev,
            f"Calendar differs: days {na} vs {nb}, weekend days {wa} vs {wb}, listed holidays {ha} vs {hb}. "
            f"Weekends carry {weekend_share:.0%} of {m}. Normalise per day or per trading day before attributing a change.")
    else:
        add(R, "calendar_mix", "OK", f"Same calendar: {na} days, {wa} weekend days, {ha} listed holidays in each period.")

    # like-for-like
    if a.unit_col and a.unit_col in d:
        ua, ub = set(A[a.unit_col].dropna()), set(B[a.unit_col].dropna())
        only_a, only_b = sorted(ua - ub), sorted(ub - ua)
        if only_a or only_b:
            va = A[A[a.unit_col].isin(only_a)][m].sum()
            vb = B[B[a.unit_col].isin(only_b)][m].sum()
            ch = B[m].sum() - A[m].sum()
            add(R, "like_for_like", "HIGH" if ch and abs(vb - va) / abs(ch) > 0.2 else "MEDIUM",
                f"{a.unit_col} only in A: {only_a or '-'}; only in B: {only_b or '-'}. They explain {vb - va:,.0f} "
                f"of the {ch:,.0f} change. Report like-for-like (units in both periods) next to the total.")
        else:
            # units present in both but with gaps (closures, refits)
            ga = A.groupby(a.unit_col)[a.date_col].nunique()
            gb = B.groupby(a.unit_col)[a.date_col].nunique()
            low = [u for u in gb.index if gb[u] < 0.8 * gb.max() or (u in ga and ga[u] < 0.8 * ga.max())]
            add(R, "like_for_like", "MEDIUM" if low else "OK",
                f"Same {a.unit_col}s in both periods" + (f"; trading-day gaps (closure/refit?) at: {low}." if low else "."))

    # price / volume / mix
    if a.qty_col and a.qty_col in d and a.item_col and a.item_col in d:
        ga = A.groupby(a.item_col).agg(q=(a.qty_col, "sum"), v=(m, "sum"))
        gb = B.groupby(a.item_col).agg(q=(a.qty_col, "sum"), v=(m, "sum"))
        g = ga.join(gb, lsuffix="_a", rsuffix="_b", how="outer").fillna(0)
        pa_ = (g.v_a / g.q_a.where(g.q_a != 0)).fillna(0)
        pb_ = (g.v_b / g.q_b.where(g.q_b != 0)).fillna(pa_)
        Qa, Qb = g.q_a.sum(), g.q_b.sum()
        vol = (Qb - Qa) * (g.v_a.sum() / Qa if Qa else 0)
        price = (g.q_b * (pb_ - pa_)).sum()
        total = g.v_b.sum() - g.v_a.sum()
        mix = total - vol - price
        add(R, "price_vs_volume", "OK",
            f"Change {total:,.0f} = volume {vol:,.0f} + price {price:,.0f} + mix {mix:,.0f} (by {a.item_col}). "
            "A large mix effect means the basket shifted between items with different average prices.",
            total=total, volume=vol, price=price, mix=mix)

    # censored demand (stock-outs)
    if a.stockout_col and a.stockout_col in d:
        sa, sb = A[a.stockout_col].mean(), B[a.stockout_col].mean()
        if max(sa, sb) > 0.01:
            add(R, "censored_demand", "HIGH" if abs(sb - sa) > 0.05 else "MEDIUM",
                f"Stock-out share {sa:.1%} in A vs {sb:.1%} in B. Sales on stock-out days understate demand: "
                f"a drop there is a supply problem, not lower demand. Estimate lost sales from comparable in-stock days.")
        else:
            add(R, "censored_demand", "OK", "Stock-outs below 1% of rows in both periods.")

    # promotions
    if a.promo_col and a.promo_col in d:
        sa = A.loc[A[a.promo_col].astype(bool), m].sum() / A[m].sum()
        sb = B.loc[B[a.promo_col].astype(bool), m].sum() / B[m].sum()
        add(R, "promo_share", "MEDIUM" if abs(sb - sa) > 0.05 else "OK",
            f"Share of {m} on promotion: {sa:.1%} in A vs {sb:.1%} in B. A change in promo intensity moves revenue "
            "and margin in opposite directions; analyse margin as well.")

    # outlier days
    daily = pd.concat([A, B]).groupby(a.date_col)[m].sum()
    med = daily.median()
    mad = (daily - med).abs().median() or 1
    out = daily[(daily - med).abs() > 6 * mad]
    if len(out):
        add(R, "outlier_days", "MEDIUM",
            f"{len(out)} days far from the usual level: " + ", ".join(f"{i:%Y-%m-%d} ({v:,.0f})" for i, v in out.head(5).items())
            + ". Check for bulk/B2B orders, system errors or one-off events before attributing the change.")
    else:
        add(R, "outlier_days", "OK", "No single day far from the usual level.")
    return R


DOMAINS = {"retail": retail}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--domain", required=True, choices=sorted(DOMAINS))
    ap.add_argument("--data", required=True)
    ap.add_argument("--date-col", required=True)
    ap.add_argument("--metric", required=True)
    ap.add_argument("--qty-col")
    ap.add_argument("--price-col")
    ap.add_argument("--unit-col", help="Store / branch / channel column for like-for-like")
    ap.add_argument("--item-col", help="Category / SKU column for the mix effect")
    ap.add_argument("--stockout-col")
    ap.add_argument("--promo-col")
    ap.add_argument("--holidays", default="", help="Comma-separated YYYY-MM-DD dates")
    ap.add_argument("--period-a")
    ap.add_argument("--period-b")
    ap.add_argument("--dayfirst", action="store_true", help="Dates written day first (01.04.2026)")
    ap.add_argument("--out", default="output/domain_checks")
    a = ap.parse_args()
    a.holidays = [h.strip() for h in a.holidays.split(",") if h.strip()]
    df = read_table(a.data)
    if not a.dayfirst:
        sample = df[a.date_col].astype(str).head(50)
        a.dayfirst = bool(sample.str.match(r"^\d{1,2}[./]\d{1,2}[./]\d{4}").any())
    res = DOMAINS[a.domain](df, a)
    res.sort(key=lambda r: SEV_ORDER[r["severity"]])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    md = [f"# Domain checks: {a.domain}", "", f"Data: `{a.data}` ({len(df):,} rows). Metric: `{a.metric}`.", "",
          "| Severity | Check | Finding |", "|---|---|---|"]
    md += [f"| {r['severity']} | {r['check']} | {r['message']} |" for r in res]
    md += ["", "HIGH: can change the conclusion; resolve or state it before any finding. "
               "MEDIUM: state it in the assumptions. Record decisions in decision_log.md [3.3]."]
    (out / "domain_checks.md").write_text("\n".join(md), encoding="utf-8")
    dump_json(res, out / "domain_checks.json")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
