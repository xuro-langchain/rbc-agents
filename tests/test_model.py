"""Tests for the model settings. They use a fake model and no network."""
import pytest
from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from credit_memo import model
from credit_memo.model import build_judge_model, build_model, retry_flagged_requests

SETTINGS = ("MODEL", "JUDGE_MODEL", "MODEL_ID", "MODEL_REASONING_EFFORT", "OPENAI_BASE_URL")


@pytest.fixture
def gateway(monkeypatch):
    """Only a gateway key is set, whatever the computer that runs the tests has in its environment."""
    for name in SETTINGS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")
    return monkeypatch


@pytest.fixture
def other_provider(gateway):
    """MODEL names a provider. The test records the name of the Claude model that is built, so it makes no client."""
    gateway.setenv("MODEL", "anthropic:claude-sonnet-5-5")
    gateway.setattr(model, "claude", lambda name: f"anthropic:{name}")
    return gateway


def gateway_settings(built) -> tuple:
    return built.model_name, built.openai_api_base, built.use_responses_api, built.reasoning


def test_the_default_is_the_gateway(gateway):
    assert gateway_settings(build_model()) == (model.DEFAULT_MODEL_ID, model.GATEWAY, True, {"effort": "low"})


def test_each_gateway_setting_replaces_its_default(gateway):
    gateway.setenv("MODEL_ID", "gpt-5.4-nano")
    gateway.setenv("MODEL_REASONING_EFFORT", "high")
    gateway.setenv("OPENAI_BASE_URL", "https://gateway.example/v1")
    assert gateway_settings(build_model()) == ("gpt-5.4-nano", "https://gateway.example/v1", True, {"effort": "high"})


def test_an_empty_setting_means_the_default(gateway):
    for name in SETTINGS:
        gateway.setenv(name, "")
    assert gateway_settings(build_model()) == (model.DEFAULT_MODEL_ID, model.GATEWAY, True, {"effort": "low"})


def test_model_names_a_different_provider(other_provider):
    assert build_model() == "anthropic:claude-sonnet-5-5"
    assert model.openai_base_url() is None


def test_the_judge_uses_the_agents_model_by_default(other_provider):
    assert build_judge_model() == "anthropic:claude-sonnet-5-5"


def test_judge_model_names_a_model_of_the_same_provider(other_provider):
    other_provider.setenv("JUDGE_MODEL", "claude-haiku-5-5")
    assert build_judge_model() == "anthropic:claude-haiku-5-5"
    assert build_model() == "anthropic:claude-sonnet-5-5"


def test_judge_model_names_a_gateway_model(gateway):
    gateway.setenv("JUDGE_MODEL", "gpt-5.4-nano")
    assert build_judge_model().model_name == "gpt-5.4-nano"
    assert build_model().model_name == model.DEFAULT_MODEL_ID


class FlaggedOnce(GenericFakeChatModel):
    """A model whose provider rejects the first request as flagged."""
    calls: int = 0

    def _generate(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise ValueError("Error code: 400 - Invalid prompt: your prompt was flagged")
        return super()._generate(*args, **kwargs)


def test_a_flagged_request_is_tried_again():
    flagged_once = FlaggedOnce(messages=iter([AIMessage(content="memo")]))
    agent = create_agent(flagged_once, middleware=[retry_flagged_requests()])
    answer = agent.invoke({"messages": [("user", "Draft the memo.")]})["messages"][-1]
    assert (flagged_once.calls, answer.content) == (2, "memo")


class Overloaded(GenericFakeChatModel):
    """A model whose provider fails with an error that does not say flagged."""
    calls: int = 0

    def _generate(self, *args, **kwargs):
        self.calls += 1
        raise ValueError("Error code: 529 - Overloaded")


def test_each_other_error_is_not_tried_again():
    overloaded = Overloaded(messages=iter([]))
    agent = create_agent(overloaded, middleware=[retry_flagged_requests()])
    with pytest.raises(ValueError, match="Overloaded"):
        agent.invoke({"messages": [("user", "Draft the memo.")]})
    assert overloaded.calls == 1


def test_a_claude_model_is_not_forced_to_call_a_tool(monkeypatch):
    """LangChain asks for tool_choice "any" for a structured response. Claude Sonnet 5.5 rejects that request."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")

    def lookup(borrower_id: str) -> str:
        """Look up a borrower."""
        return borrower_id

    bound = model.claude("claude-sonnet-5-5").bind_tools([lookup], tool_choice="any")
    assert "tool_choice" not in bound.kwargs
