# Domain pack: retail and e-commerce

Load this when the data is about stores, products, orders, baskets, customers of a shop or a marketplace. It adds domain knowledge to the 7 stages; it does not replace them.

## 1. KPI dictionary (Stage 2)

Start `metric_definitions.md` from `templates/domains/retail/metric_definitions.md` and confirm with the person what differs in their company. Memory wins over this list when they conflict.

| KPI | Formula | Decide explicitly |
|---|---|---|
| Revenue (net sales) | Σ sales − returns − discounts | VAT in or out; returns by sale date or return date; cancelled and test orders out |
| Orders / transactions | count distinct order or receipt | split shipments counted once |
| Average order value (AOV) | net revenue / orders | same exclusions as revenue |
| Units per transaction (UPT) | units / orders | |
| Average selling price (ASP) | revenue / units | per category, never across the whole mix |
| Conversion rate | orders / sessions (online) or receipts / footfall (store) | bots and staff traffic out |
| Like-for-like (LFL) growth | growth on stores open in both full periods | opening, closure and refit rules |
| Sales density | revenue / m² (or per store day) | selling area, not gross area |
| Gross margin % | (revenue − COGS) / revenue | COGS at which cost (standard, FIFO) |
| Sell-through % | units sold / units received | for seasonal goods |
| Stock-out rate | days (or SKU-store-days) with zero stock / all | stock taken at open or close |
| On-shelf availability | in-stock SKU-store-days / planned | |
| Inventory turnover, days of cover | COGS / average inventory; inventory / daily sales | |
| Return rate | returned units (or value) / sold | by sale period |
| Promo share | revenue on promotion / revenue | how a promo day is flagged |
| Customer retention / repeat rate | customers buying again within N days / customers | loyalty-card coverage |
| CLV | margin per customer over a horizon | horizon and discount rate |

## 2. Typical questions and how to run them (Stage 4–5)

| Question | Method | Scripts |
|---|---|---|
| Why did revenue fall / rise? | Decomposition: store × category, volume × price × mix; check stock-outs, calendar, LFL first | `domain_checks.py`, `root_cause.py` |
| Did the promotion / campaign work? | Compare with a control (stores or customers not in the promo), diff-in-diff; watch cannibalisation and post-promo dip | `root_cause.py`, A/B logic in `reference/05_modeling.md` |
| How much will we sell next month / season? | Baseline (same period last year × trend), then a seasonal model; forecast at the level decisions are made | `model_baseline.py --time-col` |
| Which customers will stop buying? | Churn defined as no purchase in N days; recency-frequency-monetary features; no future data in features | `model_baseline.py` |
| Which stores / SKUs under-perform? | Sales density and margin per store, controlling for size and location; SKU ABC/XYZ | `eda.py`, `root_cause.py` |
| How much stock to hold? | Demand from in-stock days only; service level target; lead time | Stage 5 with the person's planners |

## 3. Data traps (Stage 3): run the checks

Run before any period comparison:

```bash
python scripts/domain_checks.py --domain retail --data <project>/output/clean.csv --date-col date --metric revenue \
  --qty-col units --price-col price --unit-col store --item-col category --stockout-col stockout [--promo-col promo] \
  [--holidays 2026-03-20,2026-03-21,...] [--period-a ... --period-b ...] --out <project>/output/domain_checks
```

| Trap | What it does to the answer |
|---|---|
| Partial period | December to date vs full November looks like a collapse |
| Calendar mix | one more weekend or a holiday moves revenue several % with no business change |
| Store openings / closures / refits | total growth ≠ like-for-like growth |
| Returns as negative rows, or sign errors | revenue net or gross by accident |
| Stock-outs | sales are censored demand; "demand fell" is wrong when shelves were empty |
| Promotions | revenue up, margin down; post-promo dip; cannibalisation of non-promo items |
| Mix shift | ASP falls although no price changed |
| Bulk / B2B orders, test orders | one day dominates the period |
| Joins that fan out | orders × order lines multiplies order totals |
| Price changes inside a period | price effect hidden in "volume" |
| Currency and VAT | mixed in one column after a system change |

Every HIGH result is either fixed or written into the findings' confidence and the assumptions. Propose new traps found in the person's data as `source` memory entries.

## 4. Report and monitoring (Stage 6–7)

- Executive summary always shows total **and** like-for-like when stores changed, and states whether stock-outs or calendar explain part of the change.
- Default KPI tiles: revenue, orders, AOV, units, stock-out rate (and margin % when COGS is available).
- Monitoring defaults: `templates/domains/retail/monitor_config.json` (weekly revenue change, AOV, stock-out rate, return rate, drift on price and category). Adjust thresholds to the person's volatility: one month of history is not enough to set them.
- Good monitoring owners: commercial (revenue, AOV), supply chain (stock-outs), finance (returns, margin).
