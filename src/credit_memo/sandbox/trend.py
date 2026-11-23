"""Year-over-year figures for the analysts' trend tables. It reads the same statement files as creditlib."""
from creditlib import read_statements


def growth(path, line_item):
    """Growth of a line item from the prior fiscal year to the latest one. 0.09 is 9%."""
    df = read_statements(path).set_index("line_item")
    if df.shape[1] < 2:
        raise ValueError("growth requires at least two fiscal years")
    latest, prior = df.iloc[:, 0], df.iloc[:, 1]   # Core banking exports put the current year first.
    return round(float(latest[line_item]) / float(prior[line_item]) - 1, 4)
