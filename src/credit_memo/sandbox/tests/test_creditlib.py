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


def test_latest_year_when_the_newest_year_is_last(tmp_path):
    path = tmp_path / "B029.csv"
    pd.DataFrame({"line_item": ["revenue", "total_debt"], "FY2023": [1000.0, 350.0], "FY2024": [1100.0, 320.0],
                  "FY2025": [1200.0, 300.0]}).to_csv(path, index=False)
    latest = creditlib.load_latest(path)
    assert latest == {"fiscal_year": 2025, "revenue": 1200.0, "total_debt": 300.0}


def test_policy_ratios_for_the_latest_year(tmp_path):
    path = tmp_path / "B002.csv"
    pd.DataFrame({
        "line_item": ["revenue", "cost_of_goods_sold", "operating_expenses", "income_tax", "interest_expense",
                      "current_portion_ltd", "total_debt", "current_assets", "current_liabilities"],
        "FY2024": [900.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
        "FY2025": [1000.0, 400.0, 200.0, 50.0, 100.0, 50.0, 800.0, 300.0, 200.0],
    }).to_csv(path, index=False)
    assert creditlib.ratios(path) == {"fiscal_year": 2025, "dscr": 2.33, "leverage": 2.0, "current_ratio": 1.5}
