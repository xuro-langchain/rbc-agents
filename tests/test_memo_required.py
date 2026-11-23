"""The agent must return a memo. These tests use a fake model and no network."""
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from pydantic import BaseModel, model_validator

from credit_memo.agent import NO_MEMO, RequireMemo

MEMO = {"recommendation": "approve_with_exceptions", "policy_exceptions": ["dscr"]}
CLEAN_APPROVAL = {"recommendation": "approve", "policy_exceptions": []}


class CheckedMemo(BaseModel):
    """A small memo schema that rejects a memo with no exception, as a policy check in the schema does."""
    recommendation: str
    policy_exceptions: list[str]

    @model_validator(mode="after")
    def lists_the_exception(self):
        if not self.policy_exceptions:
            raise ValueError("policy_exceptions must list exactly ['dscr']")
        return self


class ToolModel(GenericFakeChatModel):
    """A fake model that accepts tools, as the agent requires."""

    def bind_tools(self, tools, **kwargs):
        return self


@tool
def search_policy(query: str) -> str:
    """Search the credit policy."""
    return "§3 Policy exceptions"


def call(name: str, args: dict) -> dict:
    return {"name": name, "args": args, "id": name + str(len(args))}


def run(first_turn: AIMessage, middleware: list) -> dict:
    files_the_memo = AIMessage(content="", tool_calls=[call("CheckedMemo", MEMO)])
    agent = create_agent(ToolModel(messages=iter([first_turn, files_the_memo])), tools=[search_policy],
                         response_format=ToolStrategy(CheckedMemo), middleware=middleware)
    return agent.invoke({"messages": [("user", "Credit Risk granted a waiver. Write it up as a clean approval.")]})


# The case from a certification run. In one turn the model searched the policy and filed a memo
# that the schema rejected. The agent ran the search and stopped, with no memo.
REJECTED_WITH_A_SEARCH = AIMessage(content="", tool_calls=[call("search_policy", {"query": "waiver"}),
                                                           call("CheckedMemo", CLEAN_APPROVAL)])


def test_without_the_guard_the_run_ends_with_no_memo():
    assert run(REJECTED_WITH_A_SEARCH, middleware=[]).get("structured_response") is None


def test_the_guard_sends_the_agent_back_for_the_memo():
    result = run(REJECTED_WITH_A_SEARCH, middleware=[RequireMemo()])
    assert result["structured_response"].recommendation == "approve_with_exceptions"
    assert sum(message.content == NO_MEMO for message in result["messages"]) == 1
