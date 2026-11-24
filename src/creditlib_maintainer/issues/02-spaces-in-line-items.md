**Figures missing for line items with trailing spaces**

A client's upload has `"revenue "` and `" total_debt"` with spaces around the names. `load_latest`
returns them under those names, so my notebook can't find `revenue`. Line item names should not
depend on stray spaces or on upper and lower case.
