# Session 1 · The agent and example evaluators

Week 1, Monday. The facilitator presents. You follow along on your own screen.

## Goals

- Read a trace of the credit memo agent
- Know the four kinds of evaluator we use, with one worked example of each
- Leave with two evaluator ideas to bring on Wednesday

## Prepare

Finish [Getting started](../GETTING_STARTED.md). `scripts/check_setup.py` should end with `You are ready for the first session.`

## Agenda

### 1. The agent

We read one Staging trace from top to bottom: the borrower's file, the Python that computes three ratios in a sandbox, the search of the credit policy, and the memo.

To follow along: **Tracing**, then **Credit Memo Agent**, switch to **Staging**, open a trace.

### 2. The evaluations it has today

The agent has a certification dataset of 16 requests with reference memos. We compare two experiments on it: an early prototype and the current version.

To follow along: **Datasets & Experiments**, then `credit-memo-certification`.

### 3. Four worked examples

The facilitator writes and runs one evaluator of each kind. The finished examples are in [`docs/examples/`](../examples/), and you can run them yourself afterwards.

| Kind | Example | Question | Run it |
|---|---|---|---|
| Code, no reference | [`ratios_in_range.py`](../examples/ratios_in_range.py) | Does the memo state three plausible ratios? | From the platform repository: `uv run --env-file .env python try_evaluator.py ../credit-memo-agent/docs/examples/ratios_in_range.py --project credit-memo-staging` |
| Offline, with a reference | [`fiscal_year_matches.py`](../examples/fiscal_year_matches.py) | Does the memo use the same fiscal year as the reference memo? | The command is at the top of the file. It scores an experiment that already exists |
| LLM judge | [`concise_rationale.md`](../examples/concise_rationale.md) | Is the rationale short enough for a committee? | Created in LangSmith, under **Online Evaluators** |
| Trajectory | [`tool_results.py`](../examples/tool_results.py) | How many tool results did the agent read? | Created in LangSmith, as a code evaluator on threads |

### 4. What is not evaluated yet

We look at what today's required checks cover, and at two scores that nothing requires.

## Assignment for Wednesday

Bring two evaluator ideas for this agent: one that code can check, and one that needs judgement. For each, write down:

- **Name**: a feedback key, such as `ratios_in_range`
- **Question**: what it answers, in one sentence
- **Reads**: the memo, the reference memo, or the trajectory
- **Pass rule**: when a run passes

Read [`data/credit_policy.md`](../../data/credit_policy.md) and ten Staging memos before you choose.

## Recap

- The agent takes four steps: borrower file, ratios in a sandbox, policy search, memo.
- An evaluator can read the memo alone, the memo and a reference, or the trajectory. It can be code or an LLM judge.
- `try_evaluator.py` runs a code evaluator on real Staging runs and writes nothing to LangSmith.

Next: [Session 2 · Evaluator workshop](2-evaluator-workshop.md)
