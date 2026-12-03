"""Tests for creditlib. Run them from the library folder: python -m pytest"""
from pathlib import Path

import pandas as pd
import pytest

import creditlib

STATEMENTS = Path(__file__).resolve().parents[4] / "data" / "statements"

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


@pytest.mark.parametrize(("borrower", "revenue"), [("B030", 4410.0), ("B032", 22615.0)])
def test_latest_year_of_a_template_2_upload(borrower, revenue):
    latest = creditlib.load_latest(STATEMENTS / f"{borrower}.xlsx")
    assert latest["fiscal_year"] == 2025
    assert latest["revenue"] == revenue
