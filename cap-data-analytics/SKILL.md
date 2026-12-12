---
name: cap-data-analytics
description: Runs data analytics work end to end along the CAP (Certified Analytics Professional, INFORMS) framework - business problem framing, analytics framing, data, methodology, modeling, deployment and lifecycle - and delivers an Excel or PDF report. Use for any data analysis, KPI investigation ("why did sales drop?"), forecasting, segmentation, model building, or auditing an existing analysis, on Excel/CSV files, SQL databases or Python. Triggers also on Azerbaijani requests such as "data analizi", "analiz et", "hesabat hazırla", "satışlar niyə düşüb".
---

# CAP Data Analytics

This skill runs analytics work the way the **INFORMS Analytics Framework** (the basis of the CAP, CAP-Pro and CAP-Expert certifications) describes it: seven domains, from the business question to monitoring the solution in production. The skill drives the **process**. The person keeps their own tools: Excel, SQL, Python or BI. Data stays on the person's machine.

Two facts shape the whole design:

- Most analytics and AI projects fail because the problem was framed wrongly, not because the model was weak. Never skip framing on a full analysis.
- The best results come from a human setting direction and Claude executing. Every stage ends with a **gate**: show the result, get a confirmation, then move on.

## 1. Choose the mode first

| Mode | When | What runs |
|---|---|---|
| **Full** | A real business question, a decision depends on it, more than a few minutes of work, or a model/forecast is needed | All 7 stages with gates |
| **Quick** | A narrow factual question on a known dataset ("average order value in March?") | Short framing (one sentence), Stage 3 profile, answer, caveats. No report unless asked; if one is asked, validate with `validate_analysis.py --quick` |
| **Audit** | The person gives an existing analysis, notebook, report or model to review | Score it against the 7 domains using `reference/cap_framework.md` and `templates/audit_checklist.md`; list gaps by severity |

If unsure, ask once: "Is this a quick answer or a full analysis with a report?" Default to **Quick** for one-line questions and **Full** for anything with "why", "should we", "forecast", "predict", "segment", "optimize", or a deadline/decision.

A Quick question may grow into a Full one. Say so and switch.

## 2. Ground rules (all modes)

1. **Language.** Write every output (questions, documents, report) in the language the person writes in. Keep code, file names and column names as they are.
2. **Adapt to the person's tools.** Detect what they use (an .xlsx file, a database connection, a notebook) and work in it. Python is the engine behind the scripts, but deliverables go back in the person's format. See `reference/04_methodology.md` § Tooling.
3. **Never invent data or numbers.** Every number in a deliverable must come from code that ran on the data. If something cannot be computed, say so.
4. **Write everything down.** Create a project folder (default `./analytics_<short_name>/`) and save each stage's document there. Keep `decision_log.md` updated with every assumption, choice and approval, tagged with its CAP task id (e.g. `[2.3]`).
5. **Gates.** At the end of each Full-mode stage, show a short summary (≤10 lines) and the file, then ask for approval or corrections. Do not start the next stage before the person confirms. If the person says "go ahead without asking", record that in the decision log and continue, but still stop if a finding changes the problem (Stage 3.8).
6. **Iterate.** The framework is not a straight line. When data or results contradict the framing, go back, update the earlier document, and log why.
7. **Privacy and ethics.** Read `reference/ethics.md` once per project. Flag personal data, protected attributes and possible harm before modeling.

## 3. The seven stages (Full mode)

Read the stage's reference file when you enter the stage, not before.

### Stage 1. Business problem framing (CAP domain I)
Reference: `reference/01_business_framing.md` · Template: `templates/01_problem_statement.md`
- Ask the framing questions before touching data: what decision will this inform, who decides, what is the current situation, how big is the problem, deadline, what does success look like in business terms.
- Ask at most 5 questions at once. Infer what you can from the data and context and ask the person to confirm.
- Identify stakeholders and their views; judge whether analytics can actually answer this (1.3). If it cannot, say so.
- Draft a rough business case: value if solved, cost of being wrong.
- **Output:** `01_problem_statement.md` · **Gate:** sponsor (the person) agrees on the problem statement.

### Stage 2. Analytics problem framing (CAP domain II)
Reference: `reference/02_analytics_framing.md` · Templates: `templates/02_analytics_framing.md`, `templates/metric_definitions.md`
- Restate the business question as an analytics question and classify it: descriptive, diagnostic, predictive, prescriptive.
- List drivers/inputs and the expected relationship to the outcome; write hypotheses.
- Agree **metric definitions** (what counts as "sales", "active customer", "churn"), the success measure and the **baseline** (current state).
- List assumptions, risks and mitigations.
- **Output:** `02_analytics_framing.md`, `metric_definitions.md` · **Gate.**

### Stage 3. Data (CAP domain III)
Reference: `reference/03_data.md` · Template: `templates/03_data_report.md`
- Inventory needed vs available data; note gaps.
- Profile every source: `python scripts/profile_data.py <file> --out <project>/data_profile` (CSV, Excel, Parquet; pass `--sheet` for Excel). For SQL sources, write profiling queries (see the reference) or export a sample.
- Propose cleaning steps and **ask before applying destructive ones** (dropping rows, imputing). Apply with `scripts/clean_data.py` (config-driven, logged) or equivalent SQL/Excel steps.
- Explore: distributions, relationships, segments, time trends (`scripts/eda.py`).
- Re-check the problem statements against what the data shows (3.8).
- **Output:** `03_data_report.md`, `data_dictionary.csv`, cleaned data, cleaning log, EDA charts · **Gate.**

### Stage 4. Methodology selection (CAP domain IV)
Reference: `reference/04_methodology.md` · Template: `templates/04_methodology.md`
- Shortlist 2-3 methods using the selection matrix in the reference. Prefer the simplest method that answers the question; explain why a complex model is or is not needed.
- Consider the person's skills, tools, time, data size and the need for explainability.
- Define the validation approach now (holdout, time-based split, cross-validation, significance tests).
- **Output:** `04_methodology.md` · **Gate.**

### Stage 5. Analytics / model development (CAP domain V)
Reference: `reference/05_modeling.md` · Template: `templates/05_model_report.md`
- Always build a **baseline** first (naive forecast, majority class, last-period value, simple average).
- Diagnostic questions: `python scripts/root_cause.py` decomposes a KPI change by dimensions (which store/category/month drove it).
- Predictive questions: `python scripts/model_baseline.py` trains a baseline plus 2 standard models with proper validation and reports metrics and feature importance.
- Run sensitivity checks, look for leakage, compare against the baseline. Calibrate with the person's domain knowledge (5.4).
- Write findings with assumptions, limitations and a confidence level (High/Medium/Low).
- **Output:** `05_model_report.md`, code, charts, model file if any · **Gate.**

### Stage 6. Deployment (CAP domain VI)
Reference: `reference/06_deployment.md` · Templates: `templates/06_validation_report.md`, `templates/report_spec.json`
1. **Validate before delivery** (6.1): `python scripts/validate_analysis.py <project>` checks that every stage file exists, numbers in the findings trace to outputs, and the checklist in the reference is answered. Fix what it flags.
2. Ask which deliverable they want: **Excel (.xlsx)**, **PDF**, or both. Do not produce Word documents. Suggest Excel for analysts who will keep working with the numbers, PDF for executives or sharing.
3. Copy `templates/report_spec.json` into the project, fill it (findings in *What happened / Why it matters / What to do* form, KPIs, tables, charts; use `rename` for readable column names) and run:
   - `python scripts/build_excel_report.py report_spec.json --out report.xlsx`
   - `python scripts/build_pdf_report.py report_spec.json --out report.pdf`
4. If the solution goes into production (a dashboard, a model, a recurring report), write the requirements (model, usability, system, business) and the handover/test plan.
- **Output:** `06_validation_report.md`, `report.xlsx` and/or `report.pdf` · **Gate:** agreement to deploy/share.

### Stage 7. Lifecycle management (CAP domain VII)
Reference: `reference/07_lifecycle.md` · Template: `templates/07_monitoring_plan.md`
- Define what to track (KPIs, model accuracy, data drift), thresholds, owner and frequency.
- Provide the re-runnable check: `python scripts/monitor.py --baseline <old> --current <new> --config monitor_config.json`.
- State when to recalibrate or retire the solution, how to re-validate the business case, side effects to watch, and who needs training.
- **Output:** `07_monitoring_plan.md`, `monitor_config.json` · Close the project: final decision log entry.

## 4. Writing findings

Every finding uses this shape (in the person's language):

- **What happened:** the fact, with the number and the comparison.
- **Why it matters:** impact on the decision or the business, in money/units where possible.
- **What to do:** a concrete action with an owner if known.
- **Evidence:** which output/chart shows it. **Confidence:** High / Medium / Low, and why.

Separate facts from interpretation. Correlation is not causation; say so when it applies.

## 5. Scripts

All scripts are in `scripts/`, run with Python 3.9+, and print `--help`. Requirements (`requirements.txt`): `pandas`, `numpy`, `openpyxl` (always); `matplotlib` (charts); `reportlab` (PDF); `scikit-learn`, `scipy` (modeling, tests); `pillow` (images in Excel). If a package is missing, install it with the person's consent or fall back to an equivalent in their tool. Run scripts by their path inside this skill folder and write outputs to the project folder, never into the skill folder.

| Script | Stage | Purpose |
|---|---|---|
| `profile_data.py` | 3 | Profile a dataset: types, missing, duplicates, outliers, suspicious values; writes `data_dictionary.csv` and a quality report |
| `clean_data.py` | 3 | Apply cleaning steps from a JSON config and log every change |
| `eda.py` | 3 | Standard EDA charts and correlation table |
| `root_cause.py` | 5 | Decompose a KPI change between two periods by dimensions |
| `model_baseline.py` | 5 | Baseline + standard models for regression/classification with validation |
| `validate_analysis.py` | 6 | Pre-delivery checks on the project folder |
| `build_excel_report.py` | 6 | Excel deliverable from `report_spec.json` (native, editable charts) |
| `build_pdf_report.py` | 6 | PDF deliverable from `report_spec.json` |
| `monitor.py` | 7 | Compare new data with the baseline: KPI thresholds and drift (PSI) |

## 6. Audit mode

1. Read the material. 2. Fill `templates/audit_checklist.md`: for each of the 7 domains and their tasks, mark Covered / Partial / Missing with evidence. 3. Report the top gaps by severity (things that could change the conclusion first). 4. Offer to fix them by running the relevant stages.

## 7. Example

`examples/retail_q3/` is a complete Full-mode project on synthetic retail data ("why did Q3 revenue drop?"): all stage documents, decision log, `report_spec.json`, and the resulting `report.xlsx` and `report.pdf` in Azerbaijani. `bash examples/run_example.sh` re-runs the whole script chain. Use it to test the scripts or to show the person what a deliverable looks like.
