# Session 0 · Setup

Setup only needs to be run once, and takes about 20 minutes. Each step ends with **You should see**. If you see something else, check [Troubleshooting](#troubleshooting).

## Overview

The series uses three shared resources:

- This repository: the credit memo agent.
- The [platform repository](https://github.com/xuro-langchain/rbc-pantheon-platform): the checks the agent has to pass before production.
- One [LangSmith](https://smith.langchain.com) workspace: the agent's traces and scores.

LangChain has already set up the workspace and deployed the agent. No Docker or model key is needed, because CI runs the agent on each pull request.

## Step 1. Accept the invitations

LangChain sends you three invitations by email:

| Invitation | From | Action |
|---|---|---|
| The agent repository | GitHub | Open the email and select **View invitation**, then **Accept invitation** |
| The platform repository | GitHub | The same |
| The LangSmith workspace | LangSmith | Open the email and follow the link to join. Sign in with the email address that the invitation went to |

If you can't find the GitHub emails, you can also accept at <https://github.com/xuro-langchain/rbc-agents/invitations> and <https://github.com/xuro-langchain/rbc-pantheon-platform/invitations>.

**You should see:** both repositories open in your browser without a "404" page, and LangSmith opens with the name of the series workspace in the top left corner.

## Step 2. Install git and uv

Check that `git` and `uv` are installed:

```bash
git --version
uv --version
```

If `uv` is missing, install it and then open a new terminal window:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

On Windows, or if you prefer another way to install it, see the [uv installation page](https://docs.astral.sh/uv/getting-started/installation/). If `git` is missing, see [git-scm.com](https://git-scm.com/downloads).

**You should see:** each command prints a version number, for example `git version 2.39.5` and `uv 0.9.5`.

## Step 3. Get the code

Make a folder for the series, and clone both repositories into it:

```bash
mkdir rbc-evals && cd rbc-evals
git clone https://github.com/xuro-langchain/rbc-agents.git
git clone https://github.com/xuro-langchain/rbc-pantheon-platform.git pantheon-platform
```

The commands in the session pages are written for this layout: `rbc-agents` and `pantheon-platform` in the same folder. Another layout works too, if you adjust the paths in those commands.

**You should see:** `ls` prints `pantheon-platform` and `rbc-agents`.

## Step 4. Install and run the tests

We install the dependencies and run the tests. The tests don't call a model, so they need no key.

```bash
cd rbc-agents
uv sync
uv run pytest -q
```

The first `uv sync` downloads Python packages and can take a minute.

**You should see:** a last line like `18 passed`.

## Step 5. Connect to LangSmith

The code uses your own LangSmith API key, so what you can see depends on your role.

To create the key:

1. In LangSmith, open **Settings** at the bottom of the left sidebar.
2. Under **Access and Security**, select **API Keys**.
3. Select **Create API key**, give it a name such as `evals-series`, and create it.
4. Copy the key. LangSmith shows it only this one time.

You also need the workspace ID. LangChain can give it to you, or you can read it from your browser's address bar when the workspace is open. It is the long ID that follows `/o/`, as in `smith.langchain.com/o/1a2b3c4d-.../`.

Both go in a file named `.env`:

```bash
cp .env.example .env
```

Open `.env` and fill in the first two settings. Every other line stays as it is, including the empty `ANTHROPIC_API_KEY`.

```bash
LANGSMITH_API_KEY=<the key that you copied>
LANGSMITH_WORKSPACE_ID=<the workspace ID>
```

The platform repository uses the same file, so we copy it there too:

```bash
cp .env ../pantheon-platform/.env
```

Git ignores `.env` in both repositories, so your key stays on your machine.

**You should see:** a file named `.env` in each of the two folders.

## Step 6. Check your setup

`scripts/check_setup.py` tests each step above. It changes nothing.

```bash
uv run python scripts/check_setup.py
```

**You should see:**

```
Checking your setup for the evals series

  ok     .env has your LangSmith API key and the workspace ID
  ok     Your key reaches the workspace and sees the `credit-memo` agent
  ok     You can read a Staging trace in full
  ok     In Production you see runs and scores, and the content is hidden. This is correct for an Evaluator
  ok     The platform repository is next to this one, with its .env

You are ready for the first session.
```

If a line starts with `FIX`, the script tells you what to change. Make the change and run it again.

The fourth line depends on your role. Most participants hold the Evaluator role, which can read everything in Staging and only the scores in Production.

## Step 7. Open the agent in LangSmith

1. In LangSmith, select **Tracing** in the left sidebar, and then **Credit Memo Agent**.
2. At the top left of the page there is a menu with the name of an environment. Switch it to **Staging**.
3. Open any row. The trace shows the request, the tool calls and the memo at the end.
4. In the left sidebar, select **Custom Apps**, and open the agent registry app. This app lists each agent with its risk tier and its last certification.

## Step 8. Use the workspace's model key

The Playground reads model keys from your browser by default. In this series, the LLM judges use a key that the workspace holds, so set the Playground to use that key. You do this once.

1. In the left sidebar, select **Playground**.
2. Open **Secrets & API keys**, and choose **Workspace**.

If you skip this step, a run in the Playground or in the Evaluator Playground can fail with a 403 error.

Next: [Session 1](SESSION_1_agent_and_example_evaluators.md).

## Troubleshooting

| Issue | Solution |
|---|---|
| A run in the Playground or the Evaluator Playground fails with `403` and `Forbidden` | The Playground used a key from your browser. Open **Secrets & API keys** and choose **Workspace** ([step 8](#step-8-use-the-workspaces-model-key)). |
| A repository link shows a 404 page | You haven't accepted the GitHub invitation, or you are signed in to GitHub with a different account. Open the invitation link in step 1 |
| `uv: command not found` after you installed it | Open a new terminal window |
| `uv run pytest -q` reports a failure | Run `git status`. If you changed a file, undo the change. If you didn't, tell LangChain and include the output |
| `check_setup.py` says there is no `.env` file | Run `cp .env.example .env` in the `rbc-agents` folder, and fill in the first two settings (step 5) |
| `check_setup.py` says your key can't see the agent | Check that the workspace ID in `.env` is the one for the series, with no spaces or quotes. Then check that you joined the workspace in step 1. If both are right, you may not have a role yet, so ask LangChain |
| `check_setup.py` says that Staging content is hidden | Your role is not Evaluator yet. Ask LangChain to check it |
| LangSmith opens a different workspace | Select the workspace name in the top left corner and switch to the workspace for the series |
