"""The function an experiment runs. Each example gets one memo in a clean sandbox.

Sandboxes come from a pool. An example borrows a sandbox, and a reset removes
its files before the next example uses it. The pool grows only to the number of
examples that run at the same time.
"""
import atexit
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


def target(inputs: dict) -> dict:
    space = borrow()
    try:
        result = build_agent(space).invoke({"messages": [{"role": "user", "content": inputs["request"]}]})
    finally:
        space.reset()
        IDLE.put(space)
    memo = result.get("structured_response")
    return {"structured_response": memo.model_dump() if memo else None}
