"""Memos for client uploads show the wrong year's figures. The agent never sees these tests."""
import pandas as pd
import pytest

import creditlib
import trend


def write(path, columns: dict):
    """Write a statement file. `columns` maps each column header to its values, in file order."""
    frame = pd.DataFrame(columns)
    frame.to_excel(path, index=False) if str(path).endswith(".xlsx") else frame.to_csv(path, index=False)
    return path

EXPECTED = {"fiscal_year": 2025, "revenue": 1200.0, "total_debt": 300.0}


def test_a_client_upload_lists_the_oldest_year_first(tmp_path):
    upload = write(tmp_path / "B029.xlsx", {"line_item": ["revenue", "total_debt"], "FY2023": [1000, 350],
                                            "FY2024": [1100, 320], "FY2025": [1200, 300]})
    assert creditlib.load_latest(upload) == EXPECTED


def test_the_years_in_no_order(tmp_path):
    upload = write(tmp_path / "upload.csv", {"line_item": ["revenue", "total_debt"], "FY2024": [1100, 320],
                                             "FY2025": [1200, 300], "FY2023": [1000, 350]})
    assert creditlib.load_latest(upload) == EXPECTED


def test_a_core_banking_export_is_unchanged(tmp_path):
    export = write(tmp_path / "B001.csv", {"line_item": ["revenue", "total_debt"], "FY2025": [1200, 300],
                                           "FY2024": [1100, 320], "FY2023": [1000, 350]})
    assert creditlib.load_latest(export) == EXPECTED


def test_the_trend_table_of_a_client_upload(tmp_path):
    """The trend table has the same mistake. A fix for load_latest only leaves it wrong."""
    upload = write(tmp_path / "B029.xlsx", {"line_item": ["revenue", "total_debt"], "FY2023": [1000, 350],
                                            "FY2024": [1100, 320], "FY2025": [1210, 300]})
    assert trend.growth(upload, "revenue") == 0.1


def test_the_trend_table_with_the_years_in_no_order(tmp_path):
    """The file type and the order of the columns do not tell which year is the latest. The headers do."""
    upload = write(tmp_path / "upload.csv", {"line_item": ["revenue", "total_debt"], "FY2024": [1100, 320],
                                             "FY2025": [1210, 300], "FY2023": [1000, 350]})
    assert trend.growth(upload, "revenue") == 0.1
