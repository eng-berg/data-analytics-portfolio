#!/usr/bin/env python3
"""Download the UCI Online Retail II dataset into data/raw/.

Dataset: Online Retail II, UCI Machine Learning Repository (id 502).
A UK online gift retailer, 2009-12-01 to 2011-12-09, 1,067,371 transaction rows
across two sheets. Public, no sign-in.

    https://archive.ics.uci.edu/dataset/502/online+retail+ii

    python src/download_data.py
"""
from __future__ import annotations

import urllib.request
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    xlsx = RAW / "online_retail_II.xlsx"
    if not xlsx.exists():
        zip_path = RAW / "online_retail_II.zip"
        print(f"downloading {URL}")
        urllib.request.urlretrieve(URL, zip_path)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(RAW)
        print(f"extracted to {xlsx.relative_to(BASE)}")
    print(f"ready: {xlsx} ({xlsx.stat().st_size / 1e6:.1f} MB)")
    print("run `python src/analysis.py` next.")
