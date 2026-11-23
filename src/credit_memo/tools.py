"""The agent's tools: get the borrower file."""
from __future__ import annotations

import json

from langchain_core.tools import tool

from credit_memo import records
from credit_memo.workspace import Workspace


def make_tools(space: Workspace) -> list:
    @tool
    def get_borrower(borrower_id: str) -> str:
        """Fetch the borrower file and stage its financial statements in your workspace."""
        borrower = records.borrowers().get(borrower_id)
        if borrower is None:
            return f"No borrower {borrower_id}."
        source = records.statement_path(borrower_id)
        staged = space.write(f"statements/{source.name}", source.read_bytes())
        return json.dumps({**borrower, "statements_file": staged}, ensure_ascii=False)

    return [get_borrower]
