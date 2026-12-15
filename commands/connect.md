---
description: Connect a live data source (database, Google Sheet, URL or recurring export) for CAP analyses, read-only
argument-hint: "[what the source is: e.g. 'our Postgres sales database' or a Google Sheets link]"
---

Use the cap-data-analytics skill to connect this data source: $ARGUMENTS

Follow `${CLAUDE_PLUGIN_ROOT}/skills/cap-data-analytics/reference/data_sources.md`:
1. Pick the connection type. If a matching database or Drive connector is already connected in this session, say so and offer it.
2. For a database: ask for nothing secret. Tell the person the exact command to set the environment variable for a read-only user, then register the source with `python3 "${CLAUDE_PLUGIN_ROOT}/skills/cap-data-analytics/scripts/sources.py" add <name> --kind sql --url-env <VAR>`.
3. Run `sources.py test <name>` and `sources.py schema <name>`; summarize the tables in the person's language.
4. Propose a `source` memory entry (name, grain, keys, refresh time, known traps) and write it only with approval.
