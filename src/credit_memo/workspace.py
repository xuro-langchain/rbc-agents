"""The workspace: where the agent runs code and keeps files.

In production, each conversation has its own LangSmith sandbox. The sandbox
boots from the bank's credit-analytics image (see sandbox/). Inside a container
that is already isolated, such as a Harbor trial, the agent works in a local
directory.
"""
from __future__ import annotations

import functools
import os
import pathlib

from deepagents.backends import LangSmithSandbox, LocalShellBackend
from langsmith.sandbox import ResourceNotFoundError, SandboxClient

IMAGE_DIR = pathlib.Path(__file__).resolve().parent / "sandbox"
VERSION = (IMAGE_DIR / "VERSION").read_text().strip()
IMAGE = f"credit-analytics-{VERSION}"   # What each analyst sandbox boots from.

# The repository that the coding agent's Harbor tasks start from: a snapshot of the library, with its own version.
SUITE_DIR = pathlib.Path(__file__).resolve().parents[2] / "harbor" / "environments" / "creditlib"
SUITE_IMAGE = f"creditlib-suite-{(SUITE_DIR / 'VERSION').read_text().strip()}" if SUITE_DIR.exists() else None
ROOT = "/work"
IDLE_SECONDS = 300   # A running sandbox costs compute. An idle conversation releases its sandbox quickly.


class Workspace:
    """No workspace. The server uses this to read the graph's schema when there is no conversation."""

    backend = None   # What Deep Agents uses for `execute`, `read_file` and `write_file`.

    def write(self, name: str, content: bytes) -> str:
        """Put a file in the workspace. Return its path there."""
        raise RuntimeError("This run has no conversation thread, so it has no workspace.")

    def close(self) -> None:
        """Release the workspace now."""


def sandbox_client() -> SandboxClient:
    """A sandbox client for the workspace in LANGSMITH_WORKSPACE_ID. A key that reaches several workspaces needs it named."""
    workspace = os.environ.get("LANGSMITH_WORKSPACE_ID")
    return SandboxClient(headers={"X-Tenant-Id": workspace} if workspace else None)


class SandboxWorkspace(Workspace):
    """One LangSmith sandbox for one conversation. The first turn creates it. Later turns reuse it."""

    def __init__(self, thread_id: str):
        self.client = sandbox_client()
        self.name = f"credit-memo-{thread_id}"
        try:
            self.sandbox = self.client.get_sandbox(self.name)
        except ResourceNotFoundError:
            self.sandbox = self.client.create_sandbox(
                snapshot_id=_image_id(), name=self.name, labels={"app": "credit-memo"},
                idle_ttl_seconds=IDLE_SECONDS, delete_after_stop_seconds=IDLE_SECONDS)
            self.sandbox.run(f"mkdir -p {ROOT}/statements {ROOT}/output")
        self.backend = LangSmithSandbox(sandbox=self.sandbox)

    def write(self, name: str, content: bytes) -> str:
        path = f"{ROOT}/{name}"
        self.sandbox.write(path, content)
        return path

    def reset(self) -> None:
        """Remove all files from the last use, so that the next use starts clean."""
        # /tmp/smithbox belongs to the sandbox runtime. Keep it.
        # `find` also removes a file whose name starts with a dot. `rm -rf {ROOT}/*` leaves such a file.
        self.sandbox.run(f"find {ROOT} -mindepth 1 -maxdepth 1 -exec rm -rf {{}} + "
                         f"&& find /tmp -mindepth 1 -maxdepth 1 ! -name smithbox -exec rm -rf {{}} + "
                         f"&& mkdir -p {ROOT}/statements {ROOT}/output")

    def close(self) -> None:
        try:
            self.client.delete_sandbox(self.name)
        except ResourceNotFoundError:
            pass   # It is already released.


class LocalWorkspace(Workspace):
    """A local directory. Shell commands get an empty environment, so the shell's environment has no credentials."""

    def __init__(self, directory: str):
        self.directory = pathlib.Path(directory)
        self.backend = LocalShellBackend(root_dir=directory, virtual_mode=False, timeout=60,
                                         env={"PATH": "/usr/local/bin:/usr/bin:/bin"})

    def write(self, name: str, content: bytes) -> str:
        path = self.directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return str(path)


@functools.lru_cache
def _image_id() -> str:
    image = next((s.id for s in sandbox_client().list_snapshots() if s.name == IMAGE), None)
    if image is None:
        raise RuntimeError(f"The sandbox image {IMAGE} does not exist. Run scripts/build_image.py.")
    return image
