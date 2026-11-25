# Session 5 · Harbor task workshop

Week 2, Wednesday. RBC brings task ideas, and we work through some of them live: write, run and tune.

## Goals

- Write a Harbor task and run it in CI
- Tune it: check the task before trusting what it says about the agent
- Tell a wrong test from a wrong agent

## Prepare

- Your task ideas from Monday's assignment
- `git pull` in this repository

## Agenda

### 1. Ideas

We go through the borrowers that RBC proposes, and check that the tasks cover borrowers that the starter suite does not. We pick the ones to write.

### 2. Write and run

1. Make a branch and create the tasks:

   ```bash
   git switch -c <your-name>/tasks
   uv run python harbor/new_task.py <your-name> <borrower id>
   ```

   **You should see** a new folder, `harbor/tasks/<your-name>/<borrower id>-memo/`.

2. Fill in `tests/expected.json`. Work out the three ratios from the borrower's statements in `data/statements/`, with the definitions in the [credit policy](data/credit_policy.md), and decide what the recommendation must be.
3. Open a pull request:

   ```bash
   git add harbor/tasks/<your-name>
   git commit -m "Harbor tasks for <borrower ids>"
   git push origin <your-name>/tasks
   ```

   CI runs your tasks in sandboxes and posts a comment with one row for each trial. This takes a few minutes.

### 3. Tune

A task can be wrong in the same way an evaluator can. We check each task before we read its result as a fact about the agent.

1. If the task has a reference solution, run the oracle. It should score 1.0. If it doesn't, the task or its expected values are wrong.
2. For each failed check, open the trial's trace in LangSmith. Work the expected value out again from the statements, and decide if the task or the agent is wrong.
3. If the task was wrong, fix `tests/expected.json`, push, and read the new comment.
4. If every task passes, add a borrower that differs from these in another way, and run again.

### 4. Exercise

Leave your pull request open, with tasks whose results you can explain.

## Assignment for Friday

The assignment is about the coding agent: choose one of three candidate improvements. It is on [the coding agent's page for this session](src/creditlib_maintainer/SESSION_5.md).

## Recap

- A suite tells us about the cases it covers and nothing about the others.
- A task needs tuning too. The oracle and the trace show if a failure is the task's or the agent's.

Next: [Session 6 · Results, automations and Engine](SESSION_6_results_automations_engine.md)
