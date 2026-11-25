# Session 5 · Harbor task workshop

Week 2, Wednesday. You build. We work in small groups.

## Goals

- Write a Harbor task and run it in CI
- Tell a wrong test from a wrong agent
- Compare versions of the coding agent from their Harbor experiments

## Prepare

- Your two task ideas from Monday's assignment
- `git pull` in this repository

## Agenda

### 1. Share ideas

Each group presents its borrowers. The room checks that, between them, the tasks cover borrowers that the starter suite does not. Each group picks two.

### 2. Write and run

1. Make a branch and create the tasks:

   ```bash
   git switch -c <your-name>/tasks
   uv run python harbor/new_task.py <your-name> <borrower id>
   ```

   **You should see** a new folder, `harbor/tasks/<your-name>/<borrower id>-memo/`.

2. Fill in `tests/expected.json`. Work out the three ratios from the borrower's statements in `data/statements/`, with the definitions in the [credit policy](../../data/credit_policy.md), and decide what the recommendation must be.
3. Open a pull request:

   ```bash
   git add harbor/tasks/<your-name>
   git commit -m "Harbor tasks for <borrower ids>"
   git push origin <your-name>/tasks
   ```

   CI runs your tasks in sandboxes and posts a comment with one row for each trial. This takes a few minutes.

### 3. Tune

If a check fails, either your expected values are wrong or the agent is. Open the trial's trace in LangSmith and find out which. Fix your expected values if they were wrong, push, and read the new comment.

If all your tasks pass, add a borrower that is different in another way.

## Assignment for Friday

Three pull requests each propose a change to the coding agent: `maintainer/prompt-notes`, `maintainer/guide` and `maintainer/reviewer`.

1. Read the gate's comment on each.
2. In LangSmith, open **Datasets & Experiments**, then `creditlib-maintainer-harbor-maintenance`, and compare the three experiments.
3. Open the Creditlib Maintainer agent and look at what its runs cost.
4. Choose the one you would merge. Bring your choice, and say what result would change your mind.

Decide from the experiments before you read the code.

## Optional

Turn an issue from [`src/creditlib_maintainer/issues/`](../../src/creditlib_maintainer/issues/) into a Harbor task in `harbor/tasks/<your-name>/`, with tests the agent can't see. Start from a copy of a task in `harbor/tasks/maintenance/`.

## Recap

- A suite tells us about the cases it covers and nothing about the others.
- When a trial fails, the trace shows if the test or the agent is wrong.

Next: [Session 6 · Results, automations and Engine](6-results-automations-and-engine.md)
