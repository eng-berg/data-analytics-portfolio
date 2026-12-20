#!/usr/bin/env python3
"""Build excel/Financial_Reporting_Dashboard.xlsx from the Superstore data.

    python src/download_data.py
    python src/build_workbook.py

The workbook is formula driven: every number on Monthly_PnL, Region_Category,
Order_Lookup and Dashboard is a live SUMIFS / COUNTIFS / SUMPRODUCT / XLOOKUP
formula over the Data sheet, so it recalculates when the data changes.

openpyxl cannot create a native Excel PivotTable (that is a Microsoft
proprietary object), so the pivot-style summaries are built with SUMIFS and the
Read_Me sheet documents the two-minute steps to insert a native PivotTable on
top of the Data table.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

from data_prep import EXCEL_COLUMNS, load_clean

BASE = Path(__file__).resolve().parents[1]
EXCEL = BASE / "excel"
EXCEL.mkdir(exist_ok=True)
OUTFILE = EXCEL / "Financial_Reporting_Dashboard.xlsx"

NAVY = "1F3B73"
TEAL = "2A9D8F"
LIGHT = "EAF0F7"
GREY_FILL = "F2F2F2"

MONEY = '#,##0.00'
PCT = '0.0%'
INT = '#,##0'

thin = Side(style="thin", color="D9D9D9")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)


def style_header(ws, row: int, first_col: int, last_col: int) -> None:
    for col in range(first_col, last_col + 1):
        c = ws.cell(row=row, column=col)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER


def title(ws, text: str, subtitle: str = "") -> None:
    ws["A1"] = text
    ws["A1"].font = Font(size=14, bold=True, color=NAVY)
    if subtitle:
        ws["A2"] = subtitle
        ws["A2"].font = Font(size=9, italic=True, color="595959")


def build() -> Path:
    df, n_raw = load_clean()
    n = len(df)
    last = n + 1  # last data row on the Data sheet

    # column letters on the Data sheet
    col = {name: get_column_letter(i + 1) for i, name in enumerate(EXCEL_COLUMNS)}
    c_order, c_date = col["Order ID"], col["Order Date"]
    c_cust, c_region = col["Customer ID"], col["Region"]
    c_cat, c_sales, c_profit = col["Category"], col["Sales"], col["Profit"]

    wb = Workbook()

    # ==================================================================== Read_Me
    ws = wb.active
    ws.title = "Read_Me"
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 105
    title(ws, "Financial reporting and sales performance dashboard",
          "Superstore retail extract, 2015-2018. Formula-driven workbook.")
    rows = [
        ("Data", f"{n:,} cleaned order lines, 18 columns, as an Excel table. All formulas point here."),
        ("Dashboard", "Headline KPIs (SUM, SUMPRODUCT distinct counts, INDEX/MATCH) and a region chart."),
        ("Monthly_PnL", "Monthly revenue, profit, margin, order lines, month-over-month growth, cumulative revenue. SUMIFS / COUNTIFS."),
        ("Region_Category", "Revenue, profit and margin matrices by region and category. SUMIFS with conditional formatting."),
        ("Order_Lookup", "Type an Order ID in cell B3 and every field is pulled by XLOOKUP, with an INDEX/MATCH fallback column."),
        ("P&L_Snapshot", "Static values from src/analysis.py so the file is readable before Excel recalculates."),
    ]
    r = 4
    ws.cell(row=r, column=1, value="Sheet").font = Font(bold=True, color="FFFFFF")
    ws.cell(row=r, column=1).fill = PatternFill("solid", fgColor=NAVY)
    ws.cell(row=r, column=2, value="What it contains").font = Font(bold=True, color="FFFFFF")
    ws.cell(row=r, column=2).fill = PatternFill("solid", fgColor=NAVY)
    for name, desc in rows:
        r += 1
        ws.cell(row=r, column=1, value=name).font = Font(bold=True)
        ws.cell(row=r, column=2, value=desc).alignment = Alignment(wrap_text=True, vertical="top")

    r += 2
    ws.cell(row=r, column=1, value="Formulas demonstrated").font = Font(bold=True, color=NAVY)
    for f, use in [
        ("SUMIFS", "revenue and profit by month, region and category"),
        ("COUNTIFS", "order lines per month"),
        ("SUMPRODUCT + COUNTIFS", "distinct order and customer counts"),
        ("XLOOKUP", "pulling a full order record from one Order ID"),
        ("INDEX / MATCH", "the same lookup, works in every Excel version"),
        ("IFERROR", "keeping empty months and missing lookups clean"),
        ("Conditional formatting", "colour scale on the margin matrix"),
    ]:
        r += 1
        ws.cell(row=r, column=1, value=f)
        ws.cell(row=r, column=2, value=use)

    r += 2
    ws.cell(row=r, column=1, value="Native PivotTable in two minutes").font = Font(bold=True, color=NAVY)
    for step in [
        "1. Select any cell inside the Data table (sheet Data).",
        "2. Insert > PivotTable > New worksheet.",
        "3. Rows: Order Date (grouped by Years and Months). Values: Sum of Sales, Sum of Profit.",
        "4. Add a calculated field Profit Margin = Profit / Sales, format as percentage.",
        "5. Second PivotTable: Rows Region, Columns Category, Values Sum of Sales.",
        "The SUMIFS sheets in this workbook reproduce those pivot tables without needing a refresh.",
    ]:
        r += 1
        ws.cell(row=r, column=2, value=step)

    r += 2
    ws.cell(row=r, column=1, value="Data source").font = Font(bold=True, color=NAVY)
    ws.cell(row=r, column=2, value=(
        f"Tableau's public 'Sample - Superstore' extract: {n_raw:,} raw rows read, "
        f"{n:,} transaction rows kept, 2015-01-03 to 2018-12-30. "
        "See the repository README for the download link.")).alignment = Alignment(wrap_text=True)
    ws.cell(row=r, column=2).font = Font(size=9)

    # ======================================================================= Data
    ws = wb.create_sheet("Data")
    ws.append(EXCEL_COLUMNS)
    style_header(ws, 1, 1, len(EXCEL_COLUMNS))
    for rec in df[EXCEL_COLUMNS].itertuples(index=False):
        row = []
        for name, value in zip(EXCEL_COLUMNS, rec):
            if name in ("Order Date", "Ship Date"):
                row.append(value.date() if hasattr(value, "date") else value)
            elif name == "Profit Margin":
                row.append(round(float(value), 6))
            else:
                row.append(value)
        ws.append(row)
    for r_ in range(2, last + 1):
        ws.cell(row=r_, column=col["Order Date"] and 2).number_format = "yyyy-mm-dd"
        ws.cell(row=r_, column=3).number_format = "yyyy-mm-dd"
        ws.cell(row=r_, column=14).number_format = MONEY
        ws.cell(row=r_, column=15).number_format = INT
        ws.cell(row=r_, column=16).number_format = '0%'
        ws.cell(row=r_, column=17).number_format = MONEY
        ws.cell(row=r_, column=18).number_format = PCT
    ws.freeze_panes = "A2"
    table = Table(displayName="SuperstoreData", ref=f"A1:R{last}")
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True,
                                          showColumnStripes=False)
    ws.add_table(table)
    widths = {"A": 18, "B": 12, "C": 12, "D": 13, "E": 12, "F": 20, "G": 10, "H": 9,
              "I": 14, "J": 15, "K": 15, "L": 16, "M": 45, "N": 11, "O": 9, "P": 9,
              "Q": 11, "R": 12}
    for k, v in widths.items():
        ws.column_dimensions[k].width = v

    # ================================================================ Monthly_PnL
    monthly = (df.groupby("YearMonth")
                 .agg(revenue=("Sales", "sum"), profit=("Profit", "sum"),
                      order_lines=("Order ID", "size"))
                 .reset_index())
    ws = wb.create_sheet("Monthly_PnL")
    title(ws, "Monthly profit and loss",
          "Every figure is a live SUMIFS / COUNTIFS formula over the Data sheet.")
    headers = ["Month", "Revenue (USD)", "Profit (USD)", "Profit Margin", "Order Lines",
               "Avg Line Value", "MoM Revenue Growth", "Cumulative Revenue"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=4, column=i, value=h)
    style_header(ws, 4, 1, len(headers))

    first_row = 5
    for i, m in enumerate(monthly["YearMonth"]):
        row = first_row + i
        y, mo = int(m[:4]), int(m[5:7])
        ny, nm = (y + 1, 1) if mo == 12 else (y, mo + 1)
        lo = f'">="&DATE({y},{mo},1)'
        hi = f'"<"&DATE({ny},{nm},1)'
        ws.cell(row=row, column=1, value=m)
        ws.cell(row=row, column=2,
                value=f"=SUMIFS(Data!${c_sales}$2:${c_sales}${last},"
                      f"Data!${c_date}$2:${c_date}${last},{lo},"
                      f"Data!${c_date}$2:${c_date}${last},{hi})")
        ws.cell(row=row, column=3,
                value=f"=SUMIFS(Data!${c_profit}$2:${c_profit}${last},"
                      f"Data!${c_date}$2:${c_date}${last},{lo},"
                      f"Data!${c_date}$2:${c_date}${last},{hi})")
        ws.cell(row=row, column=4, value=f'=IFERROR(C{row}/B{row},"")')
        ws.cell(row=row, column=5,
                value=f"=COUNTIFS(Data!${c_date}$2:${c_date}${last},{lo},"
                      f"Data!${c_date}$2:${c_date}${last},{hi})")
        ws.cell(row=row, column=6, value=f'=IFERROR(B{row}/E{row},"")')
        if i == 0:
            ws.cell(row=row, column=7, value="")
        else:
            ws.cell(row=row, column=7, value=f'=IFERROR((B{row}-B{row-1})/B{row-1},"")')
        ws.cell(row=row, column=8, value=f"=SUM($B${first_row}:B{row})")
        for c_ in (2, 3, 6, 8):
            ws.cell(row=row, column=c_).number_format = MONEY
        ws.cell(row=row, column=4).number_format = PCT
        ws.cell(row=row, column=7).number_format = PCT
        ws.cell(row=row, column=5).number_format = INT
    last_month_row = first_row + len(monthly) - 1
    total_row = last_month_row + 1
    ws.cell(row=total_row, column=1, value="Total")
    for c_ in (2, 3, 5):
        letter = get_column_letter(c_)
        ws.cell(row=total_row, column=c_,
                value=f"=SUM({letter}{first_row}:{letter}{last_month_row})")
    ws.cell(row=total_row, column=4, value=f"=IFERROR(C{total_row}/B{total_row},\"\")")
    for c_ in range(1, 9):
        cell = ws.cell(row=total_row, column=c_)
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor=LIGHT)
    for c_ in (2, 3, 6, 8):
        ws.cell(row=total_row, column=c_).number_format = MONEY
    ws.cell(row=total_row, column=4).number_format = PCT
    ws.cell(row=total_row, column=5).number_format = INT
    for i, w in enumerate([12, 15, 14, 13, 12, 14, 20, 20], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    bar = BarChart()
    bar.type = "col"
    bar.title = "Monthly revenue and profit margin"
    bar.add_data(Reference(ws, min_col=2, min_row=4, max_row=last_month_row), titles_from_data=True)
    bar.set_categories(Reference(ws, min_col=1, min_row=first_row, max_row=last_month_row))
    bar.y_axis.title = "Revenue (USD)"
    bar.x_axis.title = "Month"
    line = LineChart()
    line.add_data(Reference(ws, min_col=4, min_row=4, max_row=last_month_row), titles_from_data=True)
    line.y_axis.axId = 200
    line.y_axis.title = "Profit margin"
    line.y_axis.crosses = "max"
    bar += line
    bar.height, bar.width = 9, 26
    ws.add_chart(bar, "J4")

    # ============================================================ Region_Category
    ws = wb.create_sheet("Region_Category")
    title(ws, "Revenue, profit and margin by region and category",
          "SUMIFS matrices - the same output a native PivotTable would give.")
    regions = sorted(df["Region"].dropna().unique().tolist())
    categories = sorted(df["Category"].dropna().unique().tolist())
    last_cat_col = get_column_letter(1 + len(categories))
    total_col = get_column_letter(2 + len(categories))

    rev_label = 4
    rev_hdr = rev_label + 1
    rev_first = rev_hdr + 1
    rev_last = rev_first + len(regions) - 1
    rev_total = rev_last + 1

    pro_label = rev_total + 3
    pro_hdr = pro_label + 1
    pro_first = pro_hdr + 1
    pro_last = pro_first + len(regions) - 1
    pro_total = pro_last + 1

    mar_label = pro_total + 3
    mar_hdr = mar_label + 1
    mar_first = mar_hdr + 1
    mar_last = mar_first + len(regions) - 1
    mar_total = mar_last + 1

    def write_header(hdr: int) -> None:
        ws.cell(row=hdr, column=1, value="Region")
        for j, cat in enumerate(categories):
            ws.cell(row=hdr, column=2 + j, value=cat)
        ws.cell(row=hdr, column=2 + len(categories), value="Total")
        style_header(ws, hdr, 1, 2 + len(categories))

    def sumifs(value_col: str, row: int, header_row: int, cat_letter: str) -> str:
        return (f"=SUMIFS(Data!${value_col}$2:${value_col}${last},"
                f"Data!${c_region}$2:${c_region}${last},$A{row},"
                f"Data!${c_cat}$2:${c_cat}${last},{cat_letter}${header_row})")

    # revenue block
    ws.cell(row=rev_label, column=1, value="Revenue (USD)").font = Font(bold=True, color=NAVY, size=11)
    write_header(rev_hdr)
    for i, region in enumerate(regions):
        row = rev_first + i
        ws.cell(row=row, column=1, value=region).font = Font(bold=True)
        for j in range(len(categories)):
            cl = get_column_letter(2 + j)
            c = ws.cell(row=row, column=2 + j, value=sumifs(c_sales, row, rev_hdr, cl))
            c.number_format = MONEY
        c = ws.cell(row=row, column=2 + len(categories),
                    value=f"=SUM(B{row}:{last_cat_col}{row})")
        c.number_format = MONEY
        c.font = Font(bold=True)
    ws.cell(row=rev_total, column=1, value="Total").font = Font(bold=True)
    for j in range(len(categories) + 1):
        cl = get_column_letter(2 + j)
        c = ws.cell(row=rev_total, column=2 + j,
                    value=f"=SUM({cl}{rev_first}:{cl}{rev_last})")
        c.number_format = MONEY
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor=LIGHT)

    # profit block
    ws.cell(row=pro_label, column=1, value="Profit (USD)").font = Font(bold=True, color=NAVY, size=11)
    write_header(pro_hdr)
    for i, region in enumerate(regions):
        row = pro_first + i
        ws.cell(row=row, column=1, value=region).font = Font(bold=True)
        for j in range(len(categories)):
            cl = get_column_letter(2 + j)
            c = ws.cell(row=row, column=2 + j, value=sumifs(c_profit, row, pro_hdr, cl))
            c.number_format = MONEY
        c = ws.cell(row=row, column=2 + len(categories),
                    value=f"=SUM(B{row}:{last_cat_col}{row})")
        c.number_format = MONEY
        c.font = Font(bold=True)
    ws.cell(row=pro_total, column=1, value="Total").font = Font(bold=True)
    for j in range(len(categories) + 1):
        cl = get_column_letter(2 + j)
        c = ws.cell(row=pro_total, column=2 + j,
                    value=f"=SUM({cl}{pro_first}:{cl}{pro_last})")
        c.number_format = MONEY
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor=LIGHT)

    # margin block, straight from the two blocks above
    ws.cell(row=mar_label, column=1, value="Profit margin").font = Font(bold=True, color=NAVY, size=11)
    write_header(mar_hdr)
    for i, region in enumerate(regions):
        row = mar_first + i
        ws.cell(row=row, column=1, value=region).font = Font(bold=True)
        for j in range(len(categories) + 1):
            cl = get_column_letter(2 + j)
            c = ws.cell(row=row, column=2 + j,
                        value=f"=IFERROR({cl}{pro_first + i}/{cl}{rev_first + i},0)")
            c.number_format = PCT
    ws.cell(row=mar_total, column=1, value="Total").font = Font(bold=True)
    for j in range(len(categories) + 1):
        cl = get_column_letter(2 + j)
        c = ws.cell(row=mar_total, column=2 + j,
                    value=f"=IFERROR({cl}{pro_total}/{cl}{rev_total},0)")
        c.number_format = PCT
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor=LIGHT)

    ws.conditional_formatting.add(
        f"B{mar_first}:{last_cat_col}{mar_last}",
        ColorScaleRule(start_type="num", start_value=-0.1, start_color="F8696B",
                       mid_type="num", mid_value=0.12, mid_color="FFEB84",
                       end_type="num", end_value=0.3, end_color="63BE7B"))
    ws.column_dimensions["A"].width = 14
    for j in range(len(categories) + 1):
        ws.column_dimensions[get_column_letter(2 + j)].width = 17

    # ================================================================ Order_Lookup
    ws = wb.create_sheet("Order_Lookup")
    title(ws, "Order lookup", "Change the Order ID in cell B3 - the record follows.")
    ws["A3"] = "Order ID"
    ws["A3"].font = Font(bold=True)
    ws["B3"] = str(df["Order ID"].iloc[0])
    ws["B3"].fill = PatternFill("solid", fgColor="FFF2CC")
    ws["B3"].font = Font(bold=True)
    ws["A4"] = "Field"
    ws["B4"] = "XLOOKUP (Excel 365 / 2021)"
    ws["C4"] = "INDEX + MATCH (all versions)"
    style_header(ws, 4, 1, 3)
    fields = [("Customer Name", col["Customer Name"]), ("Segment", col["Segment"]),
              ("Region", col["Region"]), ("State", col["State"]),
              ("Category", col["Category"]), ("Sub-Category", col["Sub-Category"]),
              ("Sales", col["Sales"]), ("Profit", col["Profit"])]
    for i, (label, letter) in enumerate(fields):
        row = 5 + i
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        ws.cell(row=row, column=2,
                value=f'=IFERROR(XLOOKUP($B$3,Data!${c_order}$2:${c_order}${last},'
                      f'Data!${letter}$2:${letter}${last}),"not found")')
        ws.cell(row=row, column=3,
                value=f'=IFERROR(INDEX(Data!${letter}$2:${letter}${last},'
                      f'MATCH($B$3,Data!${c_order}$2:${c_order}${last},0)),"not found")')
        if label in ("Sales", "Profit"):
            ws.cell(row=row, column=2).number_format = MONEY
            ws.cell(row=row, column=3).number_format = MONEY
    ws["A14"] = ("XLOOKUP needs Excel 365 / 2021 or Google Sheets. Column C gives the same "
                 "answer with INDEX + MATCH for older Excel versions.")
    ws["A14"].font = Font(size=9, italic=True, color="595959")
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 32
    ws.column_dimensions["C"].width = 32

    # =================================================================== Dashboard
    ws = wb.create_sheet("Dashboard")
    title(ws, "Sales performance dashboard",
          "KPIs recalculate from the Data sheet. Distinct counts use SUMPRODUCT + COUNTIFS.")
    REV_ROW, PRO_ROW, MAR_ROW = 5, 6, 7
    ORD_ROW, CUST_ROW, AOV_ROW = 8, 9, 10
    kpis = [
        ("Total revenue (USD)", f"=SUM(Data!${c_sales}$2:${c_sales}${last})", MONEY),
        ("Total profit (USD)", f"=SUM(Data!${c_profit}$2:${c_profit}${last})", MONEY),
        ("Overall profit margin", f"=IFERROR(B{PRO_ROW}/B{REV_ROW},\"\")", PCT),
        ("Distinct orders", f"=SUMPRODUCT(1/COUNTIFS(Data!${c_order}$2:${c_order}${last},"
                            f"Data!${c_order}$2:${c_order}${last}))", INT),
        ("Distinct customers", f"=SUMPRODUCT(1/COUNTIFS(Data!${c_cust}$2:${c_cust}${last},"
                               f"Data!${c_cust}$2:${c_cust}${last}))", INT),
        ("Average order value (USD)", f"=IFERROR(B{REV_ROW}/B{ORD_ROW},\"\")", MONEY),
        ("Average discount", f"=AVERAGE(Data!${col['Discount']}$2:${col['Discount']}${last})", PCT),
        ("Best month by revenue",
         f"=INDEX(Monthly_PnL!$A${first_row}:$A${last_month_row},"
         f"MATCH(MAX(Monthly_PnL!$B${first_row}:$B${last_month_row}),"
         f"Monthly_PnL!$B${first_row}:$B${last_month_row},0))", None),
        ("Weakest month by revenue",
         f"=INDEX(Monthly_PnL!$A${first_row}:$A${last_month_row},"
         f"MATCH(MIN(Monthly_PnL!$B${first_row}:$B${last_month_row}),"
         f"Monthly_PnL!$B${first_row}:$B${last_month_row},0))", None),
        ("Best region by margin",
         f"=INDEX(Region_Category!$A${mar_first}:$A${mar_last},"
         f"MATCH(MAX(Region_Category!${total_col}${mar_first}:${total_col}${mar_last}),"
         f"Region_Category!${total_col}${mar_first}:${total_col}${mar_last},0))", None),
        ("Weakest region by margin",
         f"=INDEX(Region_Category!$A${mar_first}:$A${mar_last},"
         f"MATCH(MIN(Region_Category!${total_col}${mar_first}:${total_col}${mar_last}),"
         f"Region_Category!${total_col}${mar_first}:${total_col}${mar_last},0))", None),
    ]
    ws["A4"] = "Metric"
    ws["B4"] = "Value"
    style_header(ws, 4, 1, 2)
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 18
    for i, (label, formula, fmt) in enumerate(kpis):
        row = 5 + i
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        c = ws.cell(row=row, column=2, value=formula)
        if fmt:
            c.number_format = fmt
        c.font = Font(bold=True, color=NAVY)

    region_chart = BarChart()
    region_chart.type = "bar"
    region_chart.title = "Revenue by region (USD)"
    region_chart.add_data(
        Reference(wb["Region_Category"], min_col=2 + len(categories),
                  min_row=rev_first - 1, max_row=rev_total - 1), titles_from_data=True)
    region_chart.set_categories(
        Reference(wb["Region_Category"], min_col=1, min_row=rev_first, max_row=rev_total - 1))
    region_chart.y_axis.numFmt = '#,##0'
    region_chart.height, region_chart.width = 8, 16
    region_chart.legend = None
    ws.add_chart(region_chart, "D4")

    cat_chart = BarChart()
    cat_chart.type = "col"
    cat_chart.title = "Revenue by category (USD)"
    cat_chart.add_data(
        Reference(wb["Region_Category"], min_row=rev_total, min_col=2,
                  max_col=1 + len(categories)), from_rows=True, titles_from_data=False)
    cat_chart.set_categories(
        Reference(wb["Region_Category"], min_col=2, max_col=1 + len(categories), min_row=rev_first - 1))
    cat_chart.y_axis.scaling.min = 0
    cat_chart.height, cat_chart.width = 8, 14
    cat_chart.legend = None
    ws.add_chart(cat_chart, "D21")

    # ============================================================== P&L_Snapshot
    ws = wb.create_sheet("P&L_Snapshot")
    title(ws, "Monthly P&L snapshot (static values)",
          "Written by src/analysis.py. Identical to Monthly_PnL after Excel recalculates.")
    snap_cols = ["Month", "Revenue (USD)", "Profit (USD)", "Profit Margin", "Order Lines",
                 "Avg Line Value"]
    ws.append([])
    ws.append(snap_cols)
    style_header(ws, 3, 1, len(snap_cols))
    for _, m in monthly.iterrows():
        ws.append([m["YearMonth"], round(float(m["revenue"]), 2), round(float(m["profit"]), 2),
                   round(float(m["profit"] / m["revenue"]), 6), int(m["order_lines"]),
                   round(float(m["revenue"] / m["order_lines"]), 2)])
    for r_ in range(4, 4 + len(monthly)):
        ws.cell(row=r_, column=2).number_format = MONEY
        ws.cell(row=r_, column=3).number_format = MONEY
        ws.cell(row=r_, column=4).number_format = PCT
        ws.cell(row=r_, column=6).number_format = MONEY
    for i, w in enumerate([12, 15, 14, 13, 12, 14], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # print setup: landscape, fit to one page wide, so the sheets print and
    # export to PDF without splitting columns across pages
    for sheet in wb.worksheets:
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.print_options.horizontalCentered = True

    wb.calculation.fullCalcOnLoad = True
    wb.save(OUTFILE)
    return OUTFILE


if __name__ == "__main__":
    path = build()
    print(f"wrote {path} ({path.stat().st_size / 1024:.0f} KB)")
