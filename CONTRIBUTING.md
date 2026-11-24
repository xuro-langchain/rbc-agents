# Contributing

> How to work in this repository alongside everyone else on the team.

Everyone shares one repository and one LangSmith workspace. You work on a branch and open a pull request, and CI runs the agent for you.

## Ground rules

- **Work on a branch, not a fork.** A fork can't read the CI secrets, so the gate and Harbor won't run on it. Name your branch `<your-name>/<topic>`, for example `priya/upload-tasks`.
- **Use your own LangSmith API key.** The access policy then applies to you the way it does in production.
- **Leave shared resources alone.** That means the `main` branch, the certification dataset, the Staging and Production deployments, and any evaluator rule whose name starts with `pantheon:`.

## What you need

| To | You need |
|---|---|
| Read the code, write Harbor tasks or write evaluators | `git` and `uv`. No keys. |
| Run the tests | `uv sync`, then `uv run pytest -q`. No keys. |
| Look at traces and scores | Your LangSmith API key and the workspace ID in `.env`. |
| Run the agent yourself | A model key in `.env`: an LLM Gateway key as `OPENAI_API_KEY`, or the settings in the README's [Model settings](README.md#model-settings). This is optional, because CI runs the agent on your pull request. |

## Where your work goes

Put your name on everything you create, so two people never collide.

| You create | Where | Name it |
|---|---|---|
| Harbor tasks | `harbor/tasks/<your-name>/` | The suite is named after you. |
| An evaluator in the LangSmith UI | The **Staging** environment of the `credit-memo` agent | `<feedback key>_<your-name>` |
| An evaluator proposal | The platform repository, under `evaluators/proposed/<your-name>/` | See that repository's `CONTRIBUTING.md`. |

## What CI does on your pull request

CI runs the tests and then the gate for each of the two agents on every pull request. Each gate decides if your change can affect its agent.

| If your pull request changes | CI | You get |
|---|---|---|
| `harbor/tasks/<your-name>/` | Runs your suite, one sandbox per trial. | A comment with a row per trial, and a LangSmith experiment. |
| The agent's code, prompt, tools, data or evals | Runs the gate for `credit-memo` as a full certification run. | A comment with the decision and each check. |
| The coding agent, under `src/creditlib_maintainer/` | Runs the gate for `creditlib-maintainer` as a full run: its Harbor suite, two trials for each task. | A comment with the decision and each of the verifier's checks. |
| Only docs or tests | Runs both gates. Each gate carries the last certification forward. | A comment from each gate in about 20 seconds. |

## What happens after you merge

CI runs the gate again on `main`. A change that the gate certifies deploys to Staging at once. It deploys to Production only after an approver approves it in the platform's agent registry app. You can't approve your own change: the Agent Owner role doesn't have the permission. Refer to [Certification](README.md#certification) in the README.

## Add a Harbor task

1. Create a branch:

   ```bash
   git switch -c <your-name>/tasks
   ```

2. Scaffold a task for a borrower:

   ```bash
   uv run python harbor/new_task.py <your-name> B025
   ```

3. If the script asks you to, fill in `tests/expected.json`. Work the values out from the borrower's statements in `data/statements/`.
4. Commit, push and open a pull request. The Harbor result is posted as a comment.
