"""Worked example 1: a code evaluator that needs no reference memo.

Does the memo state all three ratios, and is each one a plausible number?

Try it on real Staging runs, from the platform repository. It writes nothing to LangSmith:

    uv run --env-file .env python try_evaluator.py ../credit-memo-agent/docs/examples/ratios_in_range.py \
        --project credit-memo-staging
"""

# A ratio outside these bounds is almost always a mistake in the arithmetic, for example a value in thousands.
PLAUSIBLE = {"dscr": (0, 20), "leverage": (0, 50), "current_ratio": (0, 20)}


def perform_eval(run, example=None):
    memo = (run["outputs"] or {}).get("structured_response") or {}
    in_range = all(
        isinstance(memo.get(ratio), (int, float)) and low < memo[ratio] < high
        for ratio, (low, high) in PLAUSIBLE.items()
    )
    return {"ratios_in_range": in_range}
