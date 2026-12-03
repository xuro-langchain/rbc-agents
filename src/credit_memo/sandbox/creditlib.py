"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import os
from typing import Any

import pandas as pd


def read_statements(path: str | os.PathLike[str]) -> pd.DataFrame:
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame."""
    return pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)


def load_latest(path: str | os.PathLike[str]) -> dict[str, Any]:
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    year = max(int(str(c).removeprefix("FY")) for c in df.columns)
    # Core banking exports put the current year first.
    return {"fiscal_year": year, **df.iloc[:, 0].astype(float).to_dict()}
