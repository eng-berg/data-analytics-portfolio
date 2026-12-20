#!/usr/bin/env python3
"""Financial reporting and sales performance - the pandas rebuild of the Excel workbook.

    python src/download_data.py   # once
    python src/analysis.py        # writes charts/ and outputs/

The numbers quoted in the README come from outputs/summary_metrics.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from data_prep import load_clean

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "outputs"
CHARTS = BASE / "charts"
OUT.mkdir(exist_ok=True)
CHARTS.mkdir(exist_ok=True)

NAVY, TEAL, ORANGE, GREY, RED = "#1f3b73", "#2a9d8f", "#e76f51", "#8d99ae", "#9b2226"
try:
    plt.style.use("seaborn-v0_8-whitegrid")
except Exception:
    pass
plt.rcParams.update({"figure.dpi": 150, "savefig.dpi": 150, "font.size": 10,
                     "axes.titlesize": 12, "axes.titleweight": "bold"})


def save(fig, name: str) -> None:
    fig.savefig(CHARTS / name, bbox_inches="tight")
    plt.close(fig)
    print(f"  chart  -> charts/{name}")


def main() -> None:
    df, n_raw = load_clean()
    print(f"raw rows {n_raw:,} -> clean transactions {len(df):,}")

    # ------------------------------------------------------------- monthly P&L
    monthly = (df.groupby("YearMonth")
                 .agg(revenue=("Sales", "sum"), profit=("Profit", "sum"),
                      order_lines=("Order ID", "size"), orders=("Order ID", "nunique"),
                      avg_discount=("Discount", "mean"))
                 .reset_index())
    monthly["margin"] = monthly["profit"] / monthly["revenue"]
    monthly["avg_line_value"] = monthly["revenue"] / monthly["order_lines"]
    monthly["mom_growth"] = monthly["revenue"].pct_change()
    monthly["cumulative_revenue"] = monthly["revenue"].cumsum()
    monthly.to_csv(OUT / "monthly_pnl.csv", index=False)

    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.bar(monthly["YearMonth"], monthly["revenue"] / 1e3, color=NAVY, alpha=.85,
           label="Revenue (thousand USD)")
    ax.set_ylabel("Revenue (thousand USD)")
    ax2 = ax.twinx()
    ax2.plot(monthly["YearMonth"], monthly["margin"] * 100, color=ORANGE, lw=1.8,
             marker="o", ms=3, label="Profit margin (%)")
    ax2.set_ylabel("Profit margin (%)")
    ax2.grid(False)
    ax.set_title("Monthly revenue and profit margin, 2015-2018")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False)
    for tick in ax.get_xticklabels():
        tick.set_rotation(90)
        tick.set_fontsize(7)
    save(fig, "01_monthly_revenue_margin.png")

    # --------------------------------------------------------- region x category
    piv_rev = df.pivot_table(index="Region", columns="Category", values="Sales", aggfunc="sum")
    piv_pro = df.pivot_table(index="Region", columns="Category", values="Profit", aggfunc="sum")
    piv_margin = piv_pro / piv_rev
    piv_margin.to_csv(OUT / "region_category_margin.csv")

    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    im = ax.imshow(piv_margin.values, cmap="RdYlGn", vmin=-0.05, vmax=0.25)
    ax.set_xticks(range(len(piv_margin.columns)))
    ax.set_xticklabels(piv_margin.columns)
    ax.set_yticks(range(len(piv_margin.index)))
    ax.set_yticklabels(piv_margin.index)
    for i in range(piv_margin.shape[0]):
        for j in range(piv_margin.shape[1]):
            ax.text(j, i, f"{piv_margin.values[i, j]*100:.1f}%", ha="center", va="center",
                    fontsize=10, color="black")
    ax.set_title("Profit margin by region and category")
    ax.grid(False)
    fig.colorbar(im, ax=ax, label="Profit margin")
    save(fig, "02_region_category_margin.png")

    # ------------------------------------------------------------- discount effect
    df["discount_band"] = pd.cut(df["Discount"], bins=[-.01, .001, .1, .2, .3, .4, 1],
                                 labels=["0%", "1-10%", "11-20%", "21-30%", "31-40%", "40%+"])
    disc = (df.groupby("discount_band", observed=True)
              .agg(revenue=("Sales", "sum"), profit=("Profit", "sum"),
                   lines=("Sales", "size"))
              .reset_index())
    disc["margin"] = disc["profit"] / disc["revenue"]
    disc.to_csv(OUT / "discount_effect.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    colors = [TEAL if m > 0 else RED for m in disc["margin"]]
    bars = ax.bar(disc["discount_band"].astype(str), disc["margin"] * 100, color=colors)
    ax.axhline(0, color="black", lw=.8)
    ax.set_ylabel("Profit margin (%)")
    ax.set_xlabel("Discount band")
    ax.set_title("Profit margin collapses as discounts grow")
    for bar, n in zip(bars, disc["lines"]):
        y = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, y + (1.5 if y >= 0 else -3.5),
                f"{y:.1f}%\n({n:,} lines)", ha="center", fontsize=8.5)
    save(fig, "03_discount_vs_margin.png")

    # ------------------------------------------------------- sub-category profit
    sub = (df.groupby("Sub-Category")
             .agg(revenue=("Sales", "sum"), profit=("Profit", "sum"))
             .sort_values("profit"))
    sub["margin"] = sub["profit"] / sub["revenue"]
    sub.to_csv(OUT / "subcategory_profit.csv")
    top = pd.concat([sub.head(5), sub.tail(8)]).sort_values("profit")
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = [RED if v < 0 else TEAL for v in top["profit"]]
    ax.barh(top.index, top["profit"] / 1e3, color=colors)
    ax.set_xlabel("Profit (thousand USD)")
    ax.set_title("Sub-categories: the 5 loss makers and 8 biggest profit drivers")
    for y, v in enumerate(top["profit"] / 1e3):
        ax.text(v + (4 if v >= 0 else -4), y, f"{v:,.0f}k", va="center",
                ha="left" if v >= 0 else "right", fontsize=8.5)
    ax.set_xlim(top["profit"].min() / 1e3 * 1.25, top["profit"].max() / 1e3 * 1.2)
    save(fig, "04_subcategory_profit.png")

    # -------------------------------------------------------------- annual growth
    annual = (df.groupby("Year")
                .agg(revenue=("Sales", "sum"), profit=("Profit", "sum"),
                     orders=("Order ID", "nunique"))
                .reset_index())
    annual["margin"] = annual["profit"] / annual["revenue"]
    annual["yoy_growth"] = annual["revenue"].pct_change()
    annual.to_csv(OUT / "annual_summary.csv", index=False)

    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.bar(annual["Year"].astype(str), annual["revenue"] / 1e6, color=NAVY, width=.55,
           label="Revenue (million USD)")
    ax.set_ylabel("Revenue (million USD)")
    ax2 = ax.twinx()
    ax2.plot(annual["Year"].astype(str), annual["yoy_growth"] * 100, color=ORANGE,
             marker="o", lw=2, label="YoY growth (%)")
    ax2.set_ylabel("YoY revenue growth (%)")
    ax2.grid(False)
    ax2.axhline(0, color=GREY, ls=":", lw=.8)
    ax.set_title("Annual revenue and year-over-year growth")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False)
    save(fig, "05_annual_growth.png")

    # ---------------------------------------------------------------- summary
    best_month = monthly.loc[monthly["revenue"].idxmax()]
    worst_month = monthly.loc[monthly["revenue"].idxmin()]
    region = (df.groupby("Region").agg(revenue=("Sales", "sum"), profit=("Profit", "sum")))
    region["margin"] = region["profit"] / region["revenue"]
    region.to_csv(OUT / "region_summary.csv")
    loss_subs = sub[sub["profit"] < 0]

    summary = {
        "raw_rows_read": n_raw,
        "clean_transactions": int(len(df)),
        "dropped_rows": n_raw - int(len(df)),
        "date_range": [str(df["Order Date"].min().date()), str(df["Order Date"].max().date())],
        "orders": int(df["Order ID"].nunique()),
        "customers": int(df["Customer ID"].nunique()),
        "products": int(df["Product ID"].nunique()),
        "revenue_usd": round(float(df["Sales"].sum()), 2),
        "profit_usd": round(float(df["Profit"].sum()), 2),
        "overall_margin": round(float(df["Profit"].sum() / df["Sales"].sum()), 4),
        "avg_order_value_usd": round(float(df["Sales"].sum() / df["Order ID"].nunique()), 2),
        "avg_discount": round(float(df["Discount"].mean()), 4),
        "best_month": str(best_month["YearMonth"]),
        "best_month_revenue_usd": round(float(best_month["revenue"]), 2),
        "worst_month": str(worst_month["YearMonth"]),
        "best_region": str(region["margin"].idxmax()),
        "worst_region": str(region["margin"].idxmin()),
        "best_region_margin": round(float(region["margin"].max()), 4),
        "worst_region_margin": round(float(region["margin"].min()), 4),
        "best_subcategory": str(sub["profit"].idxmax()),
        "loss_making_subcategories": [str(s) for s in loss_subs.index],
        "loss_making_subcategory_profit_usd": round(float(loss_subs["profit"].sum()), 2),
        "margin_at_zero_discount": round(float(disc.iloc[0]["margin"]), 4),
        "margin_at_40_plus_discount": round(float(disc.iloc[-1]["margin"]), 4),
        "revenue_2015_usd": round(float(annual.iloc[0]["revenue"]), 2),
        "revenue_2018_usd": round(float(annual.iloc[-1]["revenue"]), 2),
        "data_source": "full dataset" if len(df) > 2000 else "committed sample",
    }
    (OUT / "summary_metrics.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
