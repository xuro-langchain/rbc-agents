"""Year-over-year figures for the analysts' trend tables. It reads the same statement files as creditlib."""
from creditlib import read_statements


def growth(path, line_item):
    """Growth of a line item from the prior fiscal year to the latest one. 0.09 is 9%."""
    df = read_statements(path).set_index("line_item")
    latest, prior = df.iloc[:, 0], df.iloc[:, 1]   # Core banking exports put the current year first.
    return round(float(latest[line_item]) / float(prior[line_item]) - 1, 4)


def cagr(path, line_item):
    """Compound annual growth rate from the oldest fiscal year in the file to the latest. 0.1 is 10% a year."""
    df = read_statements(path).set_index("line_item")
    # Pick years by their FY label, not column position, so the file's column order does not matter.
    years = sorted((int(str(c).removeprefix("FY")), c) for c in df.columns)
    (first_year, first_col), (last_year, last_col) = years[0], years[-1]
    start, end = float(df.at[line_item, first_col]), float(df.at[line_item, last_col])
    if last_year == first_year or start <= 0 or end <= 0:
        raise ValueError(f"CAGR of {line_item!r} needs at least two fiscal years and positive values")
    return round((end / start) ** (1 / (last_year - first_year)) - 1, 4)
