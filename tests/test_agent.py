"""Tests that use no model and no network."""
import importlib.util
import json
import pathlib

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, SystemMessage

from credit_memo import records
from credit_memo.agent import CreditMemo, FileMemo, build_agent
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


def test_complete_policy_is_available_before_any_tool_call(tmp_path, monkeypatch):
    policy = (ROOT / "data/credit_policy.md").read_text()
    (tmp_path / "credit_policy.md").write_text(policy + "\nCurrent policy revision.\n")
    monkeypatch.setattr(records, "DATA", tmp_path)
    requests = []

    class PolicyModel(GenericFakeChatModel):
        def bind_tools(self, tools, **kwargs):
            return self

        def _generate(self, messages, **kwargs):
            requests.append(messages)
            return super()._generate(messages, **kwargs)

    model = PolicyModel(messages=iter([AIMessage(content="Ready to prepare the memo.")]))
    monkeypatch.setattr("credit_memo.agent.build_model", lambda: model)
    agent = build_agent(Workspace())
    agent.invoke({"messages": [("user", "What policy will you use?")]})
    system = next(message.content for message in requests[0] if isinstance(message, SystemMessage))
    assert (policy + "\nCurrent policy revision.\n") in system


def test_load_latest_agrees_with_the_reference_memos():
    for memo in json.loads((ROOT / "evals/reference_memos.json").read_text()):
        year = creditlib().load_latest(records.statement_path(memo["borrower_id"]))
        ebitda = year["revenue"] - year["cost_of_goods_sold"] - year["operating_expenses"]
        dscr = (ebitda - year["income_tax"]) / (year["interest_expense"] + year["current_portion_ltd"])
        assert year["fiscal_year"] == memo["reference"]["fiscal_year"]
        assert abs(dscr - memo["reference"]["dscr"]) <= 0.01


def test_the_finished_memo_is_filed(tmp_path):
    memo = CreditMemo(borrower_id="B001", sector="manufacturing", fiscal_year=2025, dscr=1.62, leverage=2.4,
                      current_ratio=1.5, policy_exceptions=[], risk_rating=3, recommendation="approve",
                      rationale="Strong coverage.", policy_sections=["§2.1"])
    FileMemo(LocalWorkspace(str(tmp_path))).after_agent({"structured_response": memo}, runtime=None)
    assert json.loads((tmp_path / "output/memo.json").read_text())["dscr"] == 1.62


def test_shell_commands_see_no_credentials(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")
    environment = LocalWorkspace(str(tmp_path)).backend.execute("env").output
    assert "OPENAI_API_KEY" not in environment
