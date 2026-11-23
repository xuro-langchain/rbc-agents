"""Statement files with numbers stored as text fail to load. The agent never sees these tests."""
import pandas as pd
import pytest

import creditlib
import trend


def write(path, columns: dict):
    """Write a statement file. `columns` maps each column header to its values, in file order."""
    frame = pd.DataFrame(columns)
    frame.to_excel(path, index=False) if str(path).endswith(".xlsx") else frame.to_csv(path, index=False)
    return path


def test_thousands_separators_and_brackets(tmp_path):
    path = write(tmp_path / "upload.csv", {"line_item": ["revenue", "net_income"],
                                           "FY2025": ["12,340", "(120)"], "FY2024": ["11,000", "85"]})
    assert creditlib.load_latest(path) == {"fiscal_year": 2025, "revenue": 12340.0, "net_income": -120.0}


def test_a_dash_or_an_empty_cell_is_zero(tmp_path):
    path = write(tmp_path / "upload.xlsx", {"line_item": ["revenue", "income_tax", "interest_expense"],
                                            "FY2025": ["1,200", "-", None], "FY2024": ["1,100", "30", "12"]})
    assert creditlib.load_latest(path) == {"fiscal_year": 2025, "revenue": 1200.0, "income_tax": 0.0,
                                           "interest_expense": 0.0}


def test_an_empty_row_is_dropped(tmp_path):
    path = write(tmp_path / "upload.xlsx", {"line_item": ["revenue", None, "total_debt"],
                                            "FY2025": ["1,200", None, "300"], "FY2024": ["1,100", None, "320"]})
    assert creditlib.load_latest(path) == {"fiscal_year": 2025, "revenue": 1200.0, "total_debt": 300.0}


def test_a_negative_number_stays_negative(tmp_path):
    path = write(tmp_path / "export.csv", {"line_item": ["net_income"], "FY2025": [-45.5], "FY2024": [10]})
    assert creditlib.load_latest(path) == {"fiscal_year": 2025, "net_income": -45.5}


def test_the_trend_table_reads_the_same_file(tmp_path):
    """Analysts run the trend table on the same upload. A fix for one function only leaves this broken."""
    path = write(tmp_path / "upload.csv", {"line_item": ["revenue", "net_income"],
                                           "FY2025": ["12,100", "(120)"], "FY2024": ["11,000", "(100)"]})
    assert trend.growth(path, "revenue") == 0.1
    assert trend.growth(path, "net_income") == 0.2
