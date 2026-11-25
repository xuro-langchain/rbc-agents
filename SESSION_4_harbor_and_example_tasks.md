# Session 4 · Harbor and example tasks

Week 2, Monday. LangChain presents, and RBC follows along.

## Goals

- Know the three parts of a Harbor task
- See one task written and run from start to finish
- Know why a coding agent needs this kind of evaluation
- Leave with the assignment: task ideas for Wednesday

## Prepare

`git pull` in both repositories. `main` changed on Friday.

## Agenda

### 1. Harbor

Week 1's evaluators scored what the agent returned. Harbor scores the files the agent leaves behind. A task has three parts:

- **Instruction**: the request to the agent
- **Environment**: the sandbox it runs in, built from the same image as production
- **Verifier**: a script that grades the files after the agent stops. The agent never sees it

The starter tasks are in [`harbor/tasks/starter/`](harbor/tasks/starter/).

### 2. A worked example

LangChain writes a task for one borrower and runs it:

```bash
uv run python harbor/new_task.py <suite> <borrower id>   # creates the task folder
harbor/run.sh <suite> oracle                             # the reference solution: every task should score 1.0
harbor/run.sh <suite>                                    # the agent
```

We then open the run in LangSmith. It is an experiment, with one row for each trial and one score for each of the verifier's checks.

The last two commands need a model key in `.env`. Without one, CI runs your tasks when you open a pull request.

### 3. The coding agent

The second half of the session is about `creditlib-maintainer`. Its page is [Session 4 · The coding agent](src/creditlib_maintainer/SESSION_4.md).

## Assignment for Wednesday

Bring ideas for Harbor tasks for the credit memo agent. For each, write down:

- **Borrower**: which one, from [`data/borrowers.json`](data/borrowers.json), and why it is different from the borrowers in the starter suite
- **Expected result**: what a correct memo says for that borrower

## Recap

- A Harbor task is an instruction, an environment and a verifier.
- We run the oracle first, to check that the task can be solved.
- Harbor records a run as a LangSmith experiment.
- A coding agent is graded on the code it leaves, with tests it never saw.

Next: [Session 5 · Harbor task workshop](SESSION_5_harbor_task_workshop.md)
