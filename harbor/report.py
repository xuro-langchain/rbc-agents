"""Print one Harbor job as a Markdown table: python harbor/report.py <jobs directory>

The table has one row for each task, with the reward and each check.
"""
import json
import pathlib
import sys

job = sorted(pathlib.Path(sys.argv[1]).glob("*/result.json"))[-1].parent
rewards = {path.parts[-3].split("__")[0]: json.loads(path.read_text())
           for path in sorted(job.glob("*/verifier/reward.json"))}
if not rewards:
    sys.exit("No trial has a reward. Look at the job log.")

checks = [key for key in next(iter(rewards.values())) if key != "reward"]
print("| task | reward | " + " | ".join(checks) + " |")
print("|---|---|" + "---|" * len(checks))
for task, reward in rewards.items():
    marks = " | ".join("✅" if reward[key] else "⛔" for key in checks)
    print(f"| `{task}` | {reward['reward']} | {marks} |")
mean = sum(r["reward"] for r in rewards.values()) / len(rewards)
print(f"\nMean reward: **{mean:.2f}** for {len(rewards)} tasks.")
