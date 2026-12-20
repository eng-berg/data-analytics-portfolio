# E-commerce business intelligence in SQL

**Business question.** Twelve questions a commercial team asks every month of a marketplace: how fast is revenue growing, which categories carry the business, how concentrated is revenue in a few sellers, how good is delivery by state, which customers are worth keeping, and where is the quality risk.

Everything is answered in SQL against the real Olist dataset loaded into SQLite, so every query in this repository runs and every result below came out of it.

## What is in here

`sql/02_analysis_queries.sql` holds twelve queries, each labelled with the technique it demonstrates:

| Query | Question | Technique |
| --- | --- | --- |
| q01 | Monthly revenue, order count, month-over-month growth, cumulative revenue | CTE, `LAG()`, running `SUM() OVER` |
| q02 | How order value is distributed, and which band carries revenue | CTE, `CASE` bucketing, window share of total |
| q03 | Category ranking with share of total and cumulative revenue | `RANK()`, `DENSE_RANK()`, cumulative window sum |
| q04 | Seller revenue concentration in quartiles, with average review score | `NTILE()`, two CTEs joined back |
| q05 | Delivery speed by state against the national average | window `AVG()` as a benchmark, `RANK()` |
| q06 | RFM segmentation of customers | `NTILE()` on recency and monetary, `CASE` scoring on frequency |
| q07 | Best selling product in every category | `ROW_NUMBER() OVER (PARTITION BY ...)` |
| q08 | Repeat purchase mix | CTE, bucketing, window share |
| q09 | Credit card instalment behaviour | filtered aggregate, window share |
| q10 | Categories above the average category revenue | scalar subquery in `WHERE` |
| q11 | Orders that were never reviewed, by month | correlated `NOT EXISTS` |
| q12 | Sellers with volume but weak reviews | `HAVING` on aggregated quality metrics |

## Headline results

| Metric | Value |
| --- | --- |
| Revenue, January 2017 to August 2018 | BRL 15,944,480.57 |
| Top category | health_beauty, 9.26% of item revenue |
| Revenue share of the top seller quartile (774 sellers) | 87.10% |
| National average delivery time | 17.89 days |
| Fastest state | SP, 8.76 days |
| Slowest state | AM, 26.43 days |
| Customers who ordered only once | 96.88% |
| Orders never reviewed | 768 |
| Sellers with 50+ orders and an average review under 4 | 20 |

## What the queries show

**Revenue concentration is extreme on both sides.** The top quartile of sellers takes 87.10% of revenue (BRL 11,838,586.20 across 774 sellers, 106.9 orders each on average). The bottom quartile takes 0.58%, and its average review score is 3.823 against 4.039 for the top quartile: the sellers doing the least business also disappoint the most.

**Big baskets carry the month.** Orders under BRL 50 are 17.01% of all orders but only 3.89% of revenue. Orders above BRL 500 are 4.32% of orders and 24.96% of revenue. A commercial team watching order counts alone would miss where the money is.

**Delivery is a geography problem.** The national average is 17.89 days. São Paulo is 9.13 days faster than that at 8.76 days, while Amazonas takes 26.43 days and Alagoas delivers 23.93% of orders late.

**Almost nobody comes back.** 96.88% of the 96,096 unique customers ordered exactly once, 2.86% twice, and 19 customers ordered five times or more. That is why the RFM "Champions" segment holds only 14 customers: an honest segmentation of a marketplace with a one-off purchase pattern. The revenue that does repeat is concentrated: 15,821 "Loyal high value" customers hold BRL 4.90M, and 14,941 "At risk" customers hold BRL 4.70M, so a win-back campaign has a defined target.

**Quality risk sits in a small group.** Twenty sellers have at least 50 orders and an average review below 4. The worst, with 114 orders, averages 2.20.

## Charts

![Monthly revenue growth](charts/01_monthly_revenue_growth.png)

![Order value bands](charts/02_order_value_bands.png)

![Category ranking](charts/03_category_ranking.png)

![RFM segments](charts/04_rfm_segments.png)

![Seller revenue quartiles](charts/05_seller_revenue_quartiles.png)

## Dataset

Olist Brazilian E-Commerce Public Dataset (Kaggle: <https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce>), pulled from Olist's public GitHub mirror so no Kaggle account is needed: <https://github.com/olist/work-at-olist-data/tree/master/datasets>

Loaded tables and real row counts: orders 99,441, order_items 112,650, payments 103,886, reviews 99,224, customers 99,441, products 32,951, sellers 3,095, category translation 71. Money is Brazilian reais.

Revenue here is summed over January 2017 to August 2018, the complete months in the file, which is why it reads BRL 15.94M rather than the BRL 16.01M all-time total used in project 1.

## Repository layout

```
02_olist_sql_bi/
├── sql/01_schema.sql            typed schema with keys and indexes
├── sql/02_analysis_queries.sql  the twelve queries
├── src/build_database.py        loads the CSVs into data/olist.db
├── src/run_queries.py           runs every query, saves results, builds the charts
├── data/sample/                 3,000-row samples (committed)
├── charts/                      PNG charts built from query results
└── outputs/                     one CSV per query plus summary_metrics.json
```

## How to run

```bash
pip install -r requirements.txt
python src/download_data.py     # downloads the eight CSVs
python src/build_database.py    # builds data/olist.db (about 5 seconds)
python src/run_queries.py       # runs the twelve queries and writes charts/ and outputs/
```

With `data/raw/` empty, the build falls back to the committed samples and prints a warning.
