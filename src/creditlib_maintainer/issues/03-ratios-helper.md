**Add the three policy ratios**

Every notebook computes the same three ratios by hand. Please add `ratios(path)` that returns
`{"fiscal_year": ..., "dscr": ..., "leverage": ..., "current_ratio": ...}` for the latest year,
rounded to two decimals, with the definitions in the credit policy:

- EBITDA = revenue - cost_of_goods_sold - operating_expenses
- DSCR = (EBITDA - income_tax) / (interest_expense + current_portion_ltd)
- leverage = total_debt / EBITDA
- current ratio = current_assets / current_liabilities
