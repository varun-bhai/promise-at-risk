# Data dictionary

## `fact_order_risk`

One row per marketplace order. This is the primary table for analytical queries and dashboard KPIs.

| Field | Definition |
|---|---|
| `order_id` | Anonymous order identifier. |
| `customer_unique_id` | Anonymous customer identifier; can repeat across orders. |
| `customer_state` / `customer_city` | Customer destination geography. |
| `order_purchase_timestamp` | Timestamp at which the customer placed the order. |
| `order_delivered_customer_date` | Actual delivery date, where supplied. |
| `order_estimated_delivery_date` | Promised delivery date supplied with the order. |
| `merchandise_value` | Sum of item prices in the order, BRL. |
| `freight_value` | Sum of item freight values in the order, BRL. |
| `gross_order_value` | Merchandise plus freight, BRL; this project’s order-value measure. |
| `delivery_days` | Actual delivery date minus purchase date. |
| `delivery_delta_days` | Actual delivery date minus promised delivery date. Positive means late. |
| `order_value_quartile` | Quartile based on `gross_order_value`; 4 is the highest-value quartile. |
| `customer_order_number` | Order sequence for a customer, based on the purchase timestamp. |
| `risk_segment` | On track, Watchlist, Late, High-value late, Not fulfilled, or Data quality exception. |
| `is_late` | 1 when delivered after the promise date; 0 when on time; null for date exceptions. |

## `mart_seller_risk`

One row per seller, used to prioritize investigation.

| Field | Definition |
|---|---|
| `seller_alias` | Seller rank alias by revenue; original identifiers are intentionally not shown in the dashboard. |
| `orders` | Number of seller-order combinations. |
| `revenue` | Seller-attributed item price plus freight, BRL. Multi-seller order values are allocated at item level. |
| `late_rate_pct` | Share of seller orders delivered after the promise. |
| `avg_review_score` | Average review score of orders containing the seller’s items. |
| `exposed_revenue` | Seller-attributed value attached to late orders. Not a loss estimate. |
