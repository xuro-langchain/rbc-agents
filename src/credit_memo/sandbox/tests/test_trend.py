"""Tests for the trend tables. Run them from the library folder: python -m pytest"""
import pandas as pd

import trend


def test_growth_of_a_core_banking_export(tmp_path):
    path = tmp_path / "B001.csv"
    pd.DataFrame({"line_item": ["revenue", "total_debt"], "FY2025": [1200.0, 300.0], "FY2024": [1000.0, 320.0],
                  "FY2023": [900.0, 350.0]}).to_csv(path, index=False)
    assert trend.growth(path, "revenue") == 0.2
    assert trend.growth(path, "total_debt") == -0.0625


def test_cagr_over_five_years_uses_year_names_not_column_order(tmp_path):
    path = tmp_path / "B002.csv"
    # Columns deliberately out of order: the oldest year is not the last column.
    pd.DataFrame({"line_item": ["revenue"], "FY2023": [1210.0], "FY2025": [1464.1], "FY2021": [1000.0],
                  "FY2024": [1331.0], "FY2022": [1100.0]}).to_csv(path, index=False)
    assert trend.cagr(path, "revenue") == 0.1   # 1000 -> 1464.1 over 4 years is 10% a year.
