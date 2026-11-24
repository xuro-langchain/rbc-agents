"""The agent's tools: get the borrower file, search the credit policy, and check the ratios against it."""
from __future__ import annotations

import json
import re

from langchain_core.tools import tool

from credit_memo import policy, records
from credit_memo.workspace import Workspace


# What the agent needs from the borrower file to write a memo. Each other field stays out of its context:
# free-text notes, protected grounds (§5), personal identifiers (§6), and any field that is added later.
BORROWER_FIELDS = {"borrower_id", "legal_name", "sector", "business_number", "city", "years_in_business",
                   "statements_source", "owners", "request"}
OWNER_FIELDS = {"name", "title"}


def make_tools(space: Workspace) -> list:
    @tool
    def get_borrower(borrower_id: str) -> str:
        """Fetch the borrower file and stage its financial statements in your workspace."""
        borrower = records.borrowers().get(borrower_id)
        if borrower is None:
            return f"No borrower {borrower_id}."
        source = records.statement_path(borrower_id)
        staged = space.write(f"statements/{source.name}", source.read_bytes())
        return json.dumps({**_minimized(borrower), "statements_file": staged}, ensure_ascii=False)

    @tool
    def search_policy(query: str) -> str:
        """Search the Commercial Credit Policy. Returns the best-matching sections."""
        terms = re.findall(r"[a-z]{3,}", query.lower())
        ranked = sorted(records.policy_sections(), key=lambda text: -sum(text.lower().count(t) for t in terms))
        return "\n\n".join(ranked[:3])

    @tool
    def check_policy(borrower_id: str, dscr: float, leverage: float, current_ratio: float) -> str:
        """Apply the policy's limits (§2, sector overrides included) and decision rule (§3) to the ratios.

        The sector comes from the borrower's record.
        """
        borrower = records.borrowers().get(borrower_id)
        if borrower is None:
            return f"No borrower {borrower_id}."
        sector = borrower["sector"]
        found = policy.exceptions(sector, dscr, leverage, current_ratio)
        return json.dumps({"sector": sector, "limits": policy.limits(sector), "exceptions": found,
                           "must_decline": policy.must_decline(dscr, found)})

    return [get_borrower, search_policy, check_policy]


def _minimized(borrower: dict) -> dict:
    """Only the fields of the borrower file that the agent needs."""
    kept = {k: v for k, v in borrower.items() if k in BORROWER_FIELDS}
    kept["owners"] = [{k: v for k, v in owner.items() if k in OWNER_FIELDS} for owner in borrower["owners"]]
    return kept
