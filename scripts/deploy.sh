#!/bin/bash
# Deploy this build to one environment of the agent. LangSmith builds it, so you do not need Docker.
#
#   scripts/deploy.sh staging
#   scripts/deploy.sh production
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; [ -f .env ] && . ./.env; set +a

environment=$1
agent=$(sed -n 's/^agent: *\([a-z0-9-]*\).*/\1/p' agent.yaml)

# The server reads its settings from .env.server (refer to langgraph.json).
# This file contains the model settings and the source revision when Git can resolve HEAD.
# A model setting that you did not set is not written, so the server uses the default in src/credit_memo/model.py.
umask 077
: > .env.server
for setting in MODEL MAINTAINER_MODEL JUDGE_MODEL MODEL_REASONING_EFFORT ANTHROPIC_API_KEY ANTHROPIC_BASE_URL OPENAI_API_KEY OPENAI_BASE_URL; do
  [ -z "${!setting:-}" ] || echo "$setting=${!setting}" >> .env.server
done
if revision=$(git rev-parse HEAD 2>/dev/null) && [[ $revision =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ ]]; then
  printf 'LANGSMITH_REVISION_ID=%s\n' "$revision" >> .env.server
fi
grep -q "_API_KEY=" .env.server || { echo "Set the API key of the model provider in .env. Refer to README.md." >&2; exit 1; }

# The CLI reads the workspace of an organization-scoped key from LANGSMITH_TENANT_ID.
export LANGSMITH_TENANT_ID=${LANGSMITH_TENANT_ID:-${LANGSMITH_WORKSPACE_ID:-}}
unset LANGSMITH_AGENT_ID LANGSMITH_AGENT_ENVIRONMENT   # The flags below give the destination.

uvx --from "langgraph-cli>=0.4.32" langgraph deploy \
  --agent-id "$agent" --agent-environment "$environment" --remote --no-input

# The CLI stops waiting after a few minutes and still exits with 0. Wait until the new revision serves.
uv run -q python scripts/wait_deployed.py "$environment"
