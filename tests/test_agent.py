"""Tests that use no model and no network."""
import importlib.util
import json
import pathlib

import pytest

from credit_memo import records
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


@pytest.mark.parametrize("borrower_id", ["B001", "B025", "B038"])
def test_get_borrower_returns_business_details_and_stages_statements(tmp_path, borrower_id):
    get_borrower = make_tools(LocalWorkspace(str(tmp_path)))[0]
    record = records.borrowers()[borrower_id]
    source = records.statement_path(borrower_id)
    staged = tmp_path / "statements" / source.name
    borrower = json.loads(get_borrower.invoke({"borrower_id": borrower_id}))
    expected = {
        "borrower_id": borrower_id,
        "legal_name": record["legal_name"],
        "sector": record["sector"],
        "business_number": record["business_number"],
        "city": record["city"],
        "years_in_business": record["years_in_business"],
        "statements_source": record["statements_source"],
        "request": record["request"],
        "owners": [{"name": owner["name"], "title": owner["title"]} for owner in record["owners"]],
        "statements_file": str(staged),
    }
    if borrower_id == "B025":
        expected["statements_template"] = record["statements_template"]
    assert borrower == expected
    assert staged.read_bytes() == source.read_bytes()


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
    rationale = "Coverage is thin. The documented succession plan delegates operations to the management team."
    memo = CreditMemo(borrower_id="B001", sector="manufacturing", fiscal_year=2025, dscr=1.19, leverage=2.4,
                      current_ratio=1.5, risk_rating=5, recommendation="approve_with_exceptions",
                      policy_exceptions=[dict(rule="dscr", actual=1.19, limit=1.25, mitigant="Strong collateral.")],
                      rationale=rationale, policy_sections=["§2.1", "§3", "§5"])
    update = FileMemo(LocalWorkspace(str(tmp_path))).after_agent({"structured_response": memo}, runtime=None)
    filed = json.loads((tmp_path / "output/memo.json").read_text())
    assert filed["dscr"] == 1.19
    assert filed["rationale"] == rationale
    reply = update["messages"][0].content
    assert rationale in reply
    assert "**Recommendation: approve with exceptions**" in reply
    assert "- **Debt service coverage:** 1.19x against a limit of 1.25x. Strong collateral." in reply


def test_shell_commands_see_no_credentials(tmp_path, monkeypatch):
    """The shell's environment has no credentials."""
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")
    environment = LocalWorkspace(str(tmp_path)).backend.execute("env").output
    assert "OPENAI_API_KEY" not in environment
