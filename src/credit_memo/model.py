"""The chat models. The defaults are Claude models from Anthropic.

All settings come from the environment:

  MODEL                   The credit memo agent's model, as provider:model. The default is "anthropic:claude-sonnet-5-5".
  MAINTAINER_MODEL        The coding agent's model, of the same provider. The default is "anthropic:claude-haiku-5-5":
                          a small model is sufficient for a small patch, and it costs less.
  JUDGE_MODEL             A model of the same provider for LLM judges, for example "claude-haiku-5-5".
                          The default is the agents' model.
  ANTHROPIC_API_KEY       The key for an anthropic model. For an openai model, it is OPENAI_API_KEY.
  ANTHROPIC_BASE_URL      Where requests go, if not to the provider's own endpoint. For an openai model,
                          it is OPENAI_BASE_URL. For the LangSmith LLM Gateway, give the gateway's endpoint
                          for the provider, and a gateway key as the provider's key.
  MODEL_REASONING_EFFORT  For an openai model only. The default is "low".

The provider's package reads its key and its endpoint from the environment.
"""
from __future__ import annotations

import os

from langchain.agents.middleware import ModelRetryMiddleware
from langchain.chat_models import init_chat_model
from langchain_openai import ChatOpenAI

DEFAULT_MODEL = "anthropic:claude-sonnet-5-5"
DEFAULT_MAINTAINER_MODEL = "anthropic:claude-haiku-5-5"
SETTINGS = ("MODEL", "MAINTAINER_MODEL", "JUDGE_MODEL", "MODEL_REASONING_EFFORT", "ANTHROPIC_BASE_URL", "OPENAI_BASE_URL")

# CI gives a variable an empty value when the repository does not set it. An empty value means the default.
# A provider's package reads an empty endpoint as an endpoint, so remove each setting that is empty.
for name in SETTINGS:
    if os.environ.get(name) == "":
        del os.environ[name]


def model_name() -> str:
    """The credit memo agent's model, as provider:name."""
    return os.environ.get("MODEL", DEFAULT_MODEL)


def maintainer_model_name() -> str:
    """The coding agent's model, as provider:name."""
    return os.environ.get("MAINTAINER_MODEL", DEFAULT_MAINTAINER_MODEL)


def judge_model_name() -> str:
    """The judges' model, as provider:name. The judges use the agent's provider, so one key is sufficient."""
    provider, _, name = model_name().partition(":")
    return f"{provider}:{os.environ.get('JUDGE_MODEL', name)}"


def base_url(model: str) -> str | None:
    """Where requests for this model go, if the settings name an endpoint. None means the provider's own endpoint."""
    return os.environ.get(f"{model.partition(':')[0].upper()}_BASE_URL")


def build_model():
    return chat_model(model_name())


def build_maintainer_model():
    return chat_model(maintainer_model_name())


def build_judge_model():
    """The rehearsal scripts of the series use this model to score memos."""
    return chat_model(judge_model_name())


def chat_model(name: str):
    provider, _, model = name.partition(":")
    if provider == "anthropic":
        return claude(model)
    if provider == "openai":
        # The LLM Gateway accepts tools together with reasoning only on the Responses API.
        return ChatOpenAI(model=model, use_responses_api=True,
                          reasoning={"effort": os.environ.get("MODEL_REASONING_EFFORT", "low")})
    return init_chat_model(name)   # This imports the provider's package.


def claude(model: str):
    """A Claude model that is asked for a tool call and not forced to make one.

    LangChain forces a tool call when an agent has a structured response. Claude Sonnet 5.5 and
    Claude Opus 5.5 reject a request that forces one. Without the force, a run can end with no memo,
    and then RequireMemo sends the agent back.
    """
    from langchain_anthropic import ChatAnthropic   # Imported here, because only this provider needs the package.

    class AsksForTheTool(ChatAnthropic):
        def bind_tools(self, tools, *, tool_choice=None, **kwargs):
            forced = tool_choice not in (None, "auto", "none")   # "any", or the name of one tool.
            return super().bind_tools(tools, tool_choice=None if forced else tool_choice, **kwargs)

    return AsksForTheTool(model=model, max_tokens=16000, name="ChatAnthropic")   # The name of its runs in a trace.


def flagged(error: Exception) -> bool:
    return "flagged" in str(error)


def retry_flagged_requests() -> ModelRetryMiddleware:
    """Try a request again if the gateway rejects it as flagged.

    The LLM Gateway rejects about one request in a hundred this way, and accepts the
    same request the next time. Without a second try, one such request fails a
    whole run, and one failed run blocks a certification.

    Each other error goes to the caller immediately. A different provider does not
    use the word "flagged" for a rejected request, so there this does nothing.
    """
    return ModelRetryMiddleware(max_retries=2, retry_on=flagged, on_failure="error", initial_delay=1.0)
