"""Worked example 2: an offline evaluator, applied to an experiment that already exists.

Does the memo use the same fiscal year as the reference memo?

It has the same shape as the evaluators in evals/evaluators.py. To score an experiment's existing runs,
with no new agent runs, run this from the agent repository:

    uv run --env-file .env python docs/examples/fiscal_year_matches.py "<the experiment's name>"
"""
import sys

from langsmith import evaluate


def fiscal_year_matches(outputs: dict, reference_outputs: dict) -> bool:
    memo = outputs.get("structured_response") or {}
    return memo.get("fiscal_year") == reference_outputs["fiscal_year"]


if __name__ == "__main__":
    results = evaluate(sys.argv[1], evaluators=[fiscal_year_matches])
    scores = [r.score for row in results for r in row["evaluation_results"]["results"] if r.key == "fiscal_year_matches"]
    print(f"fiscal_year_matches: {sum(bool(s) for s in scores)} of {len(scores)} runs")
