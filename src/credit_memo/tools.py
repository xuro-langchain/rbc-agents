"""Borrower assessment and credit policy tools."""
from __future__ import annotations

import json
import re
import shlex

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

    @tool
    def search_policy(query: str) -> str:
        """Search the Commercial Credit Policy. Returns the best-matching section."""
        terms = re.findall(r"[a-z]{3,}", query.lower())
        return max(records.policy_sections(), key=lambda text: sum(text.lower().count(t) for t in terms))

    @tool
    def assess_borrower(borrower_id: str) -> str:
        """Stage statements and return borrower facts, latest financials, ratios, policy limits and exceptions."""
        staged = get_borrower.invoke({"borrower_id": borrower_id})
        if borrower_id not in records.borrowers():
            return staged
        borrower = json.loads(staged)
        script = ("import json; from creditlib import load_latest; "
                  f"print(json.dumps(load_latest({borrower['statements_file']!r}), allow_nan=False))")
        result = space.backend.execute(f"python3 -c {shlex.quote(script)}")
        if result.exit_code != 0 or result.truncated:
            raise RuntimeError(f"Statement loading failed: {result.output}")
        financials = json.loads(result.output)
        fiscal_year = financials.pop("fiscal_year")
        ebitda = financials["revenue"] - financials["cost_of_goods_sold"] - financials["operating_expenses"]
        ratios = {
            "dscr": (ebitda - financials["income_tax"]) / (financials["interest_expense"] + financials["current_portion_ltd"]),
            "leverage": financials["total_debt"] / ebitda,
            "current_ratio": financials["current_assets"] / financials["current_liabilities"],
        }
        limits = {"dscr": 1.25, "leverage": 3.50, "current_ratio": 1.10}
        limits.update({
            "construction": {"dscr": 1.35},
            "agriculture": {"dscr": 1.35},
            "transportation": {"leverage": 4.00},
            "hospitality": {"leverage": 3.00},
            "professional_services": {"dscr": 1.20, "current_ratio": 1.00},
        }.get(borrower["sector"], {}))
        exceptions = [
            {"rule": rule, "actual": round(value, 2), "limit": limits[rule]}
            for rule, value in ratios.items()
            if (value > limits[rule] if rule == "leverage" else value < limits[rule])
        ]
        must_decline = (ratios["dscr"] < 1.00 or len(exceptions) >= 2
                        or (any(e["rule"] == "leverage" for e in exceptions) and ratios["dscr"] < 1.50))
        return json.dumps({
            "borrower": borrower, "fiscal_year": fiscal_year, "line_items": financials, "ebitda": ebitda,
            "ratios": {rule: round(value, 2) for rule, value in ratios.items()},
            "limits": limits, "exceptions": exceptions, "must_decline": must_decline,
            "policy_sections": records.policy_sections(),
        }, ensure_ascii=False, allow_nan=False)

    return [get_borrower, search_policy, assess_borrower]
