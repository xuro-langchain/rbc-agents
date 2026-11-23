"""The chat model. The default is the LangSmith LLM Gateway. Set MODEL to use a different provider."""
from __future__ import annotations

import os

from langchain.agents.middleware import ModelRetryMiddleware
from langchain.chat_models import init_chat_model
from langchain_openai import ChatOpenAI

GATEWAY = "https://gateway.smith.langchain.com/openai/v1"


def build_model():
    if os.environ.get("MODEL"):   # For example "azure_openai:gpt-5.6" or "anthropic:claude-sonnet-5-5".
        return init_chat_model(os.environ["MODEL"])
    return ChatOpenAI(
        model=os.environ.get("MODEL_ID", "gpt-5.6-terra"),
        base_url=os.environ.get("OPENAI_BASE_URL", GATEWAY),
        api_key=os.environ["OPENAI_API_KEY"],   # An LLM Gateway key (lsv2_sk_...). The tracing key does not work here.
        use_responses_api=True,                 # The gateway requires this API for tools together with reasoning.
        reasoning={"effort": os.environ.get("MODEL_REASONING_EFFORT", "low")},
    )


def flagged(error: Exception) -> bool:
    return "flagged" in str(error)


def retry_flagged_requests() -> ModelRetryMiddleware:
    """Try a request again if the provider rejects it as flagged.

    The provider rejects about one request in a hundred this way, and accepts the
    same request the next time. Without a second try, one such request fails a
    whole run, and one failed run blocks a certification.
    """
    return ModelRetryMiddleware(max_retries=2, retry_on=flagged, on_failure="error", initial_delay=1.0)
