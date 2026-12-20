-- Analysis queries for the Olist business intelligence report.
-- Technique used is named above each block. src/run_queries.py executes them in
-- order against data/olist.db and writes every result to outputs/.

-- name: q01_monthly_revenue_growth
-- Technique: CTE + LAG() and running SUM() OVER ()
WITH monthly AS (
    SELECT strftime('%Y-%m', o.order_purchase_timestamp) AS month,
           COUNT(DISTINCT o.order_id)                    AS orders,
           SUM(p.payment_value)                          AS revenue
    FROM orders o
    JOIN payments p ON p.order_id = o.order_id
    GROUP BY month
)
SELECT month,
       orders,
       ROUND(revenue, 2) AS revenue,
       ROUND(revenue - LAG(revenue) OVER (ORDER BY month), 2) AS revenue_change,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / LAG(revenue) OVER (ORDER BY month), 2)       AS mom_growth_pct,
       ROUND(SUM(revenue) OVER (ORDER BY month), 2)         AS cumulative_revenue
FROM monthly
WHERE month >= '2017-01' AND month <= '2018-08'
ORDER BY month;

-- name: q02_order_value_bands
-- Technique: CTE + CASE bucketing + window share of totals
WITH order_values AS (
    SELECT order_id, SUM(payment_value) AS order_value
    FROM payments
    GROUP BY order_id
)
SELECT CASE WHEN order_value <  50 THEN '1. under 50'
            WHEN order_value < 100 THEN '2. 50-99'
            WHEN order_value < 200 THEN '3. 100-199'
            WHEN order_value < 500 THEN '4. 200-499'
            ELSE                       '5. 500+' END                AS value_band,
       COUNT(*)                                                    AS orders,
       ROUND(AVG(order_value), 2)                                  AS avg_order_value,
       ROUND(SUM(order_value), 2)                                  AS revenue,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)          AS pct_orders,
       ROUND(100.0 * SUM(order_value) / SUM(SUM(order_value)) OVER (), 2) AS pct_revenue
FROM order_values
GROUP BY value_band
ORDER BY value_band;

-- name: q03_category_ranking
-- Technique: RANK() + DENSE_RANK() + cumulative window sum
WITH category_revenue AS (
    SELECT COALESCE(t.product_category_name_english, pr.product_category_name, 'unknown') AS category,
           COUNT(*)          AS items_sold,
           SUM(i.price)      AS revenue
    FROM order_items i
    JOIN products pr ON pr.product_id = i.product_id
    LEFT JOIN product_category_name_translation t
           ON t.product_category_name = pr.product_category_name
    GROUP BY category
)
SELECT RANK()       OVER (ORDER BY revenue DESC) AS revenue_rank,
       DENSE_RANK() OVER (ORDER BY revenue DESC) AS dense_rank,
       category,
       items_sold,
       ROUND(revenue, 2)                                    AS revenue,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 2)      AS pct_of_total,
       ROUND(SUM(revenue) OVER (ORDER BY revenue DESC), 2)   AS cumulative_revenue
FROM category_revenue
ORDER BY revenue DESC
LIMIT 15;

-- name: q04_seller_revenue_quartiles
-- Technique: NTILE() over a CTE, plus a separate review CTE joined back
WITH seller_revenue AS (
    SELECT seller_id,
           COUNT(DISTINCT order_id) AS orders,
           SUM(price)               AS revenue
    FROM order_items
    GROUP BY seller_id
),
scored AS (
    SELECT seller_id, orders, revenue,
           NTILE(4) OVER (ORDER BY revenue DESC) AS revenue_quartile
    FROM seller_revenue
),
seller_reviews AS (
    SELECT i.seller_id, AVG(r.review_score) AS avg_review
    FROM order_items i
    JOIN reviews r ON r.order_id = i.order_id
    GROUP BY i.seller_id
)
SELECT s.revenue_quartile,
       COUNT(*)                                                         AS sellers,
       ROUND(SUM(s.revenue), 2)                                         AS revenue,
       ROUND(100.0 * SUM(s.revenue) / (SELECT SUM(revenue) FROM seller_revenue), 2) AS pct_revenue,
       ROUND(AVG(s.orders), 1)                                          AS avg_orders,
       ROUND(AVG(sr.avg_review), 3)                                     AS avg_review_score
FROM scored s
LEFT JOIN seller_reviews sr ON sr.seller_id = s.seller_id
GROUP BY s.revenue_quartile
ORDER BY s.revenue_quartile;

-- name: q05_delivery_vs_national
-- Technique: window AVG() compared against each group (benchmarking)
WITH state_delivery AS (
    SELECT c.customer_state,
           COUNT(*) AS delivered_orders,
           AVG(julianday(o.order_delivered_customer_date)
               - julianday(o.order_purchase_timestamp)) AS avg_days,
           1.0 * SUM(CASE WHEN o.order_delivered_customer_date
                               > o.order_estimated_delivery_date
                          THEN 1 ELSE 0 END) / COUNT(*)     AS late_rate
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
    GROUP BY c.customer_state
)
SELECT customer_state,
       delivered_orders,
       ROUND(avg_days, 2)                        AS avg_delivery_days,
       ROUND(AVG(avg_days) OVER (), 2)           AS national_avg_days,
       ROUND(avg_days - AVG(avg_days) OVER (), 2) AS days_vs_national,
       ROUND(late_rate, 4)                       AS late_rate,
       RANK() OVER (ORDER BY avg_days)           AS speed_rank
FROM state_delivery
WHERE delivered_orders >= 100
ORDER BY avg_days;

-- name: q06_customer_rfm_segments
-- Technique: NTILE() scoring on recency, frequency and monetary value
WITH customer_orders AS (
    SELECT c.customer_unique_id,
           MAX(o.order_purchase_timestamp) AS last_order,
           COUNT(DISTINCT o.order_id)      AS frequency,
           SUM(p.payment_value)            AS monetary
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    JOIN payments p ON p.order_id = o.order_id
    GROUP BY c.customer_unique_id
),
scored AS (
    SELECT customer_unique_id,
           CAST(julianday((SELECT MAX(order_purchase_timestamp) FROM orders))
                - julianday(last_order) AS INTEGER) AS recency_days,
           frequency,
           monetary,
           NTILE(5) OVER (ORDER BY julianday((SELECT MAX(order_purchase_timestamp) FROM orders))
                                   - julianday(last_order) DESC) AS r_score,
           CASE WHEN frequency >= 10 THEN 5
                WHEN frequency >= 5  THEN 4
                WHEN frequency >= 3  THEN 3
                WHEN frequency = 2   THEN 2
                ELSE 1 END                                    AS f_score,
           NTILE(5) OVER (ORDER BY monetary ASC)              AS m_score
    FROM customer_orders
)
SELECT CASE WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
            WHEN r_score >= 4 AND m_score >= 4 THEN 'Loyal high value'
            WHEN r_score >= 4 AND f_score = 1  THEN 'New / promising'
            WHEN r_score <= 2 AND m_score >= 4 THEN 'At risk (high value)'
            WHEN r_score <= 2                  THEN 'Hibernating'
            ELSE                                    'Regular' END AS segment,
       COUNT(*)                                    AS customers,
       ROUND(AVG(monetary), 2)                     AS avg_spend,
       ROUND(SUM(monetary), 2)                     AS revenue,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_customers,
       ROUND(AVG(frequency), 2)                    AS avg_orders
FROM scored
GROUP BY segment
ORDER BY revenue DESC;

-- name: q07_top_product_per_category
-- Technique: ROW_NUMBER() partitioned by category
WITH product_revenue AS (
    SELECT COALESCE(t.product_category_name_english, pr.product_category_name, 'unknown') AS category,
           i.product_id,
           COUNT(*)     AS items_sold,
           SUM(i.price) AS revenue
    FROM order_items i
    JOIN products pr ON pr.product_id = i.product_id
    LEFT JOIN product_category_name_translation t
           ON t.product_category_name = pr.product_category_name
    GROUP BY category, i.product_id
),
ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC) AS rn
    FROM product_revenue
)
SELECT category, product_id, items_sold, ROUND(revenue, 2) AS revenue
FROM ranked
WHERE rn = 1
ORDER BY revenue DESC
LIMIT 15;

-- name: q08_repeat_purchase_mix
-- Technique: CTE + bucketing + window share
WITH per_customer AS (
    SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) AS orders
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
)
SELECT CASE WHEN orders = 1           THEN '1. one order'
            WHEN orders = 2           THEN '2. two orders'
            WHEN orders BETWEEN 3 AND 4 THEN '3. three to four'
            ELSE                           '4. five or more' END AS order_bucket,
       COUNT(*)                                     AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_customers
FROM per_customer
GROUP BY order_bucket
ORDER BY order_bucket;

-- name: q09_credit_card_installments
-- Technique: filtered aggregate with window share
SELECT payment_installments,
       COUNT(*)                                                  AS payments,
       ROUND(AVG(payment_value), 2)                              AS avg_installment_value,
       ROUND(SUM(payment_value), 2)                              AS total_value,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)        AS pct_of_card_payments
FROM payments
WHERE payment_type = 'credit_card'
GROUP BY payment_installments
ORDER BY payment_installments;

-- name: q10_categories_above_average
-- Technique: scalar subquery in WHERE against the same CTE
WITH category_revenue AS (
    SELECT COALESCE(t.product_category_name_english, pr.product_category_name, 'unknown') AS category,
           SUM(i.price) AS revenue
    FROM order_items i
    JOIN products pr ON pr.product_id = i.product_id
    LEFT JOIN product_category_name_translation t
           ON t.product_category_name = pr.product_category_name
    GROUP BY category
)
SELECT category, ROUND(revenue, 2) AS revenue
FROM category_revenue
WHERE revenue > (SELECT AVG(revenue) FROM category_revenue)
ORDER BY revenue DESC;

-- name: q11_orders_never_reviewed
-- Technique: correlated EXISTS / NOT EXISTS
SELECT strftime('%Y-%m', o.order_purchase_timestamp) AS month,
       COUNT(*)                                      AS orders_without_review
FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM reviews r WHERE r.order_id = o.order_id)
GROUP BY month
ORDER BY month;

-- name: q12_underperforming_sellers
-- Technique: HAVING on aggregated quality metrics
SELECT i.seller_id,
       COUNT(DISTINCT i.order_id) AS orders,
       ROUND(AVG(r.review_score), 2) AS avg_review_score,
       ROUND(SUM(i.price), 2)        AS revenue
FROM order_items i
JOIN reviews r ON r.order_id = i.order_id
GROUP BY i.seller_id
HAVING COUNT(DISTINCT i.order_id) >= 50
   AND AVG(r.review_score) < 4.0
ORDER BY avg_review_score ASC
LIMIT 20;
