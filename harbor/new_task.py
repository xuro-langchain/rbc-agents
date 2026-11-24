"""Make a Harbor task for each borrower. One task is one credit memo.

    python harbor/new_task.py starter B001 B013     # makes tasks/starter/b001-memo and b013-memo

A task has an instruction and a verifier. The agent cannot see the verifier.
The verifier grades the memo that the agent files (output/memo.json) against
tests/expected.json.

If the borrower has a reference memo, the expected values come from it.
If not, you must enter the expected values. Compute them from the borrower's
statements.
"""
import json
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
BORROWERS = {b["borrower_id"]: b for b in json.loads((ROOT / "data/borrowers.json").read_text())}
REFERENCE = {m["borrower_id"]: m["reference"]
             for m in json.loads((ROOT / "evals/reference_memos.json").read_text())}
TO_FILL = {"fiscal_year": None, "dscr": None, "leverage": None, "current_ratio": None,
           "exceptions": [], "recommendation": None}


def scaffold(suite: str, borrower_id: str) -> pathlib.Path:
    b = BORROWERS[borrower_id]
    r = b["request"]
    task = HERE / "tasks" / suite / f"{borrower_id.lower()}-memo"
    if task.exists():   # The folder can hold expected values that a person entered.
        sys.exit(f"{task.relative_to(ROOT)} exists. Delete the folder to make the task again.")
    shutil.copytree(HERE / "template", task)
    (task / "task.toml").write_text((task / "task.toml").read_text().format(task=task.name, **b))
    (task / "instruction.md").write_text(
        f"Draft the credit memo for {b['legal_name']} ({borrower_id}): ${r['amount']:,.0f} {r['type']}, "
        f"{r['term_years']}-year term, for {r['purpose']}.\n")

    # Harbor requires this folder. It stays empty, because each trial boots from the shared image.
    (task / "environment").mkdir()
    (task / "environment/README.md").write_text(
        "This task boots from the credit-analytics image that production uses. Refer to harbor/run.sh.\n")

    expected = REFERENCE.get(borrower_id, TO_FILL)
    (task / "tests/expected.json").write_text(json.dumps(expected, indent=2) + "\n")
    if borrower_id in REFERENCE:   # With a reference solution, `run.sh <suite> oracle` can prove the task has a solution.
        memo = {"borrower_id": borrower_id, "sector": b["sector"],
                **{key: value for key, value in expected.items() if key != "exceptions"},
                "policy_exceptions": [{"rule": rule} for rule in expected["exceptions"]]}
        (task / "solution").mkdir()
        (task / "solution/solve.sh").write_text(
            "#!/bin/bash\nmkdir -p /work/output\ncat > /work/output/memo.json <<'JSON'\n"
            f"{json.dumps(memo, indent=2)}\nJSON\n")
        (task / "solution/solve.sh").chmod(0o755)
    (task / "tests/test.sh").chmod(0o755)
    return task


if __name__ == "__main__":
    suite, *borrower_ids = sys.argv[1:]
    for borrower_id in borrower_ids:
        task = scaffold(suite, borrower_id)
        note = "" if borrower_id in REFERENCE else "  <- enter the expected values in tests/expected.json"
        print(f"{task.relative_to(ROOT)}{note}")
