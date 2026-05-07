def currency(x):
    if x is None:
        return "N/A"
    return f"${x:,.0f}"


def number(x):
    if x is None:
        return "N/A"
    return f"{x:,.1f}"