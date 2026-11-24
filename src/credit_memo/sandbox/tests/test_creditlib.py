"""Tests for creditlib. Run them from the library folder: python -m pytest"""
import pandas as pd

import creditlib

LINES = {"revenue": [1200.0, 1100.0, 1000.0], "total_debt": [300.0, 320.0, 350.0]}


def statement(path, years=("FY2025", "FY2024", "FY2023")):
    """Write a statement file with the newest year first, as core banking exports it."""
    frame = pd.DataFrame({"line_item": list(LINES), **{year: [LINES[line][i] for line in LINES]
                                                       for i, year in enumerate(years)}})
    frame.to_excel(path, index=False) if str(path).endswith(".xlsx") else frame.to_csv(path, index=False)
    return path


def test_reads_a_core_banking_export(tmp_path):
    frame = creditlib.read_statements(statement(tmp_path / "B001.csv"))
    assert list(frame.columns) == ["line_item", "FY2025", "FY2024", "FY2023"]


def test_reads_a_client_upload(tmp_path):
    frame = creditlib.read_statements(statement(tmp_path / "B029.xlsx"))
    assert frame.shape == (2, 4)


def test_latest_year_of_a_core_banking_export(tmp_path):
    latest = creditlib.load_latest(statement(tmp_path / "B001.csv"))
    assert latest == {"fiscal_year": 2025, "revenue": 1200.0, "total_debt": 300.0}


def test_latest_year_when_years_are_oldest_first(tmp_path):
    # Regression: the figures came from the first column, FY2023, while fiscal_year said 2025.
    path = tmp_path / "ascending.csv"
    pd.DataFrame({"line_item": ["revenue", "total_debt"],
                  "FY2023": [1000.0, 350.0], "FY2024": [1100.0, 320.0], "FY2025": [1200.0, 300.0]}).to_csv(path, index=False)
    assert creditlib.load_latest(path) == {"fiscal_year": 2025, "revenue": 1200.0, "total_debt": 300.0}


def test_policy_ratios_for_latest_year(tmp_path):
    # EBITDA 1000-400-150=450; DSCR (450-45)/(70+30)=4.05; leverage 1000/450=2.22; current 600/250=2.40
    path = tmp_path / "ratios.csv"
    rows = {"revenue": 1000.0, "cost_of_goods_sold": 400.0, "operating_expenses": 150.0, "income_tax": 45.0,
            "interest_expense": 70.0, "current_portion_ltd": 30.0, "total_debt": 1000.0,
            "current_assets": 600.0, "current_liabilities": 250.0}
    pd.DataFrame({"line_item": list(rows), "FY2025": list(rows.values()),
                  "FY2024": [v * 0.9 for v in rows.values()]}).to_csv(path, index=False)
    assert creditlib.ratios(path) == {"fiscal_year": 2025, "dscr": 4.05, "leverage": 2.22, "current_ratio": 2.4}
