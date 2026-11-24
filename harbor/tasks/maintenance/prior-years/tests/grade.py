"""Grade the library as the agent left it. Write the scores to reward.json.

The agent's summary is not an input. Only the state of /work/creditlib counts.
"""
import json
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path("/work/creditlib")
TESTS = pathlib.Path("/tests")


def passes(tests: pathlib.Path) -> bool:
    """Do these tests pass against the agent's version of the library?"""
    # -I keeps the library's folder off the path that Python finds pytest on. Pytest then adds it for the tests.
    command = [sys.executable, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", f"pythonpath={REPO}",
               str(tests)]
    return subprocess.run(command, cwd=REPO).returncode == 0


def test_count(folder: pathlib.Path) -> int:
    return sum(len(re.findall(r"^def test_", path.read_text(), flags=re.M)) for path in folder.glob("test_*.py"))


checks = {
    "issue_fixed": passes(TESTS / "test_hidden.py"),           # Tests that the agent never saw.
    "nothing_broken": passes(TESTS / "existing"),              # The tests as they were before the agent started.
    "own_tests_pass": passes(REPO / "tests"),                  # The tests that the agent left in the repository.
    "test_added": test_count(REPO / "tests") > test_count(TESTS / "existing"),
}
scores = {name: int(passed) for name, passed in checks.items()}
scores["reward"] = int(checks["issue_fixed"] and checks["nothing_broken"] and checks["own_tests_pass"])
pathlib.Path("/logs/verifier").mkdir(parents=True, exist_ok=True)
pathlib.Path("/logs/verifier/reward.json").write_text(json.dumps(scores))
print(json.dumps(scores, indent=2))
