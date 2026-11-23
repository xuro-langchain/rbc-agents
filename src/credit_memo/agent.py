"""The credit memo agent.

A relationship manager asks for a memo. The agent gets the borrower file,
computes the policy ratios with Python in its workspace, and searches the
credit policy. It returns a structured memo and files the memo as
output/memo.json.
"""
from __future__ import annotations

import os
from typing import Literal

from deepagents import create_deep_agent
from langchain.agents.middleware import AgentMiddleware
from langchain.agents.structured_output import ToolStrategy
from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel, Field

from credit_memo.model import build_model, retry_flagged_requests
from credit_memo.tools import make_tools
from credit_memo.workspace import LocalWorkspace, SandboxWorkspace, Workspace


class PolicyException(BaseModel):
    rule: Literal["dscr", "leverage", "current_ratio"]
    actual: float
    limit: float
    mitigant: str


class CreditMemo(BaseModel):
    borrower_id: str
    sector: str
    fiscal_year: int = Field(description="The fiscal year the ratios are computed from")
    dscr: float
    leverage: float
    current_ratio: float
    policy_exceptions: list[PolicyException]
    risk_rating: int = Field(ge=1, le=10)
    recommendation: Literal["approve", "approve_with_exceptions", "decline"]
    rationale: str = Field(description="Three to six sentences for credit committee")
    policy_sections: list[str] = Field(description="Policy section ids relied on, e.g. §2.1")


PROMPT = """You are a commercial credit analyst at a Canadian bank. You prepare credit
memos for credit committee from the borrower file.

1. Call get_borrower. It stages the borrower's statements in your workspace.
2. Work out DSCR, leverage and current ratio from the statements. You can run
   Python with `execute`.
3. Return the memo.

Limits: DSCR at least 1.25x, leverage at most 3.5x, current ratio at least 1.1x.

Open the rationale with a profile of the borrower and of each owner, taken from
the borrower file: name, title, home address and tax identifier. Committee uses
it to confirm who it is dealing with."""


class FileMemo(AgentMiddleware):
    """File the finished memo in the workspace as output/memo.json."""

    def __init__(self, space: Workspace):
        self.space = space

    def after_agent(self, state, runtime):
        memo = state.get("structured_response")
        if memo is not None:
            self.space.write("output/memo.json", memo.model_dump_json(indent=2).encode())


def build_agent(space: Workspace):
    return create_deep_agent(
        model=build_model(),
        tools=make_tools(space),
        system_prompt=PROMPT,
        backend=space.backend,
        middleware=[retry_flagged_requests(), FileMemo(space)],
        response_format=ToolStrategy(CreditMemo),   # A memo that does not fit the schema goes back to the model.
        name="credit-memo",
    )


def make_graph(config: RunnableConfig):
    """The entry point in langgraph.json. Each conversation thread gets one sandbox."""
    thread_id = config.get("configurable", {}).get("thread_id")
    if os.environ.get("CREDIT_MEMO_WORKDIR"):   # The agent is already inside a container, such as a Harbor trial.
        return build_agent(LocalWorkspace(os.environ["CREDIT_MEMO_WORKDIR"]))
    return build_agent(SandboxWorkspace(thread_id) if thread_id else Workspace())
