#!/usr/bin/env python3
"""Download the public source CSVs required by the Promise at Risk pipeline."""

from pathlib import Path
from urllib.request import urlretrieve


ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "data" / "raw"
BASE_URL = "https://raw.githubusercontent.com/xqtee-eng/Brazilian-E-Commerce-Public-Dataset-by-Olist/main/archive"
FILES = (
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
)


def main() -> None:
    DESTINATION.mkdir(parents=True, exist_ok=True)
    for filename in FILES:
        path = DESTINATION / filename
        if path.exists():
            print(f"Exists: {path.relative_to(ROOT)}")
            continue
        print(f"Downloading: {filename}")
        urlretrieve(f"{BASE_URL}/{filename}", path)
    print("Source data ready.")


if __name__ == "__main__":
    main()
