#!/usr/bin/env bash
# Runs the whole script chain on the sample data and builds the Excel and PDF reports.
# Usage: bash examples/run_example.sh   (from the skill folder or anywhere)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
S="$HERE/../scripts"
P="$HERE/retail_q3"            # project folder (stage documents live here)
O="$P/output"
mkdir -p "$O"

python3 "$S/profile_data.py" "$HERE/retail_sales_sample.csv" --key date,store,category --out "$O/data_profile" || true
python3 "$S/clean_data.py" "$HERE/retail_sales_sample.csv" --config "$P/cleaning_config.json" --out "$O/clean.csv"
python3 "$S/eda.py" "$O/clean.csv" --date-col date --metric revenue --out "$O/eda"
python3 "$S/domain_checks.py" --domain retail --data "$O/clean.csv" --date-col date --metric revenue --qty-col units \
    --price-col price --unit-col store --item-col category --stockout-col stockout \
    --period-a 2026-04-01:2026-06-30 --period-b 2026-07-01:2026-09-30 --out "$O/domain_checks" > /dev/null
python3 "$S/root_cause.py" --data "$O/clean.csv" --date-col date --metric revenue --denominator units \
    --dims store,category --period-a 2026-04-01:2026-06-30 --period-b 2026-07-01:2026-09-30 --out "$O/root_cause"
python3 - "$O" <<'PY'
import sys, pandas as pd
o = sys.argv[1]
d = pd.read_csv(f"{o}/clean.csv", parse_dates=["date"])
d[d.date < "2026-07-01"].to_csv(f"{o}/q2.csv", index=False)
d[d.date >= "2026-07-01"].to_csv(f"{o}/q3.csv", index=False)
e = d[(d.category == "Elektronika") & (d.date >= "2026-07-01")]
s = (e.groupby("store").stockout.mean() * 100).round(1).rename("stockout_days_pct").reset_index()
s.to_csv(f"{o}/stockout_by_store_q3.csv", index=False)
m = d.set_index("date").resample("MS").revenue.sum().reset_index()
m["month"] = m.date.dt.strftime("%Y-%m")
m[["month", "revenue"]].to_csv(f"{o}/monthly_revenue.csv", index=False)
PY
python3 "$S/monitor.py" --baseline "$O/q2.csv" --current "$O/q3.csv" --config "$P/monitor_config.json" --out "$O/monitoring" || true
python3 "$S/validate_analysis.py" "$P" || true
python3 "$S/build_excel_report.py" "$P/report_spec.json" --out "$P/report.xlsx"
python3 "$S/build_pdf_report.py" "$P/report_spec.json" --out "$P/report.pdf"
python3 "$S/build_dashboard.py" "$P"
python3 "$S/work_plan.py" "$P" --prefix "Q3 gəlir" > /dev/null
