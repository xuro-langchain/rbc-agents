"""Try the two examples that you create in LangSmith, before you create them. The script writes nothing to LangSmith.

    uv run --env-file .env python docs/examples/try_locally.py docs/examples/tool_results.py
    uv run --env-file .env python docs/examples/try_locally.py docs/examples/concise_rationale.md

A `.py` file is a trajectory evaluator. The script calls `evaluate` on the latest Staging threads.
A `.md` file is a judge prompt. The script asks the judge model for a verdict on the latest Staging memos.
"""
import argparse
import asyncio
import datetime as dt
import importlib.util
import json
import pathlib
import sys
import textwrap
import warnings
from types import SimpleNamespace

from langsmith import Client
from pydantic import create_model

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from credit_memo.model import build_judge_model  # noqa: E402

warnings.filterwarnings("ignore")   # A warning from a library is not something for you to fix.
AGENT = "credit-memo"


def latest_runs(client: Client, project_id: str, limit: int) -> list:
    """The newest root runs on Staging that ended with a memo."""
    async def query() -> list:
        week = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)   # Without a start time, the query covers one day.
        runs = []
        async for run in client.runs.query(project_ids=[project_id], is_root=True, min_start_time=week, page_size=100,
                                           selects=["ID", "OUTPUTS", "THREAD_ID"]):
            if (run.outputs or {}).get("structured_response") and run.thread_id:
                runs.append(run)
            if len(runs) == limit:
                break
        return runs

    return asyncio.run(query())


def trajectory(client: Client, project_id: str, thread_id: str) -> dict:
    """A thread's messages, in the shape that a trajectory evaluator gets as `ctx.trajectory`."""
    messages, cursor = [], None
    while True:
        body = {"project_id": project_id, "thread_id": thread_id, "format": "messages"} | ({"cursor": cursor} if cursor else {})
        page = client.request_with_retries("POST", "/v1/trajectory", json=body).json()
        messages += page.get("messages") or []
        cursor = page.get("next_cursor")
        if not cursor:
            return {"messages": messages}


def try_trajectory_evaluator(path: pathlib.Path, client: Client, project_id: str, runs: list) -> None:
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for thread_id in dict.fromkeys(run.thread_id for run in runs):
        ctx = SimpleNamespace(trajectory=trajectory(client, project_id, thread_id))
        print(f"{thread_id}: {module.evaluate(ctx)}")


def try_judge(path: pathlib.Path, runs: list) -> None:
    key = path.stem
    prompt = textwrap.dedent(path.read_text().split("## Prompt", 1)[1]).strip()
    Verdict = create_model("Verdict", **{key: (bool, ...), "comment": (str, ...)})
    judge = build_judge_model().with_structured_output(Verdict)
    memos = [json.dumps(run.outputs["structured_response"], indent=2) for run in runs]
    verdicts = judge.batch([prompt.replace("{{memo}}", memo) for memo in memos], config={"max_concurrency": 4})
    for run, verdict in zip(runs, verdicts):
        print(f"{run.id}: {getattr(verdict, key)}. {verdict.comment}")
    print(f"{key}: {sum(getattr(v, key) for v in verdicts)} of {len(verdicts)} pass")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("example", type=pathlib.Path)
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()

    client = Client()
    staging = next(e for e in client.agents.retrieve(AGENT).environments if e.environment == "STAGING")
    project_id = str(staging.tracer_session_id)
    runs = latest_runs(client, project_id, args.limit)
    if args.example.suffix == ".md":
        try_judge(args.example, runs)
    else:
        try_trajectory_evaluator(args.example, client, project_id, runs)


if __name__ == "__main__":
    main()
