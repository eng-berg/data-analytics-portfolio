#!/usr/bin/env python3
"""Project 1 - Olist Brazilian e-commerce: sales, logistics and customer experience.

The analysis that the Power BI report visualises, rebuilt in Python so the
repository runs end to end without Power BI.

    python src/download_data.py   # once, fetches the public CSVs
    python src/analysis.py        # writes charts/ and outputs/

All figures quoted in the README come from outputs/summary_metrics.json,
which this script writes.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
SAMPLE = BASE / "data" / "sample"
CHARTS = BASE / "charts"
OUT = BASE / "outputs"
CHARTS.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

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

NAVY = "#1f3b73"
TEAL = "#2a9d8f"
ORANGE = "#e76f51"
GREY = "#8d99ae"

try:
    plt.style.use("seaborn-v0_8-whitegrid")
except Exception:  # pragma: no cover - older matplotlib
    pass
plt.rcParams.update({"figure.dpi": 150, "savefig.dpi": 150, "font.size": 10,
                     "axes.titlesize": 12, "axes.titleweight": "bold"})


def data_dir() -> Path:
    """Full dataset if it has been downloaded, otherwise the committed sample."""
    if all((RAW / f).exists() for f in FILES):
        return RAW
    missing = [f for f in FILES if not (SAMPLE / f).exists()]
    if missing:
        raise SystemExit(
            "No data found. Run `python src/download_data.py` first "
            f"(missing: {', '.join(missing)})."
        )
    print("!! full dataset not found - running on the committed sample. "
          "Run src/download_data.py for the real numbers.")
    return SAMPLE


def save(fig, name: str) -> None:
    path = CHARTS / name
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  chart  -> charts/{name}")


def load(dd: Path) -> dict[str, pd.DataFrame]:
    orders = pd.read_csv(
        dd / "olist_orders_dataset.csv",
        parse_dates=["order_purchase_timestamp", "order_approved_at",
                     "order_delivered_carrier_date", "order_delivered_customer_date",
                     "order_estimated_delivery_date"],
    )
    items = pd.read_csv(dd / "olist_order_items_dataset.csv")
    payments = pd.read_csv(dd / "olist_order_payments_dataset.csv")
    reviews = pd.read_csv(dd / "olist_order_reviews_dataset.csv")
    customers = pd.read_csv(dd / "olist_customers_dataset.csv")
    products = pd.read_csv(dd / "olist_products_dataset.csv")
    sellers = pd.read_csv(dd / "olist_sellers_dataset.csv")
    trans = pd.read_csv(dd / "product_category_name_translation.csv", encoding="utf-8-sig")
    return dict(orders=orders, items=items, payments=payments, reviews=reviews,
                customers=customers, products=products, sellers=sellers, trans=trans)


def main() -> None:
    dd = data_dir()
    t = load(dd)
    orders, items, payments = t["orders"], t["items"], t["payments"]
    reviews, customers = t["reviews"], t["customers"]
    products, trans = t["products"], t["trans"]

    # ---------------------------------------------------------------- order level
    order_rev = (payments.groupby("order_id", as_index=False)["payment_value"].sum()
                 .rename(columns={"payment_value": "order_revenue"}))
    o = orders.merge(order_rev, on="order_id", how="left")
    o["month"] = o["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()

    delivered = o[(o["order_status"] == "delivered")
                  & o["order_delivered_customer_date"].notna()].copy()
    delivered["delivery_days"] = ((delivered["order_delivered_customer_date"]
                                  - delivered["order_purchase_timestamp"]).dt.total_seconds() / 86400)
    delivered["late_days"] = ((delivered["order_delivered_customer_date"]
                              - delivered["order_estimated_delivery_date"]).dt.total_seconds() / 86400)

    # ------------------------------------------------------------------- headline
    n_orders = int(o["order_id"].nunique())
    revenue = float(order_rev["order_revenue"].sum())
    aov = revenue / n_orders
    late_rate = float((delivered["late_days"] > 0).mean())
    median_delivery = float(delivered["delivery_days"].median())
    mean_review = float(reviews["review_score"].mean())

    # ------------------------------------------------------- monthly sales trend
    monthly = (o.groupby("month")
                 .agg(orders=("order_id", "nunique"), revenue=("order_revenue", "sum"))
                 .reset_index())
    monthly = monthly[(monthly["month"] >= "2017-01-01") & (monthly["month"] <= "2018-08-01")]
    monthly["aov"] = monthly["revenue"] / monthly["orders"]
    monthly.to_csv(OUT / "monthly_kpis.csv", index=False)

    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.bar(monthly["month"], monthly["revenue"] / 1e6, width=20, color=NAVY, alpha=.85,
           label="Revenue (million BRL)")
    ax.set_ylabel("Revenue (million BRL)")
    ax.set_xlabel("")
    ax2 = ax.twinx()
    ax2.plot(monthly["month"], monthly["orders"], color=ORANGE, lw=2, marker="o",
             ms=3.5, label="Orders")
    ax2.set_ylabel("Orders")
    ax2.grid(False)
    ax.set_title("Monthly revenue and order volume, Jan 2017 - Aug 2018")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False)
    fig.autofmt_xdate()
    save(fig, "01_monthly_revenue_orders.png")

    # ------------------------------------------------------- category performance
    it = items.merge(products[["product_id", "product_category_name"]],
                     on="product_id", how="left")
    it = it.merge(trans, on="product_category_name", how="left")
    it["category"] = (it["product_category_name_english"]
                      .fillna(it["product_category_name"]).fillna("unknown"))
    cat = (it.groupby("category")
             .agg(revenue=("price", "sum"), items=("order_item_id", "count"),
                  freight=("freight_value", "sum"))
             .sort_values("revenue", ascending=False))
    cat["freight_share"] = cat["freight"] / (cat["revenue"] + cat["freight"])
    cat.to_csv(OUT / "category_performance.csv")

    top = cat.head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.barh(top.index, top["revenue"] / 1e6, color=TEAL)
    ax.set_xlabel("Revenue (million BRL)")
    ax.set_title("Top 12 product categories by revenue")
    for y, v in enumerate(top["revenue"] / 1e6):
        ax.text(v + 0.02, y, f"{v:.2f}", va="center", fontsize=8.5, color="#333")
    save(fig, "02_top_categories_revenue.png")

    # -------------------------------------------------------- delivery performance
    fig, ax = plt.subplots(figsize=(9, 4.4))
    clipped = delivered["delivery_days"].clip(upper=60)
    ax.hist(clipped, bins=60, color=NAVY, alpha=.85)
    ax.axvline(delivered["delivery_days"].median(), color=ORANGE, lw=2,
               label=f"median {delivered['delivery_days'].median():.1f} days")
    ax.set_xlabel("Days from purchase to delivery (clipped at 60)")
    ax.set_ylabel("Orders")
    ax.set_title("Delivery time distribution for delivered orders")
    ax.legend(frameon=False)
    save(fig, "03_delivery_days_distribution.png")

    dstate = (delivered.merge(customers[["customer_id", "customer_state"]],
                              on="customer_id", how="left")
              .groupby("customer_state")
              .agg(orders=("order_id", "nunique"),
                   late_rate=("late_days", lambda s: float((s > 0).mean())),
                   median_days=("delivery_days", "median"))
              .sort_values("orders", ascending=False))
    dstate.to_csv(OUT / "delivery_by_state.csv")
    top_states = dstate.head(12).sort_values("late_rate")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(top_states.index, top_states["late_rate"] * 100, color=ORANGE)
    ax.axvline(late_rate * 100, color=NAVY, ls="--", lw=1.5,
               label=f"national {late_rate*100:.1f}%")
    ax.set_xlabel("Orders delivered after the estimated date (%)")
    ax.set_title("Late delivery rate by state (12 states with most orders)")
    ax.legend(frameon=False)
    save(fig, "04_late_delivery_rate_by_state.png")

    # -------------------------------------------------- review score vs delay
    rev = reviews.merge(delivered[["order_id", "late_days"]], on="order_id", how="inner")
    bins = [-1e9, 0, 3, 7, 1e9]
    labels = ["On time / early", "1-3 days late", "4-7 days late", "8+ days late"]
    rev["delay_bucket"] = pd.cut(rev["late_days"], bins=bins, labels=labels)
    revtab = (rev.groupby("delay_bucket", observed=True)
                 .agg(reviews=("review_id", "count"), mean_score=("review_score", "mean"))
                 .reindex(labels))
    revtab.to_csv(OUT / "review_score_by_delay.csv")

    fig, ax = plt.subplots(figsize=(8, 4.4))
    bars = ax.bar(revtab.index.astype(str), revtab["mean_score"], color=[TEAL, "#e9c46a", ORANGE, "#9b2226"])
    ax.set_ylim(0, 5)
    ax.set_ylabel("Mean review score (1-5)")
    ax.set_title("Customer review score by delivery delay")
    for b, n in zip(bars, revtab["reviews"]):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + .08,
                f"{b.get_height():.2f}\n(n={int(n):,})", ha="center", fontsize=8.5)
    save(fig, "05_review_score_by_delay.png")

    # --------------------------------------------------------------- payment mix
    pay = (payments.groupby("payment_type")
           .agg(value=("payment_value", "sum"), payments=("order_id", "count"))
           .sort_values("value", ascending=False))
    pay["share"] = pay["value"] / pay["value"].sum()
    pay.to_csv(OUT / "payment_mix.csv")

    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(pay.index, pay["share"] * 100, color=[NAVY, TEAL, ORANGE, GREY, "#6d597a"])
    ax.set_ylabel("Share of payment value (%)")
    ax.set_title("Payment methods by value")
    for i, (idx, row) in enumerate(pay.iterrows()):
        ax.text(i, row["share"] * 100 + .6, f"{row['share']*100:.1f}%", ha="center", fontsize=9)
    save(fig, "06_payment_method_mix.png")

    # --------------------------------------------------------------- summary
    summary = {
        "dataset_rows": {
            "orders": int(len(orders)),
            "order_items": int(len(items)),
            "payments": int(len(payments)),
            "reviews": int(len(reviews)),
            "customers": int(len(customers)),
            "products": int(len(products)),
            "sellers": int(len(t["sellers"])),
        },
        "period": {"first_order": str(orders["order_purchase_timestamp"].min().date()),
                   "last_order": str(orders["order_purchase_timestamp"].max().date())},
        "orders": n_orders,
        "delivered_orders": int(len(delivered)),
        "revenue_brl": round(revenue, 2),
        "average_order_value_brl": round(aov, 2),
        "median_delivery_days": round(median_delivery, 2),
        "late_delivery_rate": round(late_rate, 4),
        "mean_review_score": round(mean_review, 3),
        "share_of_5_star_reviews": round(float((reviews["review_score"] == 5).mean()), 4),
        "top_category": cat.index[0],
        "top_category_revenue_brl": round(float(cat["revenue"].iloc[0]), 2),
        "top_state_by_orders": dstate.index[0],
        "worst_late_state": str(dstate.head(12)["late_rate"].idxmax()),
        "data_source": "full dataset" if dd is RAW else "committed sample",
    }
    (OUT / "summary_metrics.json").write_text(json.dumps(summary, indent=2))
    print("\nsummary_metrics.json")
    print(json.dumps(summary, indent=2))
    print("\ntop 8 categories")
    print(cat.head(8)[["revenue", "items"]].round(0).to_string())
    print("\nreview score by delay")
    print(revtab.round(3).to_string())


if __name__ == "__main__":
    main()
