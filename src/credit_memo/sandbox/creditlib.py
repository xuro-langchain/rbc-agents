"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame."""
    return pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)


def _fiscal_year(column):
    return int(str(column).removeprefix("FY"))


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    column = max(df.columns, key=_fiscal_year)
    return {"fiscal_year": _fiscal_year(column), **df[column].astype(float).to_dict()}
