-- Promise at Risk: analytics-ready order model (SQLite)
-- Grain: one row per marketplace order.

DROP TABLE IF EXISTS fact_order_risk;

CREATE TABLE fact_order_risk AS
WITH item_rollup AS (
    SELECT
        order_id,
        ROUND(SUM(CAST(price AS REAL)), 2) AS merchandise_value,
        ROUND(SUM(CAST(freight_value AS REAL)), 2) AS freight_value,
        ROUND(SUM(CAST(price AS REAL) + CAST(freight_value AS REAL)), 2) AS gross_order_value,
        COUNT(*) AS item_count,
        COUNT(DISTINCT seller_id) AS seller_count
    FROM raw_order_items
    GROUP BY order_id
),
payment_rollup AS (
    SELECT order_id, ROUND(SUM(CAST(payment_value AS REAL)), 2) AS payment_value
    FROM raw_payments
    GROUP BY order_id
),
review_rollup AS (
    SELECT order_id, ROUND(AVG(CAST(review_score AS REAL)), 2) AS review_score
    FROM raw_reviews
    GROUP BY order_id
),
base AS (
    SELECT
        o.order_id,
        c.customer_unique_id,
        c.customer_state,
        c.customer_city,
        o.order_status,
        o.order_purchase_timestamp,
        o.order_delivered_customer_date,
        o.order_estimated_delivery_date,
        i.merchandise_value,
        i.freight_value,
        i.gross_order_value,
        i.item_count,
        i.seller_count,
        p.payment_value,
        r.review_score,
        ROUND(julianday(o.order_delivered_customer_date) - julianday(o.order_purchase_timestamp), 2) AS delivery_days,
        ROUND(julianday(o.order_delivered_customer_date) - julianday(o.order_estimated_delivery_date), 2) AS delivery_delta_days
    FROM raw_orders o
    LEFT JOIN raw_customers c ON o.customer_id = c.customer_id
    LEFT JOIN item_rollup i ON o.order_id = i.order_id
    LEFT JOIN payment_rollup p ON o.order_id = p.order_id
    LEFT JOIN review_rollup r ON o.order_id = r.order_id
),
ranked AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY COALESCE(gross_order_value, 0)) AS order_value_quartile,
        ROW_NUMBER() OVER (
            PARTITION BY customer_unique_id
            ORDER BY order_purchase_timestamp, order_id
        ) AS customer_order_number
    FROM base
)
SELECT
    *,
    CASE
        WHEN order_status <> 'delivered' THEN 'Not fulfilled'
        WHEN order_delivered_customer_date IS NULL OR order_estimated_delivery_date IS NULL THEN 'Data quality exception'
        WHEN delivery_delta_days > 0 AND order_value_quartile = 4 THEN 'High-value late'
        WHEN delivery_delta_days > 0 THEN 'Late'
        WHEN delivery_delta_days >= -2 THEN 'Watchlist'
        ELSE 'On track'
    END AS risk_segment,
    CASE
        WHEN order_delivered_customer_date IS NULL OR order_estimated_delivery_date IS NULL THEN NULL
        WHEN delivery_delta_days > 0 THEN 1 ELSE 0
    END AS is_late,
    CASE WHEN customer_order_number > 1 THEN 1 ELSE 0 END AS is_repeat_customer
FROM ranked;

CREATE INDEX idx_fact_order_risk_purchase_date
    ON fact_order_risk(order_purchase_timestamp);
CREATE INDEX idx_fact_order_risk_segment
    ON fact_order_risk(risk_segment);
CREATE INDEX idx_fact_order_risk_state
    ON fact_order_risk(customer_state);

DROP TABLE IF EXISTS mart_seller_risk;
CREATE TABLE mart_seller_risk AS
WITH seller_order AS (
    SELECT
        order_id,
        seller_id,
        ROUND(SUM(CAST(price AS REAL) + CAST(freight_value AS REAL)), 2) AS seller_order_value
    FROM raw_order_items
    GROUP BY order_id, seller_id
),
seller_metrics AS (
    SELECT
        so.seller_id,
        COUNT(*) AS orders,
        ROUND(SUM(so.seller_order_value), 2) AS revenue,
        ROUND(100.0 * AVG(f.is_late), 1) AS late_rate_pct,
        ROUND(AVG(f.review_score), 2) AS avg_review_score,
        ROUND(SUM(CASE WHEN f.is_late = 1 THEN so.seller_order_value ELSE 0 END), 2) AS exposed_revenue
    FROM seller_order so
    JOIN fact_order_risk f ON so.order_id = f.order_id
    GROUP BY so.seller_id
)
SELECT
    'Seller ' || printf('%03d', ROW_NUMBER() OVER (ORDER BY revenue DESC, seller_id)) AS seller_alias,
    *
FROM seller_metrics;
