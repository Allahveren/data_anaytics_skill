#!/usr/bin/env python3
"""File-based memory for cap-data-analytics: what the skill has learned about this
organization, its data and the person's preferences.

This is not model training. It is a small set of markdown files the skill reads at the
start of a project and appends to (after the person approves) at the end.

Scopes:
  project (default)  ./.cap/memory/              knowledge about this team's data and metrics
  user               ~/.cap-analytics/memory/    personal preferences across all projects
  CAP_MEMORY_DIR env var overrides the project location.

  python memory.py init                       # create the files if missing
  python memory.py show [--max-lines 60]      # print memory to read at project start
  python memory.py add lesson "Sales export double-counts returns; filter type='R'" --task 3.5 --project q3_sales
  python memory.py search "returns"
Types: metric, source, lesson, preference, analysis
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import sys
from pathlib import Path

FILES = {
    "lesson": "lessons_learned.md",
    "metric": "metrics_glossary.md",
    "source": "data_sources.md",
    "preference": "preferences.md",
    "analysis": "analysis_index.md",
}
ORDER = ["lesson", "preference", "metric", "source", "analysis"]
TEMPLATES = Path(__file__).resolve().parent.parent / "templates" / "memory"
SECRET_RE = re.compile(r"(password|passwd|secret|token|api[_-]?key)\s*[:=]\s*\S+", re.I)


def mem_dir(scope: str) -> Path:
    if scope == "user":
        return Path.home() / ".cap-analytics" / "memory"
    return Path(os.environ.get("CAP_MEMORY_DIR", ".cap/memory"))


def init(d: Path) -> list[str]:
    d.mkdir(parents=True, exist_ok=True)
    created = []
    for name in FILES.values():
        if not (d / name).exists():
            src = TEMPLATES / name
            if src.exists():
                shutil.copy(src, d / name)
            else:
                (d / name).write_text(f"# {name}\n", encoding="utf-8")
            created.append(name)
    return created


def entries(p: Path) -> list[str]:
    if not p.exists():
        return []
    return [line for line in p.read_text(encoding="utf-8").splitlines() if line.startswith("- [")]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scope", choices=["project", "user"], default="project")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    s = sub.add_parser("show")
    s.add_argument("--max-lines", type=int, default=60, help="Most recent entries per file")
    a = sub.add_parser("add")
    a.add_argument("type", choices=list(FILES))
    a.add_argument("text")
    a.add_argument("--task", default="", help="CAP task id, e.g. 3.5")
    a.add_argument("--project", default="")
    q = sub.add_parser("search")
    q.add_argument("term")
    args = ap.parse_args()

    scopes = ["user", "project"] if args.cmd in ("show", "search") and args.scope == "project" else [args.scope]

    if args.cmd == "init":
        d = mem_dir(args.scope)
        made = init(d)
        print(f"Memory at {d.resolve()}" + (f" (created {', '.join(made)})" if made else " (already present)"))
        return 0

    if args.cmd == "add":
        if SECRET_RE.search(args.text):
            print("Refused: the entry looks like it contains a credential. Never store secrets in memory.", file=sys.stderr)
            return 2
        d = mem_dir(args.scope)
        init(d)
        p = d / FILES[args.type]
        tag = ", ".join(x for x in (args.task, args.project) if x)
        line = f"- [{dt.date.today().isoformat()}]" + (f" ({tag})" if tag else "") + f" {args.text.strip()}"
        existing = {re.sub(r"^- \[[^\]]+\]( \([^)]*\))? ", "", e).strip().lower() for e in entries(p)}
        if args.text.strip().lower() in existing:
            print(f"Already in {p}: not added again")
            return 0
        with open(p, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        print(f"Added to {p}: {line}")
        return 0

    found_any = False
    for sc in scopes:
        d = mem_dir(sc)
        if not d.exists():
            continue
        for t in ORDER:
            es = entries(d / FILES[t])
            if args.cmd == "search":
                es = [e for e in es if args.term.lower() in e.lower()]
            if not es:
                continue
            found_any = True
            print(f"## {sc}: {FILES[t]} ({len(es)} entries)")
            for e in es[-getattr(args, "max_lines", 10**6):]:
                print(e)
            print()
    if not found_any:
        print("No memory yet." if args.cmd == "show" else "No matches.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
