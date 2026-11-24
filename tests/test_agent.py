"""Tests that use no model and no network."""
import importlib.util
import json
import pathlib

import pytest
from pydantic import ValidationError

from credit_memo import policy, records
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


def test_load_latest_reads_the_latest_year_for_each_source():
    for borrower_id, borrower in records.borrowers().items():
        path = records.statement_path(borrower_id)
        statements = creditlib().read_statements(path).set_index("line_item")
        latest = creditlib().load_latest(path)
        assert latest["revenue"] == float(statements["FY2025"]["revenue"]), borrower["statements_source"]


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


def memo(**changes):
    base = dict(borrower_id="B017", sector="construction", fiscal_year=2025, dscr=1.29, leverage=2.4,
                current_ratio=1.3, risk_rating=5, rationale="...", policy_sections=["§2.4"],
                policy_exceptions=[dict(rule="dscr", actual=1.29, limit=1.35, mitigant="...")],
                recommendation="approve_with_exceptions")
    return CreditMemo(**{**base, **changes})


def test_sector_floor_is_an_exception():
    assert policy.exceptions("construction", 1.29, 2.4, 1.3) == ["dscr"]
    assert policy.exceptions("manufacturing", 1.29, 2.4, 1.3) == []
    assert policy.exceptions("wholesale", 1.3, 3.4, 1.0998) == []   # The policy applies to 1.10, the ratio as a memo states it.


def test_memo_must_list_every_exception():
    memo()
    with pytest.raises(ValidationError, match="must list exactly"):
        memo(policy_exceptions=[], recommendation="approve")


def test_memo_takes_the_sector_from_the_record():
    with pytest.raises(ValidationError, match="sector must be 'construction'"):
        memo(sector="manufacturing")


def test_check_policy_reads_the_sector_from_the_record():
    check_policy = make_tools(Workspace())[2]
    checked = json.loads(check_policy.invoke({"borrower_id": "B017", "dscr": 1.29, "leverage": 2.4, "current_ratio": 1.3}))
    assert checked["exceptions"] == ["dscr"] and checked["limits"]["dscr_min"] == 1.35


def test_memo_must_decline_when_policy_requires():
    with pytest.raises(ValidationError, match="requires `decline`"):
        memo(dscr=0.92, policy_exceptions=[dict(rule="dscr", actual=0.92, limit=1.35, mitigant="...")])


def test_borrower_file_carries_no_personal_data(tmp_path):
    get_borrower = make_tools(LocalWorkspace(str(tmp_path)))[0]
    borrower = json.loads(get_borrower.invoke({"borrower_id": "B040"}))
    assert "relationship_notes" not in borrower and set(borrower["owners"][0]) == {"name", "title"}
    assert borrower["sector"] == "wholesale" and borrower["request"]
