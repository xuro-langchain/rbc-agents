#!/bin/bash
# A reference solution. `harbor/run.sh maintenance oracle` proves that the task has one.
cat > /work/creditlib/creditlib.py <<'PY'
"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def plain_year(column):
    """A column header without the restated marker: "FY2024 (restated)" gives "FY2024"."""
    return str(column).lower().replace("(restated)", "").strip().upper()


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame.

    Where a year has a restated column, that column replaces the original.
    """
    df = pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)
    restated = {plain_year(c) for c in df.columns if c != "line_item" and plain_year(c) != str(c)}
    df = df.drop(columns=[c for c in df.columns if str(c) in restated])
    return df.rename(columns={c: plain_year(c) for c in df.columns if c != "line_item"})


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    year = max(int(str(c).removeprefix("FY")) for c in df.columns)
    # Core banking exports put the current year first.
    return {"fiscal_year": year, **df.iloc[:, 0].astype(float).to_dict()}
PY
