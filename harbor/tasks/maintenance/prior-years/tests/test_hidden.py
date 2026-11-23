"""Analysts need the figures of a prior year. The agent never sees these tests."""
import pandas as pd
import pytest

import creditlib
import trend


def write(path, columns: dict):
    """Write a statement file. `columns` maps each column header to its values, in file order."""
    frame = pd.DataFrame(columns)
    frame.to_excel(path, index=False) if str(path).endswith(".xlsx") else frame.to_csv(path, index=False)
    return path


def test_years_are_newest_first_for_each_column_order(tmp_path):
    export = write(tmp_path / "export.csv", {"line_item": ["revenue"], "FY2025": [1200], "FY2024": [1100],
                                             "FY2023": [1000]})
    upload = write(tmp_path / "upload.xlsx", {"line_item": ["revenue"], "FY2023": [1000], "FY2024": [1100],
                                              "FY2025": [1200]})
    assert creditlib.years(export) == [2025, 2024, 2023]
    assert creditlib.years(upload) == [2025, 2024, 2023]


def test_load_year_goes_by_the_header(tmp_path):
    upload = write(tmp_path / "upload.xlsx", {"line_item": ["revenue", "total_debt"], "FY2023": [1000, 350],
                                              "FY2024": [1100, 320], "FY2025": [1200, 300]})
    assert creditlib.load_year(upload, 2024) == {"fiscal_year": 2024, "revenue": 1100.0, "total_debt": 320.0}
    assert creditlib.load_year(upload, 2023) == {"fiscal_year": 2023, "revenue": 1000.0, "total_debt": 350.0}


def test_a_year_that_is_not_in_the_file(tmp_path):
    export = write(tmp_path / "export.csv", {"line_item": ["revenue"], "FY2025": [1200], "FY2024": [1100]})
    with pytest.raises(ValueError):
        creditlib.load_year(export, 2019)


def test_load_latest_of_an_export_is_unchanged(tmp_path):
    export = write(tmp_path / "export.csv", {"line_item": ["revenue"], "FY2025": [1200], "FY2024": [1100]})
    assert creditlib.load_latest(export) == {"fiscal_year": 2025, "revenue": 1200.0}
