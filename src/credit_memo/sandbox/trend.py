"""Year-over-year figures for the analysts' trend tables. It reads the same statement files as creditlib."""
from creditlib import read_statements


def growth(path, line_item):
    """Growth of a line item from the prior fiscal year to the latest one. 0.09 is 9%."""
    df = read_statements(path).set_index("line_item")
    latest, prior = df.iloc[:, 0], df.iloc[:, 1]   # Core banking exports put the current year first.
    return round(float(latest[line_item]) / float(prior[line_item]) - 1, 4)


def cagr(path, line_item):
    """Compound annual growth from the oldest fiscal year in the file to the latest. 0.09 is 9%.

    Years are read from the column labels (FY2021, FY2025, ...), so column order does not matter.
    """
    df = read_statements(path).set_index("line_item")
    years = sorted(df.columns, key=lambda c: int(str(c).removeprefix("FY")))
    if len(years) < 2:
        raise ValueError("cagr needs at least two fiscal years")
    first = float(df.loc[line_item, years[0]])
    last = float(df.loc[line_item, years[-1]])
    if first <= 0 or last <= 0:
        raise ValueError("cagr needs positive values in the first and last year")
    periods = int(str(years[-1]).removeprefix("FY")) - int(str(years[0]).removeprefix("FY"))
    return round((last / first) ** (1 / periods) - 1, 4)
