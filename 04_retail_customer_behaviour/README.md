# Retail sales performance and customer behaviour (Python, pandas, NumPy, Matplotlib, Seaborn)

**Business question.** A UK online giftware retailer has two years of transaction data. Where is revenue coming from, do customers come back, who are the few customers carrying the business, and when do people actually shop?

## Headline numbers

| Metric | Value |
| --- | --- |
| Rows read (two sheets) | 1,067,371 |
| Sales lines after cleaning | 1,041,671 |
| Cancellation lines | 19,494 |
| Period | 2009-12-01 to 2011-12-09 |
| Gross revenue | GBP 20,972,968.14 |
| Cancelled revenue | GBP 1,526,667.86 |
| Net revenue | GBP 19,446,300.28 |
| Cancellation rate by value | 7.28% |
| Invoices | 40,078 |
| Identified customers | 5,878 |
| Countries | 43 |
| UK share of revenue | 85.21% |
| Peak month | 2011-11, GBP 1,509,496.33 |
| Average order value | GBP 523.30 |
| Median basket size | 149 items |
| Top 20% of customers, share of revenue | 77.24% |

## Dataset

Online Retail II, UCI Machine Learning Repository, dataset 502: <https://archive.ics.uci.edu/dataset/502/online+retail+ii>

It is the real transaction log of a UK registered online giftware retailer, delivered as one Excel workbook with two sheets: 525,461 rows for 2009-2010 and 541,910 rows for 2010-2011, 1,067,371 rows in total. Public and free, no sign-in. Money is pounds sterling.

Cleaning: rows with a missing invoice date are dropped, cancellations (invoice numbers starting with `C`) are separated out and counted rather than mixed into revenue, and revenue is `Quantity * Price` on positive quantity and price lines only. 236,122 sales lines have no customer ID, which is normal for this dataset and is why customer-level analysis uses the 5,878 identified customers.

## What was done

- Loaded both sheets, typed the dates and money columns, and split sales from cancellations.
- Monthly revenue trend with the seasonal peak marked.
- Country revenue mix.
- Cohort retention: customers grouped by the month of their first purchase, then the share still buying in each later month.
- RFM segmentation with quintile scores on recency, frequency and monetary value.
- Basket size distribution and the weekday by hour shopping heatmap.
- Revenue concentration curve (ABC / Pareto) across customers.
- All charts are produced by `src/analysis.py`; all numbers above come from `outputs/summary_metrics.json`.

## What the data shows

**The business is seasonal and the peak is in November.** Revenue climbs through the autumn and peaks at GBP 1,509,496.33 in November 2011, then falls back sharply in December as the Christmas cut-off passes. Both years show the same shape.

**It is a wholesale pattern, not a consumer one.** Average order value is GBP 523.30 and the median invoice contains 149 items. This is a trade supplier, so per-invoice metrics look large next to consumer retail.

**Retention is weak after month one.** The median cohort keeps 20.63% of its customers buying in month one, and by month six most cohorts are in the 5% to 15% range. There is a loyal core, but it is a minority.

**A small customer base pays the bills.** The top 20% of identified customers produce 77.24% of revenue. In RFM terms, 21.98% of customers are "Champions" and they generate 68.12% of revenue, while the "At risk" and "Hibernating" groups hold revenue that a win-back campaign could chase.

**Shopping happens on weekday mornings.** Thursday is the busiest day and 12:00 the busiest hour, with very little activity at weekends. That is a trade-buyer pattern: orders are placed during office hours.

## Charts

![Monthly revenue](charts/01_monthly_revenue.png)

![Country revenue](charts/02_country_revenue.png)

![Cohort retention](charts/03_cohort_retention.png)

![RFM segments](charts/04_rfm_segments.png)

![Basket size](charts/05_basket_size.png)

![Orders by day and hour](charts/06_orders_by_day_hour.png)

![Revenue concentration](charts/07_revenue_concentration.png)

## Repository layout

```
04_retail_customer_behaviour/
├── src/download_data.py   downloads the UCI workbook
├── src/analysis.py        cleaning, analysis, all seven charts
├── data/sample/           5,000-row sample (committed)
├── charts/                PNG charts
└── outputs/               CSV tables and summary_metrics.json
```

## How to run

```bash
pip install -r requirements.txt
python src/download_data.py     # downloads and unzips the workbook (about 45 MB)
python src/analysis.py          # charts and outputs, takes about a minute
```

With `data/raw/` empty the script falls back to the committed 5,000-row sample and prints a warning.
