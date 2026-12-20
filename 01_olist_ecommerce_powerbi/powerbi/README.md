# Power BI build guide

The Python and SQL in this folder reproduce the analysis. This guide rebuilds it as a Power BI report, which is the part that goes on the CV.

## 1. Data model

Import the eight CSVs from `data/raw/` (Get Data > Text/CSV). In Power Query:

- Set `order_purchase_timestamp`, `order_approved_at`, `order_delivered_carrier_date`, `order_delivered_customer_date` and `order_estimated_delivery_date` to Date/Time.
- Set `price`, `freight_value` and `payment_value` to Decimal Number.
- Merge `product_category_name_translation` into `products` to get `product_category_name_english`.
- Add a Date table: `DimDate = CALENDAR(DATE(2016,1,1), DATE(2018,12,31))`, then mark it as the date table.

Relationships (all single direction, one to many):

| From | To | Key |
| --- | --- | --- |
| customers | orders | customer_id |
| orders | order_items | order_id |
| orders | payments | order_id |
| orders | reviews | order_id |
| products | order_items | product_id |
| sellers | order_items | seller_id |
| DimDate[Date] | orders[order_purchase_timestamp] | date |

## 2. Calculated columns

```dax
Delivery Days =
DATEDIFF ( orders[order_purchase_timestamp], orders[order_delivered_customer_date], DAY )

Late Days =
DATEDIFF ( orders[order_estimated_delivery_date], orders[order_delivered_customer_date], DAY )

Delivery Status =
SWITCH ( TRUE (),
    ISBLANK ( orders[order_delivered_customer_date] ), "In transit",
    orders[Late Days] > 0, "Late",
    "On time"
)
```

## 3. Measures

`dax_measures.dax` holds the full list. The core ones:

```dax
Total Revenue = SUM ( payments[payment_value] )
Total Orders = DISTINCTCOUNT ( orders[order_id] )
Average Order Value = DIVIDE ( [Total Revenue], [Total Orders] )
Late Delivery Rate = DIVIDE ( CALCULATE ( [Total Orders], orders[Delivery Status] = "Late" ), [Delivered Orders] )
Average Delivery Days = CALCULATE ( AVERAGE ( orders[Delivery Days] ), orders[order_delivered_customer_date] <> BLANK () )
Average Review Score = AVERAGE ( reviews[review_score] )
Revenue MoM % =
VAR CurrentMonth = [Total Revenue]
VAR PreviousMonth = CALCULATE ( [Total Revenue], DATEADD ( DimDate[Date], -1, MONTH ) )
RETURN DIVIDE ( CurrentMonth - PreviousMonth, PreviousMonth )
```

## 4. Report pages

1. **Executive overview**: KPI cards (revenue, orders, AOV, average review score), a monthly revenue and orders line chart with the date slicer, and a filled map of revenue by customer state.
2. **Delivery performance**: late delivery rate by state (bar), delivery days distribution (column), a scatter of average delivery days against average review score by state.
3. **Category analysis**: revenue by category (bar), a treemap of category share, and a matrix of category by state with conditional formatting.
4. **Customer experience**: review score by delivery status (clustered column), review volume trend, and a decomposition tree from state to category to review score.

## 5. Screenshots

Save each page as PNG into `powerbi/screenshots/` using these names, then uncomment the image block in the project README:

- `01_executive_overview.png`
- `02_delivery_performance.png`
- `03_category_analysis.png`

Use View > Page view > Actual size before capturing so the layout is not cropped.
