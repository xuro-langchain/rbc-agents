"""Tests for the model settings. They use a fake model and no network."""
import importlib
import shutil
import subprocess
from pathlib import Path

import pytest
from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from credit_memo import model
from credit_memo.model import build_judge_model, build_model, retry_flagged_requests



@pytest.fixture
def settings(monkeypatch):
    """No model setting is in the environment, whatever the computer that runs the tests has there.

    A test that builds a Claude model records the model's name, so it makes no client.
    """
    for name in model.SETTINGS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")
    monkeypatch.setattr(model, "claude", lambda name: f"anthropic:{name}")
    return monkeypatch


def test_the_default_is_claude(settings):
    assert build_model() == "anthropic:claude-sonnet-5-5"
    assert build_judge_model() == "anthropic:claude-sonnet-5-5"


def test_the_coding_agent_has_a_smaller_model_by_default(settings):
    assert model.build_maintainer_model() == "anthropic:claude-haiku-5-5"
    settings.setenv("MAINTAINER_MODEL", "anthropic:claude-sonnet-5-5")
    assert model.build_maintainer_model() == "anthropic:claude-sonnet-5-5"


def test_judge_model_names_a_model_of_the_same_provider(settings):
    settings.setenv("JUDGE_MODEL", "claude-haiku-5-5")
    assert build_judge_model() == "anthropic:claude-haiku-5-5"
    assert build_model() == "anthropic:claude-sonnet-5-5"


def test_model_names_a_different_provider(settings):
    settings.setenv("MODEL", "openai:gpt-5.6-terra")
    settings.setenv("MODEL_REASONING_EFFORT", "high")
    built = build_model()
    assert (built.model_name, built.use_responses_api, built.reasoning) == ("gpt-5.6-terra", True, {"effort": "high"})


def test_the_endpoint_is_the_providers_own_unless_a_setting_names_one(settings):
    assert model.base_url("anthropic:claude-sonnet-5-5") is None
    settings.setenv("ANTHROPIC_BASE_URL", "https://gateway.example/anthropic/")
    assert model.base_url("anthropic:claude-sonnet-5-5") == "https://gateway.example/anthropic/"
    assert model.base_url("openai:gpt-5.6-terra") is None


def test_an_empty_setting_means_the_default(settings):
    for name in model.SETTINGS:
        settings.setenv(name, "")
    importlib.reload(model)   # The module removes the empty settings when it is imported.
    settings.setattr(model, "claude", lambda name: f"anthropic:{name}")
    assert model.build_model() == "anthropic:claude-sonnet-5-5"
    assert model.base_url("anthropic:claude-sonnet-5-5") is None


@pytest.mark.parametrize(("git_output", "git_status", "expected_revision"), [
    ("0123456789abcdef0123456789abcdef01234567", 0, True),
    ("HEAD", 128, False),
    ("", 0, False),
    ("HEAD", 0, False),
])
def test_deploy_writes_model_settings_and_available_revision(
    tmp_path, git_output, git_status, expected_revision
):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    deploy = scripts / "deploy.sh"
    shutil.copyfile(Path(__file__).resolve().parents[1] / "scripts" / "deploy.sh", deploy)
    (tmp_path / "agent.yaml").write_text("agent: credit-memo\n")

    for name, command in {
        "git": f"printf '%s\\n' '{git_output}'\nexit {git_status}\n",
        "uvx": "exit 0\n",
        "uv": "exit 0\n",
    }.items():
        executable = scripts / name
        executable.write_text("#!/bin/bash\n" + command)
        executable.chmod(0o755)
    subprocess.run(
        ["bash", str(deploy), "production"],
        env={
            "PATH": f"{scripts}:/usr/bin:/bin",
            "MODEL": "openai:test-model",
            "OPENAI_API_KEY": "not-a-real-key",
        },
        check=True,
    )

    expected = ["MODEL=openai:test-model", "OPENAI_API_KEY=not-a-real-key"]
    if expected_revision:
        expected.append(f"LANGSMITH_REVISION_ID={git_output}")
    assert (tmp_path / ".env.server").read_text().splitlines() == expected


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
