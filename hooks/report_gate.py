#!/usr/bin/env python3
"""PreToolUse hook (Bash): block the Excel/PDF report builders until
validate_analysis.py has passed for the exact report_spec.json being built.

This turns CAP task 6.1 (business validation before delivery) from advice into a rule.
validate_analysis.py writes <spec dir>/.cap_validated with the spec's sha256 when it
finds no blocking issues; any later edit to the spec invalidates the stamp.
Bypass only with the person's explicit consent: prefix the command with CAP_SKIP_GATE=1.
"""
import hashlib
import json
import re
import shlex
import sys
from pathlib import Path

BUILDERS = ("build_excel_report.py", "build_pdf_report.py")


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        return 0  # not our business; never block on unreadable input
    cmd = (data.get("tool_input") or {}).get("command", "") or ""
    if not any(b in cmd for b in BUILDERS) or "CAP_SKIP_GATE=1" in cmd:
        return 0
    cwd = Path(data.get("cwd") or ".")
    blocked = []
    for segment in re.split(r"&&|\|\||;|\n", cmd):
        if not any(b in segment for b in BUILDERS):
            continue
        try:
            tokens = shlex.split(segment)
        except ValueError:
            tokens = segment.split()
        idx = next((i for i, t in enumerate(tokens) if t.endswith(BUILDERS)), None)
        spec = next((t for t in tokens[(idx or 0) + 1:] if t.endswith(".json") and not t.startswith("-")), None)
        if not spec:
            continue
        spec_path = Path(spec) if Path(spec).is_absolute() else cwd / spec
        if not spec_path.exists():
            continue  # the builder will report the missing file itself
        stamp = spec_path.parent / ".cap_validated"
        digest = hashlib.sha256(spec_path.read_bytes()).hexdigest()
        try:
            ok = json.loads(stamp.read_text(encoding="utf-8")).get("sha256") == digest
        except Exception:  # noqa: BLE001
            ok = False
        if not ok:
            blocked.append(str(spec_path))
    if blocked:
        print("CAP gate (task 6.1): run validate_analysis.py on this project and fix blocking issues "
              "before building the report. Not validated (or changed since validation): " + ", ".join(blocked) +
              ". If the person explicitly asks to skip validation, prefix the command with CAP_SKIP_GATE=1 "
              "and say so in the report's limitations.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
