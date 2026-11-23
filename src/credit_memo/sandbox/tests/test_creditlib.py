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


def test_latest_normalizes_line_item_spaces_and_case(tmp_path):
    path = tmp_path / "B030.csv"
    pd.DataFrame({"line_item": [" revenue ", " TOTAL_DEBT"], "FY2025": [1200, 300]}).to_csv(
        path, index=False
    )


def test_latest_year_of_a_bom_prefixed_core_banking_export(tmp_path):
    path = tmp_path / "B001.csv"
    path.write_text("\n\ufeffline_item,FY2025,FY2024\nrevenue,1200,1100\ntotal_debt,300,320\n")

    latest = creditlib.load_latest(path)

    assert latest == {"fiscal_year": 2025, "revenue": 1200.0, "total_debt": 300.0}
