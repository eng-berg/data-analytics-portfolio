#!/usr/bin/env python3
"""Run sql/02_analysis_queries.sql and chart the results.

    python src/build_database.py
    python src/run_queries.py

Every query result is written to outputs/qNN_<name>.csv; the charts in
charts/ are built from those same result sets.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from build_database import DB, build

BASE = Path(__file__).resolve().parents[1]
SQL_FILE = BASE / "sql" / "02_analysis_queries.sql"
OUT = BASE / "outputs"
CHARTS = BASE / "charts"
OUT.mkdir(exist_ok=True)
CHARTS.mkdir(exist_ok=True)

NAVY, TEAL, ORANGE, GREY = "#1f3b73", "#2a9d8f", "#e76f51", "#8d99ae"
try:
    plt.style.use("seaborn-v0_8-whitegrid")
except Exception:
    pass
plt.rcParams.update({"figure.dpi": 150, "savefig.dpi": 150, "font.size": 10,
                     "axes.titlesize": 12, "axes.titleweight": "bold"})


def parse_queries(text: str) -> list[tuple[str, str]]:
    parts = re.split(r"^-- name:\s*(\S+)\s*$", text, flags=re.MULTILINE)
    queries = []
    for i in range(1, len(parts), 2):
        name = parts[i]
        body = "\n".join(l for l in parts[i + 1].splitlines()
                         if not l.strip().startswith("--"))
        queries.append((name, body.strip().rstrip(";")))
    return queries


def save(fig, name: str) -> None:
    fig.savefig(CHARTS / name, bbox_inches="tight")
    plt.close(fig)
    print(f"  chart  -> charts/{name}")


def main() -> None:
    con = build()
    results: dict[str, pd.DataFrame] = {}
    for name, sql in parse_queries(SQL_FILE.read_text()):
        df = pd.read_sql_query(sql, con)
        results[name] = df
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"\n== {name}  ({len(df):,} rows)")
        print(df.head(6).to_string(index=False))
    con.close()

    # ---------------------------------------------------------------- chart 1
    m = results["q01_monthly_revenue_growth"]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.bar(m["month"], m["revenue"] / 1e6, color=NAVY, alpha=.85, label="Revenue (million BRL)")
    ax.set_ylabel("Revenue (million BRL)")
    ax2 = ax.twinx()
    ax2.plot(m["month"], m["mom_growth_pct"], color=ORANGE, lw=1.8, marker="o", ms=3,
             label="Month-over-month growth (%)")
    ax2.axhline(0, color=GREY, lw=.8, ls=":")
    ax2.set_ylabel("MoM growth (%)")
    ax2.grid(False)
    ax.set_title("Monthly revenue with month-over-month growth (SQL: LAG window function)")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False)
    for tick in ax.get_xticklabels():
        tick.set_rotation(45)
        tick.set_ha("right")
    save(fig, "01_monthly_revenue_growth.png")

    # ---------------------------------------------------------------- chart 2
    b = results["q02_order_value_bands"]
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    x = list(range(len(b)))
    ax.bar([i - .2 for i in x], b["pct_orders"], width=.4, color=NAVY, label="% of orders")
    ax.bar([i + .2 for i in x], b["pct_revenue"], width=.4, color=TEAL, label="% of revenue")
    ax.set_xticks(x)
    ax.set_xticklabels(b["value_band"], rotation=20, ha="right")
    ax.set_ylabel("Share (%)")
    ax.set_title("Order value bands: orders versus revenue (BRL)")
    ax.legend(frameon=False)
    save(fig, "02_order_value_bands.png")

    # ---------------------------------------------------------------- chart 3
    c = results["q03_category_ranking"].head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(c["category"], c["revenue"] / 1e6, color=TEAL)
    for y, (v, p) in enumerate(zip(c["revenue"] / 1e6, c["pct_of_total"])):
        ax.text(v + .02, y, f"{v:.2f}M ({p:.1f}%)", va="center", fontsize=8.5)
    ax.set_xlabel("Revenue (million BRL)")
    ax.set_title("Category ranking with share of total revenue (SQL: RANK + window share)")
    save(fig, "03_category_ranking.png")

    # ---------------------------------------------------------------- chart 4
    s = results["q06_customer_rfm_segments"].sort_values("revenue")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    colors = ["#9b2226", "#6d597a", GREY, "#e9c46a", TEAL, NAVY][:len(s)]
    for ax, col, label, fmt in (
        (axes[0], "customers", "Customers", "{:,.0f}"),
        (axes[1], "revenue", "Revenue (BRL million)", "{:,.2f}M"),
    ):
        values = s[col] / (1e6 if col == "revenue" else 1)
        ax.barh(s["segment"], values, color=colors)
        ax.set_xlabel(label)
        top = values.max()
        for y, v in enumerate(values):
            ax.text(v + top * .02, y, fmt.format(v), va="center", fontsize=8.5)
        ax.set_xlim(0, top * 1.25)
    axes[0].set_title("RFM segments: customers")
    axes[1].set_title("RFM segments: revenue")
    fig.suptitle("RFM segmentation with NTILE() window functions "
                 "(note: 96.9% of customers buy only once)", fontsize=12, fontweight="bold", y=1.02)
    save(fig, "04_rfm_segments.png")

    # ---------------------------------------------------------------- chart 5
    q = results["q04_seller_revenue_quartiles"]
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    ax.bar([f"Q{int(v)}" for v in q["revenue_quartile"]], q["pct_revenue"],
           color=[ORANGE, "#e9c46a", TEAL, NAVY])
    for i, (pct, n) in enumerate(zip(q["pct_revenue"], q["sellers"])):
        ax.text(i, pct + 1, f"{pct:.1f}%\n{n:,} sellers", ha="center", fontsize=9)
    ax.set_ylabel("Share of total revenue (%)")
    ax.set_xlabel("Seller quartile by revenue (Q1 = highest revenue)")
    ax.set_ylim(0, max(q["pct_revenue"]) * 1.3)
    ax.set_title("Revenue concentration across sellers (SQL: NTILE)")
    save(fig, "05_seller_revenue_quartiles.png")

    def seg_value(segment: str, column: str, default: float = 0.0) -> float:
        table = results["q06_customer_rfm_segments"].set_index("segment")
        if segment in table.index:
            return float(table.loc[segment, column])
        return default

    def first_state(which: str, column: str, default: float = 0.0) -> float:
        table = results["q05_delivery_vs_national"]
        if table.empty:
            return default
        row = table.iloc[0] if which == "first" else table.iloc[-1]
        return float(row[column]) if column in row else default

    states = results["q05_delivery_vs_national"]
    summary = {
        "queries_executed": len(results),
        "total_revenue_brl": round(float(results["q01_monthly_revenue_growth"]["revenue"].sum()), 2),
        "top_category": results["q03_category_ranking"].iloc[0]["category"],
        "top_category_share_pct": float(results["q03_category_ranking"].iloc[0]["pct_of_total"]),
        "top_quartile_seller_revenue_share_pct": float(
            results["q04_seller_revenue_quartiles"].iloc[0]["pct_revenue"]),
        "fastest_state": str(states.iloc[0]["customer_state"]) if not states.empty else "n/a",
        "slowest_state": str(states.iloc[-1]["customer_state"]) if not states.empty else "n/a",
        "slowest_state_avg_days": first_state("last", "avg_delivery_days"),
        "national_avg_delivery_days": first_state("first", "national_avg_days"),
        "champions_pct_of_customers": seg_value("Champions", "pct_customers"),
        "champions_revenue_brl": seg_value("Champions", "revenue"),
        "one_order_customer_pct": float(results["q08_repeat_purchase_mix"].iloc[0]["pct_customers"]),
        "orders_without_review": int(results["q11_orders_never_reviewed"]["orders_without_review"].sum()),
        "underperforming_sellers": int(len(results["q12_underperforming_sellers"])),
    }
    (OUT / "summary_metrics.json").write_text(json.dumps(summary, indent=2))
    print("\nsummary_metrics.json")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
