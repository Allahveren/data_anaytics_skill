#!/usr/bin/env python3
"""Live data sources for CAP Stage 3 and Stage 7: databases, Google Sheets, URLs.

Sources are registered in `.cap/sources.json` (or $CAP_SOURCES_FILE). The file never
holds secrets: a database source names an ENVIRONMENT VARIABLE that holds its
connection URL, so the registry can be shared or committed safely.

Every query is READ-ONLY, enforced twice:
  1. a statement guard: one statement, must start with SELECT or WITH, no
     data-changing keywords (INSERT, UPDATE, DELETE, DROP, ... , SELECT INTO);
  2. a read-only session where the database supports it (SQLite mode=ro,
     PostgreSQL default_transaction_read_only, MySQL READ ONLY transaction).
Use a database user with read-only grants as well: the guard is a second line.

Every pull is logged to `.cap/queries/` (SQL text, source, rows, sha256 of the
result) so the numbers in a report can be traced back to an exact query (CAP 3.x).

Subcommands
  add NAME --kind sqlite --path shop.db
  add NAME --kind sql --url-env CAP_DB_URL            (postgresql://, mysql+pymysql://, mssql+pyodbc://, ...)
  add NAME --kind sheet --url "https://docs.google.com/spreadsheets/d/<id>/edit#gid=0"
  add NAME --kind url --url https://example.com/data.csv
  add NAME --kind file --path data/export.xlsx
  list
  test NAME
  schema NAME [--table T]                   tables and columns (databases)
  query NAME --sql "SELECT ..." | --sql-file q.sql  --out data.csv [--limit 1000000]
  pull NAME --out data.csv                  sheets, URLs and files
  check-sql "SELECT ..."                    run only the read-only guard
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd

from _common import read_table, write_table

# Keywords that change data, schema, permissions or session state. Kept narrow on purpose so ordinary
# column names (comment, status, load_date ...) and functions such as REPLACE() still work.
FORBIDDEN = ("INSERT", "UPDATE", "DELETE", "MERGE", "UPSERT", "DROP", "ALTER", "CREATE", "TRUNCATE", "GRANT",
             "REVOKE", "COPY", "CALL", "EXEC", "EXECUTE", "ATTACH", "DETACH", "PRAGMA", "VACUUM")
DEFAULT_LIMIT = 1_000_000


# ---------------------------------------------------------------- registry
def registry_path() -> Path:
    return Path(os.environ.get("CAP_SOURCES_FILE", ".cap/sources.json"))


def load_registry() -> dict:
    p = registry_path()
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"sources": {}}


def save_registry(reg: dict) -> None:
    p = registry_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")


def get_source(name: str) -> dict:
    src = load_registry()["sources"].get(name)
    if not src:
        sys.exit(f"Unknown source '{name}'. Registered: {', '.join(load_registry()['sources']) or 'none'}. "
                 f"Add one with: sources.py add {name} --kind ...")
    return src


# ---------------------------------------------------------------- read-only guard
def _strip_sql(sql: str) -> str:
    """Remove comments and string/identifier literals so keywords inside them don't count."""
    s = re.sub(r"--[^\n]*", " ", sql)
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    s = re.sub(r"'(?:[^']|'')*'", "''", s)
    s = re.sub(r'"(?:[^"]|"")*"', '""', s)
    s = re.sub(r"`[^`]*`", "``", s)
    s = re.sub(r"\[[^\]]*\]", "[]", s)
    s = re.sub(r"\$(\w*)\$.*?\$\1\$", "''", s, flags=re.S)  # PostgreSQL dollar quoting
    return s


def check_sql(sql: str) -> list[str]:
    """Return reasons the statement is not allowed; empty list means it passes."""
    problems = []
    s = _strip_sql(sql).strip().rstrip(";").strip()
    if not s:
        return ["Empty statement."]
    if ";" in s:
        problems.append("Only one statement is allowed (found ';' inside the query).")
    first = re.match(r"\(*\s*(\w+)", s)
    if not first or first.group(1).upper() not in ("SELECT", "WITH"):
        problems.append("The query must start with SELECT or WITH.")
    words = {w.upper() for w in re.findall(r"[A-Za-z_]+", s)}
    bad = sorted(words & set(FORBIDDEN))
    if bad:
        problems.append(f"Data-changing or session keywords are not allowed: {', '.join(bad)}.")
    if re.search(r"\bSELECT\b[^;]*\bINTO\b\s+(?!@)", s, flags=re.I | re.S) and not re.search(r"\bINTO\s+OUTFILE\b", s, re.I):
        problems.append("SELECT ... INTO creates a table; not allowed.")
    if re.search(r"\bREPLACE\s+INTO\b", s, re.I):
        problems.append("REPLACE INTO writes data; not allowed.")
    if re.search(r"\bINTO\s+(OUTFILE|DUMPFILE)\b", s, re.I):
        problems.append("Writing to files is not allowed.")
    if re.search(r"\bFOR\s+UPDATE\b|\bFOR\s+SHARE\b", s, re.I):
        problems.append("Row locks (FOR UPDATE/SHARE) are not allowed.")
    return problems


# ---------------------------------------------------------------- connections
def _connect_sqlite(path: str):
    p = Path(path).resolve()
    if not p.exists():
        sys.exit(f"SQLite file not found: {p}")
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    con.execute("PRAGMA query_only = ON")
    return con


def _engine(src: dict):
    env = src.get("url_env")
    url = os.environ.get(env or "")
    if not url:
        sys.exit(f"Environment variable {env} is not set. Set it to the connection URL of a READ-ONLY database "
                 f"user, e.g. export {env}='postgresql+psycopg://reader:***@host:5432/db'. "
                 f"Never paste the password into the chat or into sources.json.")
    try:
        import sqlalchemy as sa
    except ImportError:
        sys.exit("Missing package 'sqlalchemy' (plus the driver for your database, e.g. psycopg, pymysql, pyodbc). "
                 "Install: pip install sqlalchemy psycopg[binary]")
    dialect = url.split(":", 1)[0].split("+", 1)[0].lower()
    kwargs = {}
    if dialect in ("postgresql", "postgres", "redshift"):
        kwargs["connect_args"] = {"options": "-c default_transaction_read_only=on"}
    eng = sa.create_engine(url, **kwargs)
    if dialect in ("mysql", "mariadb"):
        @sa.event.listens_for(eng, "connect")
        def _ro(dbapi_con, _rec):  # noqa: ANN001
            cur = dbapi_con.cursor()
            cur.execute("SET SESSION TRANSACTION READ ONLY")
            cur.close()
    return eng


def run_query(src: dict, sql: str, limit: int) -> pd.DataFrame:
    problems = check_sql(sql)
    if problems:
        sys.exit("Query refused (read-only guard):\n- " + "\n- ".join(problems))
    if src["kind"] == "sqlite":
        con = _connect_sqlite(src["path"])
        try:
            cur = con.execute(sql)
            cols = [c[0] for c in cur.description]
            rows = cur.fetchmany(limit + 1)
        finally:
            con.close()
        df = pd.DataFrame(rows, columns=cols)
    elif src["kind"] == "sql":
        import sqlalchemy as sa
        eng = _engine(src)
        with eng.connect() as con:
            res = con.execution_options(stream_results=True).execute(sa.text(sql))
            cols = list(res.keys())
            df = pd.DataFrame(res.fetchmany(limit + 1), columns=cols)
    else:
        sys.exit(f"Source kind '{src['kind']}' does not take SQL; use 'pull'.")
    if len(df) > limit:
        print(f"WARNING: result truncated to {limit:,} rows (--limit). Aggregate in SQL or raise the limit.",
              file=sys.stderr)
        df = df.iloc[:limit]
    return df


def schema(src: dict, table: str | None) -> pd.DataFrame:
    if src["kind"] == "sqlite":
        con = _connect_sqlite(src["path"])
        try:
            tables = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY name")]
            out = []
            for t in tables if not table else [table]:
                n = con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
                for _cid, col, typ, *_ in con.execute(f'PRAGMA table_info("{t}")'):
                    out.append({"table": t, "column": col, "type": typ, "rows": n})
        finally:
            con.close()
        return pd.DataFrame(out)
    if src["kind"] == "sql":
        import sqlalchemy as sa
        insp = sa.inspect(_engine(src))
        out = []
        for sch in [src.get("schema")]:
            for t in ([table] if table else insp.get_table_names(schema=sch) + insp.get_view_names(schema=sch)):
                for c in insp.get_columns(t, schema=sch):
                    out.append({"table": t, "column": c["name"], "type": str(c["type"])})
        return pd.DataFrame(out)
    sys.exit("schema works for database sources only; use 'pull' and profile_data.py for files and sheets.")


# ---------------------------------------------------------------- sheets, urls, files
def sheet_csv_url(url: str) -> str:
    m = re.search(r"/spreadsheets/d/([A-Za-z0-9_-]+)", url)
    if not m:
        sys.exit("Not a Google Sheets URL (expected .../spreadsheets/d/<id>/...).")
    gid = re.search(r"[#&?]gid=(\d+)", url)
    return f"https://docs.google.com/spreadsheets/d/{m.group(1)}/export?format=csv" + (f"&gid={gid.group(1)}" if gid else "")


def _http_get(url: str) -> bytes:
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "cap-analytics/0.3"})
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 - user-registered URL
        ctype = r.headers.get("Content-Type", "")
        data = r.read()
    if "text/html" in ctype and b"<html" in data[:2000].lower():
        raise PermissionError("The URL returned a web page, not data (sign-in or sharing needed).")
    return data


def pull(src: dict) -> pd.DataFrame:
    kind = src["kind"]
    if kind == "file":
        return read_table(src["path"], sheet=src.get("sheet"))
    if kind in ("sheet", "url"):
        url = sheet_csv_url(src["url"]) if kind == "sheet" else src["url"]
        try:
            data = _http_get(url)
        except Exception as e:  # noqa: BLE001
            hint = ("Share the sheet as 'Anyone with the link: Viewer', or read it through the Google Drive "
                    "connector in Claude and save it as a file, or export it to CSV/XLSX.") if kind == "sheet" else ""
            sys.exit(f"Could not download {kind} '{src['url']}': {e}. {hint}")
        low = url.lower().split("?")[0]
        if low.endswith((".xlsx", ".xls")):
            return pd.read_excel(io.BytesIO(data), sheet_name=src.get("sheet") or 0)
        if low.endswith(".parquet"):
            return pd.read_parquet(io.BytesIO(data))
        if low.endswith(".json"):
            return pd.read_json(io.BytesIO(data))
        return pd.read_csv(io.BytesIO(data), sep=None, engine="python", encoding="utf-8-sig")
    sys.exit(f"Source kind '{kind}' is a database; use 'query'.")


# ---------------------------------------------------------------- query log
def log_pull(name: str, src: dict, text: str, df: pd.DataFrame, out: str) -> Path:
    qdir = Path(os.environ.get("CAP_QUERY_LOG_DIR", ".cap/queries"))
    qdir.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    digest = hashlib.sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()[:16]
    qhash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
    entry = qdir / f"{now}_{name}_{qhash}.sql"
    n = 2
    while entry.exists():  # same query twice in one second
        entry = qdir / f"{now}_{name}_{qhash}_{n}.sql"
        n += 1
    entry.write_text(f"-- source: {name} ({src['kind']})\n-- pulled: {dt.datetime.now().isoformat(timespec='seconds')}\n"
                     f"-- rows: {len(df)}  columns: {len(df.columns)}\n-- result sha256/16: {digest}\n"
                     f"-- saved to: {out}\n{text.strip()}\n", encoding="utf-8")
    log = qdir / "query_log.csv"
    new = not log.exists()
    with open(log, "a", encoding="utf-8") as f:
        if new:
            f.write("timestamp,source,kind,rows,columns,result_hash,output,sql_file\n")
        f.write(f"{dt.datetime.now().isoformat(timespec='seconds')},{name},{src['kind']},{len(df)},{len(df.columns)},"
                f"{digest},{out},{entry.name}\n")
    return entry


def fetch(name: str, sql: str | None = None, limit: int = DEFAULT_LIMIT) -> tuple[pd.DataFrame, str]:
    """Used by monitor_job.py: returns the data and the text to log."""
    src = get_source(name)
    if src["kind"] in ("sqlite", "sql"):
        sql = sql or src.get("default_query")
        if not sql:
            sys.exit(f"Source '{name}' is a database: give a query.")
        return run_query(src, sql, limit), sql
    return pull(src), f"-- pull {src.get('url') or src.get('path')}"


# ---------------------------------------------------------------- CLI
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("name")
    a.add_argument("--kind", required=True, choices=["sqlite", "sql", "sheet", "url", "file"])
    a.add_argument("--path")
    a.add_argument("--url")
    a.add_argument("--url-env", help="Name of the environment variable holding the connection URL")
    a.add_argument("--schema", help="Database schema to list (sql sources)")
    a.add_argument("--sheet", help="Excel sheet name (file/url sources)")
    a.add_argument("--note", default="", help="What this source is, owner, refresh time")
    sub.add_parser("list")
    t = sub.add_parser("test")
    t.add_argument("name")
    s = sub.add_parser("schema")
    s.add_argument("name")
    s.add_argument("--table")
    q = sub.add_parser("query")
    q.add_argument("name")
    g = q.add_mutually_exclusive_group(required=True)
    g.add_argument("--sql")
    g.add_argument("--sql-file")
    q.add_argument("--out", required=True)
    q.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    p = sub.add_parser("pull")
    p.add_argument("name")
    p.add_argument("--out", required=True)
    c = sub.add_parser("check-sql")
    c.add_argument("sql")
    args = ap.parse_args()

    if args.cmd == "add":
        if args.kind == "sql" and not args.url_env:
            sys.exit("--url-env is required for sql sources (the URL itself must stay in the environment).")
        if args.kind == "sql" and args.url_env and "://" in args.url_env:
            sys.exit("--url-env takes the NAME of an environment variable, not the URL itself.")
        if args.kind in ("sqlite", "file") and not args.path:
            sys.exit("--path is required.")
        if args.kind in ("sheet", "url") and not args.url:
            sys.exit("--url is required.")
        if args.url and re.search(r"://[^/\s:@]+:[^/\s@]+@", args.url):
            sys.exit("The URL contains a password. Keep credentials in an environment variable instead.")
        reg = load_registry()
        entry = {k: v for k, v in {"kind": args.kind, "path": args.path, "url": args.url, "url_env": args.url_env,
                                   "schema": args.schema, "sheet": args.sheet, "note": args.note}.items() if v}
        reg["sources"][args.name] = entry
        save_registry(reg)
        print(f"Registered source '{args.name}' in {registry_path()}: {entry}")
        return 0
    if args.cmd == "list":
        reg = load_registry()["sources"]
        if not reg:
            print("No sources registered.")
        for n, s_ in reg.items():
            where = s_.get("path") or s_.get("url") or f"${s_.get('url_env')}"
            print(f"- {n} [{s_['kind']}] {where}  {s_.get('note', '')}")
        return 0
    if args.cmd == "check-sql":
        problems = check_sql(args.sql)
        print("OK: read-only" if not problems else "REFUSED:\n- " + "\n- ".join(problems))
        return 1 if problems else 0
    src = get_source(args.name)
    if args.cmd == "test":
        if src["kind"] in ("sqlite", "sql"):
            df = run_query(src, "SELECT 1 AS ok", 1)
            print(f"OK: connected to '{args.name}' read-only ({src['kind']}).")
        else:
            df = pull(src)
            print(f"OK: '{args.name}' readable: {len(df):,} rows x {len(df.columns)} columns.")
        return 0
    if args.cmd == "schema":
        df = schema(src, args.table)
        print(df.to_string(index=False) if not df.empty else "No tables found.")
        return 0
    if args.cmd == "query":
        sql = args.sql if args.sql else Path(args.sql_file).read_text(encoding="utf-8")
        df = run_query(src, sql, args.limit)
        write_table(df, args.out)
        entry = log_pull(args.name, src, sql, df, args.out)
        print(f"Saved {len(df):,} rows x {len(df.columns)} columns to {args.out}. Query logged: {entry}")
        return 0
    if args.cmd == "pull":
        df = pull(src)
        write_table(df, args.out)
        entry = log_pull(args.name, src, f"-- pull {src.get('url') or src.get('path')}", df, args.out)
        print(f"Saved {len(df):,} rows x {len(df.columns)} columns to {args.out}. Pull logged: {entry}")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
