# Brazilian e-commerce: sales, delivery and customer experience

**Business question.** A Brazilian marketplace sells across 27 states and 73 product categories, but delivery times vary from one week to more than a month depending on where the customer lives. Which categories and states actually drive revenue, how reliable is delivery, and what does a late delivery cost in customer satisfaction?

The answer is built three ways from the same data: a Power BI report, a Python analysis, and SQL KPI queries. The Python and SQL parts run end to end on their own, so the project is reproducible without Power BI.

## Headline numbers

| Metric | Value |
| --- | --- |
| Orders | 99,441 |
| Delivered orders | 96,470 |
| Revenue (all payments, BRL) | 16,008,872.12 |
| Average order value | BRL 160.99 |
| Median delivery time | 10.22 days |
| Orders delivered after the estimated date | 8.11% |
| Mean review score | 4.086 out of 5 |
| Five-star reviews | 57.78% |
| Top category by revenue | health_beauty, BRL 1,258,681.34 |

## Dataset

Olist Brazilian E-Commerce Public Dataset, published by Olist on Kaggle: <https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce>

The same nine CSV files are mirrored in Olist's own public GitHub repository, which is what `src/download_data.py` uses so no Kaggle account is needed: <https://github.com/olist/work-at-olist-data/tree/master/datasets>

Real row counts, read from the files (header excluded):

| File | Rows |
| --- | --- |
| olist_orders_dataset.csv | 99,441 |
| olist_order_items_dataset.csv | 112,650 |
| olist_order_payments_dataset.csv | 103,886 |
| olist_order_reviews_dataset.csv | 99,224 |
| olist_customers_dataset.csv | 99,441 |
| olist_products_dataset.csv | 32,951 |
| olist_sellers_dataset.csv | 3,095 |
| product_category_name_translation.csv | 71 |

Order dates run from 2016-09-04 to 2018-10-17. All money is Brazilian reais (BRL). The geolocation file (1,000,163 rows) is not used here, so it is not downloaded.

## What was done

- Loaded the eight files into pandas, parsed the five order timestamps, and derived order-level revenue from the payments table (an order can be split across several payment rows).
- Built a delivery table from delivered orders only: delivery days from purchase, and late days against the estimated date.
- Joined the translation table so category names are in English.
- Computed the monthly sales trend, category and state performance, delivery time distribution, the late-delivery rate by state, the link between delay and review score, and the payment method mix.
- Wrote the same KPIs as SQL in `sql/business_kpis.sql`, run by `src/run_sql.py` against a SQLite copy of the tables.
- Documented the Power BI star schema and DAX measures in `powerbi/` so the report can be rebuilt in Power BI Desktop.

## What the data shows

**Revenue grew steadily, then flattened.** Monthly revenue climbs from BRL 0.13M in January 2017 to a peak of BRL 1,194,882.80 in November 2017 (Black Friday), holds around BRL 1.0M through 2018, and ends at BRL 1.03M in August 2018. The last two months of the file are incomplete, so the trend chart stops at August 2018.

**Health and beauty leads, but no category dominates.** health_beauty brings BRL 1,258,681.34 (9.26% of item revenue), followed by watches_gifts at BRL 1,205,005.68 and bed_bath_table at BRL 1,036,988.68. The top ten categories are spread across the range, so this is a long-tail catalogue rather than a few hero products.

**Delivery is the weak point, and it is concentrated in the north.** The median order arrives in 10.22 days and 8.11% arrive after the estimated date. Among the twelve states with the most orders, Ceará (CE) has the highest late rate, while São Paulo (SP) handles 40,494 delivered orders at 5.89% late and a 7.2 day median. The pattern is geography, not product: the further from the São Paulo distribution hub, the worse the service.

**Late delivery destroys review scores.** Orders that arrive on time or early average 4.294 (88,653 reviews). One to three days late drops to 3.765 (2,651), four to seven days late to 2.316 (1,777), and eight or more days late to 1.731 (3,272). A late parcel costs roughly two and a half stars, which is far more than any product attribute moves the score.

**Card payments dominate.** Credit cards carry 78.34% of payment value, boleto 17.92%, vouchers 2.37% and debit cards 1.36%.

## Charts

![Monthly revenue and orders](charts/01_monthly_revenue_orders.png)

![Top categories by revenue](charts/02_top_categories_revenue.png)

![Delivery time distribution](charts/03_delivery_days_distribution.png)

![Late delivery rate by state](charts/04_late_delivery_rate_by_state.png)

![Review score by delivery delay](charts/05_review_score_by_delay.png)

![Payment method mix](charts/06_payment_method_mix.png)

## Dashboard

![Dashboard overview](charts/dashboard_overview.png)

This is a dashboard built in Python with matplotlib (`src/build_dashboard.py`), not a Power BI screenshot. It reads the same Olist files and runs the same calculations as `src/analysis.py`, so the numbers on the image are the numbers in the table at the top of this README: revenue, average order value, median delivery days, late delivery rate and mean review score across the top, then the monthly trend, top categories, late delivery by state and review score by delay underneath. Running the script regenerates the image at 200 dpi.

The Power BI version of the same report is documented in `powerbi/`: the star schema and relationships, the real DAX measures in `powerbi/dax_measures.dax`, and the page-by-page build steps. That folder is the blueprint for rebuilding this dashboard in Power BI Desktop; the Python image above is what runs in this repository.

## Repository layout

```
01_olist_ecommerce_powerbi/
├── src/download_data.py     download the eight CSVs into data/raw/
├── src/analysis.py          the Python analysis, writes charts/ and outputs/
├── src/run_sql.py           build SQLite and run sql/business_kpis.sql
├── src/build_dashboard.py   renders charts/dashboard_overview.png
├── sql/business_kpis.sql    six KPI queries
├── powerbi/                 data model, DAX measures, build guide
├── data/sample/             3,000-row samples of each file (committed)
├── charts/                  PNG charts produced by analysis.py
└── outputs/                 CSV tables and summary_metrics.json
```

## How to run

```bash
pip install -r requirements.txt
python src/download_data.py     # downloads the eight CSVs (about 60 MB)
python src/analysis.py          # charts/ and outputs/
python src/run_sql.py           # builds data/olist.db and runs the SQL
python src/build_dashboard.py   # renders charts/dashboard_overview.png
```

If `data/raw/` is empty the scripts fall back to the 3,000-row samples in `data/sample/` and print a warning. The numbers will then differ from the ones above; the sample exists so the code runs straight after cloning.
