"""Tests for the model settings. They use a fake model and no network."""
from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from credit_memo.model import retry_flagged_requests


class FlaggedOnce(GenericFakeChatModel):
    """A model whose provider rejects the first request as flagged."""
    calls: int = 0

    def _generate(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise ValueError("Error code: 400 - Invalid prompt: your prompt was flagged")
        return super()._generate(*args, **kwargs)


def test_a_flagged_request_is_tried_again():
    model = FlaggedOnce(messages=iter([AIMessage(content="memo")]))
    agent = create_agent(model, middleware=[retry_flagged_requests()])
    answer = agent.invoke({"messages": [("user", "Draft the memo.")]})["messages"][-1]
    assert (model.calls, answer.content) == (2, "memo")
