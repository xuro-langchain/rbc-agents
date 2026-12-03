"""Year-over-year figures for the analysts' trend tables. It reads the same statement files as creditlib."""
from creditlib import _fiscal_year, read_statements


def growth(path, line_item):
    """Growth of a line item from the prior fiscal year to the latest one. 0.09 is 9%."""
    df = read_statements(path).set_index("line_item")
    columns = sorted(df.columns, key=_fiscal_year, reverse=True)
    latest, prior = df[columns[0]], df[columns[1]]
    return round(float(latest[line_item]) / float(prior[line_item]) - 1, 4)
