"""creditlib-maintainer: a coding agent that maintains creditlib, the bank's statement library.

The agent gets one issue. It works in the library's folder with file tools and a
shell: it reproduces the issue, changes the library, and runs the tests.

The agent reads the maintainers' guide, AGENTS.md, before it starts. When it
says that it is done, a reviewer grades the work (refer to review.py).

You cannot grade this agent from its answer. Many patches are correct, and a
confident summary can describe a patch that does not work. The Harbor suite in
harbor/tasks/maintenance grades the library as the agent left it, with tests
that the agent never sees.
"""
import os
import pathlib
import shutil
import subprocess

from credit_memo.model import build_maintainer_model, build_model, retry_flagged_requests
from deepagents import create_deep_agent
from deepagents.backends import LocalShellBackend

from creditlib_maintainer.review import review_middleware

# What the maintainers know. The agent reads it through its backend, so the file must be there too.
GUIDE = str(pathlib.Path(__file__).resolve().parent / "AGENTS.md")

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
    return create_deep_agent(model=build_maintainer_model(), system_prompt=PROMPT, backend=backend, memory=[GUIDE],
                             middleware=[retry_flagged_requests(), *review_middleware(backend, build_model())],
                             name="creditlib-maintainer")


def make_graph(config: dict):
    """The entry point for Harbor. The agent is inside the trial's sandbox, so its shell is the sandbox's shell."""
    directory = os.environ.get("CREDITLIB_DIR", ".")
    # Shell commands get an empty environment, so code that the model writes sees no credentials.
    backend = LocalShellBackend(root_dir=directory, virtual_mode=False, timeout=120,
                                env={"PATH": "/usr/local/bin:/usr/bin:/bin"})
    return build_agent(backend).with_config(metadata=trace_metadata(directory))
