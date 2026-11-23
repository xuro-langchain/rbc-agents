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


def cagr(path, line_item):
    """Compound annual growth from the oldest reported year to the latest."""
    df = read_statements(path).set_index("line_item")
    latest, oldest = df.iloc[:, 0], df.iloc[:, -1]
    return round((float(latest[line_item]) / float(oldest[line_item])) ** (1 / (len(df.columns) - 1)) - 1, 4)
