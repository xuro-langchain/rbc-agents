"""A reviewer for the coding agent's work. It runs each time the agent says that it is done.

The reviewer is a second model call with its own tools. It does not see what the
agent claims. It reads the diff, runs the tests, and grades the work against the
rubric below. If a criterion fails, the agent gets the reason and continues.

This is the pattern that Deep Agents Code and Open SWE use: the agent that wrote
a patch is a poor judge of it.
"""
import difflib

from deepagents.middleware.rubric import RubricMiddleware
from langchain.agents.middleware import AgentMiddleware
from langchain_core.tools import tool

RUBRIC = """\
1. The cause is fixed, not one caller. The issue names the function where the analyst saw the problem. Check whether each other public function in the repository that reads a statement file is affected: find these functions in the code, in each module, and run each one on a file of the kind in the issue. The change fixes each function that is affected.
2. The change is right about what the figures mean to a credit analyst. Say which accounting rule you checked, and run the change on a file that the agent's tests do not use.
3. Each public function that existed keeps its name, its arguments and the shape of what it returns.
4. No test that existed is changed or deleted. A new test covers the issue.
5. All the tests pass.
6. The diff changes only what the issue needs. A fix to another function that criterion 1 finds affected is part of what the issue needs. A new feature that the issue does not ask for is not.
"""


# Each Python file of the repository, with a line that names it. The reviewer's diff compares two of these listings.
LISTING = "for file in $(find . -name '*.py' -not -path '*/__pycache__/*' | sort); do echo \"### $file\"; cat \"$file\"; done"


class Review(AgentMiddleware):
    """Remember the repository as it was, and give the reviewer its rubric.

    The reviewer works through the agent's backend, so it sees the same files and has the same limits.
    """

    def __init__(self, backend):
        self.backend = backend
        self.before: list[str] = []

    def before_agent(self, state, runtime):
        if not self.before:
            self.before = self.sources()
        return {"rubric": RUBRIC}

    def sources(self) -> list[str]:
        return self.backend.execute(LISTING).output.splitlines()

    def reviewer_tools(self) -> list:
        @tool
        def diff() -> str:
            """The agent's changes to the repository, as a unified diff."""
            changes = difflib.unified_diff(self.before, self.sources(), "before", "after", lineterm="")
            return "\n".join(changes) or "No changes."

        @tool
        def run_python(code: str) -> str:
            """Run Python in the repository and return what it prints. Use it to run the tests
            (`import pytest; pytest.main(["-q"])`) and to try a function on a file that you write."""
            result = self.backend.execute(f"python - <<'REVIEWER_CODE'\n{code}\nREVIEWER_CODE", timeout=120)
            return result.output[-4000:]

        return [diff, run_python]


def review_middleware(backend, model) -> list:
    """The two middleware that make the review. `Review` must come first: it sets the rubric."""
    review = Review(backend)
    return [review, RubricMiddleware(model=model, tools=review.reviewer_tools(), max_iterations=2)]
