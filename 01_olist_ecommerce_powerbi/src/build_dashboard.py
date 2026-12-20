#!/usr/bin/env python3
"""Render a one-page BI dashboard image from the Olist data.

This is a Python (matplotlib) dashboard, not a Power BI screenshot. It is built
from the same files and the same calculations as src/analysis.py, so the numbers
on the image match outputs/summary_metrics.json and the README.

    python src/download_data.py
    python src/build_dashboard.py    # writes charts/dashboard_overview.png
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

from analysis import CHARTS, data_dir, load

NAVY = "#1f3b73"
TEAL = "#2a9d8f"
ORANGE = "#e76f51"
GREY = "#8d99ae"
INK = "#12233f"
MUTED = "#5a6b82"
CARD_EDGE = "#e3e8ef"
BG = "#f5f7fb"
FONT = 11

plt.rcParams.update({"font.size": FONT, "axes.edgecolor": "#d8dee9",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.titlecolor": INK})


def kpi_card(fig, rect, label: str, value: str, sub: str, accent: str) -> None:
    ax = fig.add_axes(rect)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.01, 0.05), 0.98, 0.9,
                                boxstyle="round,pad=0.012,rounding_size=0.06",
                                facecolor="white", edgecolor=CARD_EDGE, linewidth=1.2))
    ax.add_patch(Rectangle((0.01, 0.05), 0.014, 0.9, facecolor=accent, edgecolor="none"))
    ax.text(0.075, 0.70, label.upper(), fontsize=9, color=MUTED, fontweight="bold")
    ax.text(0.075, 0.36, value, fontsize=20, color=INK, fontweight="bold")
    ax.text(0.075, 0.14, sub, fontsize=8.5, color="#8a97a8")


def tidy(ax, title: str) -> None:
    ax.set_title(title, fontsize=12, fontweight="bold", loc="left", pad=10)
    ax.grid(axis="y", color="#e6ebf2", linewidth=.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)


def main() -> None:
    dd = data_dir()
    t = load(dd)
    orders, payments, reviews = t["orders"], t["payments"], t["reviews"]
    items, products, customers, trans = t["items"], t["products"], t["customers"], t["trans"]

    order_rev = payments.groupby("order_id", as_index=False)["payment_value"].sum() \
                        .rename(columns={"payment_value": "order_revenue"})
    o = orders.merge(order_rev, on="order_id", how="left")
    o["month"] = o["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()

    delivered = o[(o["order_status"] == "delivered")
                  & o["order_delivered_customer_date"].notna()].copy()
    delivered["delivery_days"] = ((delivered["order_delivered_customer_date"]
                                  - delivered["order_purchase_timestamp"]).dt.total_seconds() / 86400)
    delivered["late_days"] = ((delivered["order_delivered_customer_date"]
                              - delivered["order_estimated_delivery_date"]).dt.total_seconds() / 86400)

    n_orders = int(o["order_id"].nunique())
    revenue = float(order_rev["order_revenue"].sum())
    aov = revenue / n_orders
    median_days = float(delivered["delivery_days"].median())
    late_rate = float((delivered["late_days"] > 0).mean())
    mean_review = float(reviews["review_score"].mean())

    # ------------------------------------------------------------------ figure
    fig = plt.figure(figsize=(16, 9), facecolor=BG)
    fig.text(0.035, 0.945, "Olist Brazilian e-commerce: sales, delivery and customer experience",
             fontsize=19, fontweight="bold", color=INK)
    fig.text(0.035, 0.912,
             f"{n_orders:,} orders  |  {o['order_purchase_timestamp'].min():%b %Y} to "
             f"{o['order_purchase_timestamp'].max():%b %Y}  |  Olist public dataset  |  "
             "dashboard built in Python (matplotlib)",
             fontsize=9.5, color=MUTED)

    cards = [
        ("Revenue", f"BRL {revenue:,.0f}", f"{revenue/1e6:.2f}M across all orders", NAVY),
        ("Average order value", f"BRL {aov:,.2f}", f"{n_orders:,} orders", TEAL),
        ("Median delivery", f"{median_days:.2f} days", f"{len(delivered):,} delivered orders", ORANGE),
        ("Late delivery rate", f"{late_rate*100:.2f}%", "arrived after the estimate", "#9b2226"),
        ("Mean review score", f"{mean_review:.3f} / 5", f"{len(reviews):,} reviews", "#6d597a"),
    ]
    width, gap, left = 0.176, 0.014, 0.035
    for i, (label, value, sub, accent) in enumerate(cards):
        kpi_card(fig, [left + i * (width + gap), 0.70, width, 0.175], label, value, sub, accent)

    # ------------------------------------------------------------ monthly trend
    monthly = (o.groupby("month").agg(orders=("order_id", "nunique"),
                                      revenue=("order_revenue", "sum")).reset_index())
    monthly = monthly[(monthly["month"] >= "2017-01-01") & (monthly["month"] <= "2018-08-01")]
    ax1 = fig.add_axes([0.045, 0.40, 0.385, 0.235])
    ax1.bar(monthly["month"], monthly["revenue"] / 1e6, width=20, color=NAVY, alpha=.9)
    ax1.set_ylabel("Revenue (million BRL)")
    tidy(ax1, "Monthly revenue and order volume")
    ax1b = ax1.twinx()
    ax1b.plot(monthly["month"], monthly["orders"], color=ORANGE, lw=2)
    ax1b.set_ylabel("Orders", color=ORANGE, fontsize=9, labelpad=2)
    ax1b.tick_params(colors=ORANGE, length=0, labelsize=8)
    for side in ("top", "right", "left"):
        ax1b.spines[side].set_visible(False)
    ax1b.grid(False)
    ax1.tick_params(axis="x", labelrotation=45, labelsize=7.5)

    # --------------------------------------------------------------- categories
    it = items.merge(products[["product_id", "product_category_name"]], on="product_id", how="left")
    it = it.merge(trans, on="product_category_name", how="left")
    it["category"] = it["product_category_name_english"].fillna(it["product_category_name"]).fillna("unknown")
    cat = it.groupby("category")["price"].sum().sort_values(ascending=False).head(8).iloc[::-1]
    ax2 = fig.add_axes([0.585, 0.40, 0.38, 0.235])
    ax2.barh(cat.index, cat.values / 1e6, color=TEAL)
    ax2.set_xlabel("Revenue (million BRL)")
    tidy(ax2, "Top 8 categories by revenue")
    ax2.grid(axis="x", color="#e6ebf2", linewidth=.8)
    ax2.grid(axis="y", visible=False)
    for y, v in enumerate(cat.values / 1e6):
        ax2.text(v + .03, y, f"{v:.2f}M", va="center", fontsize=8, color=MUTED)
    ax2.set_xlim(0, cat.max() / 1e6 * 1.22)

    # ------------------------------------------------------------------ states
    dstate = (delivered.merge(customers[["customer_id", "customer_state"]], on="customer_id", how="left")
              .groupby("customer_state")
              .agg(orders=("order_id", "nunique"),
                   late=("late_days", lambda s: float((s > 0).mean())))
              .sort_values("orders", ascending=False).head(12).sort_values("late"))
    ax3 = fig.add_axes([0.045, 0.065, 0.385, 0.235])
    colors = [ORANGE if v > late_rate else "#e9c46a" for v in dstate["late"]]
    ax3.barh(dstate.index, dstate["late"] * 100, color=colors)
    ax3.axvline(late_rate * 100, color=NAVY, ls="--", lw=1.3)
    ax3.text(late_rate * 100 + .3, len(dstate) - 0.4, f"national {late_rate*100:.2f}%",
             fontsize=8, color=NAVY)
    ax3.set_xlabel("Orders delivered late (%)")
    tidy(ax3, "Late delivery rate by state (12 states with most orders)")
    ax3.grid(axis="x", color="#e6ebf2", linewidth=.8)
    ax3.grid(axis="y", visible=False)

    # ------------------------------------------------------------ review by delay
    rev = reviews.merge(delivered[["order_id", "late_days"]], on="order_id", how="inner")
    labels = ["On time / early", "1-3 days late", "4-7 days late", "8+ days late"]
    rev["bucket"] = pd.cut(rev["late_days"], bins=[-1e9, 0, 3, 7, 1e9], labels=labels)
    revtab = rev.groupby("bucket", observed=True)["review_score"].agg(["mean", "count"]).reindex(labels)
    ax4 = fig.add_axes([0.585, 0.065, 0.38, 0.235])
    bars = ax4.bar(revtab.index.astype(str), revtab["mean"], color=[TEAL, "#e9c46a", ORANGE, "#9b2226"])
    ax4.set_ylim(0, 5.6)
    ax4.set_ylabel("Mean review score")
    tidy(ax4, "Review score by delivery delay")
    for bar, (m, n) in zip(bars, zip(revtab["mean"], revtab["count"])):
        ax4.text(bar.get_x() + bar.get_width() / 2, m + .12, f"{m:.2f}", ha="center",
                 fontsize=9.5, fontweight="bold", color=INK)
        ax4.text(bar.get_x() + bar.get_width() / 2, m - .45, f"n={int(n):,}", ha="center",
                 fontsize=7.5, color="white")

    fig.text(0.035, 0.012,
             "Source: Olist Brazilian E-Commerce Public Dataset (Kaggle). Chart and cards rendered by "
             "src/build_dashboard.py from the same calculations as src/analysis.py.",
             fontsize=7.5, color="#8a97a8")

    out = CHARTS / "dashboard_overview.png"
    fig.savefig(out, dpi=200, facecolor=BG)
    plt.close(fig)

    print(f"wrote {out.relative_to(out.parents[2])}")
    print(f"  revenue            BRL {revenue:,.2f}")
    print(f"  average order      BRL {aov:,.2f}")
    print(f"  median delivery    {median_days:.2f} days")
    print(f"  late rate          {late_rate*100:.2f}%")
    print(f"  mean review        {mean_review:.3f}")
    print(f"  orders             {n_orders:,}")


if __name__ == "__main__":
    main()
