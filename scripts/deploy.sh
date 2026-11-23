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
# This file contains only the settings for the model. It does not contain your other keys.
umask 077
cat > .env.server <<ENV
OPENAI_API_KEY=${OPENAI_API_KEY}
OPENAI_BASE_URL=${OPENAI_BASE_URL:-https://gateway.smith.langchain.com/openai/v1}
MODEL_ID=${MODEL_ID:-gpt-5.6-terra}
ENV

# The CLI reads the workspace of an organization-scoped key from LANGSMITH_TENANT_ID.
export LANGSMITH_TENANT_ID=${LANGSMITH_TENANT_ID:-${LANGSMITH_WORKSPACE_ID:-}}
unset LANGSMITH_AGENT_ID LANGSMITH_AGENT_ENVIRONMENT   # The flags below give the destination.

uvx --from "langgraph-cli>=0.4.32" langgraph deploy \
  --agent-id "$agent" --agent-environment "$environment" --remote --no-input
