**Add a way to read a prior year**

For trend analysis we need the prior years, not only the latest one. Please add two functions:

- `years(path)` returns the fiscal years in the file as integers, newest first: `[2025, 2024, 2023]`.
- `load_year(path, year)` returns the same shape as `load_latest`, for the year asked for:
  `{"fiscal_year": 2024, "revenue": ..., ...}`. It raises `ValueError` for a year that is not in the file.

Files do not all list the years in the same order, so both functions must go by the column header.
`load_latest` is used in a lot of notebooks. Do not change what it returns.
