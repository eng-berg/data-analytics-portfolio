#!/usr/bin/env python3
"""Shared loading and cleaning for the Superstore financial reporting project.

Source file: Tableau's public "Sample - Superstore" extract, 9,994 transactions.
The GitHub mirror used by src/download_data.py also appends the workbook's
People and Returns sheets as 806 extra rows with shifted columns; those rows
have no order date and no sales, so they are dropped here. Every number in the
README is produced after this cleaning step.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw" / "superstore.csv"
SAMPLE = BASE / "data" / "sample" / "superstore_sample.csv"

EXCEL_COLUMNS = [
    "Order ID", "Order Date", "Ship Date", "Ship Mode", "Customer ID",
    "Customer Name", "Segment", "Region", "State", "City", "Category",
    "Sub-Category", "Product Name", "Sales", "Quantity", "Discount", "Profit",
    "Profit Margin",
]


def load_clean() -> tuple[pd.DataFrame, int]:
    """Return (clean transactions, number of raw rows read)."""
    src = RAW if RAW.exists() else SAMPLE
    if not src.exists():
        raise SystemExit("No data. Run `python src/download_data.py` first.")
    if src is SAMPLE:
        print("!! full dataset not found - using the committed sample.")
    raw = pd.read_csv(src, encoding="utf-8-sig")
    n_raw = len(raw)

    df = raw.copy()
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y", errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%m/%d/%Y", errors="coerce")
    for col in ("Sales", "Profit", "Quantity", "Discount"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df[df["Order Date"].notna() & df["Sales"].notna() & df["Profit"].notna()].copy()
    df["Quantity"] = df["Quantity"].fillna(0).astype(int)
    df["Discount"] = df["Discount"].fillna(0.0)
    df["Profit Margin"] = df["Profit"] / df["Sales"]
    df["Year"] = df["Order Date"].dt.year
    df["Month"] = df["Order Date"].dt.month
    df["YearMonth"] = df["Order Date"].dt.strftime("%Y-%m")
    df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days
    return df.reset_index(drop=True), n_raw


if __name__ == "__main__":
    df, n_raw = load_clean()
    print(f"raw rows read      : {n_raw:,}")
    print(f"clean transactions : {len(df):,}")
    print(f"date range         : {df['Order Date'].min().date()} to {df['Order Date'].max().date()}")
    print(f"orders / customers : {df['Order ID'].nunique():,} / {df['Customer ID'].nunique():,}")
    print(f"revenue / profit   : {df['Sales'].sum():,.2f} / {df['Profit'].sum():,.2f}")
