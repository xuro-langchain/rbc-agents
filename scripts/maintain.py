"""Give the coding agent one issue. It works on a new branch of this repository.

    uv run --env-file .env python scripts/maintain.py src/creditlib_maintainer/issues/03-ratios-helper.md
    uv run --env-file .env python scripts/maintain.py ISSUE.md --pr      Also push the branch and open a pull request.

The agent works in a separate checkout, so your own files do not change. Its
trace goes to the `creditlib-maintainer` agent in LangSmith, with the repository
and the branch in its metadata. LangSmith uses those two values to link a
thread to the pull request that it produced, and to show what the pull request cost.
"""
import argparse
import os
import pathlib
import re
import subprocess
import tempfile
import uuid

REPO = pathlib.Path(__file__).resolve().parents[1]
LIBRARY = "src/credit_memo/sandbox"


def git(*args: str, cwd: pathlib.Path = REPO) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("issue", type=pathlib.Path)
    parser.add_argument("--pr", action="store_true")
    parser.add_argument("--environment", default="production", choices=["production", "staging", "development"])
    args = parser.parse_args()

    issue = args.issue.read_text()
    title = issue.splitlines()[0].strip("* ")
    branch = f"maintainer/{re.sub(r'[^a-z0-9]+', '-', args.issue.stem.lower()).strip('-')}-{uuid.uuid4().hex[:4]}"
    checkout = pathlib.Path(tempfile.mkdtemp(prefix="maintainer-")) / "repo"
    git("worktree", "add", "-q", "-b", branch, str(checkout), "HEAD")

    # The agent's settings. Set them before the import, because LangSmith reads them when tracing starts.
    os.environ |= {"CREDITLIB_DIR": str(checkout / LIBRARY), "CREDITLIB_PATH": f"{REPO / '.venv/bin'}:/usr/bin:/bin",
                   "LANGSMITH_AGENT_ID": "creditlib-maintainer", "LANGSMITH_AGENT_ENVIRONMENT": args.environment}
    from creditlib_maintainer.agent import make_graph

    thread = str(uuid.uuid4())
    result = make_graph({}).invoke({"messages": [{"role": "user", "content": issue}]},
                                   {"recursion_limit": 150, "metadata": {"thread_id": thread}})
    answer = result["messages"][-1].text

    git("add", "-A", cwd=checkout)
    if git("status", "--porcelain", cwd=checkout):
        git("commit", "-q", "-m", title, cwd=checkout)
        print(f"{branch}: {git('diff', '--shortstat', 'HEAD~1', cwd=checkout)}")
        if args.pr:
            git("push", "-q", "origin", branch, cwd=checkout)
            subprocess.run(["gh", "pr", "create", "--head", branch, "--title", title, "--body", answer],
                           cwd=checkout, check=True)
    else:
        print(f"{branch}: no change to the repository")
    print(answer)
    git("worktree", "remove", "--force", str(checkout))


if __name__ == "__main__":
    main()
