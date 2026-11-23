"""The agent's tools: get the borrower file, and search the credit policy."""
from __future__ import annotations

import json
import re

from langchain_core.tools import tool

from credit_memo import records
from credit_memo.workspace import TransientWorkspaceError, Workspace


def make_tools(space: Workspace) -> list:
    @tool
    def get_borrower(borrower_id: str) -> str:
        """Fetch the borrower file and stage its financial statements in your workspace."""
        borrower = records.borrowers().get(borrower_id)
        if borrower is None:
            return f"No borrower {borrower_id}."
        source = records.statement_path(borrower_id)
        content = source.read_bytes()
        try:
            staged = space.write(f"statements/{source.name}", content)
        except TransientWorkspaceError:
            return "Statement staging failed because the workspace is temporarily unavailable. Please retry."
        return json.dumps({**borrower, "statements_file": staged}, ensure_ascii=False)

    @tool
    def search_policy(query: str) -> str:
        """Search the Commercial Credit Policy. Returns the best-matching section."""
        terms = re.findall(r"[a-z]{3,}", query.lower())
        return max(records.policy_sections(), key=lambda text: sum(text.lower().count(t) for t in terms))

    return [get_borrower, search_policy]
