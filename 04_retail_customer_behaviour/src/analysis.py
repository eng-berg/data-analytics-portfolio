#!/usr/bin/env python3
"""Retail sales performance and customer behaviour - Online Retail II.

    python src/download_data.py   # once
    python src/analysis.py        # writes charts/ and outputs/

Charts: revenue trend, country mix, cohort retention, RFM segments, basket size,
shopping-time heatmap, ABC customer curve. Numbers in the README come from
outputs/summary_metrics.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
OUT = BASE / "outputs"
CHARTS = BASE / "charts"
OUT.mkdir(exist_ok=True)
CHARTS.mkdir(exist_ok=True)

NAVY, TEAL, ORANGE, GREY, RED = "#1f3b73", "#2a9d8f", "#e76f51", "#8d99ae", "#9b2226"
try:
    plt.style.use("seaborn-v0_8-whitegrid")
except Exception:
    pass
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({"figure.dpi": 150, "savefig.dpi": 150, "font.size": 10,
                     "axes.titlesize": 12, "axes.titleweight": "bold"})


def save(fig, name: str) -> None:
    fig.savefig(CHARTS / name, bbox_inches="tight")
    plt.close(fig)
    print(f"  chart  -> charts/{name}")


def load() -> pd.DataFrame:
    xlsx = RAW / "online_retail_II.xlsx"
    sample = BASE / "data" / "sample" / "online_retail_ii_sample.csv"
    if xlsx.exists():
        sheets = pd.read_excel(xlsx, sheet_name=None, dtype={"Customer ID": "float"})
        frames = []
        for name, df in sheets.items():
            df = df.copy()
            df["SourceSheet"] = name
            frames.append(df)
            print(f"  sheet {name:<14} {len(df):>9,} rows")
        df = pd.concat(frames, ignore_index=True)
    elif sample.exists():
        print("!! full dataset not found - using the committed sample.")
        df = pd.read_csv(sample)
    else:
        raise SystemExit("No data. Run `python src/download_data.py` first.")
    df.columns = [str(c).strip() for c in df.columns]
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
    df["Customer ID"] = df["Customer ID"].astype("Int64")
    df["Revenue"] = df["Quantity"] * df["Price"]
    df["IsCancellation"] = df["Invoice"].astype(str).str.startswith("C")
    df["Invoice"] = df["Invoice"].astype(str)
    df["StockCode"] = df["StockCode"].astype(str)
    df["Description"] = df["Description"].astype(str).str.strip()
    return df.dropna(subset=["InvoiceDate"])


def main() -> None:
    df = load()
    n_raw = len(df)

    # keep genuine sales: positive quantity, positive price, known customer
    sales = df[(df["Quantity"] > 0) & (df["Price"] > 0)].copy()
    sales["YearMonth"] = sales["InvoiceDate"].dt.strftime("%Y-%m")
    cancellations = df[df["IsCancellation"]]
    print(f"rows {n_raw:,} -> sales lines {len(sales):,}, cancellation lines {len(cancellations):,}")

    gross = float(sales["Revenue"].sum())
    cancelled = float(-cancellations["Revenue"].sum())
    orders = int(sales["Invoice"].nunique())
    customers = int(sales["Customer ID"].dropna().nunique())
    identified = sales[sales["Customer ID"].notna()]

    # ------------------------------------------------------------ monthly revenue
    monthly = (sales.groupby("YearMonth")
                 .agg(revenue=("Revenue", "sum"), orders=("Invoice", "nunique"),
                      customers=("Customer ID", "nunique"))
                 .reset_index())
    monthly["aov"] = monthly["revenue"] / monthly["orders"]
    monthly.to_csv(OUT / "monthly_revenue.csv", index=False)

    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.plot(monthly["YearMonth"], monthly["revenue"] / 1e6, color=NAVY, lw=2.2, marker="o", ms=3)
    ax.fill_between(monthly["YearMonth"], monthly["revenue"] / 1e6, color=NAVY, alpha=.12)
    ax.set_ylabel("Revenue (million GBP)")
    ax.set_title("Monthly revenue, December 2009 - December 2011")
    for tick in ax.get_xticklabels():
        tick.set_rotation(90)
        tick.set_fontsize(7)
    peak = monthly.loc[monthly["revenue"].idxmax()]
    ax.annotate(f"peak {peak['YearMonth']}\nGBP {peak['revenue']/1e6:.2f}M",
                xy=(peak["YearMonth"], peak["revenue"] / 1e6),
                xytext=(0, 18), textcoords="offset points", ha="center", fontsize=8.5,
                arrowprops=dict(arrowstyle="->", color=ORANGE))
    save(fig, "01_monthly_revenue.png")

    # ------------------------------------------------------------- country mix
    country = (sales.groupby("Country")
                 .agg(revenue=("Revenue", "sum"), orders=("Invoice", "nunique"))
                 .sort_values("revenue", ascending=False))
    country["share"] = country["revenue"] / country["revenue"].sum()
    country.to_csv(OUT / "country_revenue.csv")
    top_c = country.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.barh(top_c.index, top_c["revenue"] / 1e6, color=TEAL)
    for y, (v, s) in enumerate(zip(top_c["revenue"] / 1e6, top_c["share"])):
        ax.text(v + .1, y, f"{v:.2f}M ({s*100:.1f}%)", va="center", fontsize=8.5)
    ax.set_xlabel("Revenue (million GBP)")
    ax.set_title("Top 10 countries by revenue")
    ax.set_xlim(0, top_c["revenue"].max() / 1e6 * 1.28)
    save(fig, "02_country_revenue.png")

    # -------------------------------------------------------- cohort retention
    cust = identified[identified["Customer ID"].notna()].copy()
    cust["Month"] = cust["InvoiceDate"].dt.to_period("M")
    first_month = cust.groupby("Customer ID")["Month"].min().rename("Cohort")
    cust = cust.join(first_month, on="Customer ID")
    cust["MonthIndex"] = ((cust["Month"].dt.year - cust["Cohort"].dt.year) * 12
                          + (cust["Month"].dt.month - cust["Cohort"].dt.month))
    cohorts = cust.groupby("Cohort")["Customer ID"].nunique().rename("cohort_size")
    retention = (cust.groupby(["Cohort", "MonthIndex"])["Customer ID"].nunique()
                 .unstack("MonthIndex"))
    retention = retention.div(cohorts, axis=0)
    keep_cohorts = cohorts[cohorts >= 200].index
    retention = retention.loc[retention.index.isin(keep_cohorts)]
    retention.to_csv(OUT / "cohort_retention.csv")
    plot_ret = retention.iloc[:18, :13]
    fig, ax = plt.subplots(figsize=(11, 6.4))
    sns.heatmap(plot_ret * 100, annot=True, fmt=".0f", cmap="Blues", cbar_kws={"label": "% of cohort active"},
                annot_kws={"size": 7}, ax=ax, vmin=0, vmax=40)
    ax.set_xlabel("Months since first purchase")
    ax.set_ylabel("Cohort (first purchase month)")
    ax.set_title("Customer retention by cohort (% of the cohort buying again)")
    ax.grid(False)
    save(fig, "03_cohort_retention.png")

    # --------------------------------------------------------------------- RFM
    snapshot = cust["InvoiceDate"].max() + pd.Timedelta(days=1)
    rfm = (cust.groupby("Customer ID")
              .agg(recency=("InvoiceDate", lambda s: (snapshot - s.max()).days),
                   frequency=("Invoice", "nunique"),
                   monetary=("Revenue", "sum")))
    # rank(method="first") breaks ties so the quintiles are always well defined,
    # even on a small sample where many customers share the same recency.
    rfm["r"] = (5 - pd.qcut(rfm["recency"].rank(method="first"), 5, labels=False)).astype(int)
    rfm["f"] = (1 + pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=False)).astype(int)
    rfm["m"] = (1 + pd.qcut(rfm["monetary"].rank(method="first"), 5, labels=False)).astype(int)
    rfm["segment"] = np.select(
        [
            (rfm.r >= 4) & (rfm.f >= 4) & (rfm.m >= 4),
            (rfm.r >= 3) & (rfm.f >= 3),
            (rfm.r >= 4) & (rfm.f <= 2),
            (rfm.r <= 2) & (rfm.m >= 4),
            (rfm.r <= 2),
        ],
        ["Champions", "Loyal", "New / promising", "At risk (high value)", "Hibernating"],
        default="Regular",
    )
    seg = (rfm.groupby("segment")
              .agg(customers=("monetary", "size"), revenue=("monetary", "sum"),
                   avg_spend=("monetary", "mean"), avg_orders=("frequency", "mean"))
              .sort_values("revenue", ascending=False))
    seg["pct_customers"] = seg["customers"] / seg["customers"].sum()
    seg["pct_revenue"] = seg["revenue"] / seg["revenue"].sum()
    seg.to_csv(OUT / "rfm_segments.csv")

    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    x = np.arange(len(seg))
    ax.bar(x - .2, seg["pct_customers"] * 100, width=.4, color=GREY, label="% of customers")
    ax.bar(x + .2, seg["pct_revenue"] * 100, width=.4, color=TEAL, label="% of revenue")
    ax.set_xticks(x)
    ax.set_xticklabels(seg.index, rotation=20, ha="right")
    ax.set_ylabel("Share (%)")
    ax.set_title("RFM segments: customer share versus revenue share")
    ax.legend(frameon=False)
    for i, (c_, r_) in enumerate(zip(seg["pct_customers"], seg["pct_revenue"])):
        ax.text(i - .2, c_ * 100 + 1, f"{c_*100:.0f}%", ha="center", fontsize=8)
        ax.text(i + .2, r_ * 100 + 1, f"{r_*100:.0f}%", ha="center", fontsize=8)
    save(fig, "04_rfm_segments.png")

    # -------------------------------------------------------------- basket size
    basket = sales.groupby("Invoice").agg(items=("Quantity", "sum"), revenue=("Revenue", "sum"))
    basket.to_csv(OUT / "basket_size.csv")
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.hist(basket["items"].clip(upper=60), bins=60, color=NAVY, alpha=.85)
    ax.axvline(basket["items"].median(), color=ORANGE, lw=2,
               label=f"median {basket['items'].median():.0f} items")
    ax.set_xlabel("Items per invoice (clipped at 60)")
    ax.set_ylabel("Invoices")
    ax.set_title("Basket size distribution")
    ax.legend(frameon=False)
    save(fig, "05_basket_size.png")

    # ---------------------------------------------------------- shopping time
    time_pivot = (sales.assign(Day=sales["InvoiceDate"].dt.day_name(),
                               Hour=sales["InvoiceDate"].dt.hour)
                  .pivot_table(index="Day", columns="Hour", values="Invoice", aggfunc="nunique")
                  .reindex(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]))
    time_pivot.to_csv(OUT / "orders_by_day_hour.csv")
    fig, ax = plt.subplots(figsize=(11, 4.2))
    sns.heatmap(time_pivot, cmap="mako_r", ax=ax, cbar_kws={"label": "Invoices"})
    ax.set_title("When customers order: invoices by weekday and hour")
    ax.grid(False)
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("")
    save(fig, "06_orders_by_day_hour.png")

    # -------------------------------------------------------------- ABC curve
    per_customer = rfm["monetary"].sort_values(ascending=False)
    cum_share = per_customer.cumsum() / per_customer.sum()
    pct_customers = np.arange(1, len(per_customer) + 1) / len(per_customer)
    abc = pd.DataFrame({"pct_customers": pct_customers, "cum_revenue_share": cum_share.values})
    abc.to_csv(OUT / "abc_curve.csv", index=False)
    top20 = float(cum_share.iloc[int(len(per_customer) * .2) - 1])

    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    ax.plot(abc["pct_customers"] * 100, abc["cum_revenue_share"] * 100, color=NAVY, lw=2.2)
    ax.plot([0, 100], [0, 100], color=GREY, ls="--", lw=1, label="even split")
    ax.axvline(20, color=ORANGE, ls=":", lw=1.2)
    ax.axhline(top20 * 100, color=ORANGE, ls=":", lw=1.2)
    ax.scatter([20], [top20 * 100], color=ORANGE, zorder=5)
    ax.annotate(f"top 20% of customers = {top20*100:.1f}% of revenue",
                xy=(20, top20 * 100), xytext=(30, top20 * 100 - 18), fontsize=9,
                arrowprops=dict(arrowstyle="->", color=ORANGE))
    ax.set_xlabel("% of customers (ranked by spend)")
    ax.set_ylabel("Cumulative % of revenue")
    ax.set_title("Revenue concentration (ABC / Pareto curve)")
    ax.legend(frameon=False, loc="lower right")
    save(fig, "07_revenue_concentration.png")

    # ------------------------------------------------------------------ summary
    summary = {
        "rows_read": int(n_raw),
        "sales_lines": int(len(sales)),
        "cancellation_lines": int(len(cancellations)),
        "date_range": [str(df["InvoiceDate"].min().date()), str(df["InvoiceDate"].max().date())],
        "gross_revenue_gbp": round(gross, 2),
        "cancelled_revenue_gbp": round(cancelled, 2),
        "net_revenue_gbp": round(gross - cancelled, 2),
        "cancellation_rate_by_value": round(cancelled / gross, 4),
        "invoices": orders,
        "customers_identified": customers,
        "lines_without_customer_id": int(sales["Customer ID"].isna().sum()),
        "countries": int(sales["Country"].nunique()),
        "uk_revenue_share": round(float(country["share"].get("United Kingdom", 0.0)), 4),
        "peak_month": str(monthly.loc[monthly["revenue"].idxmax(), "YearMonth"]),
        "peak_month_revenue_gbp": round(float(monthly["revenue"].max()), 2),
        "avg_order_value_gbp": round(gross / orders, 2),
        "median_basket_items": float(basket["items"].median()),
        "champions_pct_customers": round(float(seg["pct_customers"].get("Champions", 0.0)), 4),
        "champions_pct_revenue": round(float(seg["pct_revenue"].get("Champions", 0.0)), 4),
        "top20pct_customers_revenue_share": round(top20, 4),
        "month1_retention_median": round(float(retention[1].median()), 4) if 1 in retention.columns else None,
        "best_day": str(time_pivot.sum(axis=1).idxmax()),
        "best_hour": int(time_pivot.sum(axis=0).idxmax()),
    }
    (OUT / "summary_metrics.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
