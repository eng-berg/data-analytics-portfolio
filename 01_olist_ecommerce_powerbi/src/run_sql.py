#!/usr/bin/env python3
"""Build a SQLite copy of the Olist tables and run sql/business_kpis.sql.

    python src/run_sql.py

The database is written to data/olist.db (not committed). Results are saved
to outputs/sql_<query_name>.csv and printed.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
SAMPLE = BASE / "data" / "sample"
DB = BASE / "data" / "olist.db"
SQL_FILE = BASE / "sql" / "business_kpis.sql"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

TABLES = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "product_category_name_translation": "product_category_name_translation.csv",
}


def pick_dir() -> Path:
    if all((RAW / f).exists() for f in TABLES.values()):
        return RAW
    print("!! full dataset not found - building the database from the committed sample.")
    return SAMPLE


def build(db_path: Path, dd: Path) -> sqlite3.Connection:
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    for table, filename in TABLES.items():
        df = pd.read_csv(dd / filename, encoding="utf-8-sig")
        df.to_sql(table, con, index=False)
        print(f"  loaded {table:<36} {len(df):>8,} rows")
    cur = con.cursor()
    cur.execute("CREATE INDEX idx_orders_order_id ON orders(order_id)")
    cur.execute("CREATE INDEX idx_payments_order_id ON payments(order_id)")
    cur.execute("CREATE INDEX idx_items_order_id ON order_items(order_id)")
    cur.execute("CREATE INDEX idx_reviews_order_id ON reviews(order_id)")
    cur.execute("CREATE INDEX idx_customers_customer_id ON customers(customer_id)")
    con.commit()
    return con


def parse_queries(text: str) -> list[tuple[str, str]]:
    parts = re.split(r"^-- name:\s*(\S+)\s*$", text, flags=re.MULTILINE)
    queries = []
    for i in range(1, len(parts), 2):
        name, body = parts[i], parts[i + 1]
        body = "\n".join(line for line in body.splitlines()
                         if not line.strip().startswith("--"))
        queries.append((name, body.strip().rstrip(";")))
    return queries


def main() -> None:
    dd = pick_dir()
    print(f"building {DB.relative_to(BASE)} from {dd.name}/")
    con = build(DB, dd)
    for name, sql in parse_queries(SQL_FILE.read_text()):
        df = pd.read_sql_query(sql, con)
        df.to_csv(OUT / f"sql_{name}.csv", index=False)
        print(f"\n== {name}  ({len(df):,} rows)")
        print(df.head(10).to_string(index=False))
    con.close()


if __name__ == "__main__":
    main()
