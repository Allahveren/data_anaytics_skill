---
description: Build the self-contained HTML dashboard of a CAP project (progress, KPIs, findings, charts, monitoring, decision log)
argument-hint: "[project folder]"
---

Use the cap-data-analytics skill for: $ARGUMENTS

Run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/cap-data-analytics/scripts/build_dashboard.py" <project>`. If the project has no `report_spec.json` yet, finish Stage 6 first (reviewer, `validate_analysis.py`). Tell the person where `dashboard.html` is, that it opens offline in any browser and can be shared as one file, and what it shows (validated or not, stages done, monitoring status).
