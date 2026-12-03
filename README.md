# RBC agents

Two demo agents for the evals series. All data is synthetic.

| Agent | What it does | Where |
|---|---|---|
| Credit memo agent | Drafts commercial credit memos for the credit committee | [`src/credit_memo/`](src/credit_memo/), and this page |
| Coding agent, `creditlib-maintainer` | Patches the bank's statement library from an analyst's issue | [`src/creditlib_maintainer/`](src/creditlib_maintainer/), with [its own README](src/creditlib_maintainer/README.md) |

This repository is one of three for the series. The [course repository](https://github.com/xuro-langchain/rbc-eval-course) has the outline and a page for each session, and this repository is cloned into it. The course starts with [Session 0 · Setup](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_0_setup.md), about 20 minutes.

The rest of this page is about the credit memo agent:

1. [What the agent does](#1-what-the-agent-does)
2. [How we evaluate it](#2-how-we-evaluate-it)
3. [Set up the agent](#3-set-up-the-agent)
4. [Set up for the evals](#4-set-up-for-the-evals)
5. [Exercises](#5-exercises)

Then: [the coding agent](#coding-agent-creditlib-maintainer) and a [reference](#reference).

---

## 1. What the agent does

A relationship manager at the bank asks for a credit memo on a borrower, for example:

> Draft the credit memo for Borealis Freight (B003): $4.5M renewal, 5-year term, for equipment.

The agent then takes four steps:

| Step | Action | Tool |
|---|---|---|
| 1 | It gets the borrower's file, and the borrower's financial statements are placed in a workspace | `get_borrower` |
| 2 | It writes and runs Python in that workspace to compute three ratios from the statements: debt service coverage (DSCR), leverage, and the current ratio | `execute` |
| 3 | It applies the limits, exception rules and rating bands from the full credit policy in its system prompt | |
| 4 | It returns a memo with the ratios, any policy exceptions, a recommendation and a rationale | |

The memo is structured data, so each field can be checked. The agent also files it as `output/memo.json`.

The agent is one prompt, two tools of its own (`get_borrower` and `search_policy`), a sandbox to run code in, and one output schema. The code is in two files:

- [`src/credit_memo/agent.py`](src/credit_memo/agent.py) has the prompt and the memo's schema.
- [`src/credit_memo/tools.py`](src/credit_memo/tools.py) has the two tools.

Terms in the code:

- The **workspace** is where the agent runs code and keeps files. In production, each conversation gets its own [LangSmith sandbox](https://docs.langchain.com/langsmith/sandboxes).
- The **image** is what each sandbox starts from. It has Python, pandas and the bank's statement library, `creditlib`. We define it in [`src/credit_memo/sandbox/`](src/credit_memo/sandbox/).
- **Statements** are a borrower's financial statements. Core banking exports them as `.csv` files. Clients can also upload them through a portal, which produces an `.xlsx` workbook.
- **Environments** are the places the agent runs. In LangSmith, `credit-memo` is one agent with four [environments](https://docs.langchain.com/langsmith/agent-environments). The deployed agent reports into Staging and Production, and your own runs report into Local.

---

## 2. How we evaluate it

Two terms from this series appear throughout. A **gate** runs an experiment on every proposed change and decides if the change is allowed to merge. When the gate passes a version of the agent, we say that version is **certified**.

### Evaluations

| Evaluation | Question | Location | Session |
|---|---|---|---|
| Checks against a reference | Does the memo match a memo that a person wrote for the same borrower? | [`evals/evaluators.py`](evals/evaluators.py), with the reference memos in [`evals/reference_memos.json`](evals/reference_memos.json) | 1 |
| Checks with a fixed rule | Does every memo follow a rule that applies to all agents, such as "no personal identifiers"? | The [platform repository](https://github.com/xuro-langchain/rbc-pantheon-platform), under `evaluators/standard/` | 1 |
| Code evaluators with no reference | Is the memo consistent with itself and with the policy? This works on production traffic, where there is no reference memo | Written in the week 1 exercise | Week 1 exercise |
| LLM judges | Is there a problem in the wording that code can't find? | Written in the week 1 exercise | Week 1 exercise |
| Trajectory evaluators | How did the agent get to its answer? These read the tool calls and what the tools returned | Written in the week 1 exercise | Week 1 exercise |
| Harbor tasks | Did the agent leave the right files behind? A hidden script grades the result after the agent stops | [`harbor/tasks/`](harbor/tasks/) | 4 and 5 |

The week 1 exercise also covers review by a person, with annotation queues.

### Release path

How a change to the agent reaches production:

1. You open a pull request.
2. The gate runs the agent on every request in the `credit-memo-certification` dataset.
3. The evaluators score each memo. Some come from this repository and some come from the platform.
4. The platform's policy decides. If a required check fails, the gate blocks the pull request and its comment says which check failed.
5. After a certified change merges, it deploys to Staging.
6. A person with the Release Approver role approves it in the agent registry app, and then it deploys to Production. This step exists because the agent is risk tier 1, the strictest tier.

The gate runs the agent only when a change could affect how the agent behaves. For a change to docs or tests, it reuses the last result and finishes in a few seconds. The gate posts its result as a comment on your pull request, with a link to the experiment in LangSmith.

The platform owns the gate and the policy, and this repository calls the gate from one line in [`.github/workflows/certify.yml`](.github/workflows/certify.yml). [`agent.yaml`](agent.yaml) holds the settings that the gate reads.

---

## 3. Set up the agent

You need [`git`](https://git-scm.com/downloads) and [`uv`](https://docs.astral.sh/uv/getting-started/installation/). You don't need Docker.

```bash
git clone https://github.com/xuro-langchain/rbc-agents.git rbc-agents
cd rbc-agents
uv sync
uv run pytest -q
```

**You should see** a last line like `18 passed`. The tests don't call a model, so they need no key.

The series needs nothing more from this part. The agent already runs in the shared workspace, and CI runs it on each pull request.

### Run the agent locally (optional)

To run the agent on your own machine you need a key for a model. Add `ANTHROPIC_API_KEY` to your `.env` file (see part 4 for the file), and then:

```bash
uv run --env-file .env python scripts/build_image.py   # Does nothing if the image already exists.
uv run --env-file .env python scripts/ask.py B001
```

**You should see** a memo printed as JSON. Its trace appears in LangSmith under the `credit-memo` agent, in the Local environment.

[Model settings](#model-settings) lists the other settings, for example to use the LangSmith LLM Gateway or a different model.

---

## 4. Set up for the evals

You need your own LangSmith API key and the ID of the shared workspace. [Session 0](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_0_setup.md) has each step. The short version:

```bash
cp .env.example .env
# Open .env and fill in LANGSMITH_API_KEY and LANGSMITH_WORKSPACE_ID.
cp .env ../pantheon-platform/.env
uv run python scripts/check_setup.py
```

**You should see** a list of `ok` lines that ends with `You are ready for the first session.` If a line starts with `FIX`, it says what to change.

Sessions 3 and 6 and the week 1 exercise use the platform repository. Clone it next to this one:

```bash
cd ..
git clone https://github.com/xuro-langchain/rbc-pantheon-platform.git pantheon-platform
```

---

## 5. Exercises

Each session that LangChain presents has a page with the full instructions, in the [course repository](https://github.com/xuro-langchain/rbc-eval-course), and each week has an exercise page. Both weeks follow the same order: LangChain presents on Monday and goes through the week's exercise, RBC meets the LangSmith product team on Wednesday, and on Friday RBC shows its work and LangChain presents the results.

| Session | Bring | Exercise |
|---|---|---|
| [0. Setup](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_0_setup.md) | | Set up, and run `scripts/check_setup.py` |
| [1. The agent and example evaluators](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_1_agent_and_example_evaluators.md) | A working setup | |
| [Week 1 exercise](https://github.com/xuro-langchain/rbc-eval-course/blob/main/EXERCISE_WEEK_1_evaluators.md) | | Evaluators that you built, a pull request with one of them in the platform repository, and your choice between three candidate improvements |
| [3. Results, enterprise readiness and CI/CD](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_3_results_readiness_cicd.md) | Your choice between three candidate improvements, with scores | |
| [4. Harbor and example tasks](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_4_harbor_and_example_tasks.md) | | |
| [Week 2 exercise](https://github.com/xuro-langchain/rbc-eval-course/blob/main/EXERCISE_WEEK_2_harbor_tasks.md) | | A pull request with your Harbor tasks, and your choice between three candidate improvements for the coding agent |
| [6. Results, automations and Engine](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_6_results_automations_engine.md) | Your choice between three candidate improvements for the coding agent | |

[CONTRIBUTING.md](CONTRIBUTING.md) has guidelines for the shared repositories: branch names, where your files go, and what CI does on your pull request.

---

## Coding agent: creditlib-maintainer

This repository has a second agent. `creditlib-maintainer` is a coding agent that patches `creditlib`, the bank's statement library, from an issue that an analyst writes. We use it in sessions 4 and 6.

Its [README](src/creditlib_maintainer/README.md) has the same five parts as this page, and its session pages are in the same folder.

---

## Reference

### Repository layout

| Path | Contents |
|---|---|
| `src/credit_memo/agent.py` | The memo schema, the prompt and the agent |
| `src/credit_memo/tools.py` | The two tools: `get_borrower` and `search_policy` |
| `src/credit_memo/workspace.py` | The workspace: one sandbox for each conversation |
| `src/credit_memo/records.py` | Borrower files, statements and the policy, read from `data/` |
| `src/credit_memo/sandbox/` | The image: `Dockerfile`, `creditlib.py`, its tests and `VERSION` |
| `src/creditlib_maintainer/` | The coding agent that maintains `creditlib` |
| `data/` | Borrowers, statements and the credit policy |
| `evals/` | Reference memos, the certification dataset and this team's evaluators |
| `harbor/` | Harbor tasks, and the script that runs them |
| `scripts/` | `check_setup.py`, `ask.py`, `build_image.py`, `deploy.sh`, `traffic.py` and `maintain.py` |
| `agent.yaml` | The settings that the gate reads |

### Model settings

Both agents get their model from [`src/credit_memo/model.py`](src/credit_memo/model.py). That file reads these settings from the environment and holds the defaults. `scripts/deploy.sh` and `harbor/run.sh` pass the same settings to the deployments and to the Harbor runs.

| Setting | Purpose | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | The key for the model | You can't run the agent on your machine. Everything else still works |
| `ANTHROPIC_BASE_URL` | Where the requests go. For the LangSmith LLM Gateway, it is `https://gateway.smith.langchain.com/anthropic/`, and the key is a gateway key | The requests go to Anthropic |
| `MODEL` | The credit memo agent's model, as `provider:model` | `anthropic:claude-sonnet-5-5` |
| `MAINTAINER_MODEL` | The coding agent's model, from the same provider. A small model is enough for a small patch, and it costs less | `anthropic:claude-haiku-5-5` |
| `JUDGE_MODEL` | A model from the same provider for LLM judges. For example, `claude-haiku-5-5` | The judges use the credit memo agent's model |

The Anthropic models are `claude-sonnet-5-5`, `claude-opus-5-5` and `claude-haiku-5-5`.

For a model from OpenAI, set `MODEL=openai:<model>` and `OPENAI_API_KEY`. `OPENAI_BASE_URL` and `MODEL_REASONING_EFFORT` (the default is `low`) are optional.

In CI, the key is the GitHub Actions secret with the same name, and each other setting is a GitHub Actions variable with the same name.

### Approval and release

The steps between certification and Production:

1. When the gate certifies a new version on `main`, it marks that version as awaiting approval.
2. An approver opens the platform's agent registry app in LangSmith, reads the certification evidence, and selects **Approve for Production**. LangSmith records the approval on that version's experiment.
3. [`.github/workflows/release.yml`](.github/workflows/release.yml) asks the platform every 10 minutes if a version is approved. When one is, it deploys the commit that the gate certified, and the platform marks it as deployed.

The registry app can't call GitHub, which is why the workflow asks on a schedule. A deploy can start up to 10 minutes after the approval, and GitHub sometimes starts a scheduled run late. To start the deploy at once, run the `release` workflow by hand. If the gate certifies a newer version before an older one deploys, the workflow deploys only the newer one.

### Common commands

| Task | Command |
|---|---|
| Check your setup | `uv run python scripts/check_setup.py` |
| Run the tests | `uv run pytest -q` |
| Create a Harbor task for a borrower | `uv run python harbor/new_task.py <suite> <borrower id>` |
| Run the agent on the Harbor tasks | `harbor/run.sh starter` |
| Check that the Harbor tasks can be solved | `harbor/run.sh starter oracle` |
| Grade the coding agent on its Harbor tasks | `harbor/run.sh maintenance` |
| Run the gate on your machine | `uv run --env-file .env python <platform repo>/gate/certify.py --agent-repo .` |
| Give the coding agent an issue, in a sandbox, on a new branch | `uv run --env-file .env python scripts/maintain.py src/creditlib_maintainer/issues/<issue>.md --pr` |
| Publish the reference memos as the dataset version in `agent.yaml` | `uv run --env-file .env python evals/dataset.py` |
| Deploy to an environment | `scripts/deploy.sh staging` |
| Send requests to an environment | `uv run --env-file .env python scripts/traffic.py staging --n 20` |
