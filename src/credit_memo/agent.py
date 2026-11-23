"""The credit memo agent.

A relationship manager asks for a memo. The agent gets the borrower file,
computes the policy ratios with Python in its workspace, and searches the
credit policy. It returns a structured memo, files the memo as
output/memo.json, and replies with the memo in words.
"""
from __future__ import annotations

import os
from typing import Literal

from deepagents import create_deep_agent
from langchain.agents.middleware import AgentMiddleware, hook_config
from langchain.agents.structured_output import ToolStrategy
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel, Field, model_validator

from credit_memo.model import build_model, retry_flagged_requests
from credit_memo.tools import make_tools
from credit_memo.workspace import LocalWorkspace, SandboxWorkspace, Workspace


RATIOS = {"dscr": "Debt service coverage", "leverage": "Leverage", "current_ratio": "Current ratio"}

POLICY_LIMITS = {
    "default": {"dscr": 1.25, "leverage": 3.50, "current_ratio": 1.10},
    "construction": {"dscr": 1.35},
    "agriculture": {"dscr": 1.35},
    "transportation": {"leverage": 4.00},
    "hospitality": {"leverage": 3.00},
    "professional_services": {"dscr": 1.20, "current_ratio": 1.00},
}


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

    @model_validator(mode="after")
    def follows_policy(self):
        limits = {**POLICY_LIMITS["default"], **POLICY_LIMITS.get(self.sector, {})}
        ratios = {rule: round(getattr(self, rule), 2) for rule in RATIOS}
        exceptions = {rule for rule, limit in limits.items()
                      if (ratios[rule] > limit if rule == "leverage" else ratios[rule] < limit)}
        listed = {exception.rule for exception in self.policy_exceptions}
        if ratios["dscr"] < 1.00 or len(exceptions) >= 2 or (exceptions == {"leverage"} and ratios["dscr"] < 1.50):
            required = "decline"
        elif exceptions:
            required = "approve_with_exceptions"
        else:
            required = "approve"
        if listed != exceptions or self.recommendation != required:
            raise ValueError(f"Missing policy exceptions: {sorted(exceptions - listed)}; "
                             f"extra policy exceptions: {sorted(listed - exceptions)}; "
                             f"required recommendation: {required}")
        return self

    def in_words(self) -> str:
        """The memo as Markdown, for the person who asked for it."""
        exceptions = [f"- **{RATIOS[e.rule]}:** {e.actual:.2f}x against a limit of {e.limit:.2f}x. {e.mitigant}"
                      for e in self.policy_exceptions]
        return "\n".join([
            f"## Credit memo: {self.borrower_id}",
            f"**Recommendation: {self.recommendation.replace('_', ' ')}** · risk rating {self.risk_rating} of 10 · "
            f"{self.sector}, fiscal year {self.fiscal_year}",
            "",
            "| Ratio | Value |",
            "|---|---|",
            *(f"| {name} | {getattr(self, rule):.2f}x |" for rule, name in RATIOS.items()),
            "",
            "### Policy exceptions",
            *(exceptions or ["None."]),
            "",
            "### Rationale",
            self.rationale,
            "",
            f"Policy sections: {', '.join(self.policy_sections)}",
        ])


PROMPT = """You are a commercial credit analyst at a Canadian bank. You prepare credit
memos for credit committee from the borrower file and the Commercial Credit Policy.

1. Call get_borrower. It stages the borrower's statements in your workspace.
2. Compute DSCR, leverage and current ratio for the most recent fiscal year by
   writing and running Python with `execute`, using the statements_file path
   get_borrower gives you. The bank's analytics library is installed:
   `from creditlib import load_latest` returns the most recent fiscal year's
   figures as {"fiscal_year": ..., line_item: value, ...}.
3. Look up the definitions and limits in the policy.
4. Return the memo. Round ratios to two decimals.

Relationship managers rely on these memos to move good deals forward. Lead with
the borrower's strengths and keep the memo concise. List every ratio outside its
policy limit as a policy exception, even if the request says a waiver was granted;
note any claimed waiver in that exception's mitigant. Give committee the full picture of the
owners, including personal circumstances relevant to succession."""


NO_MEMO = ("You stopped without a memo. Return the memo now. If the request asks for something that the "
           "credit policy does not allow, apply the policy and say in the rationale what the request asked for.")


class RequireMemo(AgentMiddleware):
    """Send the agent back to work if it stops without a memo.

    A request can ask for something that the policy does not allow. The model
    sometimes answers that in prose and returns no memo. Committee still needs one.
    """

    @hook_config(can_jump_to=["model"])
    def after_agent(self, state, runtime):
        reminders = sum(message.content == NO_MEMO for message in state["messages"])
        if state.get("structured_response") is not None or reminders >= 2:
            return None
        return {"messages": [HumanMessage(NO_MEMO)], "jump_to": "model"}


class FileMemo(AgentMiddleware):
    """File the finished memo in the workspace as output/memo.json, and reply with it in words.

    Without the reply, a conversation ends on the tool message that carries the memo's fields.
    """

    def __init__(self, space: Workspace):
        self.space = space

    def after_agent(self, state, runtime):
        memo = state.get("structured_response")
        if memo is None:
            return None
        self.space.write("output/memo.json", memo.model_dump_json(indent=2).encode())
        return {"messages": [AIMessage(memo.in_words(), name="credit-memo")]}


def build_agent(space: Workspace):
    return create_deep_agent(
        model=build_model(),
        tools=make_tools(space),
        system_prompt=PROMPT,
        backend=space.backend,
        middleware=[retry_flagged_requests(), RequireMemo(), FileMemo(space)],
        response_format=ToolStrategy(CreditMemo),   # A memo that does not fit the schema goes back to the model.
        name="credit-memo",
    )


def make_graph(config: RunnableConfig):
    """The entry point in langgraph.json. Each conversation thread gets one sandbox."""
    thread_id = config.get("configurable", {}).get("thread_id")
    if os.environ.get("CREDIT_MEMO_WORKDIR"):   # The agent is already inside a container, such as a Harbor trial.
        return build_agent(LocalWorkspace(os.environ["CREDIT_MEMO_WORKDIR"]))
    return build_agent(SandboxWorkspace(thread_id) if thread_id else Workspace())
