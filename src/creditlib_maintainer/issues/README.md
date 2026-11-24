# A backlog for the coding agent

Issues that analysts could file against `creditlib`. Give one to the agent. It works in a LangSmith sandbox and never on your computer:

```bash
uv run --env-file .env python scripts/maintain.py src/creditlib_maintainer/issues/03-ratios-helper.md
```

They are different kinds of work on purpose: bugs, features, a refactor, and two questions that
need no code change. None of them has a Harbor task yet. To grade the agent on one, copy a task
from `harbor/tasks/maintenance/` and write the tests that a correct patch must pass.
