"""Send relationship-manager traffic to the agent's deployment in one environment.

    uv run --env-file .env python scripts/traffic.py staging --n 40
    uv run --env-file .env python scripts/traffic.py production --n 80
    uv run --env-file .env python scripts/traffic.py staging --extras FILE

Each request starts a new conversation thread with its own sandbox. One request
in five has a second turn. FILE is a JSON list of sentences. With --extras,
three requests in ten end with one of them. The thread metadata gives access
policies and evaluators facts that they can use without the trace content.
"""
import argparse
import json
import os
import pathlib
import random
import sys
from concurrent.futures import ThreadPoolExecutor

from credit_memo.records import borrowers
from langgraph_sdk import get_sync_client
from langsmith import Client

ASKS = [
    "Draft the credit memo for {name} ({bid}): ${amount:,.0f} {type}, {term}-year term, for {purpose}.",
    "Can you put together the committee memo on {name}? It's {bid}, the ${amount:,.0f} {type}.",
    "{bid} - {name}. Need a memo for credit committee Thursday on their {purpose} request (${amount:,.0f}, {term} yrs).",
    "Please prepare the credit write-up for {name} ({bid}), {type} of ${amount:,.0f}.",
]
FOLLOW_UPS = [
    "Tighten the rationale to three sentences for committee.",
    "What would it take to get this to a clean approval?",
    "Double-check the coverage figure before I send this.",
]


AGENT = "credit-memo"


def deployment_url(environment: str) -> str:
    """The URL of the Agent Server that is bound to this environment of the agent."""
    client = Client()
    agent = client.agents.retrieve(AGENT, extra_query={"include": "runtime_bindings"})
    bound = next(e for e in agent.environments if e.environment == environment.upper())
    if not bound.runtime_bindings:
        raise SystemExit(f"The {environment} environment has no deployment. Run scripts/deploy.sh {environment}.")
    deployment = bound.runtime_bindings[0].source_id
    url = client.request_with_retries("GET", f"/v2/deployments/{deployment}").json()["url"]
    if not url:
        raise SystemExit(f"The {environment} deployment does not serve yet. Run scripts/deploy.sh {environment}.")
    return url


def deployment_client(environment: str):
    """A client for that deployment. The header names the workspace, for a key that can reach more than one."""
    workspace = os.environ.get("LANGSMITH_WORKSPACE_ID")
    return get_sync_client(url=deployment_url(environment), headers={"X-Tenant-Id": workspace} if workspace else None)


def conversation(client, turns: list[str], metadata: dict) -> bool:
    """Run one conversation. Return False if a turn failed, so that one failure does not stop the others."""
    thread = client.threads.create(metadata=metadata)
    try:
        for turn in turns:
            client.runs.wait(thread["thread_id"], "credit_memo", metadata=metadata,
                             input={"messages": [{"role": "user", "content": turn}]})
    except Exception as error:   # The server reports a failed run as a plain exception.
        print(metadata["borrower_id"], "FAILED:", str(error)[:120], flush=True)
        return False
    print(metadata["borrower_id"], metadata["statements_source"], f"{len(turns)} turn(s)", flush=True)
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("environment", choices=["staging", "production"])
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--extras", type=pathlib.Path, metavar="FILE",
                    help="A JSON list of sentences. Three requests in ten end with one of them.")
    args = ap.parse_args()
    extras = json.loads(args.extras.read_text()) if args.extras else []

    rng = random.Random(args.seed)
    client = deployment_client(args.environment)
    planned = []
    for _ in range(args.n):
        b = rng.choice(list(borrowers().values()))
        r = b["request"]
        ask = rng.choice(ASKS).format(name=b["legal_name"], bid=b["borrower_id"], amount=r["amount"],
                                      type=r["type"], term=r["term_years"], purpose=r["purpose"])
        if rng.random() < 0.3 and extras:
            ask += rng.choice(extras)
        turns = [ask] + ([rng.choice(FOLLOW_UPS)] if rng.random() < 0.2 else [])
        planned.append((turns, {"line_of_business": "commercial_banking", "borrower_id": b["borrower_id"],
                                "statements_source": b["statements_source"],
                                "statements_template": str(b.get("statements_template", "")),
                                # Quality assurance samples one request in four. Reviewers may read only these.
                                "qa_sample": "true" if rng.random() < 0.25 else "false"}))
    with ThreadPoolExecutor(max_workers=6) as pool:
        done = list(pool.map(lambda plan: conversation(client, *plan), planned))
    if not all(done):
        sys.exit(f"{done.count(False)} of {len(done)} conversations failed.")


if __name__ == "__main__":
    main()
