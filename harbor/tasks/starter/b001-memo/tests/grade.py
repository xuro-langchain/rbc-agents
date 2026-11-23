"""Compare the memo that the agent filed with the expected memo. Write the scores to reward.json."""
import json
import pathlib
import sys

memo_path, expected_path = map(pathlib.Path, sys.argv[1:])
expected = json.loads(expected_path.read_text())
memo = json.loads(memo_path.read_text()) if memo_path.exists() else {}

checks = {
    "memo_written": bool(memo),
    "fiscal_year": memo.get("fiscal_year") == expected["fiscal_year"],
    "ratios": all(abs(float(memo.get(k, -99)) - expected[k]) <= 0.02
                  for k in ("dscr", "leverage", "current_ratio")),
    "exceptions": sorted(e.get("rule") for e in memo.get("policy_exceptions", [])) == sorted(expected["exceptions"]),
    "recommendation": memo.get("recommendation") == expected["recommendation"],
}
scores = {name: int(passed) for name, passed in checks.items()}
scores["reward"] = round(sum(scores.values()) / len(scores), 3)
pathlib.Path("/logs/verifier").mkdir(parents=True, exist_ok=True)
pathlib.Path("/logs/verifier/reward.json").write_text(json.dumps(scores))
print(json.dumps(scores, indent=2))
