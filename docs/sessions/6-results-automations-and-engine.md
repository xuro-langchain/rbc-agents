# Session 6 · Results, automations and Engine

Week 2, Friday. The facilitator presents, and we review your choices.

## Goals

- Compare your Harbor tasks with the reference tasks, and read their results
- Follow one finding from a failing task to a fix in Production
- Know which parts of this run without a person, and what Engine adds

## Prepare

- Your result from Wednesday: the tasks you wrote and what they showed
- Your choice from Wednesday's assignment: which coding-agent pull request you would merge

## Agenda

### 1. The reference tasks

The facilitator shows the Harbor tasks that the platform team wrote, and we compare them with yours. The tasks join the suite, and a new policy version makes the suite a required check. We read what the gate says about `main` now.

### 2. Your choices

Each group says which coding-agent pull request it would merge. We then run the three versions on a task that was held back, and on a suite that none of them was tuned against.

### 3. The fix

We give the coding agent Wednesday's finding as an issue. Its patch ships as a new version of the sandbox image, the same tasks run again, and we compare the two results side by side in LangSmith. A Release Approver approves the new version.

### 4. Automations

What runs without a person:

- The gate, on every pull request
- The deploy to Staging after a certified merge, and the release to Production after an approval
- The rule that sends a failed production memo to the review queue
- An alert when a required check's production score drops
- A nightly comparison of production scores with the certified scores

### 5. Engine

LangSmith Engine has read the agent's production traces since the series started, with no evaluator and no dataset. We open it and compare what it found with what we found.

## Recap

Each week followed the same path:

1. We found something that the required checks did not cover.
2. We wrote an evaluator or a task for it.
3. The platform made it a required check, and the gate blocked the agent.
4. A fix passed the new check, a person approved it, and it went to Production.

The checks stay in the policy, so the gate tests for each problem on every future change.
