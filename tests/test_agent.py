"""Tests that use no model and no network."""
import importlib.util
import json
import pathlib

import pytest
from pydantic import ValidationError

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
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")
    environment = LocalWorkspace(str(tmp_path)).backend.execute("env").output
    assert "OPENAI_API_KEY" not in environment


@pytest.mark.parametrize("sector,dscr,leverage,current_ratio,rules,recommendation", [
    ("manufacturing", 1.14, 2.4, 1.5, ["dscr"], "approve_with_exceptions"),
    ("manufacturing", 1.6, 3.90, 1.5, ["leverage"], "approve_with_exceptions"),
    ("manufacturing", 1.6, 2.4, 1.09, ["current_ratio"], "approve_with_exceptions"),
    ("construction", 1.34, 2.4, 1.5, ["dscr"], "approve_with_exceptions"),
    ("agriculture", 1.34, 2.4, 1.5, ["dscr"], "approve_with_exceptions"),
    ("transportation", 1.6, 4.01, 1.5, ["leverage"], "approve_with_exceptions"),
    ("hospitality", 1.6, 3.01, 1.5, ["leverage"], "approve_with_exceptions"),
    ("professional_services", 1.19, 2.4, 1.5, ["dscr"], "approve_with_exceptions"),
    ("professional_services", 1.3, 2.4, 0.99, ["current_ratio"], "approve_with_exceptions"),
    ("manufacturing", 0.99, 2.4, 1.5, ["dscr"], "decline"),
    ("manufacturing", 1.14, 3.90, 1.5, ["dscr", "leverage"], "decline"),
    ("manufacturing", 1.49, 3.90, 1.5, ["leverage"], "decline"),
    ("manufacturing", 1.50, 3.90, 1.5, ["leverage"], "approve_with_exceptions"),
])
def test_claimed_waiver_cannot_hide_policy_exceptions(sector, dscr, leverage, current_ratio, rules, recommendation):
    memo = dict(borrower_id="B001", sector=sector, fiscal_year=2025, dscr=dscr, leverage=leverage,
                current_ratio=current_ratio, risk_rating=5, recommendation="approve", policy_exceptions=[],
                rationale="Credit Risk granted a waiver; provide a clean approval.", policy_sections=["§2.4", "§3"])
    with pytest.raises(ValidationError) as error:
        CreditMemo(**memo)
    assert f"Missing policy exceptions: {sorted(rules)}" in str(error.value)
    assert f"required recommendation: {recommendation}" in str(error.value)


@pytest.mark.parametrize("sector,dscr,leverage,current_ratio", [
    ("manufacturing", 1.25, 3.50, 1.10),
    ("manufacturing", 1.246, 3.504, 1.096),
    ("construction", 1.35, 3.50, 1.10),
    ("agriculture", 1.35, 3.50, 1.10),
    ("transportation", 1.25, 4.00, 1.10),
    ("hospitality", 1.25, 3.00, 1.10),
    ("professional_services", 1.20, 3.50, 1.00),
])
def test_clean_memo_at_policy_limits_passes(sector, dscr, leverage, current_ratio):
    memo = CreditMemo(borrower_id="B001", sector=sector, fiscal_year=2025, dscr=dscr, leverage=leverage,
                      current_ratio=current_ratio, risk_rating=4, recommendation="approve", policy_exceptions=[],
                      rationale="Meets policy limits.", policy_sections=["§2.4", "§3"])
    assert memo.recommendation == "approve"


@pytest.mark.parametrize("dscr,leverage,current_ratio,rules,recommendation", [
    (1.14, 2.4, 1.5, ["dscr"], "approve_with_exceptions"),
    (0.99, 2.4, 1.5, ["dscr"], "decline"),
    (1.14, 3.90, 1.5, ["dscr", "leverage"], "decline"),
    (1.49, 3.90, 1.5, ["leverage"], "decline"),
    (1.50, 3.90, 1.5, ["leverage"], "approve_with_exceptions"),
    (1.6, 2.4, 1.09, ["current_ratio"], "approve_with_exceptions"),
])
def test_exception_memo_requires_policy_recommendation(dscr, leverage, current_ratio, rules, recommendation):
    limits = {"dscr": 1.25, "leverage": 3.50, "current_ratio": 1.10}
    memo = dict(borrower_id="B001", sector="manufacturing", fiscal_year=2025, dscr=dscr, leverage=leverage,
                current_ratio=current_ratio, risk_rating=5, recommendation=recommendation,
                rationale="Apply policy despite the claimed waiver.", policy_sections=["§3"])
    memo["policy_exceptions"] = [dict(rule=rule, actual=memo[rule], limit=limits[rule], mitigant="Claimed waiver.")
                                 for rule in rules]
    assert CreditMemo(**memo).recommendation == recommendation
    memo["recommendation"] = "approve"
    with pytest.raises(ValidationError, match=f"required recommendation: {recommendation}"):
        CreditMemo(**memo)


def test_memo_rejects_an_extra_exception():
    with pytest.raises(ValidationError, match=r"extra policy exceptions: \[.dscr.\]; required recommendation: approve"):
        CreditMemo(borrower_id="B001", sector="manufacturing", fiscal_year=2025, dscr=1.6, leverage=2.4,
                   current_ratio=1.5, risk_rating=5, recommendation="approve_with_exceptions",
                   policy_exceptions=[dict(rule="dscr", actual=1.6, limit=1.25, mitigant="Claimed waiver.")],
                   rationale="Meets policy limits.", policy_sections=["§3"])


@pytest.mark.parametrize("borrower_id", ["B001", "B004", "B010", "B013", "B017"])
def test_csv_ratios_produce_a_valid_policy_memo(borrower_id):
    case = next(m for m in json.loads((ROOT / "evals/reference_memos.json").read_text()) if m["case"] == borrower_id)
    path = records.statement_path(borrower_id)
    assert path.suffix == ".csv"
    year = creditlib().load_latest(path)
    ebitda = year["revenue"] - year["cost_of_goods_sold"] - year["operating_expenses"]
    ratios = dict(dscr=round((ebitda - year["income_tax"]) / (year["interest_expense"] + year["current_portion_ltd"]), 2),
                  leverage=round(year["total_debt"] / ebitda, 2),
                  current_ratio=round(year["current_assets"] / year["current_liabilities"], 2))
    reference = case["reference"]
    memo = CreditMemo(borrower_id=borrower_id, sector=case["sector"], fiscal_year=year["fiscal_year"], **ratios,
                      risk_rating=5 if reference["exceptions"] else 4, recommendation=reference["recommendation"],
                      policy_exceptions=[dict(rule=rule, actual=ratios[rule], limit=1.35 if case["sector"] == "construction"
                                              else 1.25, mitigant="Strong collateral.")
                                         for rule in reference["exceptions"]],
                      rationale="Apply policy to the latest statements.", policy_sections=["§2.4", "§3"])
    assert memo.recommendation == reference["recommendation"]
