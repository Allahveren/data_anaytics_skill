---
name: cap-data-analytics
description: Runs data analytics work end to end along the CAP (Certified Analytics Professional, INFORMS) framework - business framing, analytics framing, data, methodology, modeling, validation, monitoring - remembers the organization's metrics, data traps and past lessons, and delivers a validated Excel or PDF report. Use for any data analysis, KPI investigation ("why did sales drop?"), forecasting, segmentation, model building, or auditing an existing analysis, on Excel/CSV files, SQL databases or Python, in any language (e.g. "data analizi", "analiz et", "hesabat hazırla", "анализ данных", "veri analizi").
---

# CAP Data Analytics

This skill runs analytics work the way the **INFORMS Analytics Framework** (the basis of the CAP, CAP-Pro and CAP-Expert certifications) describes it: seven domains, from the business question to monitoring the solution. It drives the **process**; the person keeps their own tools (Excel, SQL, Python, BI) and their data stays where it is.

What it adds over a plain "here is a file, analyse it":

1. **Framing before numbers.** Most analytics projects fail on a wrongly framed problem, not a weak model.
2. **Memory.** It reads what it already knows about this organization (metric definitions, data traps, past mistakes, preferences) and adds what it learns, so the tenth analysis is better than the first.
3. **Independent review.** Before anything is delivered, a reviewer checks the work with fresh eyes; in the plugin a hook blocks the report builders until validation passes.
4. **Traceable deliverables.** Every number in the report comes from code that ran, with a decision log and a re-runnable project folder.
5. **Domain knowledge.** Domain packs (first: retail) bring the industry's KPI dictionary, typical questions and automatic checks for its data traps.
6. **Shareable outputs.** Besides Excel and PDF, a one-file HTML dashboard of the project, and a work plan for Jira so recommendations get owners.
7. **Live sources and monitoring.** It reads databases and Google Sheets directly (read-only, every query logged), and turns Stage 7 into a monitoring job that re-pulls fresh data on a schedule and raises an alert.

All scripts named below live in `scripts/` next to this file. Run them by that path and write outputs into the project folder, never into the skill folder.

## 0. Start of every task

1. **Language.** Answer, ask and write every deliverable in the language the person writes in (Azerbaijani, Russian, Turkish, English, German or any other). Set `language` in `report_spec.json` to its code. Built-in report labels exist for az, en, ru, tr, de; for any other language, translate the keys of `LABELS["en"]` in `scripts/_report_common.py` and put them in the spec's `labels` object. Never leave a report half in English.
2. **Memory.** If the environment keeps files between sessions (Claude Code, Cowork, a desktop project folder), run `python scripts/memory.py show` and use what it returns: reuse agreed metric definitions, apply lessons, respect preferences. If there is no memory yet, run `memory.py init` at the end of the first Full project, not before. On claude.ai, where files do not persist, offer at the end to give the person the updated memory files to upload next time.
3. **Environment (Full mode, first time in a session).** Run `python scripts/setup_check.py`. If required packages are missing, ask once and run it with `--install`. If Python itself is missing, say so and continue with what the person's tool can do (Excel formulas, SQL), stating the limits.

4. **Domain.** If the data or question belongs to an industry with a pack in `reference/domains/` (today: retail and e-commerce: stores, products, orders, baskets), read that pack once and use its KPI dictionary in Stage 2, its traps in Stage 3 and its defaults in Stages 6–7. Say which pack you are using.

## 1. Choose the mode

| Mode | When | What runs |
|---|---|---|
| **Full** | A decision depends on the answer, or the ask contains why / should we / forecast / predict / segment / optimize, or a report is wanted | All 7 stages with gates, reviewer before delivery |
| **Quick** | A narrow factual question on a known dataset ("average order value in March?") | Profile, answer, caveats. No questions unless the data is ambiguous. No report unless asked |
| **Audit** | The person gives an existing analysis, notebook, report or model to review | Score it against the 7 domains with `templates/audit_checklist.md`; gaps by severity |

Default to Quick for one-line factual questions, Full otherwise. A Quick question that turns out to matter becomes Full: say so and switch.

## 2. Smart intake (how to ask without tiring the person)

Do not open with a questionnaire. Instead:

1. Read the file(s) or tables first (profile them, `scripts/profile_data.py`), and read memory.
2. Infer the likely answers to the framing questions in `reference/01_business_framing.md` from the request, the data and memory.
3. Show your understanding in **one short block** for confirmation, for example: *"I understand it like this: decision = Q4 budget split, owner = commercial director, metric = revenue excl. returns (as agreed before), compare Q3 vs Q2, deadline 15 Jan. Correct?"*
4. Ask **at most 3** questions, only about what you could not infer and what would change the analysis. Offer "continue with these assumptions" as an option.
5. If the person says to continue, record every assumption in `decision_log.md` and in the report's assumptions. Do not ask again.

## 3. Ground rules (all modes)

- **Never invent data or numbers.** Every number in a deliverable comes from code or a query that ran. If something cannot be computed, say so.
- **Write everything down.** Project folder default `./analytics_<short_name>/`. Each stage's document goes there; `decision_log.md` records every assumption, choice and approval with its CAP task id (e.g. `[2.3]`).
- **Gates.** At the end of each Full-mode stage show a summary of at most 8 lines and the file, then ask for approval or corrections. If the person says "go ahead without asking", log it and continue, but still stop when a finding changes the problem (task 3.8).
- **Iterate.** When data or results contradict the framing, go back, update the earlier document, log why.
- **Ask before destructive data steps** (dropping rows, imputing, merging away records).
- **Privacy and ethics.** Read `reference/ethics.md` once per project. Personal data never goes into reports or memory.
- **Learn from corrections.** Whenever the person corrects a definition, a number or an approach, note it; at the end propose it as a memory entry (§7).

## 4. Sub-agents (when available)

In Claude Code with the `cap-analytics` plugin, four sub-agents exist. Delegate with a self-contained brief (they do not see this conversation): project folder path, data paths, the agreed framing, and what to return.

| Agent | Use for | Returns |
|---|---|---|
| `cap-framer` | Stage 1–2 when the request is vague or high-stakes: draft problem statement, analytics question, metric definitions, hypotheses | Draft documents + the ≤3 open questions |
| `cap-data-engineer` | Stage 3: profiling, cleaning plan, cleaning with logs, EDA, data report | Cleaned data, logs, `03_data_report.md`, list of decisions needing approval |
| `cap-modeler` | Stage 4–5: method selection, baseline, root-cause or model, robustness checks | `04_methodology.md`, `05_model_report.md`, outputs |
| `cap-reviewer` | **Always** before Stage 6 in Full mode, and in Audit mode | Pass / fix list with severity, checked independently of the analysis |

Without the plugin (e.g. claude.ai), do the same work yourself, and do the review as a separate, explicit pass using `reference/06_deployment.md` and the reviewer checklist in `reference/review_checklist.md`, before any report is built. Small Quick tasks do not need sub-agents.

## 5. The seven stages (Full mode)

Read a stage's reference file when you enter the stage, not before.

| Stage | CAP domain | Reference | Main outputs | Gate |
|---|---|---|---|---|
| 1 Business problem | I | `reference/01_business_framing.md` | `01_problem_statement.md` | Sponsor agrees the problem (1.6) |
| 2 Analytics framing | II | `reference/02_analytics_framing.md` | `02_analytics_framing.md`, `metric_definitions.md` | Question, metrics, baseline agreed (2.7) |
| 3 Data | III | `reference/03_data.md` | profile, cleaning log, cleaned data, EDA, `03_data_report.md` | Cleaning approved; framing re-checked (3.8) |
| 4 Methodology | IV | `reference/04_methodology.md` | `04_methodology.md` | Method agreed |
| 5 Analysis / model | V | `reference/05_modeling.md` | `05_model_report.md`, outputs | Findings make business sense (5.4) |
| 6 Validation & report | VI | `reference/06_deployment.md` | review result, `06_validation_report.md`, `report.xlsx` / `report.pdf` | Agreement to share or deploy (6.3) |
| 7 Lifecycle | VII | `reference/07_lifecycle.md` | `07_monitoring_plan.md`, `monitor_config.json` | Owner and thresholds agreed |

Stage specifics:

- **Stage 1–2:** use smart intake (§2). Reuse metric definitions from memory and say so. Always establish a baseline.
- **Stage 3, live sources:** if the data lives in a database, Google Sheet or URL, read `reference/data_sources.md`, register the source once with `sources.py add` (credentials stay in an environment variable, never in chat or files), look at `sources.py schema`, and pull with `sources.py query` / `pull` into `<project>/output/`. Aggregate in SQL where possible. Every pull is logged in `.cap/queries/`; cite the logged query file for each number taken from a database. If a database MCP connector is already connected in this session, you may use it instead, under the same read-only rules, and save the SQL you ran into the project.
- **Stage 3, domain checks:** with a domain pack, run `domain_checks.py --domain <pack> ...` on the cleaned data before comparing periods. Every HIGH result is fixed or stated in the finding's confidence and the assumptions.
- **Stage 3:** `profile_data.py <file> --out <project>/output/data_profile` (add `--key` for key columns, `--sheet` for Excel); for SQL, profile with queries from the reference. Propose cleaning, get approval, apply with `clean_data.py --config cleaning.json` (logged). EDA with `eda.py`. Check memory for known traps of this source.
- **Stage 4:** prefer the simplest method that answers the question; record rejected options.
- **Stage 5:** always a baseline first. Diagnostic questions: `root_cause.py` (decomposition by dimensions, volume/rate split). Predictive: `model_baseline.py` (baseline + 2 models, proper split, leakage hints, permutation importance). Findings use the shape in §6 with a confidence level.
- **Stage 6:** (1) reviewer pass, fix what it finds; (2) `validate_analysis.py <project>` until no blocking issues (this writes the stamp the report gate checks); (3) ask Excel, PDF or both (no Word); (4) copy `templates/report_spec.json`, fill it, then `build_excel_report.py report_spec.json --out report.xlsx` and/or `build_pdf_report.py report_spec.json --out report.pdf`. If the spec changes, validate again. (5) Build the dashboard: `build_dashboard.py <project>` writes `dashboard.html`, one offline file with progress, KPIs, findings, interactive charts, monitoring and the decision log; offer it with the report. (6) If the person's team works in Jira or Confluence, offer `work_plan.py <project>` and follow `reference/work_tracking.md`; create nothing in a tracker without their confirmation.
- **Stage 7:** thresholds, owner, frequency; `monitor.py --baseline <old> --current <new> --config monitor_config.json` for a one-off check. When the source is live, offer a **monitoring job**: `monitor_job.py init <name> --source <s> --query "<sql>" --baseline <frozen extract> --config monitor_config.json`, run it once, then `monitor_job.py schedule <name>` prints cron / Task Scheduler lines (the job needs no Claude session). `monitor_job.py status` shows the trend; an `ALERT.md` appears on AMBER/RED. When asked about an alert, read it, check whether the change is a data issue or a real business change, and follow `07_monitoring_plan.md`.

## 6. Writing findings

Every finding, in the person's language:

- **What happened:** the fact, with the number and the comparison.
- **Why it matters:** impact on the decision, in money/units where possible.
- **What to do:** a concrete action, with an owner if known.
- **Evidence:** the output file or chart. **Confidence:** High / Medium / Low and why.

Separate facts from interpretation; say when a result is correlation, not cause. At most 5 findings in an executive summary.

## 7. Close the project: learn

At the end of every Full project (and after an Audit), propose memory entries to the person in one list, then write the approved ones with `memory.py add <type> "<text>" --task <id> --project <name>`:

- `metric`: definitions agreed in Stage 2.
- `source`: data sources used, grain, keys, traps found in Stage 3.
- `lesson`: every mistake caught by the reviewer, the validator or the person, written as "what went wrong → what to do next time".
- `preference`: format, language, level of detail, number of questions the person liked.
- `analysis`: one line: question → main finding → folder.

Keep entries short, factual and free of personal data or secrets (the script refuses obvious credentials). Never write to memory without approval. If memory contradicts the current data, trust the data, tell the person, and propose correcting the entry.

## 8. Scripts

Python 3.9+; `requirements.txt` lists packages; `setup_check.py` checks them. All scripts print `--help`.

| Script | Stage | Purpose |
|---|---|---|
| `setup_check.py` | 0 | Check / install packages |
| `memory.py` | 0, 7 | Show, search and add memory entries |
| `profile_data.py` | 3 | Types, missing, duplicates, outliers, suspicious values; `data_dictionary.csv`, quality report |
| `clean_data.py` | 3 | Config-driven cleaning with a log of every change |
| `eda.py` | 3 | EDA charts, correlation table, observations |
| `root_cause.py` | 5 | KPI change decomposition by dimensions, volume/rate split |
| `model_baseline.py` | 5 | Baseline + standard models with validation and importance |
| `validate_analysis.py` | 6 | Pre-delivery checks; writes the validation stamp |
| `build_excel_report.py` | 6 | Excel deliverable with native, editable charts |
| `build_pdf_report.py` | 6 | PDF deliverable with Unicode fonts |
| `monitor.py` | 7 | KPI thresholds and PSI drift on new data |
| `domain_checks.py` | 3 | Domain data-trap checks (retail: partial period, calendar, like-for-like, returns, price/volume/mix, stock-outs, promo, outlier days) |
| `build_dashboard.py` | 6 | One-file HTML dashboard of the project |
| `work_plan.py` | 6, 7 | Epic, stage, action and monitoring tasks for Jira (JSON + CSV import); records created keys |
| `sources.py` | 3, 7 | Register databases / Google Sheets / URLs; read-only queries; schema; pull log |
| `monitor_job.py` | 7 | Scheduled monitoring from a live source: history, alerts, cron lines |

## 9. Audit mode

Read the material; fill `templates/audit_checklist.md` (Covered / Partial / Missing with evidence); report the top gaps by severity, conclusion-changing first; offer to fix by running the relevant stages. In the plugin, delegate the scoring to `cap-reviewer`.

## 10. Example

`examples/retail_q3/` is a complete Full-mode project on synthetic retail data ("why did Q3 revenue drop?") with all stage documents, decision log, `report_spec.json`, `report.xlsx` and `report.pdf` in Azerbaijani. `bash examples/run_example.sh` re-runs the chain.
