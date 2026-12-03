"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame."""
    return pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path).set_index("line_item")
    # Pick the column by its year label, not by position: client uploads may put the newest year last.
    latest = max(df.columns, key=lambda c: int(str(c).removeprefix("FY")))
    year = int(str(latest).removeprefix("FY"))
    return {"fiscal_year": year, **df[latest].astype(float).to_dict()}


def ratios(path):
    """The three credit-policy ratios for the latest fiscal year, rounded to two decimals."""
    s = load_latest(path)
    ebitda = s["revenue"] - s["cost_of_goods_sold"] - s["operating_expenses"]
    dscr = (ebitda - s["income_tax"]) / (s["interest_expense"] + s["current_portion_ltd"])
    return {
        "fiscal_year": s["fiscal_year"],
        "dscr": round(dscr, 2),
        "leverage": round(s["total_debt"] / ebitda, 2),
        "current_ratio": round(s["current_assets"] / s["current_liabilities"], 2),
    }
