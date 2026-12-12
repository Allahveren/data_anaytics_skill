#!/usr/bin/env python3
"""Decompose the change of an additive KPI between two periods (CAP Stage 5, diagnostic).

For each dimension, shows how much each member contributed to the total change,
plus the top two-dimension combinations, and how few members explain 80% of it.
Also splits change into volume and rate effects when --denominator is given
(e.g. revenue = units x price -> --metric revenue --denominator units).

Example:
  python root_cause.py --data sales.csv --date-col date --metric revenue \
      --dims store,category --period-a 2026-04-01:2026-06-30 --period-b 2026-07-01:2026-09-30
"""
from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd

from _common import dump_json, parse_period, read_table


def contributions(a: pd.DataFrame, b: pd.DataFrame, dims: list[str], metric: str, total_delta: float) -> pd.DataFrame:
    ga = a.groupby(dims, dropna=False)[metric].sum()
    gb = b.groupby(dims, dropna=False)[metric].sum()
    t = pd.concat([ga.rename("period_a"), gb.rename("period_b")], axis=1).fillna(0)
    t["change"] = t["period_b"] - t["period_a"]
    t["change_pct"] = (t["change"] / t["period_a"].where(t["period_a"] != 0)).round(4)
    t["share_of_total_change"] = (t["change"] / total_delta).round(4) if total_delta else 0.0
    t = t.reindex(t["change"].abs().sort_values(ascending=False).index)
    t = t.reset_index()
    if len(dims) > 1:
        t.insert(0, "segment", t[dims].astype(str).agg(" | ".join, axis=1))
    return t


def n_to_explain(t: pd.DataFrame, total_delta: float, share: float = 0.8) -> int | None:
    if not total_delta:
        return None
    same_dir = t[t["change"] * total_delta > 0]["change"].abs().cumsum()
    hit = same_dir[same_dir >= share * abs(total_delta)]
    return int(same_dir.index.get_loc(hit.index[0]) + 1) if len(hit) else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--sheet")
    ap.add_argument("--date-col", required=True)
    ap.add_argument("--metric", required=True, help="Additive metric (sum), e.g. revenue")
    ap.add_argument("--denominator", help="Optional volume column for rate/volume split, e.g. units")
    ap.add_argument("--dims", required=True, help="Comma-separated dimension columns")
    ap.add_argument("--period-a", required=True, help="Reference period START:END (YYYY-MM-DD)")
    ap.add_argument("--period-b", required=True, help="Comparison period START:END")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--out", default="root_cause")
    args = ap.parse_args()

    df = read_table(args.data, sheet=args.sheet)
    df[args.date_col] = pd.to_datetime(df[args.date_col], errors="coerce", format="mixed")
    dims = [d.strip() for d in args.dims.split(",")]
    a0, a1 = parse_period(args.period_a)
    b0, b1 = parse_period(args.period_b)
    a = df[(df[args.date_col] >= a0) & (df[args.date_col] <= a1)]
    b = df[(df[args.date_col] >= b0) & (df[args.date_col] <= b1)]
    if a.empty or b.empty:
        sys.exit("One of the periods has no rows; check --period-a/--period-b and --date-col")

    ta, tb = a[args.metric].sum(), b[args.metric].sum()
    delta = tb - ta
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    result = {"metric": args.metric, "period_a": args.period_a, "period_b": args.period_b,
              "total_a": float(ta), "total_b": float(tb), "change": float(delta),
              "change_pct": float(delta / ta) if ta else None, "dimensions": {}}

    md = [f"# Root cause: change in `{args.metric}`", "",
          f"- Period A {args.period_a}: **{ta:,.2f}**",
          f"- Period B {args.period_b}: **{tb:,.2f}**",
          f"- Change: **{delta:+,.2f}**" + (f" ({delta / ta:+.1%})" if ta else ""), ""]

    if args.denominator:
        va, vb = a[args.denominator].sum(), b[args.denominator].sum()
        ra, rb = (ta / va if va else 0), (tb / vb if vb else 0)
        vol_eff = (vb - va) * ra
        rate_eff = (rb - ra) * vb
        result["volume_effect"], result["rate_effect"] = float(vol_eff), float(rate_eff)
        md += ["## Volume vs rate", "",
               f"- {args.denominator}: {va:,.0f} -> {vb:,.0f}; {args.metric} per {args.denominator}: {ra:,.2f} -> {rb:,.2f}",
               f"- Volume effect: **{vol_eff:+,.2f}** · Rate effect: **{rate_eff:+,.2f}**",
               f"- Note: the rate effect includes **mix** (a shift between segments with different {args.metric} per {args.denominator}); check the dimension tables before reading it as a price change.", ""]

    try:
        from _charts import contribution_bar
        charts = True
    except Exception:  # noqa: BLE001
        charts = False

    combos = [[d] for d in dims] + [list(c) for c in itertools.combinations(dims, 2)]
    for combo in combos:
        name = "_x_".join(combo)
        t = contributions(a, b, combo, args.metric, delta)
        t.to_csv(out / f"contrib_{name}.csv", index=False, encoding="utf-8-sig")
        k = n_to_explain(t, delta)
        label_col = "segment" if len(combo) > 1 else combo[0]
        top = t.head(args.top)
        result["dimensions"][name] = {"members_to_explain_80pct": k, "members": int(len(t)),
                                      "top": top[[label_col, "period_a", "period_b", "change", "share_of_total_change"]].to_dict("records")}
        md += [f"## By {' x '.join(combo)}", "",
               f"{k} of {len(t)} members explain 80% of the change." if k else "Change is spread out (no small set explains 80%).", "",
               "| Member | A | B | Change | Share of total change |", "|---|---|---|---|---|"]
        for _, r in top.iterrows():
            md.append(f"| {r[label_col]} | {r['period_a']:,.0f} | {r['period_b']:,.0f} | {r['change']:+,.0f} | {r['share_of_total_change']:.0%} |")
        md.append("")
        if charts:
            try:
                contribution_bar(top[label_col].astype(str), top["change"], f"Contribution to change in {args.metric}: {' x '.join(combo)}",
                                 out / f"contrib_{name}.png", xlabel=f"Change in {args.metric}")
            except Exception as e:  # noqa: BLE001
                print(f"chart skipped: {e}")

    md += ["## Read with care", "",
           "- This is an accounting decomposition: it shows *where* the change happened, not *why*. Confirm causes with domain knowledge or further tests.",
           "- Check that both periods are complete and comparable (days, holidays, store openings/closures).", ""]
    (out / "root_cause.md").write_text("\n".join(md), encoding="utf-8")
    dump_json(result, out / "root_cause.json")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
