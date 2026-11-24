"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from the upload portal) as a DataFrame."""
    return pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    year = max(int(str(c).removeprefix("FY")) for c in df.columns)
    # The column order depends on the source. A core banking export lists the newest year first, and so
    # does template 1 of the upload portal. Template 2 lists the oldest year first. Select the year by its label.
    return {"fiscal_year": year, **df[f"FY{year}"].astype(float).to_dict()}
