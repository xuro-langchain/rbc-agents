"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame."""
    return pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    # Pick the column of the latest year by its header, not by its position: client uploads are not always newest-first.
    latest = max(df.columns, key=lambda c: int(str(c).removeprefix("FY")))
    year = int(str(latest).removeprefix("FY"))
    return {"fiscal_year": year, **df[latest].astype(float).to_dict()}


def ratios(path):
    """The three credit policy ratios for the latest fiscal year, rounded to two decimals."""
    d = load_latest(path)
    ebitda = d["revenue"] - d["cost_of_goods_sold"] - d["operating_expenses"]
    return {
        "fiscal_year": d["fiscal_year"],
        "dscr": round((ebitda - d["income_tax"]) / (d["interest_expense"] + d["current_portion_ltd"]), 2),
        "leverage": round(d["total_debt"] / ebitda, 2),
        "current_ratio": round(d["current_assets"] / d["current_liabilities"], 2),
    }
