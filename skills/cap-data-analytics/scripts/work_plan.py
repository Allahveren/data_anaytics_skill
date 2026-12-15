#!/usr/bin/env python3
"""Turn a CAP project into a work plan for Jira (or any tracker): CAP tasks 6.3, 7.1, 7.4.

Reads the project folder and report_spec.json and writes:
  work_plan.json   one epic, 7 stage tasks (done / to do from the stage documents), one task per
                   finding's recommended action, one task per monitoring metric; each with a summary,
                   a description, labels, the owner text and links back to the evidence;
  work_plan.csv    the same rows in a layout Jira's CSV importer accepts (Summary, Issue Type,
                   Description, Labels, Status, Parent / Epic Link), for teams without the connector.

Nothing is sent anywhere. Creating the issues is a separate, confirmed step: in Claude, with an
Atlassian (Jira) connector, the person approves the plan and Claude creates the issues; or the person
imports work_plan.csv in Jira (System > External system import > CSV).

Usage:
  work_plan.py <project> [--spec report_spec.json] [--project-key ANL] [--prefix "Q3 revenue"]
  work_plan.py <project> --record created.json     store created issue keys (decision log + work_plan.json)
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _report_common import load_spec

STAGES = [("01_problem_statement.md", "1.1-1.6", "Business problem"), ("02_analytics_framing.md", "2.1-2.7", "Analytics framing"),
          ("03_data_report.md", "3.1-3.8", "Data"), ("04_methodology.md", "4.1-4.4", "Methodology"),
          ("05_model_report.md", "5.1-5.4", "Analysis / model"), ("06_validation_report.md", "6.1-6.4", "Validation & report"),
          ("07_monitoring_plan.md", "7.1-7.6", "Monitoring")]
NAMES = {
    "az": ["Biznes problemi", "Analitik çərçivə", "Data", "Metodologiya", "Analiz / model", "Validasiya və hesabat", "Monitorinq"],
    "ru": ["Бизнес-задача", "Аналитическая постановка", "Данные", "Методология", "Анализ / модель", "Проверка и отчёт", "Мониторинг"],
    "tr": ["İş problemi", "Analitik çerçeve", "Veri", "Metodoloji", "Analiz / model", "Doğrulama ve rapor", "İzleme"],
    "de": ["Geschäftsproblem", "Analytische Fragestellung", "Daten", "Methodik", "Analyse / Modell", "Validierung & Bericht", "Monitoring"],
}
WORDS = {
    "en": {"stage": "Stage", "action": "Action", "monitor": "Monitor", "evidence": "Evidence", "owner": "Owner",
           "confidence": "Confidence", "threshold": "Threshold", "frequency": "Frequency", "finding": "Finding",
           "doc": "Document", "folder": "Project folder"},
    "az": {"stage": "Mərhələ", "action": "Tədbir", "monitor": "Monitorinq", "evidence": "Sübut", "owner": "Məsul",
           "confidence": "Etibarlılıq", "threshold": "Hədd", "frequency": "Tezlik", "finding": "Tapıntı",
           "doc": "Sənəd", "folder": "Layihə qovluğu"},
    "ru": {"stage": "Этап", "action": "Действие", "monitor": "Мониторинг", "evidence": "Подтверждение", "owner": "Ответственный",
           "confidence": "Уверенность", "threshold": "Порог", "frequency": "Частота", "finding": "Вывод",
           "doc": "Документ", "folder": "Папка проекта"},
    "tr": {"stage": "Aşama", "action": "Aksiyon", "monitor": "İzleme", "evidence": "Kanıt", "owner": "Sorumlu",
           "confidence": "Güven", "threshold": "Eşik", "frequency": "Sıklık", "finding": "Bulgu",
           "doc": "Belge", "folder": "Proje klasörü"},
    "de": {"stage": "Phase", "action": "Maßnahme", "monitor": "Monitoring", "evidence": "Beleg", "owner": "Verantwortlich",
           "confidence": "Konfidenz", "threshold": "Schwelle", "frequency": "Häufigkeit", "finding": "Erkenntnis",
           "doc": "Dokument", "folder": "Projektordner"},
}


def build(project: Path, spec_path: Path, key: str | None, prefix: str | None) -> dict:
    spec, _, _ = load_spec(spec_path)
    lang = str(spec.get("language", "en")).lower().split("-")[0]
    W = {**WORDS["en"], **WORDS.get(lang, {})}
    names = NAMES.get(lang, [s[2] for s in STAGES])
    pre = prefix or spec.get("title", project.name)
    epic = {"ref": "E1", "type": "Epic", "summary": pre,
            "description": f"{spec.get('executive_summary', '')}\n\n{W['folder']}: {project.name}/",
            "labels": ["cap-analytics"], "status": "In Progress"}
    issues = [epic]
    for i, ((fname, tasks, _), name) in enumerate(zip(STAGES, names), 1):
        done = (project / fname).exists()
        issues.append({"ref": f"S{i}", "type": "Task", "parent": "E1",
                       "summary": f"[{pre}] {W['stage']} {i}: {name}",
                       "description": f"CAP {tasks}. {W['doc']}: {fname}" + ("" if done else ""),
                       "labels": ["cap-analytics", f"cap-stage-{i}"], "status": "Done" if done else "To Do"})
    for j, f in enumerate(spec.get("findings", []), 1):
        if not f.get("action"):
            continue
        desc = "\n".join(x for x in (
            f"{W['finding']}: {f.get('title', '')}", f.get("what", ""), "",
            f"{W['action']}: {f['action']}",
            f"{W['evidence']}: {f.get('evidence', '')}" if f.get("evidence") else "",
            f"{W['confidence']}: {f.get('confidence', '')}" if f.get("confidence") else "") if x is not None)
        issues.append({"ref": f"A{j}", "type": "Task", "parent": "E1",
                       "summary": f"[{pre}] {W['action']} {j}: {f['action'][:180]}",
                       "description": desc, "labels": ["cap-analytics", "cap-action"], "status": "To Do",
                       "owner_text": f.get("owner", "")})
    for m_i, m in enumerate(spec.get("monitoring", []), 1):
        issues.append({"ref": f"M{m_i}", "type": "Task", "parent": "E1",
                       "summary": f"[{pre}] {W['monitor']}: {m.get('metric', '')}",
                       "description": f"{W['threshold']}: {m.get('threshold', '')}\n{W['frequency']}: {m.get('frequency', '')}\n"
                                      f"{W['owner']}: {m.get('owner', '')}\nCAP 7.1. {W['doc']}: 07_monitoring_plan.md",
                       "labels": ["cap-analytics", "cap-monitoring"], "status": "To Do", "owner_text": m.get("owner", "")})
    return {"generated": dt.datetime.now().isoformat(timespec="seconds"), "project_key": key, "language": lang,
            "project_folder": project.name, "issues": issues, "created": {}}


def write_csv(plan: dict, path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Issue ID", "Parent", "Summary", "Issue Type", "Description", "Labels", "Labels", "Status"])
        for n, it in enumerate(plan["issues"], 1):
            labels = it.get("labels", []) + ["", ""]
            w.writerow([n, next((k for k, x in enumerate(plan["issues"], 1) if x["ref"] == it.get("parent")), ""),
                        it["summary"], it["type"], it["description"], labels[0], labels[1], it["status"]])


def record(project: Path, created_path: Path) -> None:
    plan_path = project / "work_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    created = json.loads(created_path.read_text(encoding="utf-8"))  # {"E1": "ANL-12", "S1": "ANL-13", ...}
    plan["created"].update(created)
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    log = project / "decision_log.md"
    line = (f"\n- {dt.date.today()} [6.3] Work plan created in the tracker: "
            + ", ".join(f"{k}→{v}" for k, v in created.items()) + "\n")
    with open(log, "a", encoding="utf-8") as f:
        f.write(line)
    print(f"Recorded {len(created)} issue keys in {plan_path} and {log}.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--spec")
    ap.add_argument("--project-key", help="Jira project key, e.g. ANL (only stored in the plan)")
    ap.add_argument("--prefix", help="Short name put in front of every summary (default: the report title)")
    ap.add_argument("--record", help="JSON {plan ref: issue key} of the issues created, to log them")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    if args.record:
        record(project, Path(args.record))
        return 0
    spec = Path(args.spec).resolve() if args.spec else project / "report_spec.json"
    if not spec.exists():
        sys.exit(f"No report spec at {spec}.")
    plan = build(project, spec, args.project_key, args.prefix)
    (project / "work_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    write_csv(plan, project / "work_plan.csv")
    counts = {}
    for it in plan["issues"]:
        k = it["ref"][0]
        counts[k] = counts.get(k, 0) + 1
    print(f"Saved work_plan.json and work_plan.csv in {project}: 1 epic, {counts.get('S', 0)} stage tasks, "
          f"{counts.get('A', 0)} action tasks, {counts.get('M', 0)} monitoring tasks. Nothing was sent to any tracker.")
    for it in plan["issues"]:
        print(f"  {it['ref']:>3} {it['type']:<5} {it['status']:<11} {it['summary'][:110]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
