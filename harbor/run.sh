#!/bin/bash
# Run a suite of Harbor tasks. Each trial runs in its own LangSmith sandbox.
# Each run is one LangSmith experiment.
#
#   harbor/run.sh starter            Run the agent that owns the suite.
#   harbor/run.sh starter oracle     Run the reference solutions. This proves that each task has a solution.
#   harbor/run.sh starter agent -k 3 Options after the solver go to Harbor. This one runs each task three times.
#
# The maintenance suite belongs to creditlib-maintainer. Each other suite belongs to credit-memo.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; [ -f .env ] && . ./.env; set +a

suite=$1
solver=${2:-agent}
extra=("${@:3}")
sha=$(git rev-parse --short HEAD 2>/dev/null || echo local)
version=$(cat src/credit_memo/sandbox/VERSION)

# Each trial and each verifier boots from an image that scripts/build_image.py built one time.
# Harbor builds nothing.
case $suite in
  maintenance) agent=creditlib-maintainer graph=creditlib_maintainer config=langgraph.maintainer.json
               image=creditlib-suite-$(cat harbor/environments/creditlib/VERSION) ;;
  *)           agent=credit-memo graph=credit_memo config=langgraph.json
               image=credit-analytics-$version ;;
esac

# Keep the job output outside the repository. Harbor copies the repository into each trial.
jobs=${HARBOR_JOBS:-${TMPDIR:-/tmp}/$agent-harbor}

common=(-p "harbor/tasks/$suite" --env langsmith --ek "snapshot_name=$image"
        -n "${HARBOR_CONCURRENCY:-6}" -y -o "$jobs"
        --plugin langsmith --pk "dataset_name=$agent-harbor-$suite" ${extra[@]+"${extra[@]}"})

if [ "$solver" = oracle ]; then
  uvx --from "harbor[langsmith]==0.27.0" harbor run "${common[@]}" --pk "experiment_name=oracle-$sha" -a oracle
else
  uvx --from "harbor[langsmith]==0.27.0" harbor run "${common[@]}" --pk "experiment_name=$agent-$sha" \
    --agent langgraph --ak project_path=. --ak "graph=$graph" --ak "config=$config" \
    -m "openai:${MODEL_ID:-gpt-5.6-terra}" \
    --ae CREDIT_MEMO_WORKDIR=/work --ae CREDITLIB_DIR=/work/creditlib \
    --ae OPENAI_API_KEY="$OPENAI_API_KEY" \
    --ae OPENAI_BASE_URL="${OPENAI_BASE_URL:-https://gateway.smith.langchain.com/openai/v1}" \
    --ae LANGSMITH_API_KEY="$LANGSMITH_API_KEY" --ae LANGSMITH_WORKSPACE_ID="$LANGSMITH_WORKSPACE_ID" \
    --ae LANGSMITH_TRACING=true
fi
