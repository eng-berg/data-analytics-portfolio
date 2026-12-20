# Financial reporting and sales performance dashboard (Excel + pandas)

**Business question.** A US retailer sells four product lines across four regions with heavy discounting. Where does the profit actually come from, which region and category combinations are losing money, and how much of the revenue line is being eaten by discounts?

The report is built twice: as an Excel workbook driven by live formulas (SUMIFS, COUNTIFS, XLOOKUP, INDEX/MATCH, SUMPRODUCT) and as a pandas rebuild that runs anywhere.

## Headline numbers

| Metric | Value |
| --- | --- |
| Transaction rows analysed | 9,994 |
| Orders | 5,009 |
| Customers | 793 |
| Products | 1,862 |
| Revenue | USD 2,297,200.86 |
| Profit | USD 286,397.02 |
| Overall profit margin | 12.47% |
| Average order value | USD 458.61 |
| Average discount | 15.62% |
| Best month by revenue | 2018-11, USD 118,447.82 |
| Weakest month by revenue | 2015-02 |
| Best region by margin | West, 14.94% |
| Weakest region by margin | Central, 7.92% |

## Dataset

"Sample - Superstore", the public sample extract that ships with Tableau (US retail orders, 2015-2018). Tableau and Kaggle both require a sign-in, so `src/download_data.py` pulls the same CSV from a public GitHub mirror: <https://github.com/leonism/sample-superstore>

**Data quality note.** That mirror file has 10,800 rows: the 9,994 transaction rows, plus the workbook's People and Returns sheets appended as 806 rows with shifted columns (no order date, no sales). `src/data_prep.py` drops them, and the counts above are after cleaning. Date range of the clean data: 2015-01-03 to 2018-12-30. All money is US dollars.

## What was done

- Cleaned the file: parsed `Order Date` and `Ship Date`, dropped the 806 non-transaction rows, added profit margin, ship days, year and month.
- Built `excel/Financial_Reporting_Dashboard.xlsx` with openpyxl: a formatted Data table, a formula-driven monthly P&L, region and category matrices, an order lookup sheet, a dashboard of KPI formulas and two native Excel charts.
- Rebuilt the same numbers in pandas (`src/analysis.py`) and produced the charts below, so the analysis is reviewable without opening Excel.
- Kept a static `P&L_Snapshot` sheet in the workbook so the file is readable even before Excel recalculates the formulas.

## What the data shows

**The business is profitable but thin, and discounting is the reason.** Overall margin is 12.47% on USD 2.30M of revenue. Orders with no discount earn a 29.51% margin. At a 40%+ discount the margin is -77.4%. Discounts above 30% are not buying volume, they are buying losses.

**Furniture is the drag.** The Furniture category earns a 2.49% margin, against 17.04% for Office Supplies and 17.40% for Technology. Three sub-categories lose money: Tables, Bookcases and Supplies, together -USD 22,387.14. Copiers is the single most profitable sub-category.

**Central region underperforms everywhere.** Central's margin is 7.92% against 14.94% in West, and its Furniture line runs at -1.8%. The West wins on Office Supplies (23.8%) and holds a healthy 17.6% in Technology.

**Growth is real but slowing.** Revenue rose from USD 484,247.50 in 2015 to USD 733,215.26 in 2018. November 2018 is the strongest month at USD 118,447.82, and February 2015 the weakest.

## Charts

![Monthly revenue and profit margin](charts/01_monthly_revenue_margin.png)

![Profit margin by region and category](charts/02_region_category_margin.png)

![Discount versus margin](charts/03_discount_vs_margin.png)

![Sub-category profit](charts/04_subcategory_profit.png)

![Annual revenue and growth](charts/05_annual_growth.png)

## The Excel workbook

`excel/Financial_Reporting_Dashboard.xlsx` has seven sheets:

| Sheet | Contents |
| --- | --- |
| Read_Me | What each sheet does, the formulas used, and the steps to insert a native PivotTable |
| Data | 9,994 cleaned order lines as an Excel table, 18 columns, filters and frozen header |
| Monthly_PnL | Revenue, profit, margin, order lines, month-over-month growth and cumulative revenue, all as SUMIFS and COUNTIFS over Data, plus a revenue and margin chart |
| Region_Category | Revenue, profit and margin matrices by region and category, with a colour scale on the margin block |
| Order_Lookup | Type an Order ID in B3 and XLOOKUP pulls the customer, segment, region, category, sales and profit. Column C does the same with INDEX/MATCH for older Excel versions |
| Dashboard | KPI formulas (SUM, SUMPRODUCT distinct counts, INDEX/MATCH best and worst), two native charts |
| P&L_Snapshot | Static monthly values written by `src/analysis.py` |

Two practical notes:

- **XLOOKUP needs Excel 365, Excel 2021 or Google Sheets.** It is wrapped in IFERROR, so older versions show a blank instead of an error, and the INDEX/MATCH column always works.
- **Formulas recalculate when you open the file.** openpyxl writes the formulas without cached results, so the workbook is saved with full recalculation on load. The `P&L_Snapshot` sheet holds the static numbers for quick previews.
- **There is no native PivotTable.** openpyxl cannot create one; the pivot-style summaries are SUMIFS matrices, and Read_Me lists the five steps to add a real PivotTable on top of the Data table in Excel.

## Repository layout

```
03_excel_financial_reporting/
├── src/data_prep.py         cleaning shared by both builds
├── src/build_workbook.py    writes excel/Financial_Reporting_Dashboard.xlsx
├── src/analysis.py          pandas rebuild, writes charts/ and outputs/
├── excel/                   the generated workbook
├── data/sample/             2,000-row sample (committed)
├── charts/                  PNG charts
└── outputs/                 CSV tables and summary_metrics.json
```

## How to run

```bash
pip install -r requirements.txt
python src/download_data.py     # downloads the Superstore CSV
python src/analysis.py          # pandas rebuild, charts, outputs
python src/build_workbook.py    # rebuilds the Excel workbook
```

With `data/raw/` empty the scripts fall back to the committed 2,000-row sample and print a warning.
