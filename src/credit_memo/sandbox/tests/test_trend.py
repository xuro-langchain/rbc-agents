"""Tests for the trend tables. Run them from the library folder: python -m pytest"""
from pathlib import Path

import pandas as pd
import pytest

import trend

STATEMENTS = Path(__file__).resolve().parents[4] / "data" / "statements"


def test_growth_of_a_core_banking_export(tmp_path):
    path = tmp_path / "B001.csv"
    pd.DataFrame({"line_item": ["revenue", "total_debt"], "FY2025": [1200.0, 300.0], "FY2024": [1000.0, 320.0],
                  "FY2023": [900.0, 350.0]}).to_csv(path, index=False)
    assert trend.growth(path, "revenue") == 0.2
    assert trend.growth(path, "total_debt") == -0.0625


@pytest.mark.parametrize(("borrower", "growth"), [("B030", 0.0525), ("B032", 0.0526)])
def test_growth_of_a_template_2_upload(borrower, growth):
    assert trend.growth(STATEMENTS / f"{borrower}.xlsx", "revenue") == growth
