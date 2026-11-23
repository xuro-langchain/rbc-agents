"""The chat model. The default is the LangSmith LLM Gateway. Set MODEL to use a different provider."""
from __future__ import annotations

import os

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
