"""The function an experiment runs. Each example gets one memo in a clean sandbox.

Sandboxes come from a pool. An example borrows a sandbox, and a reset removes
its files before the next example uses it. The pool grows only to the number of
examples that run at the same time.
"""
import atexit
import contextlib
import queue
import uuid

from credit_memo.agent import build_agent
from credit_memo.workspace import SandboxWorkspace

IDLE = queue.SimpleQueue()   # Sandboxes that no example is using.


def borrow() -> SandboxWorkspace:
    try:
        return IDLE.get_nowait()
    except queue.Empty:
        space = SandboxWorkspace(f"eval-{uuid.uuid4().hex[:8]}")
        atexit.register(space.close)   # Release each pooled sandbox when the experiment ends.
        return space


def give_back(space: SandboxWorkspace) -> None:
    """Clean the sandbox and return it to the pool. A sandbox that fails to reset does not go back."""
    space.reset()
    IDLE.put(space)


def target(inputs: dict) -> dict:
    space = borrow()
    try:
        result = build_agent(space).invoke({"messages": [{"role": "user", "content": inputs["request"]}]})
    except BaseException:
        with contextlib.suppress(Exception):   # The agent's error is the one to report.
            give_back(space)
        raise
    give_back(space)
    memo = result.get("structured_response")
    return {"structured_response": memo.model_dump() if memo else None}
