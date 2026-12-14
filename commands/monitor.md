---
description: Create, run or explain a CAP monitoring job on live data (KPI thresholds, drift, alerts)
argument-hint: "[init | run <job> | status | explain <job>]"
---

Use the cap-data-analytics skill, Stage 7, for: $ARGUMENTS

Read `${CLAUDE_PLUGIN_ROOT}/skills/cap-data-analytics/reference/data_sources.md` (section "Monitoring jobs") and `reference/07_lifecycle.md`. Scripts: `python3 "${CLAUDE_PLUGIN_ROOT}/skills/cap-data-analytics/scripts/monitor_job.py"`.

- **init:** take thresholds and the owner from the project's `07_monitoring_plan.md` and `monitor_config.json`; freeze a baseline extract; create the job; run it once; give the person the schedule lines from `monitor_job.py schedule`.
- **run / status:** run it and report GREEN / AMBER / RED in one line per job.
- **explain (or any AMBER / RED / FAILED):** read `ALERT.md` and `history.csv`, check data problems first (schema change, partial period, outage), then real business change, and recommend the plan's action. Propose a `lesson` memory entry if the alert taught something new.
