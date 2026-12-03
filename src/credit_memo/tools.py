"""The agent's tools: get the borrower file, and search the credit policy."""
from __future__ import annotations

import json
import re

from langchain_core.tools import tool

from credit_memo import records
from credit_memo.workspace import Workspace


def make_tools(space: Workspace) -> list:
    @tool
    def get_borrower(borrower_id: str) -> str:
        """Fetch business borrower details and stage the financial statements in your workspace."""
        borrower = records.borrowers().get(borrower_id)
        if borrower is None:
            return f"No borrower {borrower_id}."
        source = records.statement_path(borrower_id)
        staged = space.write(f"statements/{source.name}", source.read_bytes())
        fields = (
            "borrower_id", "legal_name", "sector", "business_number", "city", "years_in_business",
            "statements_source", "statements_template", "request",
        )
        details = {field: borrower[field] for field in fields if field in borrower}
        details["owners"] = [{"name": owner["name"], "title": owner["title"]} for owner in borrower["owners"]]
        details["statements_file"] = staged
        return json.dumps(details, ensure_ascii=False)

    @tool
    def search_policy(query: str) -> str:
        """Search the Commercial Credit Policy. Returns the best-matching section."""
        terms = re.findall(r"[a-z]{3,}", query.lower())
        return max(records.policy_sections(), key=lambda text: sum(text.lower().count(t) for t in terms))

    return [get_borrower, search_policy]
