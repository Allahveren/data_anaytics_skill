#!/usr/bin/env python3
"""Generate the synthetic retail sample used in the examples (deterministic).

Story: Q3 2026 revenue falls vs Q2, mostly because electronics ran out of stock
in three stores. The file also contains typical data problems for Stage 3 practice:
duplicate rows, label variants, 'N/A' strings, a few negative (return) rows.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
stores = {"S01": "Bakı", "S02": "Bakı", "S03": "Bakı", "S04": "Sumqayıt", "S05": "Gəncə", "S06": "Gəncə", "S07": "Lənkəran", "S08": "Şəki"}
cats = {"Elektronika": 180.0, "Geyim": 45.0, "Ərzaq": 12.0, "Ev əşyaları": 30.0}
base_units = {"Elektronika": 14, "Geyim": 30, "Ərzaq": 120, "Ev əşyaları": 25}
hit = {"S02", "S05", "S07"}

rows = []
for day in pd.date_range("2026-04-01", "2026-09-30"):
    season = 1 + 0.06 * np.sin(day.dayofyear / 365 * 2 * np.pi)
    weekend = 1.25 if day.dayofweek >= 5 else 1.0
    for s, city in stores.items():
        size = 0.7 + int(s[1:]) % 4 * 0.2
        for c, price in cats.items():
            lam = base_units[c] * size * season * weekend
            stockout = c == "Elektronika" and s in hit and day >= pd.Timestamp("2026-07-10") and rng.random() < 0.65
            if stockout:
                lam *= 0.15
            units = int(rng.poisson(lam))
            p = round(price * rng.uniform(0.95, 1.05), 2)
            rows.append({"date": day.strftime("%d.%m.%Y"), "store": s, "city": city, "category": c,
                         "units": units, "price": p, "revenue": round(units * p, 2), "stockout": int(stockout)})

df = pd.DataFrame(rows)
idx = rng.choice(len(df), 40, replace=False)
df.loc[idx[:15], "city"] = df.loc[idx[:15], "city"].replace({"Bakı": "Baku ", "Gəncə": "GƏNCƏ"})
df["units"] = df["units"].astype(object)
df.loc[idx[15:25], "units"] = "N/A"
df.loc[idx[25:30], "revenue"] = -df.loc[idx[25:30], "revenue"]
df = pd.concat([df, df.sample(12, random_state=1)]).reset_index(drop=True)
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("retail_sales_sample.csv")
df.to_csv(out, index=False, encoding="utf-8-sig")
print(f"wrote {out} ({len(df)} rows)")
