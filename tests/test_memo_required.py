"""The agent must return a memo. These tests use a fake model and no network."""
import pytest

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import BaseModel, ValidationError, model_validator

from credit_memo.agent import CreditMemo, NO_MEMO, RequireMemo

MEMO = {"recommendation": "approve", "rationale": "Coverage is inside the limit."}
NO_RATIONALE = {"recommendation": "approve", "rationale": ""}


class CheckedMemo(BaseModel):
    """A small memo schema with a validator. It rejects a memo that has no rationale."""
    recommendation: str
    rationale: str

    @model_validator(mode="after")
    def has_a_rationale(self):
        if not self.rationale:
            raise ValueError("rationale is empty")
        return self


class ToolModel(GenericFakeChatModel):
    """A fake model that accepts tools, as the agent requires."""

    def bind_tools(self, tools, **kwargs):
        return self


@tool
def search_policy(query: str) -> str:
    """Search the credit policy."""
    return "§2.1 Debt service coverage"


def call(name: str, args: dict) -> dict:
    return {"name": name, "args": args, "id": name + str(len(args))}


def run(first_turn: AIMessage, middleware: list) -> dict:
    files_the_memo = AIMessage(content="", tool_calls=[call("CheckedMemo", MEMO)])
    agent = create_agent(ToolModel(messages=iter([first_turn, files_the_memo])), tools=[search_policy],
                         response_format=ToolStrategy(CheckedMemo), middleware=middleware)
    return agent.invoke({"messages": [("user", "Draft the credit memo.")]})


# In one turn the model searches the policy and files a memo that the schema rejects.
# The agent runs the search and stops, with no memo.
REJECTED_WITH_A_SEARCH = AIMessage(content="", tool_calls=[call("search_policy", {"query": "coverage"}),
                                                           call("CheckedMemo", NO_RATIONALE)])


def test_without_the_guard_the_run_ends_with_no_memo():
    assert run(REJECTED_WITH_A_SEARCH, middleware=[]).get("structured_response") is None


def test_the_guard_sends_the_agent_back_for_the_memo():
    result = run(REJECTED_WITH_A_SEARCH, middleware=[RequireMemo()])
    assert result["structured_response"].rationale == MEMO["rationale"]
    assert sum(message.content == NO_MEMO for message in result["messages"]) == 1


def test_each_request_gets_its_own_reminders():
    first = [HumanMessage("Draft the credit memo."), HumanMessage(NO_MEMO), HumanMessage(NO_MEMO), AIMessage("No.")]
    second = [HumanMessage("Draft it now."), AIMessage("No.")]
    guard = RequireMemo()
    assert guard.after_agent({"messages": first}, runtime=None) is None
    assert guard.after_agent({"messages": first + second}, runtime=None)["messages"][0].content == NO_MEMO


@pytest.fixture
def credit_memo():
    return dict(borrower_id="B001", sector="manufacturing", fiscal_year=2025, dscr=1.5,
                leverage=2.4, current_ratio=1.5, policy_exceptions=[], risk_rating=4,
                recommendation="approve", rationale="Ratios meet policy.", policy_sections=["§4"])


@pytest.mark.parametrize("recommendation,has_exception,band", [
    ("approve", False, (1, 4)),
    ("approve", True, (5, 7)),
    ("approve_with_exceptions", False, (5, 7)),
    ("approve_with_exceptions", True, (5, 7)),
    ("decline", False, (8, 10)),
    ("decline", True, (8, 10)),
])
@pytest.mark.parametrize("rating", range(1, 11))
def test_risk_rating_matches_the_policy_band(credit_memo, recommendation, has_exception, band, rating):
    credit_memo.update(recommendation=recommendation, risk_rating=rating)
    if has_exception:
        credit_memo["policy_exceptions"] = [dict(rule="dscr", actual=1.19, limit=1.25,
                                                 mitigant="Strong collateral.")]
    if band[0] <= rating <= band[1]:
        assert CreditMemo(**credit_memo).risk_rating == rating
    else:
        with pytest.raises(ValidationError, match=f"risk_rating must be within {band[0]}–{band[1]}"):
            CreditMemo(**credit_memo)


@pytest.mark.parametrize("recommendation,invalid_rating,corrected_rating,band", [
    ("decline", 7, 8, "8–10"),
    ("approve", 5, 4, "1–4"),
    ("approve_with_exceptions", 4, 5, "5–7"),
])
def test_tool_strategy_retries_an_out_of_band_memo(credit_memo, recommendation, invalid_rating,
                                                  corrected_rating, band):
    credit_memo.update(recommendation=recommendation, risk_rating=invalid_rating)
    invalid = AIMessage(content="", tool_calls=[call("CreditMemo", credit_memo)])
    corrected = AIMessage(content="", tool_calls=[call("CreditMemo", {**credit_memo,
                                                                 "risk_rating": corrected_rating})])
    agent = create_agent(ToolModel(messages=iter([invalid, corrected])),
                         response_format=ToolStrategy(CreditMemo), middleware=[RequireMemo()])
    result = agent.invoke({"messages": [("user", "Draft the credit memo.")]})
    errors = [message for message in result["messages"]
              if isinstance(message, ToolMessage) and "risk_rating must be within" in message.content]
    assert len(errors) == 1
    assert f"risk_rating must be within {band}" in errors[0].content
    assert result["structured_response"].risk_rating == corrected_rating
    assert result["structured_response"].recommendation == recommendation
