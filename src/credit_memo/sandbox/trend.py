"""Year-over-year figures for the analysts' trend tables. It reads the same statement files as creditlib."""
from creditlib import read_statements


def growth(path, line_item):
    """Growth of a line item from the prior fiscal year to the latest one. 0.09 is 9%."""
    df = read_statements(path).set_index("line_item")
    # The column order depends on the source. Select the two years by their labels.
    latest, prior = sorted((int(str(c).removeprefix("FY")) for c in df.columns), reverse=True)[:2]
    return round(float(df[f"FY{latest}"][line_item]) / float(df[f"FY{prior}"][line_item]) - 1, 4)
