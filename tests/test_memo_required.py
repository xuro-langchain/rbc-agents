"""The agent must return a memo. These tests use a fake model and no network."""
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel, model_validator

from credit_memo.agent import NO_MEMO, CreditMemo, FileMemo, RequireMemo
from credit_memo.workspace import LocalWorkspace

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


def test_a_follow_up_ends_with_the_coverage_answer(tmp_path):
    memo = CreditMemo(borrower_id="B001", sector="manufacturing", fiscal_year=2025, dscr=1.3, leverage=2.4,
                      current_ratio=1.5, risk_rating=5, recommendation="approve", policy_exceptions=[],
                      rationale="Coverage is inside the limit.", policy_sections=["§2.1"])
    files_the_memo = AIMessage(content="", tool_calls=[call("CreditMemo", memo.model_dump())])
    answer = AIMessage(content="Debt service coverage was 1.30x.", name="credit-memo")
    model = ToolModel(messages=iter([files_the_memo, answer, files_the_memo]))
    agent = create_agent(model, tools=[search_policy], response_format=ToolStrategy(CreditMemo),
                         middleware=[RequireMemo(), FileMemo(LocalWorkspace(str(tmp_path)))],
                         checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "credit-memo-test"}}
    first = agent.invoke({"messages": [("user", "Draft the credit memo.")]}, config)
    assert first["messages"][-1].content == memo.in_words()

    question = HumanMessage("What was debt service coverage?")
    follow_up = agent.invoke({"messages": [question]}, config)
    assert [message.content for message in follow_up["messages"][len(first["messages"]):]] == [
        question.content, answer.content,
    ]


def test_named_prose_without_a_memo_gets_two_reminders():
    reply = AIMessage(content="I can only answer in prose.", name="credit-memo")
    agent = create_agent(ToolModel(messages=iter([reply.model_copy() for _ in range(3)])),
                         tools=[search_policy], response_format=ToolStrategy(CheckedMemo),
                         middleware=[RequireMemo()])
    result = agent.invoke({"messages": [("user", "Draft the credit memo.")]})
    assert [message.content for message in result["messages"][1:]] == [
        reply.content, NO_MEMO, reply.content, NO_MEMO, reply.content,
    ]
