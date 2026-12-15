---
description: Turn a finished CAP analysis into a work plan (epic, stage tasks, actions, monitoring) for Jira, Confluence or CSV import
argument-hint: "[project folder] [Jira project key]"
---

Use the cap-data-analytics skill for: $ARGUMENTS

Read `${CLAUDE_PLUGIN_ROOT}/skills/cap-data-analytics/reference/work_tracking.md`. Run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/cap-data-analytics/scripts/work_plan.py" <project> --project-key <KEY>` and show the plan in the person's language. Create nothing in Jira or Confluence until the person confirms the project, the issue types and the owners. If an Atlassian connector is available, create the issues after confirmation and record the keys with `--record`; otherwise hand over `work_plan.csv` with the import steps.
