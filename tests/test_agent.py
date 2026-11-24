"""Tests that use no model and no network."""
import importlib.util
import json
import pathlib

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.utils.function_calling import convert_to_openai_tool

from credit_memo import agent, records
from credit_memo.agent import CreditMemo, FileMemo
from credit_memo.tools import make_tools
from credit_memo.workspace import LocalWorkspace, Workspace

ROOT = pathlib.Path(__file__).resolve().parents[1]


def creditlib():
    """The library as the sandbox image ships it."""
    spec = importlib.util.spec_from_file_location("creditlib", ROOT / "src/credit_memo/sandbox/creditlib.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_borrower_has_statements():
    assert len(records.borrowers()) == 48
    assert all(records.statement_path(b).exists() for b in records.borrowers())


def test_get_borrower_stages_the_statements(tmp_path):
    get_borrower = make_tools(LocalWorkspace(str(tmp_path)))[0]
    borrower = json.loads(get_borrower.invoke({"borrower_id": "B001"}))
    assert borrower["legal_name"] and pathlib.Path(borrower["statements_file"]).exists()


def test_policy_search_finds_the_coverage_definition():
    search_policy = make_tools(Workspace())[1]
    assert "§2.1" in search_policy.invoke({"query": "debt service coverage ratio minimum"})


def test_load_latest_agrees_with_the_reference_memos():
    for memo in json.loads((ROOT / "evals/reference_memos.json").read_text()):
        year = creditlib().load_latest(records.statement_path(memo["borrower_id"]))
        ebitda = year["revenue"] - year["cost_of_goods_sold"] - year["operating_expenses"]
        dscr = (ebitda - year["income_tax"]) / (year["interest_expense"] + year["current_portion_ltd"])
        assert year["fiscal_year"] == memo["reference"]["fiscal_year"]
        assert abs(dscr - memo["reference"]["dscr"]) <= 0.01


def test_the_finished_memo_is_filed_and_sent_as_the_reply(tmp_path):
    memo = CreditMemo(borrower_id="B001", sector="manufacturing", fiscal_year=2025, dscr=1.19, leverage=2.4,
                      current_ratio=1.5, risk_rating=5, recommendation="approve_with_exceptions",
                      policy_exceptions=[dict(rule="dscr", actual=1.19, limit=1.25, mitigant="Strong collateral.")],
                      rationale="Coverage is thin.", policy_sections=["§2.1", "§3"])
    update = FileMemo(LocalWorkspace(str(tmp_path))).after_agent({"structured_response": memo}, runtime=None)
    assert json.loads((tmp_path / "output/memo.json").read_text())["dscr"] == 1.19
    reply = update["messages"][0].content
    assert "**Recommendation: approve with exceptions**" in reply
    assert "- **Debt service coverage:** 1.19x against a limit of 1.25x. Strong collateral." in reply


def test_shell_commands_see_no_credentials(tmp_path, monkeypatch):
    """The shell's environment has no credentials."""
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")
    environment = LocalWorkspace(str(tmp_path)).backend.execute("env").output
    assert "OPENAI_API_KEY" not in environment


@pytest.mark.parametrize("provider", ["anthropic", "openai"])
def test_bound_tools_and_memo_output(tmp_path, monkeypatch, provider):
    monkeypatch.setenv("MODEL", f"{provider}:test-credit-memo")
    monkeypatch.setenv(f"{provider.upper()}_API_KEY", "not-a-real-key")
    model = agent.build_model()
    memo = CreditMemo(borrower_id="B001", sector="manufacturing", fiscal_year=2025, dscr=1.3, leverage=2.4,
                      current_ratio=1.5, risk_rating=5, recommendation="approve", policy_exceptions=[],
                      rationale="Coverage meets policy.", policy_sections=["§2.1"])
    offered = []

    def bind_tools(self, tools, **kwargs):
        offered.append({convert_to_openai_tool(tool)["function"]["name"] for tool in tools})
        return GenericFakeChatModel(messages=iter([
            AIMessage(content="", tool_calls=[{"name": "CreditMemo", "args": memo.model_dump(), "id": "memo"}]),
        ]))

    monkeypatch.setattr(type(model), "bind_tools", bind_tools)
    monkeypatch.setattr(agent, "build_model", lambda: model)
    result = agent.build_agent(LocalWorkspace(str(tmp_path))).invoke({"messages": [("user", "Draft the memo.")]})
    expected = {"get_borrower", "search_policy", "execute", "CreditMemo"}
    if provider == "openai":
        expected |= {"ls", "read_file", "write_file", "edit_file", "delete", "glob", "grep", "task"}
    assert offered == [expected]
    assert result["structured_response"] == memo
    assert json.loads((tmp_path / "output/memo.json").read_text()) == memo.model_dump()
    assert result["messages"][-1].content == memo.in_words()
