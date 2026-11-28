"""Give the coding agent one issue. It works in a sandbox, on a new branch of this repository.

    uv run --env-file .env python scripts/maintain.py src/creditlib_maintainer/issues/03-ratios-helper.md
    uv run --env-file .env python scripts/maintain.py ISSUE.md --pr      Also push the branch and open a pull request.

The agent runs the commands that it chooses, so it never runs on your computer.
The script copies the library into a LangSmith sandbox, the agent works there,
and the script copies the result back to a separate checkout and commits it.

The trace goes to the `creditlib-maintainer` agent in LangSmith, with the
repository and the branch in its metadata. LangSmith uses those values to link
a thread to the pull request that it produced, and to show what the pull request cost.
"""
import argparse
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import uuid

from credit_memo.workspace import IDLE_SECONDS, SUITE_IMAGE, sandbox_client
from deepagents.backends import LangSmithSandbox
from langsmith.sandbox import SandboxClient

REPO = pathlib.Path(__file__).resolve().parents[1]
LIBRARY = "src/credit_memo/sandbox"   # The library in this repository.
WORKPLACE = "/work/creditlib"          # The library in the sandbox. It is the image's working directory.


def git(*args: str, cwd: pathlib.Path = REPO) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def library_files(checkout: pathlib.Path) -> list[pathlib.Path]:
    return [path.relative_to(checkout / LIBRARY) for path in sorted((checkout / LIBRARY).rglob("*.py"))]


def new_sandbox(client: SandboxClient, checkout: pathlib.Path, guide: str | None):
    """A sandbox that has the library as it is in the checkout, and the agent's guide if it has one."""
    # The suite's image has Python and the test tools. The library in it is replaced with the checkout's.
    image = next(snapshot.id for snapshot in client.list_snapshots() if snapshot.name == SUITE_IMAGE)
    sandbox = client.create_sandbox(snapshot_id=image, name=f"maintainer-{uuid.uuid4().hex[:8]}",
                                    labels={"app": "creditlib-maintainer"}, idle_ttl_seconds=IDLE_SECONDS,
                                    delete_after_stop_seconds=IDLE_SECONDS)
    for path in library_files(checkout):
        sandbox.write(f"{WORKPLACE}/{path}", (checkout / LIBRARY / path).read_bytes())
    if guide:
        sandbox.run(f"mkdir -p {pathlib.Path(guide).parent}")
        sandbox.write(guide, pathlib.Path(guide).read_bytes())
    return sandbox


def copy_back(sandbox, checkout: pathlib.Path) -> None:
    """Copy each Python file of the library that the checkout does not have, or has with other content."""
    found = sandbox.run(f"cd {WORKPLACE} && find . -name '*.py' -not -path '*/__pycache__/*'").stdout.split()
    for name in found:
        target = checkout / LIBRARY / name
        content = sandbox.read(f"{WORKPLACE}/{name}")
        if not target.exists() or target.read_bytes() != content:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)


def work(issue: str, checkout: pathlib.Path, environment: str) -> str:
    """Run the agent on the issue in a sandbox. Copy its changes to the checkout and return its answer."""
    # LangSmith reads these when tracing starts, so set them before the agent is imported.
    os.environ |= {"LANGSMITH_AGENT_ID": "creditlib-maintainer", "LANGSMITH_AGENT_ENVIRONMENT": environment}
    from creditlib_maintainer import agent as maintainer

    client = sandbox_client()
    sandbox = new_sandbox(client, checkout, getattr(maintainer, "GUIDE", None))   # A candidate build defines GUIDE.
    try:
        graph = maintainer.build_agent(LangSmithSandbox(sandbox=sandbox))
        metadata = {**maintainer.trace_metadata(str(checkout)), "thread_id": str(uuid.uuid4())}
        result = graph.invoke({"messages": [{"role": "user", "content": issue}]},
                              {"recursion_limit": 150, "metadata": metadata})
        copy_back(sandbox, checkout)
    finally:
        client.delete_sandbox(sandbox.name)
    return result["messages"][-1].text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("issue", type=pathlib.Path)
    parser.add_argument("--pr", action="store_true")
    parser.add_argument("--environment", default="production", choices=["production", "staging", "development"])
    args = parser.parse_args()

    issue = args.issue.read_text()
    title = issue.splitlines()[0].strip("* ")
    branch = f"maintainer/{re.sub(r'[^a-z0-9]+', '-', args.issue.stem.lower()).strip('-')}-{uuid.uuid4().hex[:4]}"
    folder = pathlib.Path(tempfile.mkdtemp(prefix="maintainer-"))
    checkout = folder / "repo"
    git("worktree", "add", "-q", "-b", branch, str(checkout), "HEAD")
    try:
        answer = work(issue, checkout, args.environment)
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
    finally:   # The branch stays. The checkout goes, also after an error.
        git("worktree", "remove", "--force", str(checkout))
        shutil.rmtree(folder)


if __name__ == "__main__":
    main()
