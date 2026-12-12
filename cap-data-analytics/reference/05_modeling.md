# Stage 5: Analytics / model development (Domain V)

## 5.1 Design
Write the structure: target, features (with source and timing - is it known at prediction time?), unit, split, metric, baseline.

## 5.2 Build
1. Baseline (naive). 2. Simple interpretable model. 3. One stronger model if needed.
`scripts/model_baseline.py --data clean.csv --target y [--time-col date] [--task auto|regression|classification]` does all three and saves metrics and feature importance.
For diagnostic work use `scripts/root_cause.py --data clean.csv --date-col date --metric revenue --dims store,category --period-a 2026-04-01:2026-06-30 --period-b 2026-07-01:2026-09-30`.

## 5.3 Verify and evaluate
- Regression: MAE, RMSE, MAPE (avoid when values near zero), R². Plot residuals.
- Classification: ROC-AUC, PR-AUC, precision/recall/F1 at the chosen threshold, confusion matrix, calibration.
- Forecast: MAE/MAPE on time-based holdout vs seasonal naive.
- Statistical tests: effect size + confidence interval + p-value; correct for multiple comparisons when testing many segments.
- **Leakage checks:** suspiciously high accuracy, features created after the outcome, IDs, target-derived columns.
- **Robustness:** different time windows, segments, removal of outliers; results should not flip.

## 5.4 Calibrate with the client
Show intermediate results; ask whether drivers make business sense. Domain knowledge (thresholds, known events, promotions) often beats generic feature engineering. Log changes.

## 5.5 Integrate models
When several models feed a decision (e.g. forecast -> optimization), document the chain and how errors propagate.

## 5.6 Document and communicate
`05_model_report.md`: method, data used, validation, metrics vs baseline, key drivers, limitations, assumptions, confidence level. Findings in What / Why it matters / What to do form.

## Confidence levels
- **High:** robust across checks, large sample, mechanism plausible, matches domain knowledge.
- **Medium:** consistent but with caveats (small segments, partial data, correlation only).
- **Low:** exploratory, sensitive to assumptions; treat as hypothesis to test.
