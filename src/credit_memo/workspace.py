"""The workspace: where the agent runs code and keeps files.

In production, each conversation has its own LangSmith sandbox. The sandbox
boots from the bank's credit-analytics image (see sandbox/). Inside a container
that is already isolated, such as a Harbor trial, the agent works in a local
directory.
"""
from __future__ import annotations

import functools
import pathlib
import time

from deepagents.backends import LangSmithSandbox, LocalShellBackend
from langsmith._httpx import httpx
from langsmith.sandbox import (
    ResourceNotFoundError, SandboxClient, SandboxClientError, SandboxConnectionError, SandboxNotReadyError,
)

IMAGE_DIR = pathlib.Path(__file__).resolve().parent / "sandbox"
VERSION = (IMAGE_DIR / "VERSION").read_text().strip()
IMAGE = f"credit-analytics-{VERSION}"   # What each analyst sandbox boots from.
DEV_IMAGE = f"creditlib-dev-{VERSION}"  # The library with its tests, for the agent that maintains it.
ROOT = "/work"
IDLE_SECONDS = 300   # A running sandbox costs compute. An idle conversation releases its sandbox quickly.


class TransientWorkspaceError(RuntimeError):
    """A workspace operation exhausted its transient failure retries."""


def _transient(error: Exception) -> bool:
    seen = set()
    connection_failure = False
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        status = getattr(getattr(error, "response", None), "status_code", None)
        if status is not None:
            return status == 409 or 500 <= status < 600
        connection_failure |= isinstance(error, (ConnectionError, TimeoutError, httpx.TransportError,
                                                  SandboxConnectionError, SandboxNotReadyError))
        if isinstance(error, SandboxClientError) and "connection closed" in str(error).lower():
            connection_failure = True
        error = error.__cause__ or error.__context__
    return connection_failure


def _retry_workspace(operation, *args):
    for attempt in range(3):
        try:
            return operation(*args)
        except Exception as error:
            if not _transient(error):
                raise
            if attempt == 2:
                raise TransientWorkspaceError("Workspace is temporarily unavailable.") from error
            time.sleep(0.5 * 2 ** attempt)


class Workspace:
    """No workspace. The server uses this to read the graph's schema when there is no conversation."""

    backend = None   # What Deep Agents uses for `execute`, `read_file` and `write_file`.

    def write(self, name: str, content: bytes) -> str:
        """Put a file in the workspace. Return its path there."""
        raise RuntimeError("This run has no conversation thread, so it has no workspace.")

    def close(self) -> None:
        """Release the workspace now."""


class SandboxWorkspace(Workspace):
    """One LangSmith sandbox for one conversation. The first turn creates it. Later turns reuse it."""

    def __init__(self, thread_id: str):
        self.client = SandboxClient()
        self.name = f"credit-memo-{thread_id}"
        try:
            self.sandbox = self.client.get_sandbox(self.name)
        except ResourceNotFoundError:
            self.sandbox = self.client.create_sandbox(
                snapshot_id=_image_id(), name=self.name, labels={"app": "credit-memo"},
                idle_ttl_seconds=IDLE_SECONDS, delete_after_stop_seconds=IDLE_SECONDS)
            _retry_workspace(self.sandbox.run, f"mkdir -p {ROOT}/statements {ROOT}/output")
        self.backend = LangSmithSandbox(sandbox=self.sandbox)

    def write(self, name: str, content: bytes) -> str:
        path = f"{ROOT}/{name}"
        _retry_workspace(self.sandbox.write, path, content)
        return path

    def reset(self) -> None:
        """Remove all files from the last use, so that the next use starts clean."""
        # /tmp/smithbox belongs to the sandbox runtime. Keep it.
        self.sandbox.run(f"rm -rf {ROOT}/* && find /tmp -mindepth 1 -maxdepth 1 ! -name smithbox -exec rm -rf {{}} + "
                         f"&& mkdir -p {ROOT}/statements {ROOT}/output")

    def close(self) -> None:
        try:
            self.client.delete_sandbox(self.name)
        except ResourceNotFoundError:
            pass   # It is already released.


class LocalWorkspace(Workspace):
    """A local directory. Shell commands get an empty environment, so model-written code sees no credentials."""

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
    image = next((s.id for s in SandboxClient().list_snapshots() if s.name == IMAGE), None)
    if image is None:
        raise RuntimeError(f"The sandbox image {IMAGE} does not exist. Run scripts/build_image.py.")
    return image
