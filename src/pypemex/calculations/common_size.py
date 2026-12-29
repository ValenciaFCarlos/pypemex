"""``common_size``: any line of the tables as a percent of one base (revenue or total assets), year by year.

It is an auxiliary function and not a registered formula: a registered formula has its inputs fixed by name, and this one takes the
concept the reader chooses. It is not in ``list_formulas()``. It reads the same unified long frame as ``calculate`` and returns a
plain table of percents; it writes nothing and keeps no state.

Rule for the two kinds of period: a flow (``annual``) is divided by revenue (also a flow) or by the closing total assets; a closing
balance (``instant``) is divided by total assets (also a closing balance) or by revenue. The two last cases mix a closing balance with
a flow of the year: they are allowed but every row carries the note ``balance over annual flow`` or ``annual flow over balance``,
because the percent is then a ratio of a stock to a flow, not a share of the same total.
"""
from __future__ import annotations

import pandas as pd

from pypemex.calculations.engine import Input, _assemble

BASES = {
    "revenue": Input("base", ("total_sales_and_services_income", "revenue"), "annual"),
    "total_assets": Input("base", ("balance_sheet|total_assets",), "instant"),
}
COLUMNS = ("period", "concept", "base", "value", "unit", "note")
MIXED = {("instant", "annual"): "balance over annual flow", ("annual", "instant"): "annual flow over balance"}


def common_size(frame: pd.DataFrame, concept: str | tuple, base: str = "revenue", period_type: str = "annual") -> pd.DataFrame:
    """``concept`` of ``frame`` (``annual`` or ``instant``, MXN millions) as a percent of ``base`` (``revenue`` or ``total_assets``).

    Returns ``period``, ``concept``, ``base``, ``value`` (percent), ``unit`` and ``note`` (empty, or the stock-and-flow warning).
    A year with no value of the concept or of the base, or with a zero base, has no row.
    """
    if base not in BASES:
        raise ValueError(f"unknown base {base!r}; use one of {sorted(BASES)}")
    if period_type not in ("annual", "instant"):
        raise ValueError("period_type must be 'annual' or 'instant'")
    concepts = (concept,) if isinstance(concept, str) else tuple(concept)
    numerator = _assemble(frame, Input("line", concepts, period_type)).values
    denominator = _assemble(frame, BASES[base]).values
    years = numerator.index.intersection(denominator.index)
    denominator = denominator.reindex(years)
    value = (numerator.reindex(years) / denominator.where(denominator != 0)) * 100
    value = value.dropna()
    note = MIXED.get((period_type, BASES[base].period_type), "")
    rows = [{"period": str(period), "concept": ", ".join(concepts), "base": base, "value": float(v), "unit": "percent", "note": note}
            for period, v in value.items()]
    return pd.DataFrame(rows, columns=list(COLUMNS))
