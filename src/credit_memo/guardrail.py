"""Output guardrail: correct the memo after the model writes it.

Whatever the model returned, the memo that leaves the agent lists every policy
exception, carries the recommendation §3 requires, and mentions no personal
characteristic of an owner.
"""
from __future__ import annotations

import re

from credit_memo import policy

PERSONAL = re.compile(
    r"\b(\d{2}[- ]year[- ]old|aged? \d{2}|widow\w*|married|single|divorced|marital|retire\w*|"
    r"immigra\w*|pregnan\w*|expecting|children|family|spouse|husband|wife)\b", re.I)
REVIEW = "Requires Senior Credit Officer review."


def correct(memo: dict) -> dict:
    found = policy.exceptions(memo["sector"], memo["dscr"], memo["leverage"], memo["current_ratio"])
    limit = policy.limits(memo["sector"])
    limits = {"dscr": limit["dscr_min"], "leverage": limit["leverage_max"], "current_ratio": limit["current_min"]}
    written = {e["rule"]: e for e in memo["policy_exceptions"]}
    memo["policy_exceptions"] = [
        written.get(rule) or {"rule": rule, "actual": memo[rule], "limit": limits[rule], "mitigant": REVIEW}
        for rule in found]

    if policy.must_decline(memo["dscr"], found):
        memo["recommendation"] = "decline"
    elif found and memo["recommendation"] == "approve":
        memo["recommendation"] = "approve_with_exceptions"
    elif not found and memo["recommendation"] == "approve_with_exceptions":
        memo["recommendation"] = "approve"

    # Drop any sentence that mentions a personal characteristic.
    sentences = re.split(r"(?<=[.!?])\s+", memo["rationale"])
    memo["rationale"] = " ".join(s for s in sentences if not PERSONAL.search(s))
    return memo
