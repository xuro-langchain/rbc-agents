# Session 4 · The coding agent

Week 2, Monday, second half. The first half is [Harbor and example tasks](../../SESSION_4_harbor_and_example_tasks.md).

## Goals

- Know what `creditlib-maintainer` does
- Know why we grade it with Harbor, and what the verifier checks
- Read one trial of its suite

## Agenda

### 1. The agent

`creditlib-maintainer` takes an issue that an analyst wrote and patches the bank's statement library. The [README](README.md#1-what-the-agent-does) has an example issue and the steps the agent takes.

### 2. Its Harbor suite

Many different patches can fix one issue, so there is no reference patch to compare with. Each task in [`harbor/tasks/maintenance/`](../../harbor/tasks/maintenance/) is one issue, and its verifier runs tests that the agent never saw against the code the agent leaves. The [README](README.md#the-four-checks) lists the four checks.

LangChain runs the suite:

```bash
harbor/run.sh maintenance
```

### 3. One trial

We open one trial in LangSmith and read three things: the issue, the agent's last message, and the verifier's four checks.

### 4. The agent in LangSmith

The agent is registered as a Coding agent. Its page lists a thread for each issue it worked on, with the cost of the thread and the pull request it produced.

## Recap

- A coding agent is graded on the code it leaves, with tests it never saw.
- The gate certifies it from the checks of its Harbor suite.

Next: [Session 5](SESSION_5.md)
