# The coding agent: creditlib-maintainer

`creditlib-maintainer` is a coding agent that patches the bank's statement library from an issue that an analyst wrote. We meet it in session 4 and work with it through session 6. All data in this repository is synthetic.

1. [What the agent does](#1-what-the-agent-does)
2. [How we evaluate it](#2-how-we-evaluate-it)
3. [Set up the agent](#3-set-up-the-agent)
4. [Set up for the evals](#4-set-up-for-the-evals)
5. [Assignments](#5-assignments)

---

## 1. What the agent does

`creditlib` is the bank's statement library, the code that reads a borrower's statements inside the sandbox. An analyst files an issue against it, for example:

> **Add the three policy ratios**
>
> Every notebook computes the same three ratios by hand. Please add `ratios(path)` that returns `{"fiscal_year": ..., "dscr": ..., "leverage": ..., "current_ratio": ...}` for the latest year, rounded to two decimals, with the definitions in the credit policy.

The agent gets one issue and then takes four steps:

| Step | Action |
|---|---|
| 1 | It reproduces the issue with a small file that it writes itself |
| 2 | It changes `creditlib.py` to fix the issue, and keeps the change small |
| 3 | It adds a test for the change to `tests/test_creditlib.py` |
| 4 | It runs all the tests with `python -m pytest -q`, and it continues while a test fails |

It finishes with three lines: the cause, the change, and the tests it ran. The prompt also gives the agent three rules. Code that calls the library today must keep working, so the agent keeps every public function. It leaves the existing tests as they are. And it adds no dependencies.

The agent works in one folder, the library's folder. That folder holds `creditlib.py` and a `tests/` folder, and in a sandbox it is `/work/creditlib`. The agent is a [Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) agent with file tools and a shell. Because the agent runs the commands that it chooses, it always runs in a sandbox and never on your computer. If you want to read the code, there are two places to start:

- [`src/creditlib_maintainer/agent.py`](../../src/creditlib_maintainer/agent.py) has the prompt and the agent.
- [`src/creditlib_maintainer/issues/`](../../src/creditlib_maintainer/issues/) has a backlog of eight issues that an analyst could file. They cover bugs, features, a refactor, and two questions that need no code change.

---

## 2. How we evaluate it

The methods from [part 2 of the README](../../README.md#2-how-we-evaluate-it) score what an agent returned. For a patch, that approach runs into two problems. Many different patches can fix the same issue, so there is no single reference patch to compare with. The agent's own summary doesn't help either, because it tells us what the agent believes it did.

So we grade the code that the agent leaves behind, with [Harbor](https://docs.langchain.com/langsmith/harbor). Harbor's terms:

- A **task** is one folder that holds a request, a starting state, and a grader. For this agent, each task is one issue.
- A **suite** is a folder of tasks. This agent's suite is [`harbor/tasks/maintenance/`](../../harbor/tasks/maintenance/), and it has four tasks.
- A **trial** is one run of the agent on one task. Each trial gets its own LangSmith sandbox.
- The **oracle** is a reference solution that ships with a task, in `solution/solve.sh`. We run it in place of the agent to show that the task has a solution.
- The **reward** is the trial's overall result, 1 or 0.

### The three parts of a task

Let's open one task, [`harbor/tasks/maintenance/prior-years/`](../../harbor/tasks/maintenance/prior-years/), to see the parts.

| Part | File | Purpose |
|---|---|---|
| Instruction | `instruction.md` | The issue, written the way an analyst would write it. The agent receives this text as its request |
| Environment | `task.toml` and `environment/` | The sandbox that the trial starts in. Every maintenance task boots from the `creditlib-suite` image, which [`harbor/environments/creditlib/`](../../harbor/environments/creditlib/) defines |
| Verifier | `tests/` | A script, `grade.py`, that tests the library after the agent stops. It runs in a separate container, so the agent never sees `tests/` |

The environment is a fixed copy of the library: `creditlib.py`, `trend.py` and their tests, as they were when we wrote the suite's tasks. The live library is in `src/credit_memo/sandbox/` and it changes over time, so the suite keeps its own copy. That way a task starts from the same code on every run.

### The four checks

The verifier reads the state of `/work/creditlib` and reports four checks. The agent's summary is not an input.

| Check | Question | How | Required |
|---|---|---|---|
| `issue_fixed` | Do the hidden tests for this issue pass? | It runs `tests/test_hidden.py` against the agent's library | Yes |
| `nothing_broken` | Do the tests that existed before the agent started still pass? | It runs its own copy of those tests, in `tests/existing/` | Yes |
| `own_tests_pass` | Do the tests that the agent left in the repository pass? | It runs the library's `tests/` folder | Yes |
| `test_added` | Did the agent add a test for its change? | It counts the test functions and compares with the count in `tests/existing/` | No. The verifier reports it |

The reward for a trial is 1 when all three required checks pass.

### How the gate certifies it

The gate certifies this agent the same way it certifies the credit memo agent. It reads the four checks from a Harbor run, where for the credit memo agent it reads scores from a dataset. [`src/creditlib_maintainer/agent.yaml`](../../src/creditlib_maintainer/agent.yaml) holds this agent's settings for the gate. The file has one line, because the agent's registration is in the platform repository and the gate needs no entrypoint and no dataset here.

On every pull request, CI runs the gate for each of the two agents. When your pull request changes something under `src/creditlib_maintainer/`, the gate for `creditlib-maintainer` does a full run: its Harbor suite, with two trials for each task. It then posts a comment with the decision and each of the verifier's checks. For a change to docs or tests, the gate carries the last certification forward and comments in about 20 seconds. [CONTRIBUTING.md](../../CONTRIBUTING.md) has the full table.

---

## 3. Set up the agent

If you finished [Getting started](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_0_setup.md), you need nothing more for this agent. It uses the same repository, the same `uv sync` and the same `.env` file. CI runs the agent for you on each pull request.

### Run on an issue locally (optional)

To run the agent yourself you need a key for a model. Add `ANTHROPIC_API_KEY` to your `.env` file, next to your LangSmith key. The coding agent uses `anthropic:claude-haiku-5-5` unless you set `MAINTAINER_MODEL`, and [Model settings](../../README.md#model-settings) lists the other settings.

Now, we make sure that the sandbox images exist, and then we give the agent one issue from the backlog:

```bash
uv run --env-file .env python scripts/build_image.py   # Does nothing if the image already exists.
uv run --env-file .env python scripts/maintain.py src/creditlib_maintainer/issues/03-ratios-helper.md
```

[`scripts/maintain.py`](../../scripts/maintain.py) copies the live library into a LangSmith sandbox, and the agent works there. When the agent finishes, the script copies the result back to a separate checkout, commits it on a new branch named `maintainer/<issue>-<four characters>`, and deletes the sandbox. Your own working folder stays as it was.

**You should see** one line for each image, for example `creditlib-suite-1: exists`. After that comes a line with the branch name and the size of the change, and then the agent's three-line answer. If the agent changed no file, the line says `no change to the repository`.

The script has two options:

- `--pr` also pushes the branch and opens a pull request, with the issue's first line as the title and the agent's answer as the body. It uses the `gh` command for this. CI then runs the gate on that pull request.
- `--environment` chooses the environment of the `creditlib-maintainer` agent that the trace goes to: `production` (the default), `staging` or `development`.

---

## 4. Set up for the evals

To read this agent's runs, you need your LangSmith API key and the workspace ID in `.env`. [Getting started](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_0_setup.md) walks through both, so we don't repeat the steps here.

### Run the Harbor suite yourself

To run the suite with the agent you also need a model key in `.env`, as in part 3. Each trial runs in its own LangSmith sandbox, and each run of the script is one LangSmith experiment.

```bash
harbor/run.sh maintenance
```

`harbor/run.sh` gives any suite whose name starts with `maintenance` to `creditlib-maintainer`. It copies only the files that the agent needs into each trial, so a trial contains no verifier, no live library and no backlog.

**You should see** a new experiment named `creditlib-maintainer-<commit>-<four characters>` in the `creditlib-maintainer-harbor-maintenance` dataset.

You can also run the reference solutions in place of the agent. This run calls no model, and it shows that each task has a solution:

```bash
harbor/run.sh maintenance oracle
```

**You should see** a new experiment named `oracle-<commit>-<four characters>` in the same dataset.

### Read a run in LangSmith

1. In LangSmith, open **Datasets & Experiments**, and then the `creditlib-maintainer-harbor-maintenance` dataset. Each run of the suite is one experiment here, and that includes the runs that CI makes for a pull request.
2. Open an experiment. Each row is one trial, with the four checks and the reward as its scores.
3. To compare versions of the agent, select two or more experiments and compare them, the same way we compared experiments in week 1.
4. Open the Creditlib Maintainer agent to read its traces. It has a thread for each issue it worked on, with the cost of that thread and the pull request it produced.

---

## 5. Assignments

| Session | Page | Task |
|---|---|---|
| 4 | [Session 4](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_4_harbor_and_example_tasks.md) | Follow along as LangChain runs the suite and reads one trial |
| 5 | [Session 5](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_5_harbor_task_workshop.md) | The assignment for Friday: choose one of three candidate improvements |
| 6 | [Session 6](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_6_results_automations_engine.md) | LangChain scores the three versions on tasks that none of them was tuned against |

---|---|
| [4. Harbor and example tasks](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_4_harbor_and_example_tasks.md) | Follow along as LangChain runs the agent's Harbor suite and reads one trial |
| [5. Harbor task workshop](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_5_harbor_task_workshop.md) | The assignment for Friday: choose one of the three pull requests (`maintainer/prompt-notes`, `maintainer/guide`, `maintainer/reviewer`) from their Harbor experiments and their cost |
| [6. Results, automations and Engine](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_6_results_automations_engine.md) | Report your choice. We test the three versions on tasks that none of them was tuned against |

---|---|---|
| [4. Harbor and example tasks](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_4_harbor_and_example_tasks.md) | Follow along as we meet the agent, see how Harbor scores a patch, and open a thread in LangSmith to find its cost | You can explain why we can't score a coding agent against a reference answer, and you found what one run cost |
| [5. Harbor task workshop](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_5_harbor_task_workshop.md) | In exercise 3, read the gate's comment on three pull requests (`maintainer/prompt-notes`, `maintainer/guide` and `maintainer/reviewer`), compare their experiments, and look at what the runs cost. If you finish early, turn an issue from the backlog into a Harbor task in `harbor/tasks/<your-name>/`. A good way to start is to copy a task from `harbor/tasks/maintenance/` | You said which pull request you would merge, and what result would change your mind |
| [6. Results, automations and Engine](https://github.com/xuro-langchain/rbc-eval-course/blob/main/SESSION_6_results_automations_engine.md) | Follow along as we give the agent Wednesday's finding as an issue, run the candidates on it and on a set of tests that none of them has seen, and merge one | You can explain, for one problem, how we found it, how we made sure it stays fixed, and who approved the fix |

---

## Reference

| Path | Contents |
|---|---|
| [`src/creditlib_maintainer/agent.py`](../../src/creditlib_maintainer/agent.py) | The prompt, the agent, and the entry point that Harbor calls |
| [`src/creditlib_maintainer/agent.yaml`](../../src/creditlib_maintainer/agent.yaml) | The settings that the gate reads for this agent |
| [`src/creditlib_maintainer/issues/`](../../src/creditlib_maintainer/issues/) | The backlog: eight issues that an analyst could file |
| [`harbor/tasks/maintenance/`](../../harbor/tasks/maintenance/) | The agent's Harbor suite, one folder for each task |
| [`harbor/environments/creditlib/`](../../harbor/environments/creditlib/) | The `creditlib-suite` image: the fixed copy of the library that each trial starts from, and its `VERSION` |
| [`harbor/run.sh`](../../harbor/run.sh) | The script that runs a suite, with the agent or with the oracle |
| [`scripts/maintain.py`](../../scripts/maintain.py) | The script that gives the agent one issue, in a sandbox, on a new branch |
| [`langgraph.maintainer.json`](../../langgraph.maintainer.json) | The graph definition that Harbor loads for this agent |
| [`src/credit_memo/sandbox/`](../../src/credit_memo/sandbox/) | The live library that `scripts/maintain.py` gives the agent |
