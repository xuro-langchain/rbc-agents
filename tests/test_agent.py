"""Tests that use no model and no network."""
import importlib.util
import json
import pathlib
import shlex
import sys

import pytest
from deepagents.backends import LocalShellBackend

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
    """The shell's environment has no credentials."""
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")
    environment = LocalWorkspace(str(tmp_path)).backend.execute("env").output
    assert "OPENAI_API_KEY" not in environment


@pytest.fixture
def assessment_space(tmp_path):
    """A workspace with the same statement library as the sandbox image."""
    space = LocalWorkspace(str(tmp_path))
    space.backend = LocalShellBackend(root_dir=str(tmp_path), virtual_mode=False, env={
        "PATH": f"{pathlib.Path(sys.executable).parent}:/usr/bin:/bin",
        "PYTHONPATH": str(ROOT / "src/credit_memo/sandbox"),
    })
    return space


@pytest.mark.parametrize("borrower_id", ["B001", "B028"])
def test_assessment_uses_loaded_line_items_and_sector_policy(assessment_space, borrower_id):
    tools = {t.name: t for t in make_tools(assessment_space)}
    assessment = json.loads(tools["assess_borrower"].invoke({"borrower_id": borrower_id}))
    loaded = creditlib().load_latest(records.statement_path(borrower_id))
    assert assessment["fiscal_year"] == loaded.pop("fiscal_year")
    assert assessment["line_items"] == loaded
    assert assessment["borrower"] == json.loads(tools["get_borrower"].invoke({"borrower_id": borrower_id}))
    ebitda = loaded["revenue"] - loaded["cost_of_goods_sold"] - loaded["operating_expenses"]
    raw = {
        "dscr": (ebitda - loaded["income_tax"]) / (loaded["interest_expense"] + loaded["current_portion_ltd"]),
        "leverage": loaded["total_debt"] / ebitda,
        "current_ratio": loaded["current_assets"] / loaded["current_liabilities"],
    }
    limits = {"dscr": 1.25, "leverage": 4.0 if borrower_id == "B028" else 3.5, "current_ratio": 1.1}
    assert assessment["ebitda"] == ebitda
    assert assessment["ratios"] == {k: round(v, 2) for k, v in raw.items()}
    assert assessment["limits"] == limits
    expected = [{"rule": k, "actual": round(v, 2), "limit": limits[k]} for k, v in raw.items()
                if (v > limits[k] if k == "leverage" else v < limits[k])]
    assert assessment["exceptions"] == expected
    assert assessment["must_decline"] == (raw["dscr"] < 1 or len(expected) >= 2 or
                                           (raw["leverage"] > limits["leverage"] and raw["dscr"] < 1.5))
    assert assessment["policy_sections"] == records.policy_sections()


@pytest.mark.parametrize("sector,dscr,leverage,current,limits,rules,decline", [
    ("manufacturing", 1.25, 3.5, 1.1, (1.25, 3.5, 1.1), [], False),
    ("construction", 1.3, 3, 1.2, (1.35, 3.5, 1.1), ["dscr"], False),
    ("agriculture", 1.3, 3, 1.2, (1.35, 3.5, 1.1), ["dscr"], False),
    ("transportation", 1.5, 4, 1.2, (1.25, 4, 1.1), [], False),
    ("hospitality", 1.5, 3.1, 1.2, (1.25, 3, 1.1), ["leverage"], False),
    ("professional_services", 1.2, 3.5, 1, (1.2, 3.5, 1), [], False),
    ("manufacturing", 0.99, 3, 1.2, (1.25, 3.5, 1.1), ["dscr"], True),
    ("manufacturing", 1.2, 3, 1, (1.25, 3.5, 1.1), ["dscr", "current_ratio"], True),
    ("manufacturing", 1.49, 4, 1.2, (1.25, 3.5, 1.1), ["leverage"], True),
    ("manufacturing", 1.5, 4, 1.2, (1.25, 3.5, 1.1), ["leverage"], False),
    ("manufacturing", 1.249, 3.501, 1.099, (1.25, 3.5, 1.1), ["dscr", "leverage", "current_ratio"], True),
])
def test_assessment_applies_all_sector_overrides_and_decline_rules(
        assessment_space, monkeypatch, sector, dscr, leverage, current, limits, rules, decline):
    source = assessment_space.directory / "input.csv"
    values = dict(revenue=1200, cost_of_goods_sold=100, operating_expenses=100,
                  income_tax=1000 - dscr * 100, interest_expense=50, current_portion_ltd=50,
                  total_debt=leverage * 1000, current_assets=current * 1000, current_liabilities=1000)
    source.write_text("line_item,FY2025\n" + "".join(f"{k},{v}\n" for k, v in values.items()))
    monkeypatch.setattr(records, "borrowers", lambda: {"TEST": {"borrower_id": "TEST", "sector": sector}})
    monkeypatch.setattr(records, "statement_path", lambda borrower_id: source)
    assess = next(t for t in make_tools(assessment_space) if t.name == "assess_borrower")
    result = json.loads(assess.invoke({"borrower_id": "TEST"}))
    assert result["limits"] == dict(zip(["dscr", "leverage", "current_ratio"], limits))
    assert result["exceptions"] == [dict(rule=k, actual=result["ratios"][k], limit=result["limits"][k]) for k in rules]
    assert result["must_decline"] is decline


def test_unknown_borrower_needs_no_workspace():
    assess = next(t for t in make_tools(Workspace()) if t.name == "assess_borrower")
    assert assess.invoke({"borrower_id": "unknown"}) == "No borrower unknown."


def test_one_assessment_then_memo_and_follow_up_tools(assessment_space, monkeypatch):
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
    from langchain_core.messages import AIMessage, ToolMessage

    from credit_memo import agent

    class ToolModel(GenericFakeChatModel):
        """A scripted model that accepts the agent's tools."""

        def bind_tools(self, tools, **kwargs):
            return self

    def call(name, args):
        return {"name": name, "args": args, "id": name}

    memo = CreditMemo(borrower_id="B013", sector="manufacturing", fiscal_year=2025,
                      dscr=1.14, leverage=2.8, current_ratio=1.3, risk_rating=5,
                      recommendation="approve_with_exceptions",
                      policy_exceptions=[dict(rule="dscr", actual=1.14, limit=1.25,
                                              mitigant="Require additional collateral.")],
                      rationale="Coverage is thin; require collateral and Senior Credit Officer sign-off.",
                      policy_sections=["§2.1", "§2.2", "§2.3", "§3", "§4"])
    statement = str(assessment_space.directory / "statements/B013.csv")
    script = ("from creditlib import load_latest; "
              f"y = load_latest({statement!r}); "
              "print(round((y['revenue'] - y['cost_of_goods_sold'] - y['operating_expenses'] - y['income_tax'])"
              " / (y['interest_expense'] + y['current_portion_ltd']), 2))")
    model = ToolModel(messages=iter([
        AIMessage(content="", tool_calls=[call("assess_borrower", {"borrower_id": "B013"})]),
        AIMessage(content="", tool_calls=[call("CreditMemo", memo.model_dump())]),
        AIMessage(content="", tool_calls=[call("execute", {"command": f"python3 -c {shlex.quote(script)}"}),
                                          call("search_policy", {"query": "debt service coverage ratio minimum"})]),
        AIMessage(content="", tool_calls=[call("CreditMemo", memo.model_dump())]),
    ]))
    monkeypatch.setattr(agent, "build_model", lambda: model)
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    graph = agent.build_agent(assessment_space)
    first = graph.invoke({"messages": [("user", "Draft a memo for B013.")]})
    calls = [t["name"] for m in first["messages"] if isinstance(m, AIMessage) for t in m.tool_calls]
    assert calls == ["assess_borrower", "CreditMemo"]
    assessment = json.loads(next(m.content for m in first["messages"]
                                 if isinstance(m, ToolMessage) and m.name == "assess_borrower"))
    actual = first["structured_response"]
    assert {k: getattr(actual, k) for k in assessment["ratios"]} == assessment["ratios"]
    assert [e.model_dump(exclude={"mitigant"}) for e in actual.policy_exceptions] == assessment["exceptions"]
    assert all(e.mitigant for e in actual.policy_exceptions)
    assert json.loads((assessment_space.directory / "output/memo.json").read_text()) == actual.model_dump()
    follow_up = graph.invoke({"messages": [*first["messages"],
                                           ("user", "Double-check coverage and the policy definition.")]})
    results = {m.name: m.content for m in follow_up["messages"] if isinstance(m, ToolMessage)}
    assert "1.14" in results["execute"]
    assert "§2.1" in results["search_policy"]
