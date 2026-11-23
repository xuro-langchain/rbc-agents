#!/bin/bash
# A reference solution. `harbor/run.sh maintenance oracle` proves that the task has one.
cat > /work/creditlib/creditlib.py <<'PY'
"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame."""
    return pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    year = max(int(str(c).removeprefix("FY")) for c in df.columns)
    # Core banking exports put the current year first.
    return {"fiscal_year": year, **df.iloc[:, 0].astype(float).to_dict()}


def years(path):
    """The fiscal years in the file, newest first."""
    columns = read_statements(path).columns.drop("line_item")
    return sorted((int(str(c).removeprefix("FY")) for c in columns), reverse=True)


def load_year(path, year):
    """One fiscal year's figures, found by its column header."""
    df = read_statements(path).set_index("line_item")
    if f"FY{year}" not in df.columns:
        raise ValueError(f"{path} has no FY{year}")
    return {"fiscal_year": year, **df[f"FY{year}"].astype(float).to_dict()}
PY
