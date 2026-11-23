**load_latest fails on a file with a restated year**

A client restated FY2024 after an inventory count. Their accountant's file now has these columns:

    line_item, FY2025, FY2024 (restated), FY2024, FY2023

`creditlib.load_latest` raises `ValueError: invalid literal for int()`. We get a few of these each quarter.

When a year has a restated column, the restated figures are the ones to use. The marker is always
the text `(restated)` after the year. I have seen it in upper case too.
