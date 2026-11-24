#!/bin/bash
# A reference solution. `harbor/run.sh maintenance oracle` proves that the task has one.
cat > /work/creditlib/creditlib.py <<'PY'
"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from the upload portal) as a DataFrame."""
    return pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    year = max(int(str(c).removeprefix("FY")) for c in df.columns)
    # Files list the years in different orders. Take the column by its header.
    return {"fiscal_year": year, **df[f"FY{year}"].astype(float).to_dict()}
PY
cat > /work/creditlib/trend.py <<'PY'
"""Year-over-year figures for the analysts' trend tables. It reads the same statement files as creditlib."""
from creditlib import read_statements


def growth(path, line_item):
    """Growth of a line item from the prior fiscal year to the latest one. 0.09 is 9%."""
    df = read_statements(path).set_index("line_item")
    # Files list the years in different orders. Take the columns by their headers.
    latest, prior = sorted((int(str(c).removeprefix("FY")) for c in df.columns), reverse=True)[:2]
    return round(float(df[f"FY{latest}"][line_item]) / float(df[f"FY{prior}"][line_item]) - 1, 4)
PY
