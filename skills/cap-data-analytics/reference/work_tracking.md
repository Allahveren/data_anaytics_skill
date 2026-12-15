# Work tracking: Jira and Confluence (Stage 6–7, optional)

Use this only when the person's team tracks work in Jira or keeps reports in Confluence, and they ask for it. A single analyst does not need it.

## What goes into the tracker

`scripts/work_plan.py <project>` builds the plan from the project (nothing is sent anywhere):

| Item | From | Why (CAP) |
|---|---|---|
| 1 epic | report title, executive summary | one place for the whole analysis |
| 7 stage tasks, Done / To Do | which stage documents exist | progress visible to the sponsor (1.6, 6.3) |
| 1 task per recommended action | `findings[].action`, with the finding, evidence and confidence | recommendations get an owner and a date instead of dying in a PDF (6.3, 7.4) |
| 1 task per monitored metric | `monitoring[]` | the monitoring plan has an owner (7.1) |

It writes `work_plan.json` and `work_plan.csv` (Jira CSV import layout).

## Creating the issues

Creating issues is visible to other people and is not undone easily, so:

1. Show the plan (the script prints it) and ask: which Jira project (key), which issue types exist there (Epic / Task / Sub-task names differ between sites), who owns each action.
2. Only after the person says yes:
   - **With an Atlassian / Jira connector in Claude:** create the epic first, then each task under it with the connector's create-issue tool, using the plan's summary, description and labels. Do not set fields the person did not confirm. Collect the keys as `{"E1": "ANL-12", "S1": "ANL-13", ...}`, save them to a file and run `work_plan.py <project> --record <file>`: the keys go into `work_plan.json` and `decision_log.md` [6.3].
   - **Without a connector:** give the person `work_plan.csv` and the path in Jira: *System → External system import → CSV* (or *Import issues from CSV* in the project). Map `Parent` to the parent issue ID.
3. Never create the issues twice: if `work_plan.json` already has `created` keys, update those issues (status, comments) instead of creating new ones.

## Keeping it in sync

- When a stage document is finished later, move its task to Done (connector) or tell the person which issues to move.
- When a monitoring job goes AMBER/RED, offer to add a comment with the `ALERT.md` content to the monitoring task of that metric.
- At the business-case check-point (7.4), read the action tasks' status to report what was actually done.

## Confluence

If the person wants the report in Confluence: create one page with the executive summary, the KPI table, the findings (what / why / action / evidence / confidence), assumptions and limitations, and attach or link `report.pdf`, `report.xlsx` and `dashboard.html`. Use the connector's page-create tool after the person confirms the space and the parent page. Never paste raw data or personal data into the page.
