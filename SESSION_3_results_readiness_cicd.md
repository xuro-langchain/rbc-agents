# Session 3 · Results, enterprise readiness and CI/CD

Week 1, Friday. LangChain presents the reference evaluators and the candidates' scores, and then how to productionize the flow.

## Goals

- Compare your evaluators with the reference evaluators, and read their scores
- See how the three candidate improvements score, and which one merges
- See how the evaluations run in CI and decide what merges
- Know who can see what in production, and how a release is approved

## Prepare

Your choice from Wednesday's assignment: which of the three pull requests you would merge, and the scores behind it.

## Agenda

### 1. The reference evaluators

LangChain shows the evaluators that the platform team wrote for this agent, one of each kind. We compare each with what we built on Wednesday: what it checks, and where the two disagree.

### 2. Reading the scores

We read the reference evaluators' scores on the current version of the agent: what each score means, which runs fail, and why.

### 3. The candidate improvements

RBC says which pull request it would merge, and why. We then look at how the three score on the reference evaluators, and merge one.

### 4. CI/CD

How the evaluations decide what merges: the policy, the gate on each pull request, and the deploy to Staging. This part is on [the platform's page for this session](https://github.com/xuro-langchain/rbc-pantheon-platform/blob/main/SESSION_3_cicd_and_enterprise_readiness.md#1-cicd).

### 5. Enterprise readiness

Who can see what in production, and how a release is approved. This part is on [the same page](https://github.com/xuro-langchain/rbc-pantheon-platform/blob/main/SESSION_3_cicd_and_enterprise_readiness.md#2-enterprise-readiness).

## Recap

- The reference evaluators are now required checks, and the gate applies them to every change.
- The gate decides if a version is acceptable. We chose between versions with the scores.
- Access depends on role and environment, and it is defined in code.
- Production needs a certified version and a person's approval.

Next: [Session 4 · Harbor and example tasks](SESSION_4_harbor_and_example_tasks.md)
