"""The bank's records: borrower files, financial statements, and the credit policy.

The records are synthetic files in data/. In a bank, they come from core
banking, the document store, and the policy library.
"""
from __future__ import annotations

import json
import pathlib
import re

# An installed package contains the data. A repository checkout reads the data from data/.
_HERE = pathlib.Path(__file__).resolve().parent
DATA = next(d for d in (_HERE / "data", _HERE.parents[1] / "data") if (d / "borrowers.json").exists())


def borrowers() -> dict[str, dict]:
    return {b["borrower_id"]: b for b in json.loads((DATA / "borrowers.json").read_text())}


def statement_path(borrower_id: str) -> pathlib.Path:
    """The statement file. A core banking export is a .csv. A workbook from the upload portal is a .xlsx."""
    return next((DATA / "statements").glob(f"{borrower_id}.*"))


def policy_text() -> str:
    return (DATA / "credit_policy.md").read_text(encoding="utf-8")


def policy_sections() -> list[str]:
    """The policy as a list of sections. Each section starts at a '## §' heading."""
    text = policy_text()
    return ["§" + s.strip() for s in re.split(r"^## §", text, flags=re.M)[1:]]
