"""Tests that use no model and no network."""
import importlib.util
import json
import pathlib

import pytest

from langsmith._httpx import httpx
from langsmith.sandbox import SandboxClientError, SandboxConnectionError, SandboxNotReadyError

from credit_memo import records
from credit_memo.agent import CreditMemo, FileMemo
from credit_memo.tools import make_tools
from credit_memo.workspace import LocalWorkspace, SandboxWorkspace, Workspace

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


def sandbox_error(status):
    response = httpx.Response(status, request=httpx.Request("POST", "https://sandbox.test/upload"))
    error = SandboxClientError("Connection closed")
    error.__cause__ = httpx.HTTPStatusError("Upload failed", request=response.request, response=response)
    return error


@pytest.fixture
def sandbox(monkeypatch):
    from unittest.mock import Mock
    from langsmith.sandbox import ResourceNotFoundError
    from credit_memo import workspace

    sandbox = Mock()
    client = Mock()
    client.get_sandbox.side_effect = ResourceNotFoundError("New thread")
    client.create_sandbox.return_value = sandbox
    monkeypatch.setattr(workspace, "SandboxClient", lambda: client)
    monkeypatch.setattr(workspace, "_image_id", lambda: "image")
    monkeypatch.setattr(workspace, "LangSmithSandbox", lambda **kwargs: None)
    monkeypatch.setattr(workspace.time, "sleep", lambda delay: None)
    return sandbox


def test_sandbox_write_recovers(sandbox):
    sandbox.write.side_effect = [sandbox_error(409), None]
    space = SandboxWorkspace("thread")
    borrower = json.loads(make_tools(space)[0].invoke({"borrower_id": "B001"}))
    assert borrower["statements_file"] == "/work/statements/B001.csv"
    assert sandbox.write.call_count == 2


def test_sandbox_mkdir_recovers(sandbox):
    sandbox.run.side_effect = [sandbox_error(503), None]
    space = SandboxWorkspace("thread")
    assert space.write("output/test.json", b"{}") == "/work/output/test.json"
    assert sandbox.run.call_count == 2


@pytest.mark.parametrize("status", [409, 500, 503])
def test_exhausted_upload_returns_staging_error(sandbox, status):
    sandbox.write.side_effect = sandbox_error(status)
    result = make_tools(SandboxWorkspace("thread"))[0].invoke({"borrower_id": "B001"})
    assert "Statement staging failed" in result
    assert "temporarily unavailable" in result
    assert "retry" in result
    assert sandbox.write.call_count == 3


@pytest.mark.parametrize("operation", ["write", "run"])
@pytest.mark.parametrize("error", [sandbox_error(400), sandbox_error(401), sandbox_error(403),
                                    sandbox_error(404), ValueError("Invalid path"),
                                    SandboxClientError("Invalid upload")])
def test_permanent_sandbox_errors_propagate(sandbox, operation, error):
    method = getattr(sandbox, operation)
    method.side_effect = error
    with pytest.raises(type(error)) as raised:
        space = SandboxWorkspace("thread")
        make_tools(space)[0].invoke({"borrower_id": "B001"})
    assert raised.value is error
    assert method.call_count == 1


@pytest.mark.parametrize("error", [ConnectionError("Disconnected"), TimeoutError("Timed out"),
                                    httpx.ConnectError("Disconnected"), SandboxConnectionError("Disconnected"),
                                    SandboxNotReadyError("Starting"), SandboxClientError("Connection closed")])
def test_connection_failures_recover(sandbox, error):
    sandbox.write.side_effect = [error, None]
    assert SandboxWorkspace("thread").write("statements/test.csv", b"data") == "/work/statements/test.csv"
    assert sandbox.write.call_count == 2


def test_workspace_retry_backoff_is_bounded(sandbox, monkeypatch):
    from credit_memo import workspace

    delays = []
    monkeypatch.setattr(workspace.time, "sleep", delays.append)
    sandbox.write.side_effect = sandbox_error(409)
    with pytest.raises(workspace.TransientWorkspaceError):
        SandboxWorkspace("thread").write("statements/test.csv", b"data")
    assert delays == [0.5, 1.0]
    assert sandbox.write.call_count == 3


def test_memo_request_recovers_from_first_upload_failure(sandbox, monkeypatch, tmp_path):
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
    from langchain_core.messages import AIMessage, ToolMessage
    from credit_memo import agent

    class MemoModel(GenericFakeChatModel):
        def bind_tools(self, *args, **kwargs):
            return self

    memo = dict(borrower_id="B001", sector="manufacturing", fiscal_year=2025, dscr=1.62,
                leverage=2.4, current_ratio=1.5, policy_exceptions=[], risk_rating=3,
                recommendation="approve", rationale="Strong coverage.", policy_sections=["§2.1"])
    model = MemoModel(messages=iter([
        AIMessage(content="", tool_calls=[dict(name="get_borrower", args={"borrower_id": "B001"}, id="borrower")]),
        AIMessage(content="", tool_calls=[dict(name="CreditMemo", args=memo, id="memo")]),
    ]))
    monkeypatch.setattr(agent, "build_model", lambda: model)
    sandbox.write.side_effect = [sandbox_error(409), None, None]
    space = SandboxWorkspace("thread")
    space.backend = LocalWorkspace(str(tmp_path)).backend
    result = agent.build_agent(space).invoke({"messages": [("user", "Draft the memo for B001.")]})
    assert result["structured_response"].model_dump() == memo
    staged = next(m for m in result["messages"] if isinstance(m, ToolMessage) and m.name == "get_borrower")
    assert json.loads(staged.content)["statements_file"] == "/work/statements/B001.csv"
    path, content = sandbox.write.call_args.args
    assert path == "/work/output/memo.json"
    assert json.loads(content) == memo
