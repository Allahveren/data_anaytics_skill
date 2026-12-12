# Stage 7: Lifecycle management (Domain VII)

## 7.1 Track performance
Define for each tracked item: metric, threshold (green/amber/red), frequency, owner, data source.
- KPI monitoring: does the business KPI move as expected after the action?
- Model monitoring: accuracy on new labeled data, prediction distribution.
- Data drift: Population Stability Index (PSI) per feature. Rule of thumb: < 0.1 stable, 0.1-0.25 moderate, > 0.25 significant.
- Data quality: missing rate, row counts, schema changes.
`scripts/monitor.py` implements KPI thresholds and PSI drift; save `monitor_config.json` in the project.

## 7.2 Recalibrate / maintain
Triggers: drift > threshold, accuracy below the agreed level, business change (new product, pricing, region). Actions: retrain on recent data, revisit features, revisit the framing if the business changed.

## 7.3 Training
Who uses the output, what they need to know (how to read it, limits, when not to trust it). A short how-to section in the report or a one-page guide.

## 7.4 Business case over time
Compare realized value vs the Stage 1 estimate at agreed checkpoints (e.g. 1, 3, 6 months).

## 7.5 Side effects
Unintended consequences: gaming of metrics, shifted problems (stock moved to other stores), fairness drift, customer complaints.

## 7.6 Documentation
Keep all stage documents and decision_log.md current; version the report; record when the solution is retired.
