#!/usr/bin/env python3
"""Load the Olist CSVs into a local SQLite database using sql/01_schema.sql.

    python src/download_data.py     # optional, if data/raw is empty
    python src/build_database.py    # writes data/olist.db

The database file is not committed; it is rebuilt in a few seconds.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
SAMPLE = BASE / "data" / "sample"
DB = BASE / "data" / "olist.db"
SCHEMA = BASE / "sql" / "01_schema.sql"

TABLES = {
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "product_category_name_translation": "product_category_name_translation.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
}


def pick_dir() -> Path:
    if all((RAW / f).exists() for f in TABLES.values()):
        return RAW
    if all((SAMPLE / f).exists() for f in TABLES.values()):
        print("!! full dataset not found - building from the committed sample.")
        return SAMPLE
    raise SystemExit("No data. Run `python src/download_data.py` first.")


def build(db_path: Path = DB) -> sqlite3.Connection:
    dd = pick_dir()
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA.read_text())
    for table, filename in TABLES.items():
        df = pd.read_csv(dd / filename, encoding="utf-8-sig")
        if table == "product_category_name_translation":
            df.columns = [c.strip().lstrip("\ufeff") for c in df.columns]
        df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")], errors="ignore")
        df.to_sql(table, con, if_exists="append", index=False)
        print(f"  {table:<36} {len(df):>8,} rows")
    con.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_orders_customer  ON orders(customer_id);
        CREATE INDEX IF NOT EXISTS idx_orders_purchase  ON orders(order_purchase_timestamp);
        CREATE INDEX IF NOT EXISTS idx_items_product    ON order_items(product_id);
        CREATE INDEX IF NOT EXISTS idx_items_seller     ON order_items(seller_id);
        CREATE INDEX IF NOT EXISTS idx_payments_order   ON payments(order_id);
        CREATE INDEX IF NOT EXISTS idx_reviews_order    ON reviews(order_id);
        CREATE INDEX IF NOT EXISTS idx_customers_uniq   ON customers(customer_unique_id);
        """
    )
    con.commit()
    return con


if __name__ == "__main__":
    print(f"building {DB.relative_to(BASE)}")
    build().close()
    print("done")
    sys.exit(0)
