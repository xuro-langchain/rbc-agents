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


def ratios(path):
    """The three credit policy ratios for the latest fiscal year, rounded to two decimals."""
    df = read_statements(path).set_index("line_item")
    col = max(df.columns, key=lambda c: int(str(c).removeprefix("FY")))  # pick by year label, not position
    s = df[col].astype(float)
    ebitda = s["revenue"] - s["cost_of_goods_sold"] - s["operating_expenses"]
    return {
        "fiscal_year": int(str(col).removeprefix("FY")),
        "dscr": round(float((ebitda - s["income_tax"]) / (s["interest_expense"] + s["current_portion_ltd"])), 2),
        "leverage": round(float(s["total_debt"] / ebitda), 2),
        "current_ratio": round(float(s["current_assets"] / s["current_liabilities"]), 2),
    }
