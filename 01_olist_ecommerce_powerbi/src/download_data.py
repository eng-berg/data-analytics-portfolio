#!/usr/bin/env python3
"""Download the Olist Brazilian e-commerce public dataset into data/raw/.

Source dataset (Kaggle): https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
The nine CSV files are also published by Olist in their public GitHub
repository, so this script needs no Kaggle account:

    https://github.com/olist/work-at-olist-data/tree/master/datasets

Usage:
    python src/download_data.py
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
BASE_URL = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets"

FILES = [
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        dest = RAW / name
        if dest.exists() and dest.stat().st_size > 0:
            print(f"already present: {name}")
            continue
        url = f"{BASE_URL}/{name}"
        print(f"downloading {url}")
        urllib.request.urlretrieve(url, dest)
    print("\nrow counts (data rows, header excluded):")
    for name in FILES:
        df = pd.read_csv(RAW / name, encoding="utf-8-sig")
        print(f"  {name:<45} {len(df):>9,} rows  {df.shape[1]} columns")
    return 0


if __name__ == "__main__":
    sys.exit(main())
