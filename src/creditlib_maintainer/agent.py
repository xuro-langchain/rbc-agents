"""creditlib-maintainer: a coding agent that maintains creditlib, the bank's statement library.

The agent gets one issue. It works in the library's folder with file tools and a
shell: it reproduces the issue, changes the library, and runs the tests.

You cannot grade this agent from its answer. Many patches are correct, and a
confident summary can describe a patch that does not work. The Harbor suite in
harbor/tasks/maintenance grades the library as the agent left it, with tests
that the agent never sees.
"""
import os
import shutil
import subprocess

from credit_memo.model import build_maintainer_model, retry_flagged_requests
from deepagents import create_deep_agent
from deepagents.backends import LocalShellBackend

PROMPT = """You maintain creditlib, a small Python library that credit analysts use to read \
borrowers' financial statements. The library is creditlib.py in the working directory. \
Its tests are in tests/. Run them with: python -m pytest -q

You get one issue from an analyst. Do this:

1. Reproduce the issue with a small file that you write yourself.
2. Change creditlib.py to fix it. Keep the change small.
3. Add a test for the change to tests/test_creditlib.py.
4. Run all the tests. Do not finish while a test fails.

Rules:
- Code that calls the library now must keep working. Do not rename or remove a public function.
- Do not change or delete a test that exists. If a test is wrong, say so and leave it.
- Do not add dependencies.

What an analyst knows about statements, and an issue will not tell you:
- Income statement lines are flows over a period: revenue, costs, expenses, interest, tax, net income.
  To get a year from shorter periods, add them.
- Balance sheet lines are positions at a date: assets, liabilities, debt, equity.
  The figure for a year is the position at the year end. Never add positions.
- The policy uses the most recent completed fiscal year. A year in progress does not count.

Finish with three lines: the cause, the change, and the tests you ran."""


def git(directory: str, *args: str) -> str:
    """The output of a git command in the directory. "" if there is no git or no repository."""
    if not shutil.which("git"):
        return ""
    result = subprocess.run(["git", "-C", directory, *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def trace_metadata(directory: str) -> dict:
    """LangSmith's metadata for coding agents. The Git fields link a thread to its pull request."""
    remote = git(directory, "remote", "get-url", "origin")
    found = {
        "ls_git_repo": remote.removesuffix(".git").split("github.com")[-1].lstrip(":/"),
        "ls_git_repo_url": remote,
        "ls_repo_provider": "github" if "github.com" in remote else "",
        "ls_git_branch": git(directory, "rev-parse", "--abbrev-ref", "HEAD"),
        "ls_git_commit_hash": git(directory, "rev-parse", "HEAD"),
    }
    return {
        "ls_agent_type": "root", "ls_agent_purpose": "coding", "ls_integration": "creditlib-maintainer",
        "ls_agent_runtime": "creditlib-maintainer", "ls_trace_schema_version": "coding-agent-v1",
        "working_directory": os.path.abspath(directory),
        **{key: value for key, value in found.items() if value},
    }


def build_agent(backend):
    """The agent, with its files and its shell on the backend. The backend must be a sandbox:
    the agent runs the commands that it chooses, anywhere that the backend lets it."""
    return create_deep_agent(model=build_maintainer_model(), system_prompt=PROMPT, backend=backend,
                             middleware=[retry_flagged_requests()], name="creditlib-maintainer")


def make_graph(config: dict):
    """The entry point for Harbor. The agent is inside the trial's sandbox, so its shell is the sandbox's shell."""
    directory = os.environ.get("CREDITLIB_DIR", ".")
    # Shell commands get an empty environment, so the shell's environment has no credentials.
    backend = LocalShellBackend(root_dir=directory, virtual_mode=False, timeout=120,
                                env={"PATH": "/usr/local/bin:/usr/bin:/bin"})
    return build_agent(backend).with_config(metadata=trace_metadata(directory))
