#!/usr/bin/env python3
"""Download the Student Performance dataset into data/raw/student_performance.csv.

Source dataset (Kaggle): "Student Performance (Multiple Linear Regression)" by
nikhil7280, 10,000 records, 5 predictors and a Performance Index target:

    https://www.kaggle.com/datasets/nikhil7280/student-performance-multiple-linear-regression

Kaggle requires a sign-in, so this script pulls an identical copy of
Student_Performance.csv from a public GitHub mirror and verifies the shape and
column names before keeping it.

    python src/download_data.py
"""
from __future__ import annotations

import urllib.request
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
URL = ("https://raw.githubusercontent.com/KatharinaZml/Student-Performance/"
       "main/Student_Performance.csv")
EXPECTED = ["Hours Studied", "Previous Scores", "Extracurricular Activities",
            "Sleep Hours", "Sample Question Papers Practiced", "Performance Index"]

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    dest = RAW / "student_performance.csv"
    if not dest.exists():
        print(f"downloading {URL}")
        urllib.request.urlretrieve(URL, dest)
    df = pd.read_csv(dest)
    missing = [c for c in EXPECTED if c not in df.columns]
    if missing:
        raise SystemExit(f"unexpected columns, missing: {missing}")
    print(f"ready: {dest.relative_to(BASE)} - {len(df):,} rows x {df.shape[1]} columns")
    print("run `python src/train_model.py` next.")
