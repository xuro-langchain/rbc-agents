#!/bin/bash
# A reference solution. `harbor/run.sh maintenance oracle` proves that the task has one.
cat > /work/creditlib/creditlib.py <<'PY'
"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def to_number(value):
    """A statement cell as a float. Accountants write 1,234 and (120), and a dash or nothing for zero."""
    if pd.isna(value):
        return 0.0
    text = str(value).strip().replace(",", "")
    if text in ("", "-"):
        return 0.0
    return -float(text[1:-1]) if text.startswith("(") and text.endswith(")") else float(text)


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame of numbers."""
    df = pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)
    df = df.dropna(subset=["line_item"]).reset_index(drop=True)
    years = df.columns.drop("line_item")
    df[years] = df[years].map(to_number)
    return df


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    year = max(int(str(c).removeprefix("FY")) for c in df.columns)
    # Core banking exports put the current year first.
    return {"fiscal_year": year, **df.iloc[:, 0].astype(float).to_dict()}
PY
