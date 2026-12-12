#!/usr/bin/env python3
"""Build the Excel deliverable from report_spec.json (CAP Stage 6).

Sheets: Summary (executive summary + findings), KPIs (with change formulas and status
colours), one sheet per table with a native, editable Excel chart, Charts (images),
Data quality, Assumptions & limitations, Monitoring, optional Data.

  python build_excel_report.py report_spec.json --out report.xlsx
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

from _report_common import STATUS_COLORS, display_frame, load_spec, num, status_label, table_frame

ACCENT = "2F6DB5"
HEAD_FILL = PatternFill("solid", fgColor=ACCENT)
HEAD_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=16, color="1F2937")
H2_FONT = Font(bold=True, size=12, color=ACCENT)
WRAP = Alignment(wrap_text=True, vertical="top")
THIN = Border(bottom=Side(style="thin", color="D9DDE3"))


def safe_name(name: str, used: set) -> str:
    n = re.sub(r"[\[\]:*?/\\]", " ", str(name)).strip()[:31] or "Sheet"
    base, i = n, 2
    while n.lower() in used:
        n = f"{base[:28]} {i}"
        i += 1
    used.add(n.lower())
    return n


def header(ws, row: int, values: list, widths: list | None = None):
    for j, v in enumerate(values, 1):
        c = ws.cell(row=row, column=j, value=v)
        c.fill, c.font, c.alignment = HEAD_FILL, HEAD_FONT, Alignment(wrap_text=True, vertical="center")
    if widths:
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w


def paint_status(cell, status):
    colors = STATUS_COLORS.get(str(status).strip().lower())
    if colors:
        cell.fill = PatternFill("solid", fgColor=colors[0])
        cell.font = Font(bold=True, color=colors[1])


def list_sheet(wb, used, title, cols, keys, items, widths, L):
    if not items:
        return
    ws = wb.create_sheet(safe_name(title, used))
    ws["A1"] = title
    ws["A1"].font = TITLE_FONT
    header(ws, 3, [L.get(c, c) for c in cols], widths)
    for i, it in enumerate(items, 4):
        for j, k in enumerate(keys, 1):
            c = ws.cell(row=i, column=j, value=(status_label(it.get(k), L) if k == "status" else it.get(k)) if isinstance(it, dict) else it)
            c.alignment = WRAP
            if k == "status":
                paint_status(c, it.get(k))
    ws.freeze_panes = "A4"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--out", default="report.xlsx")
    args = ap.parse_args()
    spec, base, L = load_spec(args.spec)
    wb = Workbook()
    used: set = set()

    # Summary
    ws = wb.active
    ws.title = safe_name(L["summary"], used)
    ws.sheet_view.showGridLines = False
    ws["A1"] = spec.get("title", "")
    ws["A1"].font = TITLE_FONT
    ws["A2"] = spec.get("subtitle", "")
    ws["A2"].font = Font(italic=True, color="6B7280")
    meta = " · ".join(x for x in (f"{L['prepared_by']}: {spec['author']}" if spec.get("author") else "",
                                   f"{L['date']}: {spec['date']}" if spec.get("date") else "") if x)
    ws["A3"] = meta
    ws["A3"].font = Font(color="6B7280")
    widths = [5, 30, 44, 40, 40, 30, 28]
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    r = 5
    if spec.get("executive_summary"):
        ws.cell(row=r, column=1, value=L["executive_summary"]).font = H2_FONT
        r += 1
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=7)
        c = ws.cell(row=r, column=1, value=spec["executive_summary"])
        c.alignment = WRAP
        ws.row_dimensions[r].height = 15 * (len(spec["executive_summary"]) // 140 + 2)
        r += 2
    findings = spec.get("findings", [])
    if findings:
        ws.cell(row=r, column=1, value=L["findings"]).font = H2_FONT
        r += 1
        header(ws, r, ["#", L["finding"], L["what"], L["why"], L["action"], L["evidence"], L["confidence"]])
        for i, f in enumerate(findings, 1):
            r += 1
            vals = [i, f.get("title"), f.get("what"), f.get("why"), f.get("action"), f.get("evidence"), f.get("confidence")]
            longest = max(len(str(v or "")) for v in vals)
            for j, v in enumerate(vals, 1):
                c = ws.cell(row=r, column=j, value=v)
                c.alignment, c.border = WRAP, THIN
            ws.cell(row=r, column=2).font = Font(bold=True)
            conf = str(f.get("confidence", "")).lower()
            key = "good" if conf.startswith(("high", "yüksək")) else "warning" if conf.startswith(("medium", "orta")) else "bad" if conf.startswith(("low", "aşağı")) else ""
            paint_status(ws.cell(row=r, column=7), key)
            ws.row_dimensions[r].height = min(240, max(45, 14 * (longest // 34 + 2)))

    # KPIs
    kpis = spec.get("kpis", [])
    if kpis:
        ws = wb.create_sheet(safe_name(L["kpis"], used))
        ws["A1"] = L["kpis"]
        ws["A1"].font = TITLE_FONT
        header(ws, 3, [L["kpi"], L["value"], L["baseline"], L["change"], L["change_pct"], L["unit"], L["status"], L["note"]],
               [34, 16, 16, 16, 14, 12, 14, 50])
        for i, k in enumerate(kpis, 4):
            v, b = num(k.get("value")), num(k.get("baseline"))
            ws.cell(row=i, column=1, value=k.get("name")).font = Font(bold=True)
            ws.cell(row=i, column=2, value=v if v is not None else k.get("value"))
            ws.cell(row=i, column=3, value=b if b is not None else k.get("baseline"))
            if v is not None and b is not None:
                ws.cell(row=i, column=4, value=f"=B{i}-C{i}")
                ws.cell(row=i, column=5, value=f'=IF(C{i}=0,"",(B{i}-C{i})/C{i})').number_format = "0.0%"
            fmt = k.get("number_format", "#,##0.00" if (v or 0) % 1 else "#,##0")
            for col in (2, 3, 4):
                ws.cell(row=i, column=col).number_format = fmt
            ws.cell(row=i, column=6, value=k.get("unit"))
            paint_status(ws.cell(row=i, column=7, value=status_label(k.get("status"), L)), k.get("status"))
            ws.cell(row=i, column=8, value=k.get("note")).alignment = WRAP
        ws.freeze_panes = "A4"

    # Tables with native charts
    for t in spec.get("tables", []):
        df, pct_cols, ch = display_frame(t, table_frame(t, base))
        ws = wb.create_sheet(safe_name(t.get("name", "Table"), used))
        ws["A1"] = t.get("title", t.get("name", ""))
        ws["A1"].font = H2_FONT
        if t.get("note"):
            ws["A2"] = t["note"]
            ws["A2"].font = Font(italic=True, color="6B7280")
        start = 4
        header(ws, start, list(map(str, df.columns)))
        for i, row in enumerate(df.itertuples(index=False), start + 1):
            for j, v in enumerate(row, 1):
                c = ws.cell(row=i, column=j, value=None if (isinstance(v, float) and v != v) else (v.to_pydatetime() if hasattr(v, "to_pydatetime") else v))
                if df.columns[j - 1] in pct_cols:
                    c.number_format = "0.0%"
                elif isinstance(v, float):
                    c.number_format = t.get("number_format", "#,##0.00")
                elif isinstance(v, int):
                    c.number_format = t.get("number_format", "#,##0")
        for j, col in enumerate(df.columns, 1):
            width = max([len(str(col))] + [len(f"{x:,.2f}" if isinstance(x, float) else str(x)) for x in df[col].head(200)]) + 3
            ws.column_dimensions[get_column_letter(j)].width = min(45, max(10, width))
        last = start + len(df)
        if len(df) and len(df.columns) > 0:
            ref = f"A{start}:{get_column_letter(len(df.columns))}{last}"
            tbl = Table(displayName=f"Table{len(wb.sheetnames)}", ref=ref)
            tbl.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
            # Excel tables require unique string headers; style is enough otherwise
            if len(set(map(str, df.columns))) == len(df.columns):
                ws.add_table(tbl)
        ws.freeze_panes = ws.cell(row=start + 1, column=1)
        if ch and len(df):
            kind = ch.get("type", "bar")
            cols = list(map(str, df.columns))
            xi = cols.index(ch["x"]) + 1 if ch.get("x") in cols else 1
            ys = [cols.index(y) + 1 for y in ch.get("y", cols[1:2]) if y in cols]
            chart = {"line": LineChart, "pie": PieChart}.get(kind, BarChart)()
            if kind in ("bar", "column"):
                chart.type = "bar" if kind == "bar" else "col"
                if kind == "bar":
                    chart.x_axis.scaling.orientation = "maxMin"
            chart.title = ch.get("title", t.get("title", ""))
            chart.height, chart.width = ch.get("height", 9), ch.get("width", 18)
            cats = Reference(ws, min_col=xi, min_row=start + 1, max_row=last)
            for yi in ys[: 1 if kind == "pie" else 6]:
                chart.add_data(Reference(ws, min_col=yi, min_row=start, max_row=last), titles_from_data=True)
            chart.set_categories(cats)
            if kind == "line":
                for ser in chart.series:
                    ser.smooth = False
            if kind != "pie":
                chart.y_axis.number_format = ch.get("number_format", "#,##0")
                chart.y_axis.majorGridlines = None
                chart.x_axis.delete = False
                chart.x_axis.tickLblPos = "low"  # keep labels clear of negative bars
                chart.y_axis.delete = False
                if len(ys) == 1:
                    chart.legend = None
            ws.add_chart(chart, f"{get_column_letter(len(df.columns) + 2)}{start}")

    # Images (charts produced by scripts)
    imgs = spec.get("images", [])
    if imgs:
        try:
            from openpyxl.drawing.image import Image as XLImage
            ws = wb.create_sheet(safe_name(L["charts"], used))
            r = 1
            for im in imgs:
                p = Path(im["path"])
                p = p if p.is_absolute() else base / p
                if not p.exists():
                    print(f"image not found: {p}")
                    continue
                ws.cell(row=r, column=1, value=im.get("caption", p.name)).font = H2_FONT
                img = XLImage(str(p))
                scale = min(1.0, 720 / img.width)
                img.width, img.height = img.width * scale, img.height * scale
                ws.add_image(img, f"A{r + 1}")
                r += int(img.height / 20) + 4
        except ImportError:
            print("Pillow not installed: images skipped (pip install pillow)")

    list_sheet(wb, used, L["data_quality"], ["dimension", "status", "note"], ["dimension", "status", "note"],
               spec.get("data_quality", []), [28, 14, 80], L)
    al = [{"type": L["assumptions"], "text": a} for a in spec.get("assumptions", [])] + \
         [{"type": L["limitations"], "text": x} for x in spec.get("limitations", [])]
    if spec.get("methodology"):
        al.insert(0, {"type": L["methodology"], "text": spec["methodology"]})
    list_sheet(wb, used, L["assumptions_limitations"], ["", ""], ["type", "text"], al, [22, 110], L)
    list_sheet(wb, used, L["monitoring"], ["metric", "threshold", "frequency", "owner"],
               ["metric", "threshold", "frequency", "owner"], spec.get("monitoring", []), [34, 34, 16, 22], L)

    ds = spec.get("data_sheet")
    if ds:
        df = table_frame(ds, base)
        ws = wb.create_sheet(safe_name(ds.get("name", L["data"]), used))
        ws.append(list(map(str, df.columns)))
        for row in df.itertuples(index=False):
            ws.append([None if (isinstance(v, float) and v != v) else (v.to_pydatetime() if hasattr(v, "to_pydatetime") else v) for v in row])
        for j, _ in enumerate(df.columns, 1):
            ws.cell(row=1, column=j).fill, ws.cell(row=1, column=j).font = HEAD_FILL, HEAD_FONT
            ws.column_dimensions[get_column_letter(j)].width = 16
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    for sheet in wb.worksheets:  # print-friendly: landscape, fit to one page wide
        sheet.page_setup.orientation = "landscape"
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.fitToWidth, sheet.page_setup.fitToHeight = 1, 0

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    print(f"Saved {out} with sheets: {', '.join(wb.sheetnames)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
