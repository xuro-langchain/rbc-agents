# The evals series

Six one-hour sessions over two weeks, built around the credit memo agent in this repository. Start with [Getting started](GETTING_STARTED.md).

## What you will learn

By the end of the series, you will be able to:

- Read what an agent did, step by step, from its trace
- Write three kinds of evaluator: code, an LLM judge, and one that reads the agent's steps
- Turn an evaluator into a required check that runs on every change to an agent
- Choose between two versions of an agent with evidence
- Test an agent by what it leaves behind, with Harbor
- Explain who is allowed to see what in production, and how a person approves a release

## Format

Both weeks follow the same order.

| Day | Format |
|---|---|
| Monday | The facilitator presents the material and works through examples |
| Wednesday | You bring ideas, and we build, run and tune them in small groups |
| Friday | The facilitator shows the reference answers and how to read the results, and we review your choices |

Each session page has the same parts: Goals, Prepare, Agenda, the assignment for the next session, and Recap.

## Start here

1. [Getting started](GETTING_STARTED.md): setup, about 20 minutes, before the first session.
2. The page for the next session.

## The sessions

**Week 1: Evaluation & Review**

| Session | Format | Bring |
|---|---|---|
| [1. The agent and example evaluators](sessions/1-agent-and-example-evaluators.md) | Presentation | A working setup |
| [2. Evaluator workshop](sessions/2-evaluator-workshop.md) | Workshop | Two evaluator ideas |
| [3. Results, enterprise readiness and CI/CD](sessions/3-results-readiness-and-cicd.md) | Presentation and review | Your choice between three fixes |

**Week 2: Harbor Evaluations & Automations**

| Session | Format | Bring |
|---|---|---|
| [4. Harbor and example tasks](sessions/4-harbor-and-example-tasks.md) | Presentation | Nothing |
| [5. Harbor task workshop](sessions/5-harbor-task-workshop.md) | Workshop | Two task ideas |
| [6. Results, automations and Engine](sessions/6-results-automations-and-engine.md) | Presentation and review | Your choice between three coding-agent fixes |

## Shared repositories

Everyone works in the same two repositories and the same LangSmith workspace. [CONTRIBUTING.md](../CONTRIBUTING.md) has the full rules.

- Work on a branch named `<your-name>/<topic>` and open a pull request. CI does not run on a fork.
- Put your name on what you create, for example `harbor/tasks/<your-name>/` or an evaluator named `<feedback key>_<your-name>`.
- Leave `main`, the certification dataset, the deployments, and any evaluator named `pantheon:…` as they are.

## Troubleshooting

| Issue | Solution |
|---|---|
| A production trace shows no inputs and no outputs | This is the access policy at work. An Evaluator can read content only in Staging |
| "Not found" on a production trace, as a Compliance Reviewer | A reviewer can read only the memos that were sampled for review. Open a memo from the review queue |
| CI did not run on your pull request | Your branch is probably on a fork. Push the branch to this repository |
| The gate's comment says that the evidence is carried forward | Your change can't affect the agent, so the gate did not run it again. This is correct for a change to docs, tests or Harbor tasks |
| A Harbor trial fails with a quota error | The workspace has a limit on sandboxes. Wait five minutes and run the job again |
| Production does not change after an approval | The release starts every 10 minutes, and GitHub can start it late. The facilitator can start it by hand |

For a problem with your setup, see the table at the end of [Getting started](GETTING_STARTED.md#troubleshooting).
