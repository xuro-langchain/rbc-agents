# Session 3 · Results, enterprise readiness and CI/CD

Week 1, Friday. The facilitator presents, and we review your choices.

## Goals

- Compare your evaluators with the reference evaluators, and read their scores
- See how the evaluations run in CI and decide what merges
- Know who can see what in production, and how a release gets approved
- See how a failed memo reaches a human reviewer

## Prepare

Your choice from Wednesday's assignment: which of the three pull requests you would merge, and the scores behind it.

## Agenda

### 1. The reference evaluators

The facilitator shows the evaluators that the platform team wrote for this agent, one of each kind. For each, we compare it with what the groups built on Wednesday: what it checks, and where the two disagree.

### 2. Reading the scores

We read the reference evaluators' scores on the current version of the agent: what each score means, which runs fail, and why.

### 3. Your choices

Each group says which pull request it would merge and why. We then look at the three versions with the reference evaluators, and merge one.

### 4. CI/CD

How the evaluations decide what merges.

- The platform team adds the reference evaluators to the policy. We read the change in [`policy/policy.yaml`](https://github.com/xuro-langchain/rbc-pantheon-platform/blob/main/policy/policy.yaml) and [`agents/credit-memo.yaml`](https://github.com/xuro-langchain/rbc-pantheon-platform/blob/main/agents/credit-memo.yaml).
- The gate runs on every pull request, from one line in [`.github/workflows/certify.yml`](../../.github/workflows/certify.yml). We read its comment on each of the three pull requests.
- A change that can't affect the agent, such as a docs edit, reuses the last result.
- After the merge, `main` deploys to Staging.

### 5. Enterprise readiness

Who can see and do what, now that scores are in.

- An Evaluator reads every trace in Staging. In Production, the same role sees runs and scores, with inputs and outputs hidden. Try it: switch the environment to **Production** and open a trace.
- Roles and access policies are code, in the platform repository's [`terraform/`](https://github.com/xuro-langchain/rbc-pantheon-platform/tree/main/terraform) folder. [Who sees what](https://github.com/xuro-langchain/rbc-pantheon-platform#who-sees-what) has the table.
- A tier 1 agent needs a person's approval before Production. A Release Approver approves the certified version in the agent registry app, and CI deploys it.
- Each required check has an alert on its production score.

### 6. Review

In production, the judge scores a sample of memos. A memo that fails goes to a review queue, and a Compliance Reviewer gives a verdict in the `memo-review` app. A reviewer can open the memos in the queue and no other production trace.

## Follow-up

If you hold the Compliance Reviewer role, review ten memos in the `memo-review` app (**Custom Apps**), and note where you disagree with the judge.

## Recap

- The reference evaluators are now required checks, and the gate applies them to every change.
- The gate decides if a version is acceptable. We chose between versions with the scores.
- Access depends on role and environment, and it is defined in code.
- Production needs a certified version and a person's approval.

Next: [Session 4 · Harbor and example tasks](4-harbor-and-example-tasks.md)
