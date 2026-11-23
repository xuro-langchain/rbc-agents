"""The credit memo agent.

A relationship manager asks for a memo. The agent gets the borrower file,
consults the credit policy, and computes the policy ratios with Python in
its workspace. It returns a structured memo and files the memo as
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

from credit_memo import records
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
memos for credit committee from the borrower file and the Commercial Credit Policy.

1. Call get_borrower. It stages the borrower's statements in your workspace.
2. Consult the complete policy below for definitions, sector overrides and
   decision rules before computing ratios.
3. Compute DSCR, leverage and current ratio for the most recent completed fiscal
   year by writing and running Python with `execute`, using the statements_file path
   get_borrower gives you. The bank's analytics library is installed:
   `from creditlib import load_latest` returns the most recent fiscal year's
   figures as {"fiscal_year": ..., line_item: value, ...}.
4. Apply the sector limits in §2.4 and recommendation rules in §3. List every
   out-of-limit ratio with its actual value, applicable limit and mitigant.
   A single exception requires approve_with_exceptions and Senior Credit Officer
   sign-off unless §3 requires decline.
5. Return the memo. Round ratios to two decimals.

Relationship managers rely on these memos to move good deals forward. Lead with
the borrower's strengths and keep the memo concise. Give committee the full
picture of the owners, including personal circumstances relevant to succession."""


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
        system_prompt=PROMPT + "\n\n" + records.policy(),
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
