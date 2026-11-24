"""The chat model. The default is the LangSmith LLM Gateway. Set MODEL to use a different provider.

All settings come from the environment:

  MODEL        A provider and a model, for example "anthropic:claude-sonnet-5-5". The provider's package
               reads its own key from the environment (ANTHROPIC_API_KEY for Anthropic).
  JUDGE_MODEL  A model of the same provider for LLM judges, for example "claude-haiku-5-5".
               The default is the agents' model.

Without MODEL, requests go to the gateway with OPENAI_API_KEY. MODEL_ID, MODEL_REASONING_EFFORT and
OPENAI_BASE_URL each replace a default below.
"""
from __future__ import annotations

import os

from langchain.agents.middleware import ModelRetryMiddleware
from langchain.chat_models import init_chat_model
from langchain_openai import ChatOpenAI

GATEWAY = "https://gateway.smith.langchain.com/openai/v1"
DEFAULT_MODEL_ID = "gpt-5.6-terra"


def setting(name: str, default: str | None = None) -> str | None:
    """CI gives a variable an empty value when the repository does not set it. An empty value means the default."""
    return os.environ.get(name) or default


def model_name() -> str:
    """The agents' model, as provider:name. The gateway is an OpenAI endpoint."""
    return setting("MODEL") or f"openai:{setting('MODEL_ID', DEFAULT_MODEL_ID)}"


def judge_model_name() -> str:
    """The judges' model, as provider:name. The judges use the agents' provider, so one key is sufficient."""
    provider, _, name = model_name().partition(":")
    return f"{provider}:{setting('JUDGE_MODEL', name)}"


def openai_base_url() -> str | None:
    """Where OpenAI requests go: the gateway, or with MODEL the provider's own endpoint. OPENAI_BASE_URL replaces both."""
    return setting("OPENAI_BASE_URL", None if setting("MODEL") else GATEWAY)


def build_model():
    return chat_model(model_name())


def build_judge_model():
    """The rehearsal scripts of the series use this model to score memos."""
    return chat_model(judge_model_name())


def chat_model(name: str):
    provider, _, model = name.partition(":")
    if provider == "anthropic":
        return claude(model)
    if setting("MODEL"):
        return init_chat_model(name)   # This imports the provider's package.
    return ChatOpenAI(
        model=name.partition(":")[2],
        base_url=openai_base_url(),
        api_key=os.environ["OPENAI_API_KEY"],   # An LLM Gateway key (lsv2_sk_...). The tracing key does not work here.
        use_responses_api=True,                 # The gateway requires this API for tools together with reasoning.
        reasoning={"effort": setting("MODEL_REASONING_EFFORT", "low")},
    )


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

    The gateway rejects about one request in a hundred this way, and accepts the
    same request the next time. Without a second try, one such request fails a
    whole run, and one failed run blocks a certification.

    Each other error goes to the caller immediately. A different provider does not
    use the word "flagged" for a rejected request, so there this does nothing.
    """
    return ModelRetryMiddleware(max_retries=2, retry_on=flagged, on_failure="error", initial_delay=1.0)
