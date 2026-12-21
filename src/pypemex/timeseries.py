"""One concept of a unified long frame as a series ready to plot.

The core extracts and does not add: this function only selects rows. It never sums, interpolates, converts or
chooses between two figures. Two rows for the same period are an error (or, with ``on_conflict="all"``, both come
back with their source): the caller decides, the library does not.
"""
from __future__ import annotations

import difflib

import pandas as pd

from pypemex.schema import COLUMNS, validate_frame

ON_CONFLICT = ("raise", "all")
# Columns that identify one series: a concept in one kind of period, one unit and one currency.
_SERIES_KEYS = ("period_type", "unit", "currency")


def _wanted(value) -> list[str] | None:
    if value is None:
        return None
    return [value] if isinstance(value, str) else list(value)


def _check_present(rows: pd.DataFrame, column: str, wanted: list[str] | None, concept: str) -> None:
    if wanted is None:
        return
    available = sorted(set(rows[column].dropna()))
    missing = [w for w in wanted if w not in available]
    if missing:
        raise ValueError(f"{column} {missing} is not in the frame for concept '{concept}'; available: {available}")


def series(
    frame: pd.DataFrame,
    concept: str,
    currency: str | list[str] | None = None,
    period_type: str | list[str] | None = None,
    source: str | list[str] | None = None,
    from_year: int | None = None,
    to_year: int | None = None,
    on_conflict: str = "raise",
) -> pd.DataFrame:
    """The rows of one ``concept`` as a series: one row per period, sorted by date, ready to plot.

    ``frame`` is anything in the unified long format (``financials()``, ``pemex_bdi_table()``, ``shcp_table()``,
    their concatenation, or a calculation result). Optional filters: ``currency``, ``period_type`` and ``source``
    (a value or a list; a value the frame does not hold for this concept is an error, not an empty result) and
    ``from_year`` / ``to_year`` (the year of ``date``, both included). The result keeps every column of the frame
    (``value``, ``unit``, ``currency``, ``source``, ``document``, ``version``, ``page_or_table``, ``attribution``,
    ...); nothing is added up, converted or filled, so a missing year is a missing row.

    A series is one ``period_type``, one ``unit`` and one currency, with one row per period. If the filters leave
    more than that (two presentations of a year in ``version_policy="all"``, the annex and the SEC, USD and MXN,
    annual and quarterly), ``on_conflict="raise"`` (default) stops and lists the competing rows with their source,
    so that the caller adds a filter. ``on_conflict="all"`` returns every row instead, with its source, and picks
    none. Rows identical in every column are one row.
    """
    if on_conflict not in ON_CONFLICT:
        raise ValueError(f"on_conflict must be one of {ON_CONFLICT}, found {on_conflict!r}")
    validate_frame(frame[list(COLUMNS)] if set(COLUMNS) <= set(frame.columns) else frame)  # extra columns (calc results) pass
    rows = frame[frame["concept"] == concept]
    if rows.empty:
        close = difflib.get_close_matches(concept, sorted(set(frame["concept"].dropna())), n=5)
        hint = f"; similar: {close}" if close else ""
        raise ValueError(f"concept '{concept}' is not in the frame{hint}")
    for column, value in (("currency", currency), ("period_type", period_type), ("source", source)):
        wanted = _wanted(value)
        _check_present(rows, column, wanted, concept)
        if wanted is not None:
            rows = rows[rows[column].isin(wanted)]
    years = rows["date"].dt.year
    if from_year is not None:
        rows = rows[years >= from_year]
        years = rows["date"].dt.year
    if to_year is not None:
        rows = rows[years <= to_year]
    rows = rows.drop_duplicates().sort_values(["date", "period", "source", "document"], kind="stable")
    rows = rows.reset_index(drop=True)
    if on_conflict == "raise" and len(rows):
        _raise_on_conflict(rows, concept)
    return rows


def _raise_on_conflict(rows: pd.DataFrame, concept: str) -> None:
    mixed = [k for k in _SERIES_KEYS if rows[k].nunique(dropna=False) > 1]
    if mixed:
        found = {k: sorted(set(rows[k].astype(str))) for k in mixed}
        raise ValueError(
            f"'{concept}' has more than one {', '.join(mixed)} after the filters: {found}; "
            "add a filter (currency=, period_type=, source=) or pass on_conflict='all' to get every row")
    repeated = rows[rows.duplicated("period", keep=False)]
    if repeated.empty:
        return
    lines = []
    for period, group in repeated.groupby("period", sort=False):
        offers = "; ".join(f"{r.value:g} from {r.source} / {r.document or '-'} (version {r.version or '-'})"
                           for r in group.itertuples())
        lines.append(f"  {period}: {offers}")
    shown = lines[:10] + ([f"  ... and {len(lines) - 10} more periods"] if len(lines) > 10 else [])
    raise ValueError(
        f"'{concept}' has {len(repeated)} rows for {len(lines)} period(s) that appear more than once; "
        "the library does not choose between sources. Filter with source=, use "
        "financials(version_policy='latest'), or pass on_conflict='all':\n" + "\n".join(shown))
