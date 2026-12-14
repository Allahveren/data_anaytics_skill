#!/usr/bin/env python3
"""Live monitoring job for CAP Stage 7 (tasks 7.1-7.3): fresh data from a source, checks, history, alert.

A job is a small JSON file (default folder `.cap/monitors/`):

{
  "name": "weekly_revenue",
  "source": "shop",                         # a source registered with sources.py
  "query": "SELECT ... WHERE order_date >= date('now','-7 day')",   # or "query_file": "q.sql"; omit for sheets/urls/files
  "baseline": "analytics_q3/output/q2.csv", # frozen reference extract, or {"source": "...", "query": "..."}
  "config": "analytics_q3/monitor_config.json",   # same format monitor.py uses
  "out": ".cap/monitoring/weekly_revenue",
  "schedule": "0 8 * * 1",                  # cron text, for the person's scheduler (informational)
  "keep_snapshots": 8
}

Each run:
  1. pulls the current data through sources.py (read-only, logged in .cap/queries/);
  2. runs monitor.py against the baseline (KPIs, PSI drift, missing rates, schema);
  3. appends one row per check to history.csv and keeps the last N snapshots;
  4. writes ALERT.md when the status is AMBER or RED, and removes it when GREEN.
Exit code: 0 green, 1 amber, 2 red, 3 the job itself failed (source down, bad query).

Usage
  monitor_job.py init NAME --source S [--query "..."] --baseline B --config C
  monitor_job.py run NAME | --all
  monitor_job.py status [NAME]         last runs and trend
  monitor_job.py schedule NAME         prints cron / Windows Task Scheduler lines
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pandas as pd

from _common import write_table

LEVEL = {"GREEN": 0, "AMBER": 1, "RED": 2}


def jobs_dir() -> Path:
    return Path(os.environ.get("CAP_MONITORS_DIR", ".cap/monitors"))


def load_job(name: str) -> dict:
    p = jobs_dir() / f"{name}.json"
    if not p.exists():
        sys.exit(f"No monitoring job '{name}' ({p}). Create one with: monitor_job.py init {name} ...")
    return json.loads(p.read_text(encoding="utf-8"))


def _fetch(spec_source: str, query: str | None, query_file: str | None):
    import sources  # same folder
    sql = Path(query_file).read_text(encoding="utf-8") if query_file else query
    return sources.fetch(spec_source, sql)


def run(name: str) -> int:
    job = load_job(name)
    out = Path(job.get("out", f".cap/monitoring/{name}"))
    snaps = out / "snapshots"
    snaps.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    try:
        cur, _ = _fetch(job["source"], job.get("query"), job.get("query_file"))
    except SystemExit as e:  # sources.py exits with a readable message
        return _job_failed(out, name, f"Could not read the source: {e}")
    if cur.empty:
        return _job_failed(out, name, "The source returned no rows. The extract or the source may be broken.")
    cur_path = snaps / f"current_{stamp}.csv"
    write_table(cur, cur_path)

    base = job["baseline"]
    if isinstance(base, dict):
        try:
            bdf, _ = _fetch(base["source"], base.get("query"), base.get("query_file"))
        except SystemExit as e:
            return _job_failed(out, name, f"Could not read the baseline: {e}")
        base_path = out / "baseline.csv"
        if not base_path.exists() or base.get("refresh", False):
            write_table(bdf, base_path)
    else:
        base_path = Path(base)
    run_dir = out / "last_run"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    proc = subprocess.run([sys.executable, str(HERE / "monitor.py"), "--baseline", str(base_path), "--current",
                           str(cur_path), "--config", job["config"], "--out", str(run_dir)],
                          capture_output=True, text=True)
    if proc.returncode not in (0, 1, 2) or not (run_dir / "monitor_result.json").exists():
        return _job_failed(out, name, f"monitor.py failed: {proc.stderr.strip()[-800:]}")
    result = json.loads((run_dir / "monitor_result.json").read_text(encoding="utf-8"))
    overall = result["overall"]

    hist = out / "history.csv"
    rows = [{"run_at": dt.datetime.now().isoformat(timespec="seconds"), "job": name, "overall": overall,
             "rows_current": len(cur), **c} for c in result["checks"]] or [
        {"run_at": dt.datetime.now().isoformat(timespec="seconds"), "job": name, "overall": overall,
         "rows_current": len(cur), "check": "-", "measure": "-", "value": "-", "status": overall}]
    pd.DataFrame(rows).to_csv(hist, mode="a", header=not hist.exists(), index=False, encoding="utf-8")

    keep = int(job.get("keep_snapshots", 8))
    for old in sorted(snaps.glob("current_*.csv"))[:-keep]:
        old.unlink()

    alert = out / "ALERT.md"
    if overall in ("AMBER", "RED"):
        bad = [c for c in result["checks"] if c["status"] != "GREEN"]
        lines = [f"# {overall}: monitoring job '{name}'", "", f"Run at {dt.datetime.now():%Y-%m-%d %H:%M}.",
                 f"Current rows: {len(cur):,}. Baseline: `{base_path}`.", "", "| Check | Measure | Value | Status |",
                 "|---|---|---|---|"] + [f"| {c['check']} | {c['measure']} | {c['value']} | {c['status']} |" for c in bad]
        lines += ["", "Next step: open the analysis, check whether the change is real (data issue or business change), "
                      "and decide per the monitoring plan (07_monitoring_plan.md): investigate, recalibrate or retire."]
        alert.write_text("\n".join(lines), encoding="utf-8")
    elif alert.exists():
        alert.unlink()
    print(f"[{name}] {overall}: {len(result['checks'])} checks, {len(cur):,} current rows. "
          f"History: {hist}" + (f". ALERT: {alert}" if alert.exists() else ""))
    return LEVEL[overall]


def _job_failed(out: Path, name: str, msg: str) -> int:
    out.mkdir(parents=True, exist_ok=True)
    (out / "ALERT.md").write_text(f"# JOB FAILED: monitoring job '{name}'\n\n{dt.datetime.now():%Y-%m-%d %H:%M}: {msg}\n",
                                  encoding="utf-8")
    hist = out / "history.csv"
    pd.DataFrame([{"run_at": dt.datetime.now().isoformat(timespec="seconds"), "job": name, "overall": "FAILED",
                   "rows_current": 0, "check": "job", "measure": "-", "value": msg[:200], "status": "FAILED"}]
                 ).to_csv(hist, mode="a", header=not hist.exists(), index=False, encoding="utf-8")
    print(f"[{name}] FAILED: {msg}", file=sys.stderr)
    return 3


def status(name: str | None) -> int:
    names = [name] if name else sorted(p.stem for p in jobs_dir().glob("*.json"))
    if not names:
        print("No monitoring jobs.")
        return 0
    for n in names:
        job = load_job(n)
        hist = Path(job.get("out", f".cap/monitoring/{n}")) / "history.csv"
        if not hist.exists():
            print(f"- {n}: never run. Schedule: {job.get('schedule', 'not set')}")
            continue
        h = pd.read_csv(hist)
        runs = h.drop_duplicates("run_at")[["run_at", "overall"]].tail(10)
        trend = " ".join({"GREEN": "G", "AMBER": "A", "RED": "R"}.get(s, "F") for s in runs["overall"])
        last = runs.iloc[-1]
        print(f"- {n}: last {last['overall']} at {last['run_at']}; last {len(runs)} runs: {trend}")
        bad = h[(h.run_at == last["run_at"]) & (h.status != "GREEN")]
        for _, r in bad.iterrows():
            print(f"    {r['status']}: {r['check']} {r['measure']} {r['value']}")
    return 0


def schedule(name: str) -> int:
    job = load_job(name)
    cron = job.get("schedule", "0 8 * * 1")
    cwd = Path.cwd().resolve()
    py = sys.executable
    me = Path(__file__).resolve()
    print("Run this job on a schedule with the tool you already use (the job needs no Claude session):\n")
    print("Linux / macOS (crontab -e):")
    print(f"  {cron} cd '{cwd}' && {py} '{me}' run {name} >> .cap/monitoring/{name}/cron.log 2>&1\n")
    parts = cron.split()
    t = f"{int(parts[1]):02d}:{int(parts[0]):02d}" if len(parts) == 5 and parts[0].isdigit() and parts[1].isdigit() else "08:00"
    print("Windows (Task Scheduler, one line in cmd; change /SC to DAILY or MONTHLY to match the cron text):")
    print(f'  schtasks /Create /TN "CAP {name}" /SC WEEKLY /ST {t} /TR "cmd /c cd /d \\"{cwd}\\" && python \\"{me}\\" run {name}"\n')
    print("Inside Claude Code: ask Claude to run `/cap-analytics:monitor run " + name + "` on a schedule "
          "(a scheduled task or /loop), so Claude also explains an AMBER/RED result.")
    print("Database credentials must be available to the scheduler as the environment variable named in sources.json.")
    return 0


def init(args) -> int:
    d = jobs_dir()
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{args.name}.json"
    if p.exists() and not args.force:
        sys.exit(f"{p} exists; use --force to overwrite.")
    job = {"name": args.name, "source": args.source, "baseline": args.baseline, "config": args.config,
           "out": f".cap/monitoring/{args.name}", "schedule": args.schedule, "keep_snapshots": 8}
    if args.query:
        job["query"] = args.query
    if args.query_file:
        job["query_file"] = args.query_file
    p.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Created {p}. Try it once: monitor_job.py run {args.name}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("name")
    i.add_argument("--source", required=True)
    i.add_argument("--query")
    i.add_argument("--query-file")
    i.add_argument("--baseline", required=True, help="Frozen reference extract (CSV/XLSX)")
    i.add_argument("--config", required=True, help="monitor_config.json")
    i.add_argument("--schedule", default="0 8 * * 1", help="cron text, default Mondays 08:00")
    i.add_argument("--force", action="store_true")
    r = sub.add_parser("run")
    r.add_argument("name", nargs="?")
    r.add_argument("--all", action="store_true")
    s = sub.add_parser("status")
    s.add_argument("name", nargs="?")
    c = sub.add_parser("schedule")
    c.add_argument("name")
    args = ap.parse_args()
    if args.cmd == "init":
        return init(args)
    if args.cmd == "run":
        names = sorted(p.stem for p in jobs_dir().glob("*.json")) if args.all else [args.name]
        if not names or names == [None]:
            sys.exit("Give a job name or --all.")
        return max(run(n) for n in names)
    if args.cmd == "status":
        return status(args.name)
    return schedule(args.name)


if __name__ == "__main__":
    sys.exit(main())
