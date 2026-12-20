#!/usr/bin/env python3
"""Fetch the Olist Brazilian e-commerce CSVs into data/raw/.

Source dataset (Kaggle): https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
Files are served from Olist's public GitHub repository so no Kaggle account is
needed: https://github.com/olist/work-at-olist-data/tree/master/datasets

    python src/download_data.py
"""
from __future__ import annotations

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

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        dest = RAW / name
        if dest.exists() and dest.stat().st_size:
            print(f"already present: {name}")
            continue
        print(f"downloading {name}")
        urllib.request.urlretrieve(f"{BASE_URL}/{name}", dest)
    for name in FILES:
        print(f"  {name:<45} {len(pd.read_csv(RAW / name, encoding='utf-8-sig')):>9,} rows")
