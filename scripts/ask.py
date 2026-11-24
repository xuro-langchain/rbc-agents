"""Draft one memo from start to finish: uv run --env-file .env python scripts/ask.py B001"""
import sys
import uuid

from credit_memo.agent import build_agent
from credit_memo.workspace import SandboxWorkspace

space = SandboxWorkspace(uuid.uuid4().hex[:12])
try:
    result = build_agent(space).invoke(
        {"messages": [{"role": "user", "content": f"Draft the credit memo for borrower {sys.argv[1]}."}]})
    print(result["structured_response"].model_dump_json(indent=2))
finally:
    space.close()
