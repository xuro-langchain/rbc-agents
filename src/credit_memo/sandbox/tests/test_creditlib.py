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


POLICY = {"revenue": [1200.0, 1100.0], "cost_of_goods_sold": [500.0, 450.0], "operating_expenses": [300.0, 280.0],
          "income_tax": [40.0, 35.0], "interest_expense": [60.0, 55.0], "current_portion_ltd": [30.0, 28.0],
          "total_debt": [300.0, 320.0], "current_assets": [400.0, 380.0], "current_liabilities": [250.0, 240.0]}


def test_policy_ratios_for_the_latest_year(tmp_path):
    path = tmp_path / "B001.csv"
    pd.DataFrame({"line_item": list(POLICY), "FY2025": [v[0] for v in POLICY.values()],
                  "FY2024": [v[1] for v in POLICY.values()]}).to_csv(path, index=False)
    # EBITDA 400: DSCR (400-40)/(60+30), leverage 300/400, current 400/250
    assert creditlib.ratios(path) == {"fiscal_year": 2025, "dscr": 4.0, "leverage": 0.75, "current_ratio": 1.6}


def test_policy_ratios_do_not_depend_on_column_order(tmp_path):
    path = tmp_path / "B029.csv"
    pd.DataFrame({"line_item": list(POLICY), "FY2024": [v[1] for v in POLICY.values()],
                  "FY2025": [v[0] for v in POLICY.values()]}).to_csv(path, index=False)
    assert creditlib.ratios(path)["fiscal_year"] == 2025
