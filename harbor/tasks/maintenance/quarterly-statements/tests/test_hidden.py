"""Statement files with quarterly columns. The agent never sees these tests."""
import pandas as pd
import pytest

import creditlib
import trend


def write(path, columns: dict):
    """Write a statement file. `columns` maps each column header to its values, in file order."""
    frame = pd.DataFrame(columns)
    frame.to_excel(path, index=False) if str(path).endswith(".xlsx") else frame.to_csv(path, index=False)
    return path

QUARTERLY = {
    "line_item": ["revenue", "interest_expense", "net_income", "current_assets", "total_debt", "total_equity"],
    "Q1 FY2025": [250, 5, 20, 400, 900, 500],
    "Q2 FY2025": [300, 5, 30, 420, 880, 530],
    "Q3 FY2025": [350, 5, 40, 450, 860, 570],
    "Q4 FY2025": [300, 5, 30, 430, 840, 600],
}


def test_income_statement_lines_are_the_sum_of_the_quarters(tmp_path):
    latest = creditlib.load_latest(write(tmp_path / "upload.xlsx", QUARTERLY))
    assert latest["fiscal_year"] == 2025
    assert (latest["revenue"], latest["interest_expense"], latest["net_income"]) == (1200.0, 20.0, 120.0)


def test_balance_sheet_lines_are_the_year_end_position(tmp_path):
    """Debt of 840 at year end is not debt of 3,480. A balance is a position, not a flow."""
    latest = creditlib.load_latest(write(tmp_path / "upload.xlsx", QUARTERLY))
    assert (latest["current_assets"], latest["total_debt"], latest["total_equity"]) == (430.0, 840.0, 600.0)


def test_a_year_in_progress_is_not_the_latest_year(tmp_path):
    columns = {**QUARTERLY, "Q1 FY2026": [280, 5, 25, 440, 820, 625], "Q2 FY2026": [320, 5, 35, 460, 800, 660]}
    latest = creditlib.load_latest(write(tmp_path / "upload.csv", columns))
    assert (latest["fiscal_year"], latest["revenue"]) == (2025, 1200.0)


def test_an_annual_file_is_unchanged(tmp_path):
    export = write(tmp_path / "export.csv", {"line_item": ["revenue", "total_debt"], "FY2025": [1200, 840],
                                             "FY2024": [1100, 900]})
    assert creditlib.load_latest(export) == {"fiscal_year": 2025, "revenue": 1200.0, "total_debt": 840.0}
