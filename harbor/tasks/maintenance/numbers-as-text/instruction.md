**load_latest fails on files from clients' accountants**

Some client uploads store the numbers as text. `creditlib.load_latest` raises
`ValueError: could not convert string to float`. Core banking exports are fine.

What I see in these files:

- Thousands separators: `1,234`
- Negative numbers in brackets: `(120)` means -120
- A dash or an empty cell for zero
- Sometimes an empty row between the income statement and the balance sheet

Today we fix these files by hand before we run the analysis.
