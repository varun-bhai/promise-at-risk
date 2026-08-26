-- 1. Executive metrics: use this query in an interview to explain the project.
SELECT
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gross_order_value), 2) AS gross_merchandise_value,
    ROUND(AVG(gross_order_value), 2) AS average_order_value,
    ROUND(AVG(review_score), 2) AS average_review_score,
    ROUND(100.0 * AVG(is_late), 1) AS late_delivery_rate_pct,
    ROUND(SUM(CASE WHEN is_late = 1 THEN gross_order_value ELSE 0 END), 2) AS revenue_exposed_to_late_delivery
FROM fact_order_risk
WHERE order_status = 'delivered'
  AND risk_segment <> 'Data quality exception';

-- 2. Does late delivery correlate with lower customer satisfaction?
SELECT
    risk_segment,
    COUNT(*) AS orders,
    ROUND(AVG(review_score), 2) AS average_review_score,
    ROUND(AVG(delivery_delta_days), 2) AS average_days_vs_promise,
    ROUND(SUM(gross_order_value), 2) AS gross_order_value
FROM fact_order_risk
WHERE order_status = 'delivered'
  AND risk_segment <> 'Data quality exception'
GROUP BY risk_segment
ORDER BY CASE risk_segment
    WHEN 'On track' THEN 1 WHEN 'Watchlist' THEN 2
    WHEN 'Late' THEN 3 WHEN 'High-value late' THEN 4 END;

-- 3. Prioritize categories where high value and delivery failure coexist.
SELECT
    COALESCE(t.product_category_name_english, p.product_category_name, 'Unknown') AS category,
    COUNT(DISTINCT f.order_id) AS orders,
    ROUND(SUM(CAST(i.price AS REAL) + CAST(i.freight_value AS REAL)), 2) AS revenue,
    ROUND(100.0 * AVG(f.is_late), 1) AS late_rate_pct,
    ROUND(AVG(f.review_score), 2) AS average_review_score
FROM fact_order_risk f
JOIN raw_order_items i ON f.order_id = i.order_id
LEFT JOIN raw_products p ON i.product_id = p.product_id
LEFT JOIN raw_category_translation t ON p.product_category_name = t.product_category_name
WHERE f.order_status = 'delivered'
  AND f.risk_segment <> 'Data quality exception'
GROUP BY 1
HAVING COUNT(DISTINCT f.order_id) >= 100
ORDER BY revenue DESC;

-- 4. Scenario: estimate the revenue protected by preventing 10% of late orders.
SELECT
    ROUND(SUM(gross_order_value) * 0.10, 2) AS revenue_reached,
    ROUND(COUNT(*) * 0.10, 0) AS orders_reached,
    ROUND(AVG(review_score), 2) AS current_late_order_review_score
FROM fact_order_risk
WHERE is_late = 1;
