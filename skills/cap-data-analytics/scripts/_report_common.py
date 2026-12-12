"""Shared spec loading and labels for the Excel and PDF report builders."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from _common import load_json, read_table

LABELS = {
    "az": {
        "summary": "Xülasə", "executive_summary": "İcra xülasəsi", "findings": "Əsas tapıntılar",
        "what": "Nə baş verib", "why": "Niyə vacibdir", "action": "Nə etməli", "evidence": "Sübut",
        "confidence": "Etibarlılıq", "kpis": "Əsas göstəricilər", "kpi": "Göstərici", "value": "Dəyər",
        "baseline": "Baza", "change": "Dəyişiklik", "change_pct": "Dəyişiklik %", "unit": "Vahid",
        "status": "Status", "note": "Qeyd", "methodology": "Metodologiya", "data_quality": "Data keyfiyyəti",
        "dimension": "Ölçü", "assumptions": "Fərziyyələr", "limitations": "Məhdudiyyətlər",
        "assumptions_limitations": "Fərziyyə və məhdudiyyətlər", "monitoring": "Monitorinq",
        "metric": "Metrik", "threshold": "Hədd", "frequency": "Tezlik", "owner": "Məsul",
        "data": "Data", "charts": "Qrafiklər", "prepared_by": "Hazırlayan", "date": "Tarix",
        "page": "Səhifə", "appendix": "Əlavələr", "finding": "Tapıntı",
        "status_good": "Yaxşı", "status_warning": "Diqqət", "status_bad": "Problem",
    },
    "en": {
        "summary": "Summary", "executive_summary": "Executive summary", "findings": "Key findings",
        "what": "What happened", "why": "Why it matters", "action": "What to do", "evidence": "Evidence",
        "confidence": "Confidence", "kpis": "Key metrics", "kpi": "Metric", "value": "Value",
        "baseline": "Baseline", "change": "Change", "change_pct": "Change %", "unit": "Unit",
        "status": "Status", "note": "Note", "methodology": "Methodology", "data_quality": "Data quality",
        "dimension": "Dimension", "assumptions": "Assumptions", "limitations": "Limitations",
        "assumptions_limitations": "Assumptions & limitations", "monitoring": "Monitoring",
        "metric": "Metric", "threshold": "Threshold", "frequency": "Frequency", "owner": "Owner",
        "data": "Data", "charts": "Charts", "prepared_by": "Prepared by", "date": "Date",
        "page": "Page", "appendix": "Appendix", "finding": "Finding",
        "status_good": "Good", "status_warning": "Watch", "status_bad": "Problem",
    },
    "ru": {
        "summary": "Сводка", "executive_summary": "Резюме для руководства", "findings": "Ключевые выводы",
        "what": "Что произошло", "why": "Почему это важно", "action": "Что делать", "evidence": "Подтверждение",
        "confidence": "Уверенность", "kpis": "Ключевые показатели", "kpi": "Показатель", "value": "Значение",
        "baseline": "База", "change": "Изменение", "change_pct": "Изменение, %", "unit": "Ед.",
        "status": "Статус", "note": "Примечание", "methodology": "Методология", "data_quality": "Качество данных",
        "dimension": "Измерение", "assumptions": "Допущения", "limitations": "Ограничения",
        "assumptions_limitations": "Допущения и ограничения", "monitoring": "Мониторинг",
        "metric": "Метрика", "threshold": "Порог", "frequency": "Частота", "owner": "Ответственный",
        "data": "Данные", "charts": "Графики", "prepared_by": "Подготовил", "date": "Дата",
        "page": "Стр.", "appendix": "Приложения", "finding": "Вывод",
        "status_good": "Норма", "status_warning": "Внимание", "status_bad": "Проблема",
    },
    "tr": {
        "summary": "Özet", "executive_summary": "Yönetici özeti", "findings": "Temel bulgular",
        "what": "Ne oldu", "why": "Neden önemli", "action": "Ne yapılmalı", "evidence": "Kanıt",
        "confidence": "Güven", "kpis": "Temel göstergeler", "kpi": "Gösterge", "value": "Değer",
        "baseline": "Referans", "change": "Değişim", "change_pct": "Değişim %", "unit": "Birim",
        "status": "Durum", "note": "Not", "methodology": "Yöntem", "data_quality": "Veri kalitesi",
        "dimension": "Boyut", "assumptions": "Varsayımlar", "limitations": "Kısıtlar",
        "assumptions_limitations": "Varsayımlar ve kısıtlar", "monitoring": "İzleme",
        "metric": "Metrik", "threshold": "Eşik", "frequency": "Sıklık", "owner": "Sorumlu",
        "data": "Veri", "charts": "Grafikler", "prepared_by": "Hazırlayan", "date": "Tarih",
        "page": "Sayfa", "appendix": "Ekler", "finding": "Bulgu",
        "status_good": "İyi", "status_warning": "Dikkat", "status_bad": "Sorun",
    },
    "de": {
        "summary": "Zusammenfassung", "executive_summary": "Management Summary", "findings": "Wichtigste Erkenntnisse",
        "what": "Was ist passiert", "why": "Warum es wichtig ist", "action": "Was zu tun ist", "evidence": "Beleg",
        "confidence": "Sicherheit", "kpis": "Kennzahlen", "kpi": "Kennzahl", "value": "Wert",
        "baseline": "Basis", "change": "Veränderung", "change_pct": "Veränderung %", "unit": "Einheit",
        "status": "Status", "note": "Hinweis", "methodology": "Methodik", "data_quality": "Datenqualität",
        "dimension": "Dimension", "assumptions": "Annahmen", "limitations": "Einschränkungen",
        "assumptions_limitations": "Annahmen und Einschränkungen", "monitoring": "Monitoring",
        "metric": "Metrik", "threshold": "Schwelle", "frequency": "Häufigkeit", "owner": "Verantwortlich",
        "data": "Daten", "charts": "Diagramme", "prepared_by": "Erstellt von", "date": "Datum",
        "page": "Seite", "appendix": "Anhang", "finding": "Erkenntnis",
        "status_good": "Gut", "status_warning": "Beobachten", "status_bad": "Problem",
    },
}

STATUS_COLORS = {  # fill, text
    "good": ("E3F2EA", "1E6B45"), "ok": ("E3F2EA", "1E6B45"), "green": ("E3F2EA", "1E6B45"),
    "warning": ("FDF1DC", "8A5A00"), "amber": ("FDF1DC", "8A5A00"),
    "bad": ("F9E0E3", "9B2335"), "red": ("F9E0E3", "9B2335"), "issue": ("F9E0E3", "9B2335"),
    "yaxşı": ("E3F2EA", "1E6B45"), "diqqət": ("FDF1DC", "8A5A00"), "problem": ("F9E0E3", "9B2335"),
    "watch": ("FDF1DC", "8A5A00"),
}
for _lang in LABELS.values():  # colour translated status words too
    for _k, _c in (("status_good", "good"), ("status_warning", "warning"), ("status_bad", "bad")):
        STATUS_COLORS.setdefault(_lang[_k].lower(), STATUS_COLORS[_c])
STATUS_CANON = {"good": "good", "ok": "good", "green": "good", "warning": "warning", "amber": "warning",
                "bad": "bad", "red": "bad", "issue": "bad"}


def status_label(status, labels: dict) -> str:
    """Show machine statuses (good/warning/bad) in the report language; keep free text as is."""
    canon = STATUS_CANON.get(str(status or "").strip().lower())
    return labels.get(f"status_{canon}", status) if canon else (status or "")


def load_spec(path: str | Path) -> tuple[dict, Path, dict]:
    spec = load_json(path)
    base = Path(path).resolve().parent
    lang = str(spec.get("language", "en")).lower().split("-")[0]
    if lang not in LABELS and not spec.get("labels"):
        print(f"Note: no built-in labels for language '{lang}'; English labels used. "
              "Add a 'labels' object to report_spec.json with translations (keys as in LABELS['en']).")
    labels = {**LABELS["en"], **LABELS.get(lang, {}), **spec.get("labels", {})}
    return spec, base, labels


def table_frame(tbl: dict, base: Path) -> pd.DataFrame:
    if tbl.get("source"):
        p = Path(tbl["source"])
        df = read_table(p if p.is_absolute() else base / p)
        if tbl.get("columns"):
            df = df[tbl["columns"]]
    else:
        df = pd.DataFrame(tbl.get("data", []), columns=tbl.get("columns"))
    if tbl.get("max_rows"):
        df = df.head(int(tbl["max_rows"]))
    return df


def display_frame(tbl: dict, df: pd.DataFrame) -> tuple[pd.DataFrame, list[str], dict]:
    """Apply 'rename' to columns; return (df, percent_columns_after_rename, chart_spec_after_rename)."""
    ren = tbl.get("rename", {})
    pct = [ren.get(c, c) for c in tbl.get("percent_columns", [])]
    ch = dict(tbl.get("chart") or {})
    if ch:
        if ch.get("x"):
            ch["x"] = ren.get(ch["x"], ch["x"])
        if ch.get("y"):
            ch["y"] = [ren.get(y, y) for y in ch["y"]]
    return df.rename(columns=ren), pct, ch


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None
