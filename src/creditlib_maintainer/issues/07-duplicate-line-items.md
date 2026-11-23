**A file with the same line item twice**

A client's accountant lists `revenue` twice: once for each of two divisions. `load_latest` keeps only
the second one, so revenue is understated and coverage looks worse than it is. When a line item
appears more than once, the figures should be added.
