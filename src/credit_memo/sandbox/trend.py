"""Year-over-year figures for the analysts' trend tables. It reads the same statement files as creditlib."""
from creditlib import read_statements


def growth(path, line_item):
    """Growth of a line item from the prior fiscal year to the latest one. 0.09 is 9%."""
    df = read_statements(path).set_index("line_item")
    latest, prior = df.iloc[:, 0], df.iloc[:, 1]   # Core banking exports put the current year first.
    return round(float(latest[line_item]) / float(prior[line_item]) - 1, 4)


def cagr(path, line_item):
    """Compound annual growth from the oldest fiscal year in the file to the latest. 0.09 is 9%."""
    df = read_statements(path).set_index("line_item")
    years = {int(str(c).removeprefix("FY")): c for c in df.columns}   # Year from the column name, not its position.
    first, last = years[min(years)], years[max(years)]
    periods = max(years) - min(years)
    return round((float(df.loc[line_item, last]) / float(df.loc[line_item, first])) ** (1 / periods) - 1, 4)
