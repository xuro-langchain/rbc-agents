"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame."""
    return pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    year = max(int(str(c).removeprefix("FY")) for c in df.columns)
    # Core banking exports put the current year first. A line item listed more than once
    # (e.g. one row per division) is added up.
    latest = df.iloc[:, 0].astype(float).groupby(level=0, sort=False).sum(min_count=1)
    return {"fiscal_year": year, **latest.to_dict()}
