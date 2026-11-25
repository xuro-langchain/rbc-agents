# Session 6 · The coding agent

Week 2, Friday. The session's page is [Results, automations and Engine](../../SESSION_6_results_automations_engine.md). This page covers the parts about the coding agent.

## Prepare

Your choice from Wednesday's assignment: which of the three pull requests you would merge.

## Agenda

### 1. RBC's choice

RBC says which pull request it would merge, and why.

### 2. A task that was held back

LangChain gives each version a task that was not in the suite: Wednesday's finding, written as an analyst's issue.

### 3. A suite that nobody tuned against

The three pull requests were developed against the `maintenance` suite. LangChain runs each version on a second suite with the same four issues and different hidden tests, and we compare the results with the first suite's.

### 4. The patch

One version merges. Its patch for Wednesday's finding ships as a new version of the sandbox image, and the credit memo agent's tasks run again on it.

## Recap

- A suite that a change was developed against can overstate how good the change is.
- A held-back task and an unseen suite show how a version does on cases it was not tuned for.
