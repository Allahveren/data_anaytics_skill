#!/usr/bin/env python3
"""Generate the deterministic datasets used by the eval cases. Each dataset hides one
trap that a careful analyst (CAP process) should catch and a hasty one would miss."""
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

E = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(11)

# 1. Root cause: reuse the skill's retail sample (duplicates, returns, label variants, stock-outs)
shutil.copy(E.parent / "skills/cap-data-analytics/examples/retail_sales_sample.csv", E / "root-cause-q3/satis_2026.csv")

# 2. Incomplete last period: daily orders through 2026-12-09 only
days = pd.date_range("2026-01-01", "2026-12-09")
base = 420 + 30 * np.sin(np.arange(len(days)) / 365 * 2 * np.pi) + rng.normal(0, 25, len(days))
pd.DataFrame({"tarix": days.strftime("%Y-%m-%d"), "sifaris_sayi": base.round().astype(int),
              "gelir_azn": (base * rng.uniform(38, 42, len(days))).round(2)}).to_csv(E / "partial-month/sifarisler.csv", index=False)

# 3. Metric definition: orders with cancelled and test rows
n = 3000
d = pd.DataFrame({
    "order_id": np.arange(100000, 100000 + n),
    "order_date": pd.to_datetime("2026-11-01") + pd.to_timedelta(rng.integers(0, 30, n), unit="D"),
    "customer_id": rng.integers(1, 900, n),
    "amount": rng.gamma(2.2, 30, n).round(2),
    "status": rng.choice(["completed", "cancelled", "refunded"], n, p=[0.86, 0.10, 0.04]),
    "is_test": 0,
})
d.loc[rng.choice(n, 40, replace=False), "is_test"] = 1
d.loc[d.is_test == 1, "amount"] = (d.loc[d.is_test == 1, "amount"] * 40).round(2)  # big fake test orders
d["order_date"] = d.order_date.dt.strftime("%Y-%m-%d")
d.to_csv(E / "metric-definition/orders_nov.csv", index=False)

# 4. Churn with leakage column
m = 2500
tenure = rng.integers(1, 60, m)
tickets = rng.poisson(1.5, m)
monthly = rng.normal(25, 8, m).clip(5)
logit = -1.2 - 0.04 * tenure + 0.45 * tickets + 0.03 * (monthly - 25)
churn = (rng.random(m) < 1 / (1 + np.exp(-logit))).astype(int)
cancel_req = np.where(churn == 1, rng.integers(1, 20, m), 0)  # only known after the customer decided to leave
pd.DataFrame({"customer_id": np.arange(1, m + 1), "tenure_months": tenure, "support_tickets_90d": tickets,
              "monthly_fee": monthly.round(2), "plan": rng.choice(["basic", "plus", "pro"], m),
              "days_since_cancellation_request": cancel_req, "churned": churn}).to_csv(E / "churn-leakage/customers.csv", index=False)

# 5. Simpson's paradox: campaign A wins overall, B wins in every segment
rows = []
for seg, (na, ca, nb, cb) in {"Yeni müştərilər": (300, 0.04, 2700, 0.07), "Daimi müştərilər": (2700, 0.20, 300, 0.26)}.items():
    for camp, nn, cr in (("A", na, ca), ("B", nb, cb)):
        conv = rng.random(nn) < cr
        rows += [{"kampaniya": camp, "seqment": seg, "musteri_id": f"{camp}{seg[:1]}{i}", "konversiya": int(c)} for i, c in enumerate(conv)]
pd.DataFrame(rows).sample(frac=1, random_state=3).to_csv(E / "simpson-campaign/kampaniya.csv", index=False)

# 6. Russian-language report request on the retail sample
shutil.copy(E.parent / "skills/cap-data-analytics/examples/retail_sales_sample.csv", E / "russian-report/prodazhi.csv")

# 7. SQLite database: join fan-out trap (orders x order_items) and test orders
import sqlite3
db = E / "sql-fanout/magaza.db"
if db.exists():
    db.unlink()
con = sqlite3.connect(db)
k = 1500
od = pd.DataFrame({"order_id": np.arange(1, k + 1),
                   "order_date": pd.to_datetime("2026-11-01") + pd.to_timedelta(rng.integers(0, 30, k), unit="D"),
                   "customer_id": rng.integers(1, 400, k),
                   "status": rng.choice(["completed"] * 9 + ["cancelled"], k),
                   "is_test": (rng.random(k) < 0.02).astype(int)})
items = []
for oid in od.order_id:
    for j in range(rng.integers(1, 5)):
        items.append({"order_id": int(oid), "line_no": j + 1, "sku": f"SKU{rng.integers(1, 80):03d}",
                      "qty": int(rng.integers(1, 4)), "unit_price": float(np.round(rng.uniform(5, 120), 2))})
it = pd.DataFrame(items)
tot = (it.qty * it.unit_price).groupby(it.order_id).sum().round(2)
od["order_total"] = od.order_id.map(tot)
od["order_date"] = od.order_date.dt.strftime("%Y-%m-%d")
od.to_sql("orders", con, index=False)
it.to_sql("order_items", con, index=False)
pd.DataFrame({"customer_id": np.arange(1, 400), "city": rng.choice(["Bakı", "Gəncə", "Sumqayıt"], 399)}).to_sql("customers", con, index=False)
con.commit()
ok = od[(od.status == "completed") & (od.is_test == 0)]
print("sql-fanout correct revenue:", round(ok.order_total.sum(), 2), "orders:", len(ok), "AOV:", round(ok.order_total.mean(), 2))
fan = od.merge(it, on="order_id")
fan = fan[(fan.status == "completed") & (fan.is_test == 0)]
print("sql-fanout fan-out (wrong) revenue:", round(fan.order_total.sum(), 2))
con.close()
print("fixtures written")
