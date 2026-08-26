#!/usr/bin/env python3
"""Build the Promise at Risk SQLite database and dashboard data.

The source data is public Olist marketplace data. This script uses only the
Python standard library so a reviewer can rerun it without package installs.
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
DB_PATH = PROCESSED / "promise_at_risk.db"

SOURCES = {
    "raw_orders": "olist_orders_dataset.csv",
    "raw_order_items": "olist_order_items_dataset.csv",
    "raw_payments": "olist_order_payments_dataset.csv",
    "raw_reviews": "olist_order_reviews_dataset.csv",
    "raw_customers": "olist_customers_dataset.csv",
    "raw_products": "olist_products_dataset.csv",
    "raw_sellers": "olist_sellers_dataset.csv",
    "raw_category_translation": "product_category_name_translation.csv",
}


def quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def load_csv(connection: sqlite3.Connection, table: str, filename: str) -> int:
    path = RAW / filename
    with path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        fields = reader.fieldnames or []
        connection.execute(f"DROP TABLE IF EXISTS {quote(table)}")
        definition = ", ".join(f"{quote(field)} TEXT" for field in fields)
        connection.execute(f"CREATE TABLE {quote(table)} ({definition})")
        placeholders = ", ".join("?" for _ in fields)
        statement = (
            f"INSERT INTO {quote(table)} ({', '.join(quote(field) for field in fields)}) "
            f"VALUES ({placeholders})"
        )
        batch: list[tuple[str | None, ...]] = []
        total = 0
        for row in reader:
            batch.append(tuple(row.get(field) or None for field in fields))
            if len(batch) == 5_000:
                connection.executemany(statement, batch)
                total += len(batch)
                batch.clear()
        if batch:
            connection.executemany(statement, batch)
            total += len(batch)
    return total


def scalar(connection: sqlite3.Connection, query: str):
    return connection.execute(query).fetchone()[0]


def rows_as_dicts(connection: sqlite3.Connection, query: str) -> list[dict]:
    cursor = connection.execute(query)
    return [dict(row) for row in cursor.fetchall()]


def build_dashboard_data(connection: sqlite3.Connection) -> dict:
    overview = connection.execute(
        """
        SELECT
            COUNT(*) AS delivered_orders,
            ROUND(SUM(gross_order_value), 2) AS gross_merchandise_value,
            ROUND(AVG(gross_order_value), 2) AS average_order_value,
            ROUND(AVG(review_score), 2) AS average_review_score,
            ROUND(100.0 * AVG(is_late), 1) AS late_delivery_rate_pct,
            ROUND(SUM(CASE WHEN is_late = 1 THEN gross_order_value ELSE 0 END), 2) AS exposed_revenue
        FROM fact_order_risk
        WHERE order_status = 'delivered'
          AND risk_segment <> 'Data quality exception'
        """
    ).fetchone()
    monthly = rows_as_dicts(
        connection,
        """
        SELECT
            substr(order_purchase_timestamp, 1, 7) AS month,
            COUNT(*) AS orders,
            ROUND(SUM(gross_order_value), 2) AS revenue,
            ROUND(100.0 * AVG(is_late), 1) AS late_rate,
            ROUND(AVG(review_score), 2) AS review_score
        FROM fact_order_risk
        WHERE order_status = 'delivered'
          AND risk_segment <> 'Data quality exception'
        GROUP BY 1
        ORDER BY 1
        """,
    )
    segments = rows_as_dicts(
        connection,
        """
        SELECT risk_segment AS segment, COUNT(*) AS orders,
               ROUND(SUM(gross_order_value), 2) AS revenue,
               ROUND(AVG(review_score), 2) AS review_score,
               ROUND(AVG(delivery_delta_days), 1) AS days_vs_promise
        FROM fact_order_risk
        WHERE order_status = 'delivered'
          AND risk_segment <> 'Data quality exception'
        GROUP BY risk_segment
        ORDER BY CASE risk_segment WHEN 'On track' THEN 1 WHEN 'Watchlist' THEN 2
                                  WHEN 'Late' THEN 3 WHEN 'High-value late' THEN 4 END
        """,
    )
    categories = rows_as_dicts(
        connection,
        """
        SELECT
            COALESCE(t.product_category_name_english, p.product_category_name, 'Unknown') AS category,
            COUNT(DISTINCT f.order_id) AS orders,
            ROUND(SUM(CAST(i.price AS REAL) + CAST(i.freight_value AS REAL)), 2) AS revenue,
            ROUND(100.0 * AVG(f.is_late), 1) AS late_rate,
            ROUND(AVG(f.review_score), 2) AS review_score
        FROM fact_order_risk f
        JOIN raw_order_items i ON f.order_id = i.order_id
        LEFT JOIN raw_products p ON i.product_id = p.product_id
        LEFT JOIN raw_category_translation t ON p.product_category_name = t.product_category_name
        WHERE f.order_status = 'delivered'
          AND f.risk_segment <> 'Data quality exception'
        GROUP BY 1
        HAVING COUNT(DISTINCT f.order_id) >= 100
        ORDER BY revenue DESC
        LIMIT 8
        """,
    )
    sellers = rows_as_dicts(
        connection,
        """
        SELECT seller_alias, orders, revenue, late_rate_pct AS late_rate,
               avg_review_score AS review_score, exposed_revenue
        FROM mart_seller_risk
        WHERE orders >= 100
        ORDER BY exposed_revenue DESC
        LIMIT 8
        """,
    )
    states = rows_as_dicts(
        connection,
        """
        SELECT customer_state AS state, COUNT(*) AS orders,
               ROUND(SUM(gross_order_value), 2) AS revenue,
               ROUND(100.0 * AVG(is_late), 1) AS late_rate
        FROM fact_order_risk
        WHERE order_status = 'delivered'
          AND risk_segment <> 'Data quality exception'
        GROUP BY customer_state
        ORDER BY revenue DESC
        LIMIT 8
        """,
    )
    return {
        "overview": dict(overview),
        "monthly": monthly,
        "segments": segments,
        "categories": categories,
        "sellers": sellers,
        "states": states,
        "scenario": {
            "improvement_rate": 10,
            "orders_reached": round(sum(row["orders"] for row in segments if "late" in row["segment"].lower()) * 0.10),
            "revenue_reached": round(sum(row["revenue"] for row in segments if "late" in row["segment"].lower()) * 0.10, 2),
        },
    }


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        row_counts = {table: load_csv(connection, table, filename) for table, filename in SOURCES.items()}
        model_sql = (ROOT / "sql" / "01_data_model.sql").read_text(encoding="utf-8")
        connection.executescript(model_sql)
        connection.commit()

        quality = {
            "source_row_counts": row_counts,
            "checks": {
                "orders_in_fact": scalar(connection, "SELECT COUNT(*) FROM fact_order_risk"),
                "duplicate_order_ids_in_fact": scalar(
                    connection,
                    "SELECT COUNT(*) FROM (SELECT order_id FROM fact_order_risk GROUP BY order_id HAVING COUNT(*) > 1)",
                ),
                "delivered_orders_missing_actual_delivery_date": scalar(
                    connection,
                    "SELECT COUNT(*) FROM fact_order_risk WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL",
                ),
                "orders_missing_item_value": scalar(
                    connection,
                    "SELECT COUNT(*) FROM fact_order_risk WHERE order_status = 'delivered' AND gross_order_value IS NULL",
                ),
                "orders_missing_review": scalar(
                    connection,
                    "SELECT COUNT(*) FROM fact_order_risk WHERE order_status = 'delivered' AND review_score IS NULL",
                ),
            },
        }
        (PROCESSED / "data_quality_report.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")
        dashboard = build_dashboard_data(connection)
        (ROOT / "dashboard" / "dashboard_data.json").write_text(json.dumps(dashboard, indent=2), encoding="utf-8")
        (ROOT / "dashboard" / "dashboard_data.js").write_text(
            "window.DASHBOARD_DATA = " + json.dumps(dashboard, indent=2) + ";\n",
            encoding="utf-8",
        )
        print(f"Built {DB_PATH.relative_to(ROOT)}")
        print(json.dumps(quality, indent=2))
    finally:
        connection.close()


if __name__ == "__main__":
    main()
