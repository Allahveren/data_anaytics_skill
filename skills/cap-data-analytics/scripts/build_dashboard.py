#!/usr/bin/env python3
"""Project dashboard for a CAP analysis: one self-contained HTML file (CAP tasks 6.2, 7.1).

Reads the project folder and its report_spec.json and writes dashboard.html with:
  - stage progress (which of the 7 stage documents exist, whether the spec is validated);
  - KPI tiles with baseline, change and status (icon + label, never colour alone);
  - executive summary and findings (what / why / action / evidence / confidence);
  - interactive charts from the spec's tables (hover tooltips, a data table under each chart);
  - monitoring status (output/monitoring and .cap/monitoring jobs) and the monitoring plan;
  - data quality, assumptions, limitations, the decision log, and links to every deliverable.

No internet, CDN or server is needed: open the file in a browser, e-mail it, or put it on a share.
Light and dark mode follow the viewer's system setting. Labels follow the spec's language.

Usage:
  build_dashboard.py <project folder> [--spec report_spec.json] [--out dashboard.html]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd

from _report_common import display_frame, load_spec, num, status_label, table_frame

STAGES = [("01_problem_statement.md", "I"), ("02_analytics_framing.md", "II"), ("03_data_report.md", "III"),
          ("04_methodology.md", "IV"), ("05_model_report.md", "V"), ("06_validation_report.md", "VI"),
          ("07_monitoring_plan.md", "VII")]

DASH_LABELS = {
    "en": {"stages": "Progress", "stage_names": ["Business problem", "Analytics framing", "Data", "Methodology",
                                                  "Analysis / model", "Validation & report", "Monitoring"],
           "done": "Done", "open": "Not started", "validated": "Validated", "not_validated": "Not validated",
           "stale": "Spec changed after validation", "decision_log": "Decision log", "files": "Files",
           "show_table": "Show data table", "monitor_status": "Monitoring status", "last_run": "Last run",
           "trend": "Recent runs", "no_monitoring": "No monitoring results yet.", "generated": "Generated",
           "vs": "vs", "critical": "Problem", "failed": "Failed"},
    "az": {"stages": "Gediş", "stage_names": ["Biznes problemi", "Analitik çərçivə", "Data", "Metodologiya",
                                              "Analiz / model", "Validasiya və hesabat", "Monitorinq"],
           "done": "Hazır", "open": "Başlanmayıb", "validated": "Validasiyadan keçib", "not_validated": "Validasiya olunmayıb",
           "stale": "Validasiyadan sonra spec dəyişib", "decision_log": "Qərar jurnalı", "files": "Fayllar",
           "show_table": "Cədvəli göstər", "monitor_status": "Monitorinq statusu", "last_run": "Son yoxlama",
           "trend": "Son yoxlamalar", "no_monitoring": "Hələ monitorinq nəticəsi yoxdur.", "generated": "Yaradılıb",
           "vs": "əvvəl", "critical": "Problem", "failed": "Xəta"},
    "ru": {"stages": "Ход работы", "stage_names": ["Бизнес-задача", "Аналитическая постановка", "Данные", "Методология",
                                                   "Анализ / модель", "Проверка и отчёт", "Мониторинг"],
           "done": "Готово", "open": "Не начато", "validated": "Проверено", "not_validated": "Не проверено",
           "stale": "Спецификация изменена после проверки", "decision_log": "Журнал решений", "files": "Файлы",
           "show_table": "Показать таблицу", "monitor_status": "Статус мониторинга", "last_run": "Последний запуск",
           "trend": "Последние запуски", "no_monitoring": "Результатов мониторинга пока нет.", "generated": "Создано",
           "vs": "было", "critical": "Проблема", "failed": "Ошибка"},
    "tr": {"stages": "İlerleme", "stage_names": ["İş problemi", "Analitik çerçeve", "Veri", "Metodoloji",
                                                 "Analiz / model", "Doğrulama ve rapor", "İzleme"],
           "done": "Tamam", "open": "Başlanmadı", "validated": "Doğrulandı", "not_validated": "Doğrulanmadı",
           "stale": "Doğrulamadan sonra spec değişti", "decision_log": "Karar günlüğü", "files": "Dosyalar",
           "show_table": "Tabloyu göster", "monitor_status": "İzleme durumu", "last_run": "Son çalıştırma",
           "trend": "Son çalıştırmalar", "no_monitoring": "Henüz izleme sonucu yok.", "generated": "Oluşturuldu",
           "vs": "önce", "critical": "Sorun", "failed": "Hata"},
    "de": {"stages": "Fortschritt", "stage_names": ["Geschäftsproblem", "Analytische Fragestellung", "Daten", "Methodik",
                                                    "Analyse / Modell", "Validierung & Bericht", "Monitoring"],
           "done": "Fertig", "open": "Offen", "validated": "Validiert", "not_validated": "Nicht validiert",
           "stale": "Spec nach Validierung geändert", "decision_log": "Entscheidungsprotokoll", "files": "Dateien",
           "show_table": "Datentabelle zeigen", "monitor_status": "Monitoring-Status", "last_run": "Letzter Lauf",
           "trend": "Letzte Läufe", "no_monitoring": "Noch keine Monitoring-Ergebnisse.", "generated": "Erstellt",
           "vs": "vorher", "critical": "Problem", "failed": "Fehler"},
}

SERIES = ["--s1", "--s2", "--s3", "--s4"]  # categorical slots, fixed order
ICON = {"good": "●", "warning": "▲", "bad": "■", "failed": "✕", "open": "○"}

CSS = """
.viz-root{color-scheme:light;--bg:#f7f7f5;--surface-1:#ffffff;--surface-2:#f1f1ef;--border:#e3e3e0;
--text-primary:#191919;--text-secondary:#666666;--grid:#ececec;--axis:#c9c9c9;
--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--neg:#ec4647;
--good:#0aac23;--good-ink:#006c10;--warning:#fbb315;--warning-ink:#8a5a00;--bad:#dc3c3d;--bad-ink:#9b2335;--muted:#9c9c9c}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--bg:#111111;
--surface-1:#191919;--surface-2:#222222;--border:#2e2e2e;--text-primary:#efefef;--text-secondary:#9c9c9c;--grid:#2a2a2a;
--axis:#444444;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--neg:#eb6263;--good-ink:#3fcf55;--warning-ink:#fbb315;
--bad-ink:#f07070;--muted:#6f6f6f}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg)}
.viz-root{font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif;color:var(--text-primary);
background:var(--bg);min-height:100vh}
.wrap{max-width:1180px;margin:0 auto;padding:32px 24px 64px}
header h1{font-size:28px;line-height:1.2;margin:0 0 6px;font-weight:650;letter-spacing:-.01em}
header .sub{color:var(--text-secondary);margin:0 0 14px}
.meta{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;color:var(--text-secondary);font-size:13px}
.badge{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:999px;font-size:13px;font-weight:600;
border:1px solid var(--border);background:var(--surface-1)}
.badge.good{color:var(--good-ink)}.badge.warning{color:var(--warning-ink)}.badge.bad{color:var(--bad-ink)}
section{margin-top:28px}
h2{font-size:18px;margin:0 0 12px;font-weight:650}
.card{background:var(--surface-1);border:1px solid var(--border);border-radius:12px;padding:18px 20px}
.stages{display:grid;grid-template-columns:repeat(7,1fr);gap:8px}
.stage{background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:10px 12px;font-size:13px}
.stage .bar{height:4px;border-radius:2px;background:var(--grid);margin-bottom:8px}
.stage.done .bar{background:var(--s1)}
.stage .dom{color:var(--text-secondary);font-size:12px}
.stage .st{color:var(--text-secondary);font-size:12px;margin-top:2px}
.stage.done .st{color:var(--text-primary)}
.stage a{color:inherit;text-decoration:none}.stage a:hover{text-decoration:underline}
.kpis{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
.kpi .name{color:var(--text-secondary);font-size:13px;margin-bottom:6px}
.kpi .val{font-size:28px;font-weight:650;line-height:1.1;font-variant-numeric:tabular-nums}
.kpi .unit{font-size:14px;color:var(--text-secondary);font-weight:500;margin-left:4px}
.kpi .cmp{font-size:13px;color:var(--text-secondary);margin-top:6px;font-variant-numeric:tabular-nums}
.kpi .st{font-size:13px;font-weight:600;margin-top:8px}
.st.good{color:var(--good-ink)}.st.warning{color:var(--warning-ink)}.st.bad{color:var(--bad-ink)}
.summary{font-size:16px;line-height:1.6}
.findings{display:grid;gap:12px}
.finding h3{margin:0 0 10px;font-size:16px}
.finding dl{display:grid;grid-template-columns:150px 1fr;gap:6px 16px;margin:0;font-size:14px}
.finding dt{color:var(--text-secondary)}.finding dd{margin:0}
.charts{display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:12px}
.chart h3{margin:0 0 2px;font-size:15px}.chart .cap{color:var(--text-secondary);font-size:13px;margin:0 0 8px}
.chart svg{display:block;width:100%;height:auto;overflow:visible}
.chart svg text{fill:var(--text-secondary);font-size:11px;font-family:inherit}
.chart svg text.lbl{fill:var(--text-primary)}
.chart .grid{stroke:var(--grid);stroke-width:1}.chart .base{stroke:var(--axis);stroke-width:1}
.chart .hit{fill:transparent;cursor:default}
.chart .mk:hover,.chart .hit:hover+.mk{opacity:.8}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--text-secondary);margin:4px 0 6px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
details{margin-top:8px;font-size:13px}summary{cursor:pointer;color:var(--text-secondary)}
table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--border);vertical-align:top}
th{color:var(--text-secondary);font-weight:600}
td.n{text-align:right}th.n{text-align:right}
.two{display:grid;grid-template-columns:1fr 1fr;gap:12px}
ul.plain{margin:0;padding-left:18px}ul.plain li{margin:3px 0}
.md h1,.md h2,.md h3{font-size:15px;margin:14px 0 6px}.md p{margin:6px 0}.md table{margin:8px 0}
.md code{background:var(--surface-2);padding:1px 5px;border-radius:4px;font-size:12px}
.files{display:flex;flex-wrap:wrap;gap:8px}
.files a{display:inline-block;padding:6px 12px;border:1px solid var(--border);border-radius:8px;background:var(--surface-1);
color:var(--text-primary);text-decoration:none;font-size:13px}.files a:hover{border-color:var(--s1)}
.trend span{display:inline-block;width:14px;height:14px;border-radius:3px;margin-right:3px;vertical-align:-2px}
.trend .good{background:var(--good)}.trend .warning{background:var(--warning)}.trend .bad{background:var(--bad)}
.trend .failed{background:var(--muted)}
#tip{position:fixed;pointer-events:none;background:var(--surface-1);color:var(--text-primary);border:1px solid var(--border);
border-radius:8px;padding:6px 10px;font-size:12px;box-shadow:0 4px 14px rgba(0,0,0,.12);display:none;z-index:10;
max-width:320px;font-variant-numeric:tabular-nums}
#tip b{display:block;font-weight:600;margin-bottom:2px}
footer{margin-top:40px;color:var(--text-secondary);font-size:12px}
@media (max-width:900px){.stages{grid-template-columns:repeat(2,1fr)}.two{grid-template-columns:1fr}
.charts{grid-template-columns:1fr}.finding dl{grid-template-columns:1fr}}
@media print{.viz-root{background:#fff}details{display:none}.card,.stage{break-inside:avoid}}
"""

JS = """
(function(){var t=document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(function(el){
 el.addEventListener('mousemove',function(e){t.innerHTML=el.getAttribute('data-tip');t.style.display='block';
  var x=e.clientX+14,y=e.clientY+14;if(x+t.offsetWidth>innerWidth-8)x=e.clientX-t.offsetWidth-14;
  if(y+t.offsetHeight>innerHeight-8)y=e.clientY-t.offsetHeight-14;t.style.left=x+'px';t.style.top=y+'px';});
 el.addEventListener('mouseleave',function(){t.style.display='none';});});})();
"""


# ---------------------------------------------------------------- helpers
def esc(x) -> str:
    return html.escape("" if x is None else str(x))


def fmt(v, pct=False) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "–"
    if pct:
        return f"{v * 100:.1f}%"
    a = abs(v)
    if a >= 100 or float(v).is_integer():
        return f"{v:,.0f}".replace(",", " ")
    return f"{v:,.2f}".replace(",", " ")


def short(v) -> str:
    a = abs(v)
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= div:
            s = f"{v / div:.1f}".rstrip("0").rstrip(".")
            return s + suf
    return f"{v:.0f}" if a >= 10 or float(v).is_integer() else f"{v:.1f}"


def nice_ticks(lo: float, hi: float, n: int = 4) -> list[float]:
    if hi == lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw), default=raw)
    start, end = math.floor(lo / step) * step, math.ceil(hi / step) * step
    ticks, v = [], start
    while v <= end + step * 0.001:
        ticks.append(round(v, 10))
        v += step
    return ticks


def md_to_html(text: str) -> str:
    """Small Markdown subset: headings, lists, tables, paragraphs, bold, code, links."""
    def inline(s):
        s = esc(s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', s)
        return s
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            head = [c.strip() for c in ln.strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append("<table><tr>" + "".join(f"<th>{inline(h)}</th>" for h in head) + "</tr>" +
                       "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>")
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", ln)
        if m:
            out.append(f"<h3>{inline(m.group(2))}</h3>")
        elif re.match(r"^\s*[-*]\s+", ln):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                items.append(f"<li>{inline(re.sub(r'^\s*[-*]\s+', '', lines[i]))}</li>")
                i += 1
            out.append("<ul class='plain'>" + "".join(items) + "</ul>")
            continue
        elif ln.strip():
            out.append(f"<p>{inline(ln)}</p>")
        i += 1
    return "\n".join(out)


def canon(status) -> str:
    s = str(status or "").strip().lower()
    if s in ("good", "ok", "green"):
        return "good"
    if s in ("warning", "amber", "watch"):
        return "warning"
    if s in ("bad", "red", "issue", "critical"):
        return "bad"
    if s == "failed":
        return "failed"
    return ""


# ---------------------------------------------------------------- charts (inline SVG)
def chart_svg(df: pd.DataFrame, ch: dict, pct_cols: list[str]) -> tuple[str, str]:
    """Return (legend html, svg). Bars: horizontal, zero baseline, negatives in red. Column / line: vertical."""
    kind = (ch.get("type") or "bar").lower()
    x = ch.get("x") or df.columns[0]
    ys = [y for y in (ch.get("y") or [c for c in df.columns if c != x][:1]) if y in df.columns][:4]
    if not ys or x not in df.columns:
        return "", ""
    d = df[[x] + ys].copy()
    for y in ys:
        d[y] = pd.to_numeric(d[y], errors="coerce")
    d = d.dropna(subset=ys, how="all")
    if d.empty:
        return "", ""
    cats = [str(v) for v in d[x]]
    legend = ""
    if len(ys) > 1:
        legend = "<div class='legend'>" + "".join(
            f"<span><i style='background:var({SERIES[k]})'></i>{esc(y)}</span>" for k, y in enumerate(ys)) + "</div>"
    vals = d[ys].to_numpy(dtype=float)
    lo, hi = min(0.0, float(pd.Series(vals.ravel()).min())), max(0.0, float(pd.Series(vals.ravel()).max()))
    ticks = nice_ticks(lo, hi)
    lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    is_pct = {y: (y in pct_cols) for y in ys}

    def tip(cat, k, v):
        return esc(f"<b>{esc(cat)}</b>{esc(ys[k])}: {fmt(v, is_pct[ys[k]])}")

    parts = []
    if kind in ("bar", "pie"):  # horizontal; pie becomes bar (part-to-whole reads better as bars)
        W, left, right, top = 640, min(200, 12 + 7 * max(len(c) for c in cats)), 70, 8
        band = 30 if len(ys) == 1 else 18 * len(ys) + 12
        H = top + band * len(cats) + 26
        pw = W - left - right
        sx = lambda v: left + (v - lo) / (hi - lo) * pw  # noqa: E731
        for t in ticks:
            parts.append(f"<line class='grid' x1='{sx(t):.1f}' x2='{sx(t):.1f}' y1='{top}' y2='{H - 22}'/>"
                         f"<text x='{sx(t):.1f}' y='{H - 6}' text-anchor='middle'>{short(t * 100) + '%' if all(is_pct.values()) else short(t)}</text>")
        z = sx(0)
        bh = min(24, (band - 10) / len(ys))
        for i, cat in enumerate(cats):
            y0 = top + i * band + (band - bh * len(ys) - 2 * (len(ys) - 1)) / 2
            parts.append(f"<text class='lbl' x='{left - 8}' y='{top + i * band + band / 2 + 4:.1f}' text-anchor='end'>"
                         f"{esc(cat[:32])}</text>")
            for k, y in enumerate(ys):
                v = vals[i, k]
                if math.isnan(v):
                    continue
                yy = y0 + k * (bh + 2)
                x0, x1 = sorted((z, sx(v)))
                w = max(x1 - x0, 1)
                fill = f"var({SERIES[k]})" if (v >= 0 or len(ys) > 1) else "var(--neg)"
                r = min(4, w / 2)
                # rounded data end only: path with square baseline side
                if v >= 0:
                    path = (f"M{x0:.1f},{yy:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{bh - 2 * r:.1f} "
                            f"a{r},{r} 0 0 1 -{r},{r} h-{w - r:.1f} z")
                else:
                    path = (f"M{x1:.1f},{yy:.1f} h-{w - r:.1f} a{r},{r} 0 0 0 -{r},{r} v{bh - 2 * r:.1f} "
                            f"a{r},{r} 0 0 0 {r},{r} h{w - r:.1f} z")
                t = tip(cat, k, v)
                parts.append(f"<g data-tip=\"{t}\"><rect class='hit' x='{left}' y='{yy - 1:.1f}' width='{pw}' height='{bh + 2:.1f}'/>"
                             f"<path class='mk' d='{path}' fill='{fill}'/></g>")
                if len(ys) == 1:  # direct value label at the bar end
                    lx = x1 + 6 if v >= 0 else x0 - 6
                    parts.append(f"<text class='lbl' x='{lx:.1f}' y='{yy + bh / 2 + 4:.1f}' text-anchor='{'start' if v >= 0 else 'end'}'>"
                                 f"{short(v * 100) + '%' if is_pct[y] else short(v)}</text>")
        parts.append(f"<line class='base' x1='{z:.1f}' x2='{z:.1f}' y1='{top}' y2='{H - 22}'/>")
    else:  # column or line, vertical value axis
        W, left, right, top, bottom = 640, 48, 16, 12, 44 if max(len(c) for c in cats) > 8 else 28
        H = 260
        pw, ph = W - left - right, H - top - bottom
        sy = lambda v: top + (hi - v) / (hi - lo) * ph  # noqa: E731
        for t in ticks:
            parts.append(f"<line class='grid' x1='{left}' x2='{W - right}' y1='{sy(t):.1f}' y2='{sy(t):.1f}'/>"
                         f"<text x='{left - 6}' y='{sy(t) + 4:.1f}' text-anchor='end'>"
                         f"{short(t * 100) + '%' if all(is_pct.values()) else short(t)}</text>")
        n = len(cats)
        step = pw / n
        every = max(1, math.ceil(n / 12))
        for i, cat in enumerate(cats):
            if i % every == 0:
                cx = left + step * (i + .5)
                rot = bottom > 30
                parts.append(f"<text x='{cx:.1f}' y='{H - bottom + 14}' text-anchor='{'end' if rot else 'middle'}'"
                             + (f" transform='rotate(-30 {cx:.1f} {H - bottom + 14})'" if rot else "") + f">{esc(cat[:18])}</text>")
        z = sy(0)
        if kind == "column":
            bw = min(24, (step - 8) / len(ys) - 2)
            for i, cat in enumerate(cats):
                gx = left + step * (i + .5) - (bw * len(ys) + 2 * (len(ys) - 1)) / 2
                for k, y in enumerate(ys):
                    v = vals[i, k]
                    if math.isnan(v):
                        continue
                    xx = gx + k * (bw + 2)
                    y0, y1 = sorted((z, sy(v)))
                    h = max(y1 - y0, 1)
                    r = min(4, h / 2, bw / 2)
                    fill = f"var({SERIES[k]})" if (v >= 0 or len(ys) > 1) else "var(--neg)"
                    if v >= 0:
                        path = (f"M{xx:.1f},{y1:.1f} v-{h - r:.1f} a{r},{r} 0 0 1 {r},-{r} h{bw - 2 * r:.1f} "
                                f"a{r},{r} 0 0 1 {r},{r} v{h - r:.1f} z")
                    else:
                        path = (f"M{xx:.1f},{y0:.1f} v{h - r:.1f} a{r},{r} 0 0 0 {r},{r} h{bw - 2 * r:.1f} "
                                f"a{r},{r} 0 0 0 {r},-{r} v-{h - r:.1f} z")
                    parts.append(f"<g data-tip=\"{tip(cat, k, v)}\"><rect class='hit' x='{xx - 2:.1f}' y='{top}' width='{bw + 4:.1f}' height='{ph}'/>"
                                 f"<path class='mk' d='{path}' fill='{fill}'/></g>")
                    if len(ys) == 1 and n <= 12:
                        ly = y0 - 5 if v >= 0 else y1 + 13
                        parts.append(f"<text class='lbl' x='{xx + bw / 2:.1f}' y='{ly:.1f}' text-anchor='middle'>"
                                     f"{short(v * 100) + '%' if is_pct[y] else short(v)}</text>")
        else:
            for k, y in enumerate(ys):
                pts = [(left + step * (i + .5), sy(vals[i, k])) for i in range(n) if not math.isnan(vals[i, k])]
                if not pts:
                    continue
                parts.append(f"<polyline fill='none' stroke='var({SERIES[k]})' stroke-width='2' stroke-linejoin='round' "
                             f"stroke-linecap='round' points='{' '.join(f'{a:.1f},{b:.1f}' for a, b in pts)}'/>")
                if n <= 24:
                    for (a, b) in pts:
                        parts.append(f"<circle cx='{a:.1f}' cy='{b:.1f}' r='4' fill='var({SERIES[k]})' "
                                     f"stroke='var(--surface-1)' stroke-width='2'/>")
                a, b = pts[-1]
                v = vals[n - 1, k]
                if not math.isnan(v) and len(ys) <= 4:
                    parts.append(f"<text class='lbl' x='{a:.1f}' y='{b - 10:.1f}' text-anchor='end'>"
                                 f"{short(v * 100) + '%' if is_pct[y] else short(v)}</text>")
            for i, cat in enumerate(cats):  # one hover column per category, all series in the tip
                rows = "".join(f"<br>{esc(y)}: {fmt(vals[i, k], is_pct[y])}" for k, y in enumerate(ys))
                parts.append(f"<rect class='hit' data-tip=\"{esc('<b>' + esc(cat) + '</b>' + rows)}\" "
                             f"x='{left + step * i:.1f}' y='{top}' width='{step:.1f}' height='{ph}'/>")
        parts.append(f"<line class='base' x1='{left}' x2='{W - right}' y1='{z:.1f}' y2='{z:.1f}'/>")
    svg = f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='{esc(ch.get('title', ''))}'>{''.join(parts)}</svg>"
    return legend, svg


def table_html(df: pd.DataFrame, pct_cols: list[str], max_rows: int = 200) -> str:
    num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    head = "".join(f"<th class='{'n' if c in num_cols else ''}'>{esc(c)}</th>" for c in df.columns)
    body = []
    for _, r in df.head(max_rows).iterrows():
        cells = []
        for c in df.columns:
            v = r[c]
            if c in num_cols:
                cells.append(f"<td class='n'>{fmt(num(v), c in pct_cols)}</td>")
            else:
                cells.append(f"<td>{esc(v)}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f"<table><tr>{head}</tr>{''.join(body)}</table>"


# ---------------------------------------------------------------- monitoring
def monitoring_block(project: Path, L: dict, D: dict) -> str:
    out = []
    res = project / "output" / "monitoring" / "monitor_result.json"
    if res.exists():
        r = json.loads(res.read_text(encoding="utf-8"))
        c = canon(r.get("overall", "").replace("GREEN", "good").replace("AMBER", "warning").replace("RED", "bad"))
        rows = "".join(
            f"<tr><td>{esc(x['check'])}</td><td>{esc(x['measure'])}</td><td>{esc(x['value'])}</td>"
            f"<td class='st {canon_mon(x['status'])}'>{ICON.get(canon_mon(x['status']), '')} {esc(mon_label(x['status'], L, D))}</td></tr>"
            for x in r.get("checks", []))
        out.append(f"<div class='card'><div class='meta'><span class='badge {c}'>{ICON.get(c, '')} "
                   f"{esc(mon_label(r.get('overall'), L, D))}</span><span>{esc(D['last_run'])}: "
                   f"{dt.datetime.fromtimestamp(res.stat().st_mtime):%Y-%m-%d %H:%M}</span></div>"
                   f"<table style='margin-top:10px'><tr><th>{esc(L['metric'])}</th><th></th><th>{esc(L['value'])}</th>"
                   f"<th>{esc(L['status'])}</th></tr>{rows}</table></div>")
    for root in (project, project.parent):
        for hist in sorted((root / ".cap" / "monitoring").glob("*/history.csv")) if (root / ".cap").exists() else []:
            h = pd.read_csv(hist)
            runs = h.drop_duplicates("run_at")[["run_at", "overall"]].tail(12)
            last = runs.iloc[-1]
            trend = "".join(f"<span class='{canon_mon(s)}' data-tip=\"{esc(t + ': ' + mon_label(s, L, D))}\"></span>"
                            for t, s in zip(runs.run_at, runs.overall))
            c = canon_mon(last.overall)
            out.append(f"<div class='card' style='margin-top:10px'><b>{esc(hist.parent.name)}</b> "
                       f"<span class='badge {c}'>{ICON.get(c, '')} {esc(mon_label(last.overall, L, D))}</span>"
                       f"<div class='meta' style='margin-top:8px'><span>{esc(D['last_run'])}: {esc(last.run_at)}</span>"
                       f"<span class='trend'>{esc(D['trend'])}: {trend}</span></div></div>")
        if out:
            break
    return "".join(out)


def canon_mon(s) -> str:
    return {"GREEN": "good", "AMBER": "warning", "RED": "bad", "FAILED": "failed"}.get(str(s).upper(), canon(s))


def mon_label(s, L, D) -> str:
    c = canon_mon(s)
    return {"good": L["status_good"], "warning": L["status_warning"], "bad": L["status_bad"],
            "failed": D["failed"]}.get(c, str(s))


# ---------------------------------------------------------------- page
def build(project: Path, spec_path: Path, out: Path) -> Path:
    spec, base, L = load_spec(spec_path)
    lang = str(spec.get("language", "en")).lower().split("-")[0]
    D = {**DASH_LABELS["en"], **DASH_LABELS.get(lang, {}), **spec.get("dashboard_labels", {})}
    S = []

    # validation state
    stamp = spec_path.parent / ".cap_validated"
    if stamp.exists():
        st = json.loads(stamp.read_text(encoding="utf-8"))
        ok = st.get("sha256") == hashlib.sha256(spec_path.read_bytes()).hexdigest()
        vbadge = (f"<span class='badge good'>{ICON['good']} {esc(D['validated'])}</span>" if ok
                  else f"<span class='badge warning'>{ICON['warning']} {esc(D['stale'])}</span>")
    else:
        vbadge = f"<span class='badge bad'>{ICON['bad']} {esc(D['not_validated'])}</span>"

    S.append(f"<header><h1>{esc(spec.get('title'))}</h1><p class='sub'>{esc(spec.get('subtitle', ''))}</p>"
             f"<div class='meta'>{vbadge}<span>{esc(L['prepared_by'])}: {esc(spec.get('author', ''))}</span>"
             f"<span>{esc(L['date'])}: {esc(spec.get('date', ''))}</span></div></header>")

    # stages
    cells = []
    for (fname, dom), name in zip(STAGES, D["stage_names"]):
        done = (project / fname).exists()
        inner = (f"<div class='bar'></div><div class='dom'>{dom}</div><div><b>{esc(name)}</b></div>"
                 f"<div class='st'>{'✓ ' + esc(D['done']) if done else ICON['open'] + ' ' + esc(D['open'])}</div>")
        cells.append(f"<div class='stage {'done' if done else ''}'>" + (f"<a href='{esc(fname)}'>{inner}</a>" if done else inner) + "</div>")
    S.append(f"<section><h2>{esc(D['stages'])}</h2><div class='stages'>{''.join(cells)}</div></section>")

    # KPIs
    if spec.get("kpis"):
        tiles = []
        for k in spec["kpis"]:
            v, b = num(k.get("value")), num(k.get("baseline"))
            c = canon(k.get("status"))
            cmp_ = ""
            if v is not None and b not in (None, 0):
                ch = (v - b) / abs(b) * 100
                cmp_ = f"<div class='cmp'>{'+' if ch >= 0 else '−'}{abs(ch):.1f}% · {esc(D['vs'])} {fmt(b)}</div>"
            stl = f"<div class='st {c}'>{ICON.get(c, '')} {esc(status_label(k.get('status'), L))}</div>" if k.get("status") else ""
            note = f"<div class='cmp'>{esc(k.get('note'))}</div>" if k.get("note") else ""
            tiles.append(f"<div class='card kpi'><div class='name'>{esc(k.get('name'))}</div><div class='val'>"
                         f"{fmt(v) if v is not None else esc(k.get('value'))}<span class='unit'>{esc(k.get('unit', ''))}</span></div>"
                         f"{cmp_}{stl}{note}</div>")
        S.append(f"<section><h2>{esc(L['kpis'])}</h2><div class='kpis'>{''.join(tiles)}</div></section>")

    if spec.get("executive_summary"):
        S.append(f"<section><h2>{esc(L['executive_summary'])}</h2><div class='card summary'>"
                 f"{esc(spec['executive_summary'])}</div></section>")

    if spec.get("findings"):
        cards = []
        for i, f in enumerate(spec["findings"], 1):
            rows = "".join(f"<dt>{esc(L[key])}</dt><dd>{esc(f.get(key))}</dd>"
                           for key in ("what", "why", "action", "evidence", "confidence") if f.get(key))
            cards.append(f"<div class='card finding'><h3>{i}. {esc(f.get('title'))}</h3><dl>{rows}</dl></div>")
        S.append(f"<section><h2>{esc(L['findings'])}</h2><div class='findings'>{''.join(cards)}</div></section>")

    charts = []
    for tbl in spec.get("tables", []):
        try:
            df0 = table_frame(tbl, base)
        except Exception as e:  # noqa: BLE001
            print(f"Skipped table '{tbl.get('name')}': {e}", file=sys.stderr)
            continue
        df, pct, ch = display_frame(tbl, df0)
        legend, svg = chart_svg(df, ch, pct) if ch else ("", "")
        title = ch.get("title") if ch else ""
        charts.append(f"<div class='card chart'><h3>{esc(tbl.get('title') or tbl.get('name'))}</h3>"
                      f"<p class='cap'>{esc(title)}</p>{legend}{svg}"
                      f"<details{' open' if not svg else ''}><summary>{esc(D['show_table'])}</summary>{table_html(df, pct)}</details></div>")
    if charts:
        S.append(f"<section><h2>{esc(L['charts'])}</h2><div class='charts'>{''.join(charts)}</div></section>")

    mon = monitoring_block(project, L, D)
    plan = spec.get("monitoring") or []
    if mon or plan:
        plan_html = ""
        if plan:
            plan_html = ("<div class='card' style='margin-top:10px'><table><tr>" +
                         "".join(f"<th>{esc(L[k])}</th>" for k in ("metric", "threshold", "frequency", "owner")) + "</tr>" +
                         "".join("<tr>" + "".join(f"<td>{esc(m.get(k))}</td>" for k in ("metric", "threshold", "frequency", "owner"))
                                 + "</tr>" for m in plan) + "</table></div>")
        S.append(f"<section><h2>{esc(L['monitoring'])}</h2>{mon or ''}{plan_html}</section>")

    dq = spec.get("data_quality") or []
    al = (spec.get("assumptions") or [], spec.get("limitations") or [])
    if dq or any(al):
        dq_html = ""
        if dq:
            dq_html = ("<div class='card'><h3 style='margin:0 0 8px;font-size:15px'>" + esc(L["data_quality"]) + "</h3><table>" +
                       "".join(f"<tr><td>{esc(q.get('dimension'))}</td><td class='st {canon(q.get('status'))}'>"
                               f"{ICON.get(canon(q.get('status')), '')} {esc(status_label(q.get('status'), L))}</td>"
                               f"<td>{esc(q.get('note'))}</td></tr>" for q in dq) + "</table></div>")
        lists = "".join(f"<h3 style='margin:0 0 8px;font-size:15px'>{esc(L[k])}</h3><ul class='plain' style='margin-bottom:12px'>"
                        + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul>"
                        for k, items in (("assumptions", al[0]), ("limitations", al[1])) if items)
        S.append(f"<section><h2>{esc(L['assumptions_limitations'])}</h2><div class='two'>{dq_html}"
                 f"<div class='card'>{lists}</div></div></section>")
    if spec.get("methodology"):
        S.append(f"<section><h2>{esc(L['methodology'])}</h2><div class='card'>{esc(spec['methodology'])}</div></section>")

    dl = project / "decision_log.md"
    if dl.exists():
        S.append(f"<section><h2>{esc(D['decision_log'])}</h2><details class='card'><summary>{esc(D['decision_log'])}"
                 f"</summary><div class='md'>{md_to_html(dl.read_text(encoding='utf-8'))}</div></details></section>")

    files = [p for p in ["report.pdf", "report.xlsx", "metric_definitions.md", "decision_log.md"] + [s for s, _ in STAGES]
             if (project / p).exists()]
    if files:
        S.append(f"<section><h2>{esc(D['files'])}</h2><div class='files'>" +
                 "".join(f"<a href='{esc(p)}'>{esc(p)}</a>" for p in files) + "</div></section>")

    S.append(f"<footer>{esc(D['generated'])}: {dt.datetime.now():%Y-%m-%d %H:%M} · CAP Analytics</footer>")
    page = (f"<!DOCTYPE html><html lang='{esc(lang)}'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'><title>{esc(spec.get('title'))}</title>"
            f"<style>{CSS}</style></head><body><div class='viz-root'><div class='wrap'>{''.join(S)}</div>"
            f"<div id='tip'></div></div><script>{JS}</script></body></html>")
    out.write_text(page, encoding="utf-8")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--spec", help="Default: <project>/report_spec.json")
    ap.add_argument("--out", help="Default: <project>/dashboard.html")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    spec = Path(args.spec).resolve() if args.spec else project / "report_spec.json"
    if not spec.exists():
        sys.exit(f"No report spec at {spec}. Fill templates/report_spec.json first (Stage 6).")
    out = Path(args.out) if args.out else project / "dashboard.html"
    build(project, spec, out)
    print(f"Saved {out} (self-contained HTML; open it in a browser).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
