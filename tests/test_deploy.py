"""Deployment metadata tests use a local repository and no remote services."""
import json
import os
import pathlib
import shutil
import subprocess
from unittest.mock import Mock

import pytest
from langchain_core.runnables import RunnableLambda
from langchain_core.tracers.langchain import LangChainTracer, wait_for_all_tracers
from langsmith import Client
from langsmith.env import get_langchain_env_var_metadata

from credit_memo import agent

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("environment", ["staging", "production"])
@pytest.mark.parametrize("api_key", [None, "not-a-real-key"])
def test_deploy_writes_trace_metadata(tmp_path, monkeypatch, environment, api_key):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    shutil.copy(ROOT / "scripts/deploy.sh", scripts / "deploy.sh")
    shutil.copy(ROOT / "agent.yaml", tmp_path / "agent.yaml")
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=Test", "-c", "user.email=test@example.com",
                    "commit", "--allow-empty", "-m", "Test deployment"], check=True, capture_output=True)
    revision = subprocess.check_output(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], text=True).strip()
    uvx = tmp_path / "uvx"
    uvx.write_text('#!/bin/bash\ntouch "$(dirname "$0")/deployed"\n')
    uvx.chmod(0o755)
    settings = {"PATH": f"{tmp_path}:{os.environ['PATH']}"}
    if api_key:
        settings["ANTHROPIC_API_KEY"] = api_key
    result = subprocess.run(["bash", str(scripts / "deploy.sh"), environment], env=settings,
                            capture_output=True, text=True)
    server_env = dict(line.split("=", 1) for line in (tmp_path / ".env.server").read_text().splitlines())
    assert server_env["LANGSMITH_REVISION_ID"] == revision
    assert server_env["CREDIT_MEMO_ENVIRONMENT"] == environment
    assert (tmp_path / ".env.server").stat().st_mode & 0o777 == 0o600
    if api_key is None:
        assert result.returncode == 1
        assert "Set the API key" in result.stderr
        assert not (tmp_path / "deployed").exists()
        return
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "deployed").exists()
    for name, value in server_env.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("CREDIT_MEMO_WORKDIR", raising=False)
    monkeypatch.setattr(agent, "build_agent", lambda space: RunnableLambda(lambda state: state))
    request = Mock()
    client = Client(api_url="https://example.com", api_key="test", auto_batch_tracing=False)
    monkeypatch.setattr(Client, "request_with_retries", request)
    tracer = LangChainTracer(client=client, project_name="deployment-test")
    get_langchain_env_var_metadata.cache_clear()
    try:
        agent.make_graph({}).invoke({"memo": "ready"}, config={"callbacks": [tracer]})
        wait_for_all_tracers()
        runs = [json.loads(call.kwargs["request_kwargs"]["data"]) for call in request.call_args_list
                if call.args[:2] == ("POST", "https://example.com/runs")]
        assert runs
        assert runs[0]["extra"]["metadata"]["revision_id"] == revision
        assert runs[0]["extra"]["metadata"]["environment"] == environment
    finally:
        get_langchain_env_var_metadata.cache_clear()
        client.close()
