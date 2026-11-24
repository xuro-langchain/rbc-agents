# Credit memo agent

> Drafts commercial credit memos for credit committee. All data in this repository is synthetic.

A relationship manager asks for a memo on a borrower. The agent reads the borrower file, computes the policy ratios by running Python in a sandbox, checks the Commercial Credit Policy, and returns a structured memo with a recommendation.

## How it works

```
"Draft the credit memo for Borealis Freight (B003)"
        │
  get_borrower   ──►  the borrower file, with its statements staged in the workspace
  execute        ──►  Python in the workspace: DSCR, leverage, current ratio
  search_policy  ──►  limits and exception rules
        │
        ▼
  CreditMemo  ──►  returned to the caller and filed as output/memo.json
```

The agent has one prompt, two tools and one output schema. The prompt and the schema are in [`src/credit_memo/agent.py`](src/credit_memo/agent.py), which is the place to start reading. The tools are in [`src/credit_memo/tools.py`](src/credit_memo/tools.py).

A few things to know before you read the code:

- **Workspace**: where the agent runs code and keeps files. In production, each conversation gets its own [LangSmith sandbox](https://docs.langchain.com/langsmith/sandboxes).
- **Image**: the `credit-analytics` image every sandbox boots from. It has Python, pandas and the bank's `creditlib`. The image is defined in [`src/credit_memo/sandbox/`](src/credit_memo/sandbox/).
- **Statements**: core banking exports them as `.csv`. Clients send them through the upload portal, which makes an `.xlsx` workbook from its template. A borrower's record says which template the workbook uses.
- **Environments**: in LangSmith, `credit-memo` is one agent with four [environments](https://docs.langchain.com/langsmith/agent-environments). Deployments report into Staging and Production, and your own runs report into Local.

## Repository layout

| Path | What it holds |
|---|---|
| `src/credit_memo/agent.py` | The memo schema, the prompt and the agent. |
| `src/credit_memo/tools.py` | The two tools: `get_borrower` and `search_policy`. |
| `src/credit_memo/workspace.py` | The workspace: one sandbox per conversation. |
| `src/credit_memo/records.py` | Borrower files, statements and the policy, read from `data/`. |
| `src/credit_memo/sandbox/` | The image: `Dockerfile`, `creditlib.py`, its tests and `VERSION`. |
| `src/creditlib_maintainer/` | A second agent: the coding agent that maintains `creditlib`. |
| `data/` | Borrowers, statements and the credit policy. |
| `evals/` | Reference memos, the certification dataset and this team's evaluators. |
| `harbor/` | Harbor tasks, where a verifier grades what an agent leaves behind: the memo it files, or the library it patched. |
| `scripts/` | `ask.py`, `build_image.py`, `deploy.sh`, `traffic.py` and `maintain.py`. |
| `agent.yaml` | The settings the certification gate reads. |

## Set up

You don't need Docker. LangSmith builds the image and the deployments, and runs the Harbor trials.

1. Copy `.env.example` to `.env`, then add your LangSmith API key, your workspace ID and your Anthropic API key. To use the LLM Gateway or a different model, refer to [Model settings](#model-settings). The commands below pass this file to `uv` with `--env-file .env`.
2. Install the dependencies:

   ```bash
   uv sync
   ```

3. Run the tests:

   ```bash
   uv run pytest -q
   ```

4. Build the sandbox images. This is a no-op for an image that already exists:

   ```bash
   uv run --env-file .env python scripts/build_image.py
   ```

5. Draft a memo:

   ```bash
   uv run --env-file .env python scripts/ask.py B001
   ```

   The trace appears under the `credit-memo` agent, in the Local environment.

## Model settings

The two agents get their model from [`src/credit_memo/model.py`](src/credit_memo/model.py). That file reads these settings from the environment and holds the defaults. `scripts/deploy.sh` and `harbor/run.sh` give the same settings to the deployments and to the Harbor trials.

| Setting | What it is | If you don't set it |
|---|---|---|
| `ANTHROPIC_API_KEY` | The key for the model. | The agent can't start. |
| `ANTHROPIC_BASE_URL` | Where the requests go. For the LangSmith LLM Gateway, it is `https://gateway.smith.langchain.com/anthropic/`, and the key is a gateway key. | The requests go to Anthropic. |
| `MODEL` | The credit memo agent's model, as `provider:model`. | `anthropic:claude-sonnet-5-5` |
| `MAINTAINER_MODEL` | The coding agent's model, of the same provider. A small model is sufficient for a small patch, and it costs less. | `anthropic:claude-haiku-5-5` |
| `JUDGE_MODEL` | A model of the same provider for LLM judges. For example, `claude-haiku-5-5`. | The judges use the credit memo agent's model. |

The Anthropic models are `claude-sonnet-5-5`, `claude-opus-5-5` and `claude-haiku-5-5`.

For a model from OpenAI, set `MODEL=openai:<model>` and `OPENAI_API_KEY`. `OPENAI_BASE_URL` and `MODEL_REASONING_EFFORT` (the default is `low`) are optional.

In CI, the key is the GitHub Actions secret with the same name, and each other setting is a GitHub Actions variable with the same name.

## Certification

This agent is registered with the certification platform as `credit-memo`, risk tier 1. Every pull request runs the platform's gate, which is called from [`.github/workflows/certify.yml`](.github/workflows/certify.yml):

1. The agent drafts a memo for each example in the `credit-memo-certification` dataset.
2. The platform's evaluators and this team's evaluators in [`evals/evaluators.py`](evals/evaluators.py) score each memo.
3. The platform's policy decides. A blocked gate blocks the merge.

When the gate reports a new certification for `main`, `main` deploys to Staging. This includes a change that was certified on its pull request. A change that cannot affect how the agent behaves deploys nothing.

A certified build goes to Production only after a person approves it, because `credit-memo` is a tier 1 agent:

1. The gate marks the certified build as awaiting approval.
2. An approver opens the platform's agent registry app in LangSmith, reads the certification evidence, and selects **Approve for Production**. LangSmith records the approval on the build's experiment.
3. [`.github/workflows/release.yml`](.github/workflows/release.yml) asks the platform every 10 minutes if a build is approved. It then deploys the commit that the gate certified, and the platform marks the build as deployed.

The registry app cannot call GitHub, so the deploy starts up to 10 minutes after the approval. GitHub can start a scheduled run late. To start the deploy at once, run the `release` workflow by hand. If a newer build is certified before an older one is deployed, only the newer build can be deployed.

The gate only does a full run when a change could affect how the agent behaves. For anything else, such as an edit to this file, it carries the last certification forward in a few seconds.

## The coding agent that maintains creditlib

`creditlib` is the statement library in the image. A second agent, `creditlib-maintainer`, takes an issue from an analyst and patches the library. It's a [Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) agent with file tools and a shell, defined in [`src/creditlib_maintainer/agent.py`](src/creditlib_maintainer/agent.py), and registered in LangSmith as a [coding agent](https://docs.langchain.com/langsmith/coding-agents).

It works on `creditlib.py`, on a second module that reads the same statement files (`trend.py`, the analysts' trend tables), and on the tests for both.

You can't grade a patch from the agent's answer. Many patches are correct, and a summary that says "fixed, tests pass" can describe one that isn't. So the `maintenance` Harbor suite grades the outcome. Each task is one issue. Each trial boots a pinned snapshot of the library ([`harbor/environments/creditlib/`](harbor/environments/creditlib/)), lets the agent work, then runs tests the agent never saw against the repository it left behind:

| Check | What it means |
|---|---|
| `issue_fixed` | The hidden tests for this issue pass. |
| `nothing_broken` | The tests that existed before the agent started still pass. |
| `own_tests_pass` | The tests the agent left in the repository pass. |
| `test_added` | The agent added a test for its change. This one is reported, not required. |

A trial gets the reward only if the first three hold.

The platform certifies this agent on that suite. The gate runs on every pull request. It runs the suite when a change could affect the agent, and carries the last certification forward for anything else. It reads the checks from the LangSmith experiment that Harbor records. [`src/creditlib_maintainer/agent.yaml`](src/creditlib_maintainer/agent.yaml) is the file the gate reads.

## Common tasks

| To | Run |
|---|---|
| Publish the reference memos as the dataset version named in `agent.yaml` | `uv run --env-file .env python evals/dataset.py` |
| Run the gate locally | `uv run --env-file .env python <platform repo>/gate/certify.py --agent-repo .` |
| Check that the Harbor tasks are solvable | `harbor/run.sh starter oracle` |
| Run the agent on the Harbor tasks | `harbor/run.sh starter` |
| Grade the coding agent on its Harbor tasks | `harbor/run.sh maintenance` |
| Give the coding agent an issue from its backlog, in a sandbox, on a new branch | `uv run --env-file .env python scripts/maintain.py src/creditlib_maintainer/issues/<issue>.md --pr` |
| Scaffold a Harbor task for a borrower | `uv run python harbor/new_task.py <suite> <borrower id>` |
| Deploy to an environment | `scripts/deploy.sh staging` |
| Send traffic to an environment | `uv run --env-file .env python scripts/traffic.py staging --n 20` |

To contribute, see [CONTRIBUTING.md](CONTRIBUTING.md).

The platform certifies each change to this repository.
