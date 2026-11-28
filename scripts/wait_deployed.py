"""Wait until the newest revision of an environment's deployment serves: python scripts/wait_deployed.py staging

`langgraph deploy` stops waiting after a few minutes and still exits with 0. deploy.sh calls this
script after it, so that a step that follows a deploy finds a server that answers.
"""
import sys
import time

from langsmith import Client

from traffic import AGENT

MINUTES = 20


REPLACES_A_DELETED_ONE = """\
Its server log says "gRPC server not ready". This is what happens when the deployment replaces a deleted
deployment of the same agent and environment: LangSmith keeps the deleted one's database, and the new
server cannot open it. Another deploy does not help. Set the series up in a new workspace, or ask
LangChain to drop the database that was left over."""


def bound_deployment(client: Client, environment: str) -> str:
    """The deployment that is bound to this environment of the agent."""
    agent = client.agents.retrieve(AGENT, extra_query={"include": "runtime_bindings"})
    bound = next(e for e in agent.environments if e.environment == environment.upper())
    return bound.runtime_bindings[0].source_id


def state(client: Client, environment: str) -> tuple[str, str | None, str]:
    """The status of the newest revision, the deployment's URL once a revision serves, and the path of the revision."""
    deployment = bound_deployment(client, environment)
    newest = client.request_with_retries("GET", f"/v2/deployments/{deployment}/revisions").json()["resources"][0]
    url = client.request_with_retries("GET", f"/v2/deployments/{deployment}").json()["url"]
    return newest["status"], url, f"/v2/deployments/{deployment}/revisions/{newest['id']}"


def server_never_started(client: Client, revision: str) -> bool:
    """Does the revision's server log show the failure of a deployment that replaced a deleted one?"""
    try:
        logs = client.request_with_retries("GET", f"{revision}/logs", params={"type": "deploy"}).json()["logs"]
    except Exception:   # The log is only for the hint.
        return False
    return any("gRPC server not ready" in line["message"] for line in logs)


def main(environment: str) -> None:
    client, status, revision = Client(), "unknown", ""
    for _ in range(MINUTES * 4):
        status, url, revision = state(client, environment)
        if status == "DEPLOYED" and url:
            print(f"{environment}: the new revision serves at {url}")
            return
        if "FAIL" in status or server_never_started(client, revision):
            break
        time.sleep(15)
    if server_never_started(client, revision):
        raise SystemExit(f"{environment}: the new revision is {status}, and it does not serve.\n{REPLACES_A_DELETED_ONE}")
    raise SystemExit(f"{environment}: the new revision is {status}, and it does not serve. "
                     f"Run scripts/deploy.sh {environment} again.")


if __name__ == "__main__":
    main(sys.argv[1])
