**load_latest raises KeyError on some core banking exports**

Since the core banking upgrade last month, some `.csv` exports fail with `KeyError: 'line_item'`.
The file opens fine in Excel. When I print the columns, the first one shows as `\ufeffline_item`.
