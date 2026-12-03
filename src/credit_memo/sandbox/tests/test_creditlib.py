"""Tests for creditlib. Run them from the library folder: python -m pytest"""
import pandas as pd

import creditlib
import trend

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


def test_cagr_over_five_years_in_either_column_order(tmp_path):
    # 1000 grows 10% a year for four years: FY2021 1000 -> FY2025 1464.1.
    years = ["FY2025", "FY2024", "FY2023", "FY2022", "FY2021"]   # newest first
    values = [1464.1, 1331.0, 1210.0, 1100.0, 1000.0]            # same order as years
    newest_first = tmp_path / "B200.csv"
    pd.DataFrame({"line_item": ["revenue"], **{y: [v] for y, v in zip(years, values)}}).to_csv(newest_first, index=False)
    oldest_first = tmp_path / "B201.xlsx"
    pd.DataFrame({"line_item": ["revenue"], **{y: [v] for y, v in zip(reversed(years), reversed(values))}}).to_excel(
        oldest_first, index=False)
    assert trend.cagr(newest_first, "revenue") == 0.1
    assert trend.cagr(oldest_first, "revenue") == 0.1
