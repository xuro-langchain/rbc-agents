"""Check that you are set up for the evals series: uv run python scripts/check_setup.py

The script reads `.env`, asks LangSmith what your key can see, and says what to fix.
It changes nothing, and it needs no model key.
"""
import asyncio
import datetime as dt
import os
import pathlib
import re
import sys
import warnings

warnings.filterwarnings("ignore")   # A warning from a library is not something for you to fix.

ROOT = pathlib.Path(__file__).resolve().parents[1]
AGENT = "credit-memo"
GUIDE = "SESSION_0_setup.md in the course folder"


def ok(text: str) -> None:
    print(f"  ok     {text}")


def stop(text: str, fix: str) -> None:
    print(f"  FIX    {text}\n         {fix}")
    sys.exit(1)


def load_env() -> None:
    """Read `.env` into the environment. A value in `.env` wins over one that the shell has."""
    path = ROOT / ".env"
    if not path.exists():
        stop("There is no .env file in this folder.", f"Copy .env.example to .env and fill it in ({GUIDE}, step 5).")
    for line in path.read_text().splitlines():
        key, equals, value = line.partition("=")
        value = value.strip().strip('"').strip("'")
        if equals and value and not key.strip().startswith("#"):
            os.environ[key.strip()] = value
    for setting in ("LANGSMITH_API_KEY", "LANGSMITH_WORKSPACE_ID"):
        if not re.search(rf"(?m)^{setting}=\S", path.read_text()):
            stop(f"{setting} is empty in .env.", f"Add it ({GUIDE}, step 5).")
    ok(".env has your LangSmith API key and the workspace ID")
    if not re.search(r"(?m)^YOUR_NAME=\S", path.read_text()):
        stop("YOUR_NAME is empty in .env.", f"Add a line such as YOUR_NAME=priya ({GUIDE}, step 5). The week 1 exercise names your branch with it.")
    ok(f".env has your name: {os.environ['YOUR_NAME']}")


def latest_run(client, project_id):
    """The newest root run of a project, read in full. None if the project is empty."""
    async def newest():
        week = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)   # Without a start time, the query covers one day.
        async for run in client.runs.query(project_ids=[project_id], is_root=True, min_start_time=week, page_size=1,
                                           selects=["ID", "INPUTS", "OUTPUTS"]):
            return run
        return None

    return asyncio.run(newest())


def main() -> None:
    print("Checking your setup for the evals series\n")
    load_env()

    from langsmith import Client   # Imported here, so that a missing .env gets a clear message first.
    client = Client()
    try:
        agent = client.agents.retrieve(AGENT)
    except Exception as error:
        stop(f"Your key can't see the `{AGENT}` agent ({type(error).__name__}).",
             "Check LANGSMITH_WORKSPACE_ID, and check that you accepted the invitation to the workspace. "
             "If both are right, ask LangChain if you have a role yet.")
    projects = {e.environment: str(e.tracer_session_id) for e in agent.environments}
    ok(f"Your key reaches the workspace and sees the `{AGENT}` agent")

    try:
        staging = latest_run(client, projects["STAGING"])
    except Exception as error:
        stop(f"You can't read the agent's Staging environment ({type(error).__name__}).",
             "Ask LangChain to check your role. A participant needs the Evaluator role.")
    if staging is None:
        print("  note   Staging has no traces yet. Ask LangChain to send some traffic.")
    elif staging.inputs or staging.outputs:
        ok("You can read a Staging trace in full")
    else:
        stop("You can see Staging runs, and their content is hidden.",
             "Ask LangChain to check your role. A participant needs the Evaluator role.")

    try:
        production = latest_run(client, projects["PRODUCTION"])
    except Exception:
        production = "refused"
    if production == "refused":
        ok("Production traces are closed to you. This is correct for a Compliance Reviewer when the review sample is empty")
    elif production is None:
        print("  note   Production has no traces yet.")
    elif production.inputs or production.outputs:
        ok("You can read a Production trace. This is correct for a Compliance Reviewer, who reads the review sample, and for an owner")
    else:
        ok("In Production you see runs and scores, and the content is hidden. This is correct for an Evaluator")

    platform = ROOT.parent / "pantheon-platform"
    if not platform.exists():
        print(f"  note   The platform repository is not next to this one. Clone it as {platform.name} ({GUIDE}, step 3).")
    elif not (platform / ".env").exists():
        print(f"  note   The platform repository has no .env. Copy this one there: cp .env ../{platform.name}/.env")
    else:
        ok("The platform repository is next to this one, with its .env")

    print("\nYou are ready for the first session.")


if __name__ == "__main__":
    main()
