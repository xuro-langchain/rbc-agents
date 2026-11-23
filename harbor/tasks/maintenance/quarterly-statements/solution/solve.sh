#!/bin/bash
# A reference solution. `harbor/run.sh maintenance oracle` proves that the task has one.
cat > /work/creditlib/creditlib.py <<'PY'
"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame."""
    return pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)


# A balance-sheet line is a position at a date. Each other line is a flow over a period.
BALANCE_SHEET = {"current_assets", "current_liabilities", "total_debt", "current_portion_ltd", "total_equity"}


def load_quarterly(df):
    """Full-year figures for the latest year that has four quarters."""
    by_year = {}
    for column in df.columns:
        quarter, year = str(column).split()
        by_year.setdefault(int(year.removeprefix("FY")), {})[quarter] = column
    year = max(y for y, quarters in by_year.items() if len(quarters) == 4)
    quarters = df[list(by_year[year].values())].astype(float)
    figures = {line: quarters.loc[line, by_year[year]["Q4"]] if line in BALANCE_SHEET else quarters.loc[line].sum()
               for line in df.index}
    return {"fiscal_year": year, **figures}


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    if str(df.columns[0]).startswith("Q"):
        return load_quarterly(df)
    year = max(int(str(c).removeprefix("FY")) for c in df.columns)
    # Core banking exports put the current year first.
    return {"fiscal_year": year, **df.iloc[:, 0].astype(float).to_dict()}
PY
