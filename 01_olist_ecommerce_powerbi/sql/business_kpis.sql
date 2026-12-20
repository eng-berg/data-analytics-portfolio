-- Business KPI queries behind the Power BI report.
-- Every query runs against the SQLite database built by src/run_sql.py.
-- Blocks are separated by "-- name:" markers; src/run_sql.py executes each one.

-- name: monthly_revenue_and_orders
-- Monthly revenue, order count and average order value.
SELECT
    strftime('%Y-%m', o.order_purchase_timestamp)          AS month,
    COUNT(DISTINCT o.order_id)                             AS orders,
    ROUND(SUM(p.payment_value), 2)                         AS revenue_brl,
    ROUND(SUM(p.payment_value) / COUNT(DISTINCT o.order_id), 2) AS avg_order_value_brl
FROM orders o
JOIN payments p ON p.order_id = o.order_id
GROUP BY month
ORDER BY month;

-- name: late_delivery_rate
-- Share of delivered orders that arrived after the estimated delivery date.
SELECT
    COUNT(*)                                                            AS delivered_orders,
    SUM(CASE WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date
             THEN 1 ELSE 0 END)                                         AS late_orders,
    ROUND(1.0 * SUM(CASE WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date
             THEN 1 ELSE 0 END) / COUNT(*), 4)                          AS late_rate
FROM orders o
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL;

-- name: delivery_performance_by_state
-- Delivery speed and punctuality per customer state, biggest states first.
SELECT
    c.customer_state,
    COUNT(*)                                                AS delivered_orders,
    ROUND(AVG(julianday(o.order_delivered_customer_date)
              - julianday(o.order_purchase_timestamp)), 2)  AS avg_delivery_days,
    ROUND(1.0 * SUM(CASE WHEN o.order_delivered_customer_date
                              > o.order_estimated_delivery_date
                         THEN 1 ELSE 0 END) / COUNT(*), 4)  AS late_rate
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY c.customer_state
HAVING COUNT(*) >= 100
ORDER BY delivered_orders DESC;

-- name: top_categories_by_revenue
-- Revenue and freight cost per product category, translated to English.
SELECT
    COALESCE(t.product_category_name_english, pr.product_category_name, 'unknown') AS category,
    COUNT(*)                                    AS items,
    ROUND(SUM(i.price), 2)                      AS revenue_brl,
    ROUND(SUM(i.freight_value), 2)              AS freight_brl,
    ROUND(SUM(i.freight_value) / SUM(i.price + i.freight_value), 4) AS freight_share
FROM order_items i
JOIN products pr ON pr.product_id = i.product_id
LEFT JOIN product_category_name_translation t
       ON t.product_category_name = pr.product_category_name
GROUP BY category
ORDER BY revenue_brl DESC
LIMIT 15;

-- name: review_score_by_delay_bucket
-- Does a late delivery actually cost review score?
SELECT
    CASE
        WHEN o.order_delivered_customer_date <= o.order_estimated_delivery_date THEN 'on time / early'
        WHEN julianday(o.order_delivered_customer_date)
             - julianday(o.order_estimated_delivery_date) <= 3 THEN '1-3 days late'
        WHEN julianday(o.order_delivered_customer_date)
             - julianday(o.order_estimated_delivery_date) <= 7 THEN '4-7 days late'
        ELSE '8+ days late'
    END                              AS delay_bucket,
    COUNT(*)                         AS reviews,
    ROUND(AVG(r.review_score), 3)    AS mean_review_score
FROM orders o
JOIN reviews r ON r.order_id = o.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY delay_bucket
ORDER BY mean_review_score DESC;

-- name: payment_method_mix
-- Payment method share of value and of transactions.
SELECT
    payment_type,
    COUNT(*)                                                             AS payments,
    ROUND(SUM(payment_value), 2)                                         AS value_brl,
    ROUND(SUM(payment_value) / (SELECT SUM(payment_value) FROM payments), 4) AS value_share
FROM payments
GROUP BY payment_type
ORDER BY value_brl DESC;
