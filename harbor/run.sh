#!/bin/bash
# Run a suite of Harbor tasks. Each trial runs in its own LangSmith sandbox.
# Each run is one LangSmith experiment.
#
#   harbor/run.sh starter            Run the agent that owns the suite.
#   harbor/run.sh starter oracle     Run the reference solutions. This proves that each task has a solution.
#   harbor/run.sh starter agent -k 3 Options after the solver go to Harbor. This one runs each task three times.
#
# A suite whose name starts with maintenance belongs to creditlib-maintainer. Each other suite belongs to credit-memo.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; [ -f .env ] && . ./.env; set +a

suite=$1
solver=${2:-agent}
extra=("${@:3}")
sha=$(git rev-parse --short HEAD 2>/dev/null || echo local)
run=$sha-$(openssl rand -hex 2)   # One experiment for each job. A second job on the same commit gets its own.

# Each trial and each verifier boots from an image that scripts/build_image.py built one time.
# Harbor builds nothing.
case $suite in
  maintenance*) agent=creditlib-maintainer graph=creditlib_maintainer config=langgraph.maintainer.json
               image=creditlib-suite-$(cat harbor/environments/creditlib/VERSION) ;;
  *)           agent=credit-memo graph=credit_memo config=langgraph.json
               image=credit-analytics-$(cat src/credit_memo/sandbox/VERSION) ;;
esac

# Keep the job output outside the repository.
jobs=${HARBOR_JOBS:-${TMPDIR:-/tmp}/$agent-harbor}

common=(-p "harbor/tasks/$suite" --env langsmith --ek "snapshot_name=$image"
        -n "${HARBOR_CONCURRENCY:-6}" -y -o "$jobs"
        --plugin langsmith --pk "dataset_name=$agent-harbor-$suite" ${extra[@]+"${extra[@]}"})

if [ "$solver" = oracle ]; then
  uvx --from "harbor[langsmith]==0.27.0" harbor run "${common[@]}" --pk "experiment_name=oracle-$run" -a oracle
else
  # Harbor copies the project folder into each trial. A trial must not contain the suite's verifiers,
  # the reference memos, or the live library and its backlog, so the project folder holds only the
  # files that the agent needs to run.
  project=$(mktemp -d)
  trap 'rm -rf "$project"' EXIT
  rsync -a --exclude __pycache__ --exclude 'sandbox/*.py' --exclude 'sandbox/tests' --exclude 'creditlib_maintainer/issues' \
    src data langgraph.json langgraph.maintainer.json pyproject.toml uv.lock "$project/"
  # The trial gets each model setting that is set here. For the others, the agent uses the defaults
  # in src/credit_memo/model.py. Harbor records the model's name, so ask that file for it.
  model=$(uv run -q python -c 'from credit_memo.model import model_name; print(model_name())')
  model_settings=()
  for setting in MODEL MAINTAINER_MODEL JUDGE_MODEL MODEL_REASONING_EFFORT ANTHROPIC_API_KEY ANTHROPIC_BASE_URL OPENAI_API_KEY OPENAI_BASE_URL; do
    [ -z "${!setting:-}" ] || model_settings+=(--ae "$setting=${!setting}")
  done
  uvx --from "harbor[langsmith]==0.27.0" harbor run "${common[@]}" --pk "experiment_name=$agent-$run" \
    --agent langgraph --ak "project_path=$project" --ak "graph=$graph" --ak "config=$config" \
    -m "$model" \
    --ae CREDIT_MEMO_WORKDIR=/work --ae CREDITLIB_DIR=/work/creditlib \
    ${model_settings[@]+"${model_settings[@]}"} \
    --ae LANGSMITH_API_KEY="$LANGSMITH_API_KEY" --ae LANGSMITH_WORKSPACE_ID="$LANGSMITH_WORKSPACE_ID" \
    --ae LANGSMITH_TRACING=true
fi
