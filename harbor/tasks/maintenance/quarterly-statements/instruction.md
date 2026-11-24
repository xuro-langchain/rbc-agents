**Support quarterly statement files**

More clients now send quarterly statements. The columns look like this:

    line_item, Q1 FY2025, Q2 FY2025, Q3 FY2025, Q4 FY2025, Q1 FY2026, Q2 FY2026

`creditlib.load_latest` fails on these files. It should return full-year figures for the latest
complete fiscal year, in the same shape as today: `{"fiscal_year": 2025, "revenue": ..., ...}`.
A year with fewer than four quarters is not complete.

Annual files must keep working.
