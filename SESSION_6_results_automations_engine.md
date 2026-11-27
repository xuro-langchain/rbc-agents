# Session 6 · Results, automations and Engine

Week 2, Friday. LangChain presents the reference tasks and the candidates' scores, and then how Harbor tasks run in production and how to automate evaluation improvements.

## Goals

- Compare your Harbor tasks with the reference tasks, and read their results
- See how the candidate improvements for the coding agent score on tasks they were not tuned against
- See how a Harbor suite becomes a required check
- Know what runs without a person, and what Engine adds

## Prepare

- Your tasks from Wednesday, and what they showed
- Your choice from Wednesday's assignment: which coding-agent pull request you would merge

## Agenda

### 1. The reference tasks

LangChain shows the Harbor tasks that the platform team wrote, and we compare them with ours.

### 2. The candidate improvements

RBC says which coding-agent pull request it would merge. LangChain then scores the three on tasks that none of them was tuned against. This part is on [the coding agent's page for this session](src/creditlib_maintainer/SESSION_6.md).

### 3. Harbor tasks in production

The tasks join the agent's Harbor suite, and a new policy version makes the suite a required check. From then on the gate runs it on each change.

- We read what the gate says about `main` under the new policy.
- The coding agent's patch for Wednesday's finding ships as a new version of the sandbox image. The same tasks run again, and we compare the two results side by side in LangSmith.
- A Release Approver approves the new version, and CI deploys it.

### 4. Automations

What runs without a person, and where each part is defined. It is on [the platform's page for this session](https://github.com/xuro-langchain/rbc-pantheon-platform/blob/main/SESSION_6_automations.md).

In [session 2](SESSION_2_evaluator_workshop.md#4-align-the-judge), an automation kept the fair-lending judge's alignment queue filled. The review queue is the same kind of rule: it sends the runs that match a filter to an annotation queue. For the coding agent, no evaluator grades a patch in Production, so a person reviews each run. Those verdicts are the labels that we would align a judge with, if we wanted a judge to make that check.

### 5. Engine

LangSmith Engine has read the agent's production traces since the series started, with no evaluator and no dataset. We open it and compare what it found with what we found. Engine also proposes a fix for each issue, which is one way to automate evaluation improvements.

## Recap

Each week followed the same path:

1. We found something that the required checks did not cover.
2. We wrote an evaluator or a task for it.
3. The platform made it a required check, and the gate blocked the agent.
4. An improvement passed the new check, a person approved it, and it went to Production.

The checks stay in the policy, so the gate tests for each problem on every future change.
