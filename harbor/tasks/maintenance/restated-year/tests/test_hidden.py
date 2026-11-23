"""Statement files with a restated year fail to load. The agent never sees these tests."""
import pandas as pd
import pytest

import creditlib
import trend


def write(path, columns: dict):
    """Write a statement file. `columns` maps each column header to its values, in file order."""
    frame = pd.DataFrame(columns)
    frame.to_excel(path, index=False) if str(path).endswith(".xlsx") else frame.to_csv(path, index=False)
    return path


def test_a_restated_prior_year_does_not_break_the_latest_year(tmp_path):
    path = write(tmp_path / "upload.xlsx", {"line_item": ["revenue", "total_debt"], "FY2025": [1200, 300],
                                            "FY2024 (restated)": [1090, 330], "FY2024": [1100, 320],
                                            "FY2023": [1000, 350]})
    assert creditlib.load_latest(path) == {"fiscal_year": 2025, "revenue": 1200.0, "total_debt": 300.0}


def test_a_restated_latest_year_wins(tmp_path):
    path = write(tmp_path / "upload.csv", {"line_item": ["revenue", "total_debt"], "FY2025": [1200, 300],
                                           "FY2025 (restated)": [1150, 310], "FY2024": [1100, 320]})
    assert creditlib.load_latest(path) == {"fiscal_year": 2025, "revenue": 1150.0, "total_debt": 310.0}


def test_the_marker_in_upper_case(tmp_path):
    path = write(tmp_path / "upload.csv", {"line_item": ["revenue"], "FY2025 (RESTATED)": [1150],
                                           "FY2025": [1200], "FY2024": [1100]})
    assert creditlib.load_latest(path) == {"fiscal_year": 2025, "revenue": 1150.0}


def test_a_file_with_no_restated_year_is_unchanged(tmp_path):
    path = write(tmp_path / "export.csv", {"line_item": ["revenue"], "FY2025": [1200], "FY2024": [1100]})
    assert creditlib.load_latest(path) == {"fiscal_year": 2025, "revenue": 1200.0}


def test_the_trend_table_uses_the_restated_prior_year(tmp_path):
    """Growth is measured against the restated FY2024, which is the figure of record."""
    path = write(tmp_path / "upload.xlsx", {"line_item": ["revenue"], "FY2025": [1200], "FY2024 (restated)": [1000],
                                            "FY2024": [1100], "FY2023": [900]})
    assert trend.growth(path, "revenue") == 0.2
