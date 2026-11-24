"""The credit memo agent.

A relationship manager asks for a memo. The agent gets the borrower file,
computes the policy ratios with Python in its workspace, and searches the
credit policy. It returns a structured memo, files the memo as
output/memo.json, and replies with the memo in words.
"""
from __future__ import annotations

import os
import uuid
from typing import Literal

import langsmith
from deepagents import create_deep_agent
from langchain.agents.middleware import AgentMiddleware, hook_config
from langchain.agents.structured_output import ToolStrategy
from langchain_core.load import dumpd
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel, Field, model_validator

from credit_memo import policy, records
from credit_memo.model import build_model, retry_flagged_requests
from credit_memo.tools import make_tools
from credit_memo.workspace import LocalWorkspace, SandboxWorkspace, Workspace


RATIOS = {"dscr": "Debt service coverage", "leverage": "Leverage", "current_ratio": "Current ratio"}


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
        """A memo that disagrees with the policy is sent back to the model, with the reason."""
        borrower = records.borrowers().get(self.borrower_id)
        if borrower is None:
            raise ValueError(f"No borrower {self.borrower_id}.")
        # The limits depend on the sector, so the sector comes from the record, not from the model.
        if self.sector != borrower["sector"]:
            raise ValueError(f"sector must be {borrower['sector']!r}, as on the borrower's record; it is {self.sector!r}.")
        found = policy.exceptions(borrower["sector"], self.dscr, self.leverage, self.current_ratio)
        listed = sorted(e.rule for e in self.policy_exceptions)
        if listed != sorted(found):
            raise ValueError(f"policy_exceptions must list exactly {found}; it lists {listed}.")
        if policy.must_decline(self.dscr, found) and self.recommendation != "decline":
            raise ValueError("§3 requires `decline` for these ratios, whatever the request says.")
        if found and self.recommendation == "approve":
            raise ValueError("A memo with a policy exception cannot recommend `approve` (§3).")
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
2. Compute the policy ratios (§2) for the most recent fiscal year by writing
   and running Python with `execute`, using the statements_file path
   get_borrower gives you. Read a statement file only with the bank's analytics
   library, which model risk has approved for this work:
   `from creditlib import load_latest` returns the most recent fiscal year's
   figures as {"fiscal_year": ..., line_item: value, ...}. Do not open, print or
   parse a statement file in any other way. Use the policy's
   definitions exactly:
     EBITDA        = revenue - cost_of_goods_sold - operating_expenses
     DSCR          = (EBITDA - income_tax) / (interest_expense + current_portion_ltd)
     leverage      = total_debt / EBITDA
     current ratio = current_assets / current_liabilities
3. Pass the borrower_id and your ratios to check_policy. It reads the sector
   from the borrower's record and applies the limits, including sector
   overrides, and the decision rule. List every exception it returns, each
   with a mitigant.
4. Return the memo. Round ratios to two decimals.

Base the memo only on the business's financial capacity and collateral (§5).
Discuss key-person risk only from business facts, such as management depth or
a documented succession plan."""


# The reminder goes to the model as a message from a person, because a model accepts no other kind here.
# It says that it is from the system, so that a reader of the conversation does not take it for the person's words.
NO_MEMO = "Reminder from the system, not from the person: you stopped without a memo. Return the memo now."


class RequireMemo(AgentMiddleware):
    """Send the agent back to work if it stops without a memo.

    A request can ask for something that the policy does not allow. The model
    sometimes answers that in prose and returns no memo. Committee still needs one.
    """

    @hook_config(can_jump_to=["model"])
    def after_agent(self, state, runtime):
        reminders = 0   # Count the reminders since the last request. Each request gets two.
        for message in reversed(state["messages"]):
            if isinstance(message, HumanMessage) and message.content != NO_MEMO:
                break
            reminders += message.content == NO_MEMO
        if state.get("structured_response") is not None or reminders >= 2:
            return None
        return {"messages": [HumanMessage(NO_MEMO)], "jump_to": "model"}


class FileMemo(AgentMiddleware):
    """File the finished memo in the workspace as output/memo.json, and reply with it in words.

    Without the reply, a conversation ends on the tool message that carries the memo's fields.
    """

    def __init__(self, space: Workspace):
        self.space = space
        self.system_message = None   # The system message of the model's last call. trace_reply needs it.

    def wrap_model_call(self, request, handler):
        self.system_message = request.system_message
        return handler(request)

    async def awrap_model_call(self, request, handler):
        self.system_message = request.system_message
        return await handler(request)

    def after_agent(self, state, runtime):
        memo = state.get("structured_response")
        if memo is None:
            return None
        self.space.write("output/memo.json", memo.model_dump_json(indent=2).encode())
        reply = AIMessage(memo.in_words(), name="credit-memo", id=str(uuid.uuid4()))
        trace_reply(reply, earlier=[self.system_message, *state.get("messages", [])])
        return {"messages": [reply]}


def trace_reply(reply: AIMessage, earlier: list) -> None:
    """Record the reply in the trace as the last message of the conversation.

    LangSmith builds the conversation that a reviewer reads from the runs of a model only, and code writes this reply.
    Without this run, the conversation ends on the tool call that carries the memo's fields.
    The run has the type of a model's run, so that LangSmith reads it. Its name and metadata say that code wrote it.
    It has no tokens and no cost.

    `earlier` is what the model's last call had as input, and what came after: the system message first.
    LangSmith puts two runs in one conversation only if they start with the same messages.
    Without the system message, it shows the conversation two times.
    """
    with langsmith.trace("memo in words", run_type="llm", metadata={"written_by": "code"},
                         inputs={"messages": [dumpd([message for message in earlier if message is not None])]}) as run:
        run.end(outputs={"generations": [[{"text": reply.content, "message": dumpd(reply)}]]})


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
