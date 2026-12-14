#!/usr/bin/env python3
"""Pre-delivery checks on a project folder (CAP tasks 6.1-6.2, 7.6).

Checks:
  - stage documents exist and have no unfilled <placeholders>
  - approvals are ticked and the decision log has entries
  - report_spec.json (if present): every finding has what/why/action/evidence/confidence
  - numbers quoted in findings can be traced to an output file (csv/json/md produced by scripts)

Exit code: 0 pass, 1 warnings, 2 blocking issues.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

STAGES = {
    "01_problem_statement.md": "Stage 1 (domain I)",
    "02_analytics_framing.md": "Stage 2 (domain II)",
    "metric_definitions.md": "Stage 2 metric definitions (2.4)",
    "03_data_report.md": "Stage 3 (domain III)",
    "04_methodology.md": "Stage 4 (domain IV)",
    "05_model_report.md": "Stage 5 (domain V)",
    "decision_log.md": "Decision log (7.6)",
}
NUM_RE = re.compile(r"(?<![\w.])[-+]?\d[\d\s,.]*\d%?|(?<![\w.])\d%?")
PLACEHOLDER_RE = re.compile(r"<[^<>\n]{2,60}>")
CONF = {"high", "medium", "low", "yüksək", "orta", "aşağı"}


def norm_numbers(text: str) -> set[float]:
    vals = set()
    for m in NUM_RE.findall(text):
        t = m.replace(" ", "").replace(" ", "").rstrip("%")
        if t.count(",") and t.count("."):
            t = t.replace(",", "") if t.rfind(".") > t.rfind(",") else t.replace(".", "").replace(",", ".")
        elif t.count(",") == 1 and len(t.split(",")[1]) != 3:
            t = t.replace(",", ".")
        else:
            t = t.replace(",", "")
        try:
            vals.add(float(t))
        except ValueError:
            pass
    return vals


def traceable(x: float, pool: set[float]) -> bool:
    if abs(x) < 10 and float(x).is_integer():
        return True  # small integers (counts like "3 stores") are not worth tracing
    for p in pool:
        for cand in (p, p * 100, p / 1000, p / 1e6):
            if cand == 0:
                continue
            if abs(cand - x) <= max(0.006 * abs(cand), 0.051):
                return True
    return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", help="Project folder")
    ap.add_argument("--spec", help="report_spec.json (default: <project>/report_spec.json)")
    ap.add_argument("--quick", action="store_true", help="Quick mode: skip stage-document checks")
    args = ap.parse_args()
    proj = Path(args.project)
    blocking, warn, ok = [], [], []

    if not args.quick:
        for f, label in STAGES.items():
            p = proj / f
            if not p.exists():
                warn.append(f"Missing {f} ({label})")
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            ph = PLACEHOLDER_RE.findall(txt)
            if ph:
                warn.append(f"{f}: {len(ph)} unfilled placeholders, e.g. {ph[0]}")
            if "- [ ]" in txt and ("Approval" in txt or "Agreed" in txt or "agreed" in txt):
                warn.append(f"{f}: approval box not ticked")
            if f == "decision_log.md" and txt.count("\n|") < 4:
                warn.append("decision_log.md has fewer than 2 entries")
            if p.exists() and not ph:
                ok.append(f"{f} present")

    spec_path = Path(args.spec) if args.spec else proj / "report_spec.json"
    if spec_path.exists():
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        findings = spec.get("findings", [])
        if not findings:
            blocking.append("report_spec.json has no findings")
        if len(findings) > 5:
            warn.append(f"{len(findings)} findings; executive summaries work best with at most 5")
        pool: set[float] = set()
        for ext in ("*.csv", "*.json", "*.md", "*.txt", "*.sql"):
            for f in proj.rglob(ext):
                if f.resolve() == spec_path.resolve() or f.stat().st_size > 20_000_000:
                    continue
                pool |= norm_numbers(f.read_text(encoding="utf-8", errors="ignore"))
        for tbl in spec.get("tables", []):
            for row in tbl.get("data", []) or []:
                pool |= norm_numbers(" ".join(map(str, row)))
        for k in spec.get("kpis", []):
            pool |= norm_numbers(f"{k.get('value', '')} {k.get('baseline', '')}")
        for i, fnd in enumerate(findings, 1):
            for field in ("title", "what", "why", "action", "evidence", "confidence"):
                if not str(fnd.get(field, "")).strip():
                    blocking.append(f"Finding {i}: missing '{field}'")
            conf = str(fnd.get("confidence", "")).split()[0].strip(".,:").lower() if fnd.get("confidence") else ""
            if conf and conf not in CONF:
                warn.append(f"Finding {i}: confidence should start with High/Medium/Low (got '{fnd.get('confidence')}')")
            nums = norm_numbers(" ".join(str(fnd.get(k, "")) for k in ("title", "what", "why")))
            untraced = [n for n in nums if not traceable(n, pool)]
            if untraced:
                warn.append(f"Finding {i}: numbers not found in any output file: {sorted(untraced)[:6]} - verify or cite the source")
        if not spec.get("limitations"):
            warn.append("report_spec.json: no limitations listed")
        if not spec.get("assumptions"):
            warn.append("report_spec.json: no assumptions listed")
        ok.append(f"report_spec.json checked ({len(findings)} findings)")
    else:
        warn.append("No report_spec.json found (needed for the Excel/PDF deliverable)")

    print("# Validation result\n")
    for title, items in (("Blocking", blocking), ("Warnings", warn), ("OK", ok)):
        print(f"## {title} ({len(items)})")
        for it in items:
            print(f"- {it}")
        print()
    print("Also answer the manual checklist in reference/06_deployment.md.")
    stamp = spec_path.parent / ".cap_validated"
    if spec_path.exists() and not blocking:
        digest = hashlib.sha256(spec_path.read_bytes()).hexdigest()
        stamp.write_text(json.dumps({"spec": spec_path.name, "sha256": digest, "warnings": len(warn)}), encoding="utf-8")
        print(f"Validation stamp written ({stamp.name}); the report builders may run for this exact spec.")
    elif stamp.exists():
        stamp.unlink()
    return 2 if blocking else (1 if warn else 0)


if __name__ == "__main__":
    sys.exit(main())
