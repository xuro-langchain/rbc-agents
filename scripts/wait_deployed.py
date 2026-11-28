"""Wait until the newest revision of an environment's deployment serves: python scripts/wait_deployed.py staging

`langgraph deploy` stops waiting after a few minutes and still exits with 0. deploy.sh calls this
script after it, so that a step that follows a deploy finds a server that answers.
"""
import sys
import time

from langsmith import Client

from traffic import AGENT

MINUTES = 20


def state(client: Client, environment: str) -> tuple[str, str | None]:
    """The status of the newest revision, and the deployment's URL once a revision serves."""
    agent = client.agents.retrieve(AGENT, extra_query={"include": "runtime_bindings"})
    bound = next(e for e in agent.environments if e.environment == environment.upper())
    deployment = bound.runtime_bindings[0].source_id
    newest = client.request_with_retries("GET", f"/v2/deployments/{deployment}/revisions").json()["resources"][0]
    return newest["status"], client.request_with_retries("GET", f"/v2/deployments/{deployment}").json()["url"]


def main(environment: str) -> None:
    client, status = Client(), "unknown"
    for _ in range(MINUTES * 4):
        status, url = state(client, environment)
        if status == "DEPLOYED" and url:
            print(f"{environment}: the new revision serves at {url}")
            return
        if "FAIL" in status:
            break
        time.sleep(15)
    raise SystemExit(f"{environment}: the new revision is {status}, and it does not serve. "
                     f"Run scripts/deploy.sh {environment} again.")


if __name__ == "__main__":
    main(sys.argv[1])
