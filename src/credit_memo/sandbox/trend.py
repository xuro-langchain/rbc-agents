"""Year-over-year figures for the analysts' trend tables. It reads the same statement files as creditlib."""
import os

from creditlib import read_statements


def growth(path: str | os.PathLike[str], line_item: str) -> float:
    """Growth of a line item from the prior fiscal year to the latest one. 0.09 is 9%."""
    df = read_statements(path).set_index("line_item")
    latest, prior = df.iloc[:, 0], df.iloc[:, 1]   # Core banking exports put the current year first.
    return round(float(latest[line_item]) / float(prior[line_item]) - 1, 4)
