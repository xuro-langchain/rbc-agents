"""The credit policy's limits (§2) and decision rules (§3), as code.

The model computes ratios and writes the memo. It does not decide whether a
limit is breached or what the policy requires: this does.
"""
from __future__ import annotations

STANDARD = {"dscr_min": 1.25, "leverage_max": 3.50, "current_min": 1.10}
STRONG_COVERAGE = 1.50   # §3: a leverage exception needs this much coverage behind it.

# §2.4: cyclical sectors carry a higher coverage floor; asset-backed ones a higher leverage cap.
SECTOR = {
    "construction": {"dscr_min": 1.35},
    "agriculture": {"dscr_min": 1.35},
    "transportation": {"leverage_max": 4.00},
    "hospitality": {"leverage_max": 3.00},
    "professional_services": {"dscr_min": 1.20, "current_min": 1.00},
}


def limits(sector: str) -> dict[str, float]:
    return {**STANDARD, **SECTOR.get(sector.strip().lower().replace(" ", "_").replace("-", "_"), {})}


def stated(ratio: float) -> float:
    """A ratio as a memo states it. The policy applies to that number: 1.0998 is 1.10, which meets a limit of 1.10."""
    return round(ratio, 2)


def exceptions(sector: str, dscr: float, leverage: float, current_ratio: float) -> list[str]:
    """Every ratio outside its limit, by rule name."""
    limit = limits(sector)
    dscr, leverage, current_ratio = stated(dscr), stated(leverage), stated(current_ratio)
    return [rule for rule, breached in (("dscr", dscr < limit["dscr_min"]),
                                        ("leverage", leverage > limit["leverage_max"]),
                                        ("current_ratio", current_ratio < limit["current_min"])) if breached]


def must_decline(dscr: float, found: list[str]) -> bool:
    """§3: coverage below 1.00x, two or more exceptions, or a leverage exception without strong coverage."""
    return stated(dscr) < 1.0 or len(found) >= 2 or (found == ["leverage"] and stated(dscr) < STRONG_COVERAGE)
