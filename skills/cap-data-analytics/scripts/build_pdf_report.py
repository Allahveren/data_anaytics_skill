#!/usr/bin/env python3
"""Build the PDF deliverable from report_spec.json (CAP Stage 6).

Layout: title block, executive summary, findings (What / Why it matters / What to do),
KPI table, tables with charts, images, methodology, assumptions & limitations,
data quality and monitoring in the appendix. Uses a Unicode font so Azerbaijani,
Turkish, Russian etc. render correctly (pass --font to override).

  python build_pdf_report.py report_spec.json --out report.pdf
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import require
from _report_common import STATUS_COLORS, display_frame, load_spec, num, status_label, table_frame

FONT_CANDIDATES = [
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
    ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
]


def register_font(custom: str | None):
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    cands = [(custom, custom)] if custom else []
    try:
        import matplotlib
        d = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
        cands.append((str(d / "DejaVuSans.ttf"), str(d / "DejaVuSans-Bold.ttf")))
    except ImportError:
        pass
    for reg, bold in cands + FONT_CANDIDATES:
        if reg and Path(reg).exists():
            pdfmetrics.registerFont(TTFont("Body", reg))
            pdfmetrics.registerFont(TTFont("Body-Bold", bold if Path(bold).exists() else reg))
            from reportlab.lib.fonts import addMapping
            addMapping("Body", 0, 0, "Body")
            addMapping("Body", 1, 0, "Body-Bold")
            return "Body", "Body-Bold"
    print("WARNING: no Unicode TTF font found; letters like ə/ğ/ş may not render. Use --font path/to/font.ttf")
    return "Helvetica", "Helvetica-Bold"


def chart_png(df, ch: dict, path: Path) -> Path | None:
    try:
        from _charts import PALETTE, plt, save
    except Exception:  # noqa: BLE001
        return None
    try:
        p = plt()
    except ImportError:
        return None
    cols = list(map(str, df.columns))
    df = df.copy()
    df.columns = cols
    x = ch.get("x", cols[0])
    ys = [y for y in ch.get("y", cols[1:2]) if y in cols]
    kind = ch.get("type", "bar")
    fig, ax = p.subplots(figsize=(7.5, 3.6 if kind != "bar" else max(2.6, 0.34 * len(df) + 1.1)))
    if kind == "line":
        for i, y in enumerate(ys):
            ax.plot(df[x].astype(str), df[y], marker="o", label=y, color=PALETTE[i % len(PALETTE)])
        if len(df) > 8:
            ax.tick_params(axis="x", labelrotation=45)
    elif kind == "pie":
        ax.pie(df[ys[0]], labels=df[x].astype(str), autopct="%1.0f%%", colors=PALETTE)
        ax.axis("equal")
    elif kind == "column":
        w = 0.8 / max(1, len(ys))
        import numpy as np
        idx = np.arange(len(df))
        for i, y in enumerate(ys):
            ax.bar(idx + i * w, df[y], width=w, label=y, color=PALETTE[i % len(PALETTE)])
        ax.set_xticks(idx + w * (len(ys) - 1) / 2, df[x].astype(str), rotation=45 if len(df) > 6 else 0, ha="right" if len(df) > 6 else "center")
    else:  # horizontal bar, signed colours when single series
        y = ys[0]
        vals = df[y]
        colors = ["#3A9D6E" if v >= 0 else "#C24B5A" for v in vals] if (vals < 0).any() else PALETTE[0]
        ax.barh(df[x].astype(str)[::-1], vals[::-1], color=colors[::-1] if isinstance(colors, list) else colors)
        if (vals < 0).any():
            ax.axvline(0, color="#444", lw=0.8)
        ax.grid(axis="y", alpha=0)
    if ch.get("title"):
        ax.set_title(ch["title"], loc="left", fontweight="bold")
    if len(ys) > 1 and kind != "pie":
        ax.legend(frameon=False)
    return Path(save(fig, path))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--out", default="report.pdf")
    ap.add_argument("--font", help="Path to a .ttf font with the needed characters")
    ap.add_argument("--max-table-rows", type=int, default=25)
    args = ap.parse_args()
    require("reportlab", "PDF output")
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                    TableStyle)
    from xml.sax.saxutils import escape

    spec, base, L = load_spec(args.spec)
    body, bold = register_font(args.font)
    accent = colors.HexColor("#2F6DB5")
    grey = colors.HexColor("#6B7280")
    S = {
        "title": ParagraphStyle("t", fontName=bold, fontSize=20, leading=24, textColor=colors.HexColor("#1F2937"), spaceAfter=4),
        "sub": ParagraphStyle("s", fontName=body, fontSize=11, leading=14, textColor=grey, spaceAfter=2),
        "h1": ParagraphStyle("h1", fontName=bold, fontSize=14, leading=18, textColor=accent, spaceBefore=12, spaceAfter=6, keepWithNext=1),
        "h2": ParagraphStyle("h2", fontName=bold, fontSize=11, leading=14, spaceBefore=6, spaceAfter=3, keepWithNext=1),
        "p": ParagraphStyle("p", fontName=body, fontSize=10, leading=14, alignment=TA_LEFT),
        "small": ParagraphStyle("sm", fontName=body, fontSize=8.5, leading=11, textColor=grey),
        "cell": ParagraphStyle("c", fontName=body, fontSize=8.5, leading=10.5),
        "cellb": ParagraphStyle("cb", fontName=bold, fontSize=8.5, leading=10.5, textColor=colors.white),
    }

    def P(text, style="p"):
        return Paragraph(escape(str(text if text is not None else "")).replace("\n", "<br/>"), S[style])

    def grid(rows, widths, head=True, status_col=None):
        t = Table(rows, colWidths=widths, repeatRows=1 if head else 0)
        st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9DDE3")),
              ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
        if head:
            st += [("BACKGROUND", (0, 0), (-1, 0), accent)]
        if status_col is not None:
            for i, r in enumerate(rows[1:], 1):
                txt = r[status_col].text if hasattr(r[status_col], "text") else str(r[status_col])
                c = STATUS_COLORS.get(txt.strip().lower()) or STATUS_COLORS.get(rev.get(txt.strip(), ""))
                if c:
                    st.append(("BACKGROUND", (status_col, i), (status_col, i), colors.HexColor("#" + c[0])))
        t.setStyle(TableStyle(st))
        return t

    rev = {L[f"status_{k}"]: k for k in ("good", "warning", "bad")}
    W = A4[0] - 3.6 * cm
    story = [P(spec.get("title", ""), "title")]
    if spec.get("subtitle"):
        story.append(P(spec["subtitle"], "sub"))
    meta = " · ".join(x for x in (f"{L['prepared_by']}: {spec['author']}" if spec.get("author") else "",
                                   f"{L['date']}: {spec['date']}" if spec.get("date") else "") if x)
    if meta:
        story.append(P(meta, "small"))
    story.append(Spacer(1, 10))

    if spec.get("executive_summary"):
        story += [P(L["executive_summary"], "h1"), P(spec["executive_summary"])]

    kpis = spec.get("kpis", [])
    if kpis:
        rows = [[P(h, "cellb") for h in (L["kpi"], L["value"], L["baseline"], L["change_pct"], L["status"])]]
        for k in kpis:
            v, b = num(k.get("value")), num(k.get("baseline"))
            ch = f"{(v - b) / b:+.1%}" if v is not None and b not in (None, 0) else ""
            fmt = (lambda x: f"{x:,.2f}" if x is not None and x % 1 else (f"{x:,.0f}" if x is not None else ""))
            unit = f" {k['unit']}" if k.get("unit") else ""
            rows.append([P(k.get("name"), "cell"), P((fmt(v) if v is not None else k.get("value", "")) + unit, "cell"),
                         P((fmt(b) if b is not None else k.get("baseline", "")) + (unit if k.get("baseline") is not None else ""), "cell"),
                         P(ch, "cell"), P(status_label(k.get("status", ""), L), "cell")])
        story += [P(L["kpis"], "h1"), grid(rows, [W * 0.36, W * 0.18, W * 0.18, W * 0.14, W * 0.14], status_col=4)]

    findings = spec.get("findings", [])
    if findings:
        story.append(P(L["findings"], "h1"))
        for i, f in enumerate(findings, 1):
            rows = [[P(L[k], "h2"), P(f.get(k, ""))] for k in ("what", "why", "action") if f.get(k)]
            rows += [[P(L["evidence"], "small"), P(f.get("evidence", ""), "small")],
                     [P(L["confidence"], "small"), P(f.get("confidence", ""), "small")]]
            box = Table(rows, colWidths=[W * 0.24, W * 0.76])
            box.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBEFORE", (0, 0), (0, -1), 3, accent),
                                     ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7F9FC")),
                                     ("LEFTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 3)]))
            story.append(KeepTogether([P(f"{i}. {f.get('title', '')}", "h2"), box, Spacer(1, 6)]))

    tmp = Path(tempfile.mkdtemp(prefix="cap_pdf_"))
    tables = spec.get("tables", [])
    for n, t in enumerate(tables):
        df, pct_cols, chs = display_frame(t, table_frame(t, base))
        block = [P(t.get("title", t.get("name", "")), "h1")]
        if t.get("note"):
            block.append(P(t["note"], "small"))
        if chs and len(df):
            png = chart_png(df, chs, tmp / f"chart_{n}.png")
            if png:
                from reportlab.lib.utils import ImageReader
                iw, ih = ImageReader(str(png)).getSize()
                w = min(W, iw * 0.6)
                block.append(Image(str(png), width=w, height=w * ih / iw))
        story.append(KeepTogether(block))
        block = []
        if t.get("show_table", True):
            d = df.head(args.max_table_rows)
            cw = W / max(1, len(d.columns))
            rows = [[P(c, "cellb") for c in d.columns]]
            for r in d.itertuples(index=False):
                rows.append([P(f"{v:.1%}" if c in pct_cols and isinstance(v, (int, float)) else (f"{v:,.2f}" if isinstance(v, float) else v), "cell")
                             for c, v in zip(d.columns, r)])
            block.append(Spacer(1, 4))
            block.append(grid(rows, [cw] * len(d.columns)))
            if len(df) > len(d):
                block.append(P(f"... {len(df) - len(d)} more rows in the Excel/CSV output", "small"))
        story += block

    for im in spec.get("images", []):
        p = Path(im["path"])
        p = p if p.is_absolute() else base / p
        if p.exists():
            from reportlab.lib.utils import ImageReader
            iw, ih = ImageReader(str(p)).getSize()
            w = min(W, iw * 0.6)
            story.append(KeepTogether([P(im.get("caption", ""), "h2"), Image(str(p), width=w, height=w * ih / iw)]))

    if spec.get("methodology"):
        story += [P(L["methodology"], "h1"), P(spec["methodology"])]
    for key in ("assumptions", "limitations"):
        if spec.get(key):
            story += [P(L[key], "h1")] + [P(f"• {x}") for x in spec[key]]

    appendix = []
    if spec.get("data_quality"):
        rows = [[P(h, "cellb") for h in (L["dimension"], L["status"], L["note"])]]
        rows += [[P(d.get("dimension"), "cell"), P(status_label(d.get("status"), L), "cell"), P(d.get("note"), "cell")] for d in spec["data_quality"]]
        appendix += [P(L["data_quality"], "h2"), grid(rows, [W * 0.25, W * 0.15, W * 0.6], status_col=1)]
    if spec.get("monitoring"):
        rows = [[P(h, "cellb") for h in (L["metric"], L["threshold"], L["frequency"], L["owner"])]]
        rows += [[P(m.get(k), "cell") for k in ("metric", "threshold", "frequency", "owner")] for m in spec["monitoring"]]
        appendix += [Spacer(1, 8), P(L["monitoring"], "h2"), grid(rows, [W * 0.32, W * 0.32, W * 0.16, W * 0.2])]
    if appendix:
        story += [P(L["appendix"], "h1")] + appendix

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(body, 8)
        canvas.setFillColor(grey)
        canvas.drawString(1.8 * cm, 1.2 * cm, spec.get("title", "")[:90])
        canvas.drawRightString(A4[0] - 1.8 * cm, 1.2 * cm, f"{L['page']} {doc.page}")
        canvas.restoreState()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.6 * cm, bottomMargin=1.8 * cm, title=spec.get("title", ""),
                            author=spec.get("author", ""))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Saved {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
