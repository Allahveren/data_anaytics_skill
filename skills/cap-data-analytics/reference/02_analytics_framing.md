# Stage 2: Analytics problem framing (Domain II)

## Classify the question (2.1)
| Type | Question form | Typical outputs |
|---|---|---|
| Descriptive | What happened? How much? | KPIs, trends, breakdowns |
| Diagnostic | Why did it happen? | Decomposition, driver analysis, segment comparison, tests |
| Predictive | What will happen? Who will churn? | Forecasts, classification/regression models |
| Prescriptive | What should we do? | Optimization, simulation, decision rules, experiments |

Write the analytics question so it is answerable with data: target variable, unit of analysis (customer, store-day, transaction), population, time window.

## Drivers and hypotheses (2.2)
List candidate drivers with the expected direction (+/-) and why. Write testable hypotheses: "H1: stores with stock-outs in electronics in Q3 account for most of the decline."
A simple driver tree helps: KPI = components (e.g. Revenue = Traffic x Conversion x Average basket).

## Metric definitions (2.4) - the "semantic layer"
For each metric: name, business definition, formula, data source/column, filters (returns? tax? test orders?), grain, owner. Use `templates/metric_definitions.md`. Confirm with the person. Many "wrong" analyses are correct calculations of a differently defined metric.

## Success measures
- Business success (e.g. reduce stock-outs by 30%).
- Analytics success (e.g. forecast MAPE < 10%, explain >= 80% of the change, test at 95% confidence).

## Baseline (2.5)
Current state value of the KPI and of the current method (e.g. "today the planner's forecast has 18% MAPE"). Without a baseline, improvement cannot be claimed.

## Assumptions (2.3) and risks (2.6)
Typical risks: data not available or late, data quality, metric disagreements, leakage, small samples, seasonality, change resistance, privacy. For each: likelihood, impact, mitigation.

## Gate (2.7)
Confirm the analytics question, metric definitions, success measure and baseline.
