# Session 2 · Evaluator workshop

Week 1, Wednesday. You build. We work in small groups.

## Goals

- Turn an idea into an evaluator that runs on real Staging traffic
- Tune it: find where it is wrong, and fix it
- Propose it to the platform team

## Prepare

- Your two evaluator ideas from Monday's assignment
- `git pull` in both repositories

Name everything you create `<feedback key>_<your-name>`, for example `policy_applied_priya`.

## Agenda

### 1. Share ideas

Each group presents its ideas. For each one, the room asks two questions: could it pass a bad memo, and could it fail a good one? Each group then picks one or two to build.

### 2. Build and run

Build on **Staging**. As an Evaluator you can read every Staging trace, and in Production you see scores only.

**Code evaluator, no reference**

1. In the platform repository, make a branch and a file:

   ```bash
   cd pantheon-platform
   git switch -c <your-name>/evaluator
   mkdir -p evaluators/proposed/<your-name>
   ```

2. Write your evaluator in `evaluators/proposed/<your-name>/<feedback_key>.py`. It needs one function, `perform_eval(run, example=None)`, that returns `{"<feedback_key>": <score>}`. The memo is in `run["outputs"]["structured_response"]`. Here is the shape:

   ```python
   def perform_eval(run, example=None):
       memo = run["outputs"]["structured_response"]
       passed = ...   # Your check goes here.
       return {"policy_applied_<your-name>": passed}
   ```

3. Try it on real Staging runs. This command reads runs and prints your scores, and it writes nothing to LangSmith:

   ```bash
   uv sync
   uv run --env-file .env python try_evaluator.py evaluators/proposed/<your-name>/<feedback_key>.py \
       --project credit-memo-staging
   ```

**LLM judge**

1. In LangSmith: **Tracing**, then **Credit Memo Agent**, switch to **Staging**.
2. Open the **Online Evaluators** tab and add an LLM-as-a-judge evaluator.
3. Write a prompt that describes a pass and a fail, and map the memo into it. [`concise_rationale.md`](../examples/concise_rationale.md) is a working example.
4. Save it. The judge scores each new Staging run.

Docs: [LLM-as-a-judge evaluators](https://docs.langchain.com/langsmith/online-evaluations-llm-as-judge)

**Trajectory evaluator**

1. Open a Staging thread and choose something to measure in its trajectory.
2. In the **Online Evaluators** tab, add a new code evaluator.
3. Select **Enable advanced features**. Then switch the **Runs** / **Threads** toggle to **Threads**, and under **Evaluator input** choose **Trajectory**.
4. Write an `evaluate(ctx)` function. The messages are in `ctx.trajectory["messages"]`:

   ```python
   def evaluate(ctx):
       messages = ctx.trajectory["messages"]
       value = ...   # Your measurement goes here.
       return {"<feedback_key>_<your-name>": value}
   ```

5. Select **Create**, and then **Test** when the build is done.

Docs: [evaluate threads](https://docs.langchain.com/langsmith/advanced-code-evaluators#evaluate-threads)

**Offline evaluator, with a reference**

1. Write a function like the ones in [`evals/evaluators.py`](../../evals/evaluators.py): it takes `outputs` and `reference_outputs` and returns `True` or `False`.
2. Score an existing experiment with it. [`fiscal_year_matches.py`](../examples/fiscal_year_matches.py) shows how.

### 3. Tune

An evaluator's first version is usually wrong somewhere.

1. Open five runs that your evaluator failed. For each, decide if the memo is wrong or the evaluator is.
2. Open five runs that it passed, and do the same.
3. Change the evaluator and run it again.

For a judge, we do this together with the alignment queue: **Annotation Queues**, then the queue for the fair-lending judge. Give your own verdict on each run, add it to the reference dataset, and compare with the judge's verdicts in the Evaluator Playground.

Docs: [align an evaluator with human feedback](https://docs.langchain.com/langsmith/improve-judge-evaluator-feedback)

### 4. Submit

Open a pull request against the platform repository with your code evaluator:

```bash
git add evaluators/proposed/<your-name>
git commit -m "Propose <feedback_key>"
git push origin <your-name>/evaluator
```

In the description, say what it finds and how many Staging runs fail it.

## Assignment for Friday

Three pull requests in this repository each propose a change to the agent: `fix/prompt-only`, `fix/policy-in-code` and `fix/output-guardrail`. The facilitator opens them after this session.

1. Open each pull request and read the gate's comment. It links to that version's experiment.
2. Score the three experiments with your evaluators. An experiment is a project, so `try_evaluator.py` reads it by name:

   ```bash
   uv run --env-file .env python try_evaluator.py evaluators/proposed/<your-name>/<feedback_key>.py \
       --project "<the experiment's name>"
   ```

   For an offline evaluator, use `evaluate("<the experiment's name>", evaluators=[...])`, as in [`fiscal_year_matches.py`](../examples/fiscal_year_matches.py).
3. Choose the one you would merge. Bring your choice and the scores behind it.

Decide from the scores before you read the code.

## Recap

- An evaluator with no reference can run on production traffic.
- Tuning means reading the runs an evaluator got wrong, in both directions.
- An evaluator reaches production through a reviewed pull request to the platform repository.

Next: [Session 3 · Results, enterprise readiness and CI/CD](3-results-readiness-and-cicd.md)
