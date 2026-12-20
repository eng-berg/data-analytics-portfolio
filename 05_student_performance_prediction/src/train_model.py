#!/usr/bin/env python3
"""Student performance analysis and prediction.

    python src/download_data.py    # once
    python src/train_model.py      # writes charts/ and outputs/

Models: ordinary least squares, ridge regression and a random forest, compared
on a held-out test set and with 5-fold cross-validation. Every number reported
in the README is written to outputs/metrics.json by this script.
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
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw" / "student_performance.csv"
SAMPLE = BASE / "data" / "sample" / "student_performance_sample.csv"
OUT = BASE / "outputs"
CHARTS = BASE / "charts"
OUT.mkdir(exist_ok=True)
CHARTS.mkdir(exist_ok=True)

NAVY, TEAL, ORANGE, GREY = "#1f3b73", "#2a9d8f", "#e76f51", "#8d99ae"
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({"figure.dpi": 150, "savefig.dpi": 150, "font.size": 10,
                     "axes.titlesize": 12, "axes.titleweight": "bold"})
RANDOM_STATE = 42


def save(fig, name: str) -> None:
    fig.savefig(CHARTS / name, bbox_inches="tight")
    plt.close(fig)
    print(f"  chart  -> charts/{name}")


def load() -> pd.DataFrame:
    src = RAW if RAW.exists() else SAMPLE
    if not src.exists():
        raise SystemExit("No data. Run `python src/download_data.py` first.")
    if src is SAMPLE:
        print("!! full dataset not found - using the committed sample.")
    return pd.read_csv(src)


def main() -> None:
    df = load()
    n = len(df)
    print(f"{n:,} records, columns: {list(df.columns)}")

    # ------------------------------------------------------------------- EDA
    df = df.copy()
    df["Extracurricular Activities"] = (df["Extracurricular Activities"]
                                        .map({"Yes": 1, "No": 0}).astype(int))
    eda = df.describe().T
    eda.to_csv(OUT / "eda_summary.csv")

    corr = df.corr(numeric_only=True)
    corr.to_csv(OUT / "correlation_matrix.csv")
    fig, ax = plt.subplots(figsize=(7.2, 5.6))
    sns.heatmap(corr, annot=True, fmt=".3f", cmap="coolwarm", center=0,
                square=True, cbar_kws={"shrink": .8}, ax=ax)
    ax.set_title("Correlation matrix")
    ax.grid(False)
    save(fig, "01_correlation_matrix.png")

    # --------------------------------------------------------------- modelling
    X = df.drop(columns=["Performance Index"])
    y = df["Performance Index"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE)

    models = {
        "Linear Regression": Pipeline([("scaler", StandardScaler()), ("model", LinearRegression())]),
        "Ridge Regression": Pipeline([("scaler", StandardScaler()), ("model", Ridge(alpha=1.0))]),
        "Random Forest": RandomForestRegressor(n_estimators=300, min_samples_leaf=2,
                                               random_state=RANDOM_STATE, n_jobs=-1),
    }

    rows, predictions = [], {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        predictions[name] = pred
        cv = cross_val_score(model, X_train, y_train, cv=5, scoring="r2")
        rows.append({
            "model": name,
            "r2_test": round(float(r2_score(y_test, pred)), 4),
            "rmse_test": round(float(np.sqrt(mean_squared_error(y_test, pred))), 4),
            "mae_test": round(float(mean_absolute_error(y_test, pred)), 4),
            "r2_cv_mean": round(float(cv.mean()), 4),
            "r2_cv_std": round(float(cv.std()), 4),
        })
    comparison = pd.DataFrame(rows).sort_values("r2_test", ascending=False)
    comparison.to_csv(OUT / "model_comparison.csv", index=False)
    print(comparison.to_string(index=False))

    best_name = comparison.iloc[0]["model"]
    best_pred = predictions[best_name]
    ols_pred = predictions["Linear Regression"]
    ols = models["Linear Regression"].named_steps["model"]

    # ---------------------------------------------------------- coefficients
    coefs = pd.Series(ols.coef_, index=X.columns).sort_values()
    coefs.to_csv(OUT / "coefficients.csv")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    colors = [ORANGE if v < 0 else TEAL for v in coefs.values]
    ax.barh(coefs.index, coefs.values, color=colors)
    for i, v in enumerate(coefs.values):
        ax.text(v + (0.15 if v >= 0 else -0.15), i, f"{v:+.2f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=8.5)
    ax.axvline(0, color="black", lw=.8)
    ax.set_xlabel("Change in Performance Index per 1 standard deviation of the feature")
    ax.set_title("Linear regression coefficients (standardised features)")
    ax.set_xlim(coefs.min() * 1.3, coefs.max() * 1.3)
    save(fig, "02_coefficients.png")

    # -------------------------------------------------------- actual vs predicted
    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    ax.scatter(y_test, best_pred, s=8, alpha=.35, color=NAVY, label=f"{best_name} predictions")
    lims = [min(y_test.min(), best_pred.min()), max(y_test.max(), best_pred.max())]
    ax.plot(lims, lims, color=ORANGE, lw=1.6, label="perfect prediction")
    ax.set_xlabel("Actual Performance Index")
    ax.set_ylabel("Predicted Performance Index")
    ax.set_title(f"Actual vs predicted on the 20% hold-out set (R2 = "
                 f"{comparison.iloc[0]['r2_test']:.4f})")
    ax.legend(frameon=False, loc="upper left")
    save(fig, "03_actual_vs_predicted.png")

    # ------------------------------------------------------------------ residuals
    residuals = y_test - ols_pred
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.hist(residuals, bins=50, color=TEAL, alpha=.85)
    ax.axvline(0, color=ORANGE, lw=1.6)
    ax.set_xlabel("Residual (actual - predicted)")
    ax.set_ylabel("Students")
    ax.set_title(f"Residual distribution, linear regression "
                 f"(mean {residuals.mean():+.2f}, sd {residuals.std():.2f})")
    save(fig, "04_residuals.png")

    # ------------------------------------------------------- study hours effect
    df["HoursBand"] = pd.cut(df["Hours Studied"], bins=[-.1, 2, 4, 6, 8, 10],
                             labels=["0-2", "3-4", "5-6", "7-8", "9-10"])
    band = df.groupby("HoursBand", observed=True)["Performance Index"].agg(["mean", "count"])
    band.to_csv(OUT / "performance_by_hours.csv")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(band.index.astype(str), band["mean"], color=NAVY)
    for i, (m, c_) in enumerate(zip(band["mean"], band["count"])):
        ax.text(i, m + .8, f"{m:.1f}\n(n={int(c_)})", ha="center", fontsize=8.5)
    ax.set_xlabel("Hours studied per day")
    ax.set_ylabel("Mean Performance Index")
    ax.set_ylim(0, 100)
    ax.set_title("Average performance index by hours studied")
    save(fig, "05_performance_by_hours.png")

    # -------------------------------------------------------- model comparison
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = np.arange(len(comparison))
    ax.bar(x - .2, comparison["r2_test"], width=.4, color=TEAL, label="Test R2")
    ax.bar(x + .2, comparison["r2_cv_mean"], width=.4, color=GREY, label="5-fold CV R2 (train)")
    ax.set_xticks(x)
    ax.set_xticklabels(comparison["model"], rotation=12, ha="right")
    ax.set_ylim(0.9, 1.0)
    ax.set_ylabel("R-squared")
    ax.set_title("Model comparison: held-out R2 and cross-validated R2")
    ax.legend(frameon=False, loc="lower right")
    for i, (a, b) in enumerate(zip(comparison["r2_test"], comparison["r2_cv_mean"])):
        ax.text(i - .2, a + .002, f"{a:.4f}", ha="center", fontsize=8)
        ax.text(i + .2, b + .002, f"{b:.4f}", ha="center", fontsize=8)
    save(fig, "06_model_comparison.png")

    # ------------------------------------------------------------------ metrics
    metrics = {
        "dataset_rows": int(n),
        "dataset_columns": int(df.shape[1] - 2),  # minus target and the added HoursBand
        "target": "Performance Index",
        "features": [c for c in X.columns],
        "test_size": int(len(y_test)),
        "train_size": int(len(y_train)),
        "models": rows,
        "best_model": best_name,
        "linear_regression_r2_test": float(comparison.set_index("model").loc["Linear Regression", "r2_test"]),
        "linear_regression_r2_cv": float(comparison.set_index("model").loc["Linear Regression", "r2_cv_mean"]),
        "linear_regression_rmse": float(comparison.set_index("model").loc["Linear Regression", "rmse_test"]),
        "linear_regression_mae": float(comparison.set_index("model").loc["Linear Regression", "mae_test"]),
        "intercept": round(float(ols.intercept_), 4),
        "coefficients_standardised": {k: round(float(v), 4) for k, v in coefs.sort_values(ascending=False).items()},
        "mean_performance_index": round(float(y.mean()), 3),
        "performance_index_range": [float(y.min()), float(y.max())],
        "correlation_hours_vs_performance": round(float(corr.loc["Hours Studied", "Performance Index"]), 4),
        "correlation_previous_scores_vs_performance": round(float(corr.loc["Previous Scores", "Performance Index"]), 4),
    }
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps({k: metrics[k] for k in
                      ("dataset_rows", "best_model", "linear_regression_r2_test",
                       "linear_regression_r2_cv", "linear_regression_rmse")}, indent=2))


if __name__ == "__main__":
    main()
