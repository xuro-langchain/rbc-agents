"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame.

    Line item names are stripped of stray spaces and lower-cased, so "revenue " and "Revenue" both read as "revenue".
    """
    df = pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)
    df["line_item"] = df["line_item"].astype(str).str.strip().str.lower()
    return df


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    year = max(int(str(c).removeprefix("FY")) for c in df.columns)
    # Core banking exports put the current year first.
    return {"fiscal_year": year, **df.iloc[:, 0].astype(float).to_dict()}
