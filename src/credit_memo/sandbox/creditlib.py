"""Statement helpers for credit analysts. Ships in the credit-analytics image."""
import pandas as pd


def read_statements(path):
    """A statement file (.csv from core banking, .xlsx from client uploads) as a DataFrame."""
    df = pd.read_excel(path) if str(path).endswith(".xlsx") else pd.read_csv(path)
    return df.rename(columns=lambda column: column.lstrip("\ufeff") if isinstance(column, str) else column)


def load_latest(path):
    """The most recent fiscal year's figures: {"fiscal_year": 2025, "revenue": ..., ...}."""
    df = read_statements(path)
    df["line_item"] = df["line_item"].str.strip().str.lower()
    df = df.set_index("line_item")
    year = max(int(str(c).removeprefix("FY")) for c in df.columns)
    # Core banking exports put the current year first.
    return {"fiscal_year": year, **df.iloc[:, 0].astype(float).to_dict()}


def ratios(path):
    """Latest fiscal year's policy ratios, rounded to two decimal places."""
    latest = load_latest(path)
    ebitda = (latest["revenue"] - latest["cost_of_goods_sold"]
              - latest["operating_expenses"])
    return {
        "fiscal_year": latest["fiscal_year"],
        "dscr": round((ebitda - latest["income_tax"])
                      / (latest["interest_expense"] + latest["current_portion_ltd"]), 2),
        "leverage": round(latest["total_debt"] / ebitda, 2),
        "current_ratio": round(latest["current_assets"] / latest["current_liabilities"], 2),
    }
