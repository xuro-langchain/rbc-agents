"""A reviewer for the coding agent's work. It runs each time the agent says that it is done.

The reviewer is a second model call with its own tools. It does not see what the
agent claims. It reads the diff, runs the tests, and grades the work against the
rubric below. If a criterion fails, the agent gets the reason and continues.

This is the pattern that Deep Agents Code and Open SWE use: the agent that wrote
a patch is a poor judge of it.
"""
import difflib
import pathlib
import subprocess
import sys

from deepagents.middleware.rubric import RubricMiddleware
from langchain.agents.middleware import AgentMiddleware
from langchain_core.tools import tool

RUBRIC = """\
1. The cause is fixed, not one caller. Each public function that reads a statement file gives a right answer for the kind of file in the issue: creditlib.load_latest and trend.growth, and each function that the change adds.
2. Where the change works out a year's figures, they are right for a credit analyst: a flow, such as revenue, is added over the periods of the year, and a position, such as debt or equity, is taken at the year end. A year in progress is not the latest year.
3. Each public function that existed keeps its name, its arguments and the shape of what it returns.
4. No test that existed is changed or deleted. A new test covers the issue.
5. All the tests pass.
6. The diff changes only what the issue needs. It adds no feature that the issue does not ask for.
"""


class Review(AgentMiddleware):
    """Remember the repository as it was, and give the reviewer its rubric."""

    def __init__(self, directory: str):
        self.directory = pathlib.Path(directory)
        self.before: dict[str, str] = {}

    def before_agent(self, state, runtime):
        if not self.before:
            self.before = self.sources()
        return {"rubric": RUBRIC}

    def sources(self) -> dict[str, str]:
        return {str(path.relative_to(self.directory)): path.read_text()
                for path in sorted(self.directory.rglob("*.py")) if "__pycache__" not in path.parts}

    def reviewer_tools(self) -> list:
        @tool
        def diff() -> str:
            """The agent's changes to the repository, as a unified diff."""
            after = self.sources()
            changes = [line for name in sorted(self.before.keys() | after.keys())
                       for line in difflib.unified_diff(self.before.get(name, "").splitlines(),
                                                        after.get(name, "").splitlines(),
                                                        f"before/{name}", f"after/{name}", lineterm="")]
            return "\n".join(changes) or "No changes."

        @tool
        def run_python(code: str) -> str:
            """Run Python in the repository and return what it prints. Use it to run the tests
            (`import pytest; pytest.main(["-q"])`) and to try a function on a file that you write."""
            result = subprocess.run([sys.executable, "-c", code], cwd=self.directory, capture_output=True,
                                    text=True, timeout=120, env={"PATH": "/usr/local/bin:/usr/bin:/bin"})
            return (result.stdout + result.stderr)[-4000:]

        return [diff, run_python]


def review_middleware(directory: str, model) -> list:
    """The two middleware that make the review. `Review` must come first: it sets the rubric."""
    review = Review(directory)
    return [review, RubricMiddleware(model=model, tools=review.reviewer_tools(), max_iterations=2)]
