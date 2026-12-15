# Live data sources (Stage 3) and monitoring jobs (Stage 7)

Read this when the data is in a database, a Google Sheet, SharePoint/OneDrive or behind a URL, or when setting up monitoring on live data.

## Which way to connect

| Situation | Use | Why |
|---|---|---|
| SQLite file, or any database reachable from the person's machine | `scripts/sources.py` | Works everywhere Python runs, read-only guard, every query logged, same path for scheduled monitoring |
| A database MCP connector is already connected in this session (e.g. a Postgres, BigQuery, Snowflake or Supabase connector, or Google's MCP Toolbox for Databases) | The connector's query tool | No credentials to set up. Apply the same rules below by hand and save the SQL you ran into `<project>/queries/` |
| Google Sheet shared "Anyone with the link: Viewer" | `sources.py add NAME --kind sheet --url <sheet url>` | Pulled as CSV through the export link |
| Private Google Sheet / Drive file, SharePoint, OneDrive | The Google Drive or Microsoft 365 connector in Claude, then save the file into the project | `sources.py` does not sign in to these services |
| CSV / Excel / Parquet behind a plain URL | `sources.py add NAME --kind url --url <url>` | |
| A file that is replaced by a new export every week | `sources.py add NAME --kind file --path <file>` | Lets a monitoring job pick up the new export |

## Rules (all connection types)

1. **Read-only.** Ask for a database user with read-only grants. `sources.py` also refuses anything that is not a single `SELECT`/`WITH` statement and opens the session read-only where the database supports it (SQLite, PostgreSQL, MySQL/MariaDB). Never try to work around the guard; if a write seems necessary (a temp table), aggregate in a CTE instead.
2. **No credentials in the chat, in files or in memory.** A database source stores only the *name* of an environment variable (`--url-env CAP_DB_URL`). Tell the person how to set it themselves, for example:
   - macOS/Linux: `export CAP_DB_URL='postgresql+psycopg://reader:PASSWORD@host:5432/sales'` (in `~/.zshrc` / `~/.bashrc` for permanence)
   - Windows PowerShell: `setx CAP_DB_URL "postgresql+psycopg://reader:PASSWORD@host:5432/sales"`
   If they paste a password into the chat, do not repeat it; tell them to rotate it.
3. **Look before you pull.** `sources.py schema NAME` (tables, columns, row counts). Check memory for known traps of this source (`memory.py search <source>`).
4. **Aggregate in the database.** Pull the grain the analysis needs (daily by store, not every receipt). The default limit is 1,000,000 rows; a truncated result prints a warning, never ignore it.
5. **Write the SQL as a file** in `<project>/queries/NN_name.sql`, run it with `--sql-file`, and cite it in the stage document. The pull log in `.cap/queries/` (SQL text, row count, result hash) is the evidence trail for validation (task 6.1).
6. **Same filters as the metric definition.** Test orders, cancelled orders, time zone, currency: put the agreed exclusions from `metric_definitions.md` into the WHERE clause and say so.
7. **Personal data.** Select only the columns the question needs. Do not pull names, phone numbers or e-mails unless the analysis requires them (`reference/ethics.md`).

## Drivers (only for databases other than SQLite)

`pip install sqlalchemy` plus one driver:

| Database | Driver | URL form |
|---|---|---|
| PostgreSQL / Redshift | `psycopg[binary]` | `postgresql+psycopg://user:pw@host:5432/db` |
| MySQL / MariaDB | `pymysql` | `mysql+pymysql://user:pw@host:3306/db` |
| SQL Server | `pyodbc` (+ ODBC driver) | `mssql+pyodbc://user:pw@dsn` |
| Snowflake | `snowflake-sqlalchemy` | `snowflake://user:pw@account/db/schema?warehouse=wh` |
| BigQuery | `sqlalchemy-bigquery` | `bigquery://project/dataset` (uses the person's gcloud login) |
| Oracle | `oracledb` | `oracle+oracledb://user:pw@host:1521/?service_name=svc` |

Install the driver only after the person agrees (`setup_check.py` lists what is missing).

## Monitoring jobs (Stage 7)

A monitoring job turns `07_monitoring_plan.md` into something that runs:

```bash
# freeze the reference extract once, at deployment
python scripts/sources.py query sales --sql-file analytics_q3/queries/01_daily.sql --out analytics_q3/output/baseline.csv
# create the job: the current window is a query with a relative date
python scripts/monitor_job.py init weekly_sales --source sales \
    --query "SELECT * FROM daily_sales WHERE day >= CURRENT_DATE - 7" \
    --baseline analytics_q3/output/baseline.csv --config analytics_q3/monitor_config.json --schedule "0 8 * * 1"
python scripts/monitor_job.py run weekly_sales      # try once: GREEN / AMBER / RED
python scripts/monitor_job.py schedule weekly_sales # cron and Task Scheduler lines to give the person
python scripts/monitor_job.py status                # trend of the last runs
```

- Exit codes: 0 green, 1 amber, 2 red, 3 the job failed (source down, empty result). Schedulers and CI can act on them.
- `ALERT.md` in the job's output folder appears on AMBER/RED/FAILED and disappears when the status returns to GREEN.
- The job needs no Claude session. If the person wants Claude to explain each alert, they can schedule `/cap-analytics:monitor run <name>` in Claude Code instead.
- When explaining an alert: check data issues first (schema change, partial period, a source outage), then real business change, then act per the plan (investigate, recalibrate, retire). Propose a `lesson` memory entry if the alert revealed a new trap.
- Which project files to keep out of version control: `.cap/monitoring/*/snapshots/` and `output/` hold data extracts.
