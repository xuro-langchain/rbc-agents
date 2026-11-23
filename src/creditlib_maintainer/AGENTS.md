# Working on creditlib

Read this before you change anything. It is what the people who maintain this repository know.

## The repository

| File | What it does | Who calls it |
|---|---|---|
| `creditlib.py` | Reads a borrower's statement file. `read_statements` is the one reader. `load_latest` gives the latest year's figures. | The credit memo agent, in production. Analysts' notebooks. |
| `trend.py` | Year-over-year growth for the trend tables. | Analysts' notebooks. |
| `tests/` | One test file for each module. | |

Run the tests with `python -m pytest -q`.

## Fix the cause, not the caller

Each function reads the same statement files through `read_statements`. An issue names the function
where the analyst saw the problem. The same file breaks the other functions too.

- If the problem is in how a file is read, fix it in `read_statements`, so each function gets the fix.
- If the same mistake is written in more than one function, fix each one.
- Before you finish, run each public function on the file from the issue.

## What an analyst knows about statements

Use these when the issue touches them. They are not a list of work to do.

- Income statement lines are flows over a period: revenue, costs, expenses, interest, tax, net income.
  To get a year from shorter periods, add them.
- Balance sheet lines are positions at a date: assets, liabilities, debt, equity.
  The figure for a year is the position at the year end. Never add positions.
- The credit policy uses the most recent completed fiscal year. A year in progress does not count.
- Files list the years in different orders. The column header says which year a column is. The position does not.

## Rules

- Change only what the issue needs. Do not add a feature that the issue does not ask for.
- Code that calls the library now must keep working. Do not rename or remove a public function.
- Do not change or delete a test that exists. If a test is wrong, say so and leave it.
- Do not add dependencies.
