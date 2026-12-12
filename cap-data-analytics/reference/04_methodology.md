# Stage 4: Methodology selection (Domain IV)

Principle: the simplest method that answers the question with acceptable accuracy and explainability wins. Complexity must be justified.

## Selection matrix (4.1)
| Question | First choice | Alternatives | Notes |
|---|---|---|---|
| What happened / how much | Aggregation, KPIs, pivot tables, trend charts | Cohort tables | Often enough in Excel |
| Why did a KPI change | Decomposition by dimension (`root_cause.py`), driver tree, mix/rate analysis | Regression with controls, contribution analysis | Watch Simpson's paradox |
| Is a difference real | t-test / Mann-Whitney, chi-square, proportions test | Bootstrap CI | Report effect size, not only p-value |
| Did an intervention work | A/B test, difference-in-differences | Interrupted time series, matched comparison | Needs a comparison group |
| Predict a number | Linear regression, gradient boosting | Random forest, regularized regression | Baseline: mean / last value |
| Predict a class (churn, fraud) | Logistic regression, gradient boosting | Random forest | Imbalance: use PR-AUC, recall at threshold |
| Forecast a time series | Seasonal naive, exponential smoothing | ARIMA/SARIMA, Prophet, gradient boosting with lags | Time-based split only |
| Group similar items | K-means on scaled features, RFM | Hierarchical, DBSCAN | Validate segments with business sense |
| Best allocation / plan | Linear/integer programming | Heuristics, simulation | Needs objective + constraints |
| Uncertain outcomes / what-if | Monte Carlo simulation, scenario analysis | Sensitivity tables | |
| Text feedback | Keyword/theme counts, sentiment | Topic models, LLM classification with review | |

## Evaluate and select (4.2)
Score shortlisted methods on: fit to the question, data requirements met, accuracy expected, explainability needed by the decision maker, time/skills/tools available, maintenance effort. Record the choice and the rejected options with reasons.

## Validation design (decide now)
- Random holdout or k-fold CV for i.i.d. data.
- Time-based split (train on past, test on later) for anything with time. Never shuffle time series.
- Group split when the same customer/store appears many times.
- Pre-register the metric and threshold from Stage 2.

## Solution architecture and tooling (4.3-4.4)
Ask where the result will live: one-off report, recurring Excel, dashboard (Power BI/Tableau/Looker), database table, API.
Tooling - adapt to the person:
- **Excel user:** do the heavy work in Python, but deliver Excel with pivot-ready tables and native charts; explain formulas they can maintain.
- **SQL user:** push filtering and aggregation into SQL; save queries; Python only for statistics/modeling.
- **Python user:** notebooks or scripts, saved in the project folder.
- **BI user:** produce a clean, documented table/extract and the metric definitions for the BI model.
