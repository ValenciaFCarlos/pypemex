"""F27: which homologated rows are controlled by a figure published somewhere else.

A homologated row (a concept of one table: a BDI line, or an annex row followed through the workbooks) is *verified*
when its series of figures is reproduced by the series of another published row: a row of another table of the BDI or
of the annexes, or a fact of the 20-F (SEC ``companyfacts``). Reproduced means the same period and the same figure in
at least three periods and in at least three quarters of the periods where
the row has a figure other than a small one. One equal figure can be a coincidence; a series of them is not. A row that fails is *no control*: it is homologated (it has
a concept, a unit and a period as the source prints them) and nothing more is claimed about it.

Nothing is summed or derived: the comparison is between figures as published. Tolerance: the same source, one part per
million; across sources 0.06, the rounding of the figures the BDI and the 20-F print (millions with one or two decimals).
"""
from __future__ import annotations

import math
import re
from collections import defaultdict

import pandas as pd

MIN_POINTS = 3           # periods a row must have, and must be reproduced in
MIN_POINTS_CROSS = 3     # ... also when the counterpart is of another source (two periods matched by chance across sources: seen in the data)
MIN_SHARE = 0.75
MIN_ABS = 5.0            # smaller figures are not used as evidence (zeros and small counts repeat by chance)
CROSS_TOLERANCE = 0.06
SAME_SOURCE_TOLERANCE = 1e-6

CONTROL_COLUMNS = ("source", "row_id", "table_id", "points", "matched", "counterpart", "status")
_SHEET_TITLE = re.compile(r"^sheet \d+: (.*?) \| [A-Z]+\d+(?: \| .*)?$")


def _add(series: dict, row_id: str, source: str, table_id: str, key: tuple[str, str], value: float) -> None:
    entry = series.setdefault(row_id, (source, table_id, {}))
    entry[2].setdefault(key, []).append(float(value))


def bdi_series(mapped: pd.DataFrame, table_column: str = "table") -> dict:
    """``{row_id: (source, table_id, {(period_type, period): [values]})}`` for the mapped BDI rows (one row per concept)."""
    series: dict = {}
    for table, concept, period, value in zip(mapped[table_column], mapped["concept"], mapped["period"], mapped["value"]):
        _add(series, f"bdi|{concept}", "bdi", f"bdi|{table}", ("annual", str(period)), value)
    return series


def annex_series(mapped: pd.DataFrame) -> dict:
    """The same for the annex rows: a row is a concept (with its currency and unit) followed through the workbooks."""
    series: dict = {}
    titles = mapped["page_or_table"].map(lambda r: (_SHEET_TITLE.match(r) or [None, ""])[1])
    for concept, currency, unit, ptype, period, value, title in zip(
            mapped["concept"], mapped["currency"].fillna(""), mapped["unit"].fillna(""), mapped["period_type"],
            mapped["period"], mapped["value"], titles):
        _add(series, f"annex|{concept}|{currency}|{unit}", "annex", f"annex|{concept.split('|')[0]}|{title}", (ptype, period), value)
    return series


def sec_series(facts: pd.DataFrame) -> dict:
    """The 20-F facts in millions: annual flows and year-end balances, one row per tag and unit (a restated figure adds a value)."""
    series: dict = {}
    money = facts[facts["unit"].isin(["MXN", "USD"])]
    for tag, unit, value, start, end in zip(money["tag"], money["unit"], money["val"], money["start"], money["end"]):
        if end is None or pd.isna(end) or str(end)[5:] != "12-31":
            continue
        if start is None or pd.isna(start):
            key = ("instant", str(end)[:4])
        else:
            days = (pd.Timestamp(end) - pd.Timestamp(start)).days + 1
            if not 350 <= days <= 380:
                continue
            key = ("annual", str(end)[:4])
        _add(series, f"sec|{tag}|{unit}", "sec", f"sec|{tag}", key, value / 1e6)
    return series


def shcp_series(shcp: pd.DataFrame) -> dict:
    """F28: the SHCP series as annual figures in millions of pesos, **for the comparison only**.

    ``shcp`` is the frame of ``shcp_table``. A year enters only when the file holds its twelve months; the figure is the
    sum of the twelve months of the file divided by 1,000 (the file is in thousands of pesos). This sum is made here, to
    compare with the annual figures of the annexes, the BDI and the 20-F; the library never delivers it. Every series has
    the same table id, so one SHCP series never controls another (they are the same file).
    """
    series: dict = {}
    months = shcp.groupby(["concept", shcp["period"].str[:4]])["value"].agg(["sum", "size"]).reset_index()
    for concept, year, total, count in zip(months["concept"], months["period"], months["sum"], months["size"]):
        if count == 12:
            _add(series, concept, "shcp", "shcp|file", ("annual", str(year)), total / 1000.0)
    return series


def control_kind(counterpart: str) -> str:
    """Which kind of figure reproduces a verified row: ``bdi`` (another table of the BDI), ``annex``, ``sec`` (20-F), ``shcp``."""
    return counterpart.split("|", 1)[0] if counterpart else ""


def _kind_rank(counterpart: str) -> int:
    """1 for a figure of another document (an annex, the 20-F), 0 for another table of the same publication (BDI, SHCP file)."""
    return 1 if control_kind(counterpart) in ("annex", "sec") else 0


def _close(a: float, b: float, same_source: bool) -> bool:
    if same_source:
        return abs(a - b) <= SAME_SOURCE_TOLERANCE * max(1.0, abs(a), abs(b))
    return abs(a - b) <= CROSS_TOLERANCE


def verify(series: dict, targets: set[str] | None = None) -> pd.DataFrame:
    """One line per row of ``series`` (or of ``targets``): its points, the points a single other row reproduces, and the status.

    ``status``: ``verified`` or ``no_control``. The counterpart is another table of the BDI or the annexes, or the 20-F;
    a row is never its own control, nor is another row of its own table.
    """
    index: dict[tuple, list[tuple[str, float]]] = defaultdict(list)
    for row_id, (_, _, points) in series.items():
        for (ptype, period), values in points.items():
            for value in values:
                if abs(value) >= MIN_ABS:
                    index[(ptype, period, math.floor(value))].append((row_id, value))
    rows = []
    for row_id, (source, table_id, points) in series.items():
        if targets is not None and row_id not in targets:
            continue
        evidence = [(key, values) for key, values in points.items() if any(abs(v) >= MIN_ABS for v in values)]
        counts: dict[str, set] = defaultdict(set)
        for (ptype, period), values in evidence:
            for value in values:
                if abs(value) < MIN_ABS:
                    continue
                for bucket in (math.floor(value) - 1, math.floor(value), math.floor(value) + 1):
                    for other, other_value in index.get((ptype, period, bucket), ()):
                        other_source, other_table, _ = series[other]
                        if other_table != table_id and _close(value, other_value, other_source == source):
                            counts[other].add((ptype, period))
        best, matched, status = "", set(), "no_control"
        qualifying = []
        for other, found in sorted(counts.items(), key=lambda kv: -len(kv[1])):
            floor = MIN_POINTS if series[other][0] == source else MIN_POINTS_CROSS
            if len(evidence) >= floor and len(found) >= max(floor, math.ceil(MIN_SHARE * len(evidence))):
                qualifying.append((other, found))
        if qualifying:
            # every counterpart that reproduces the row qualifies; the one kept is the strongest kind (another document
            # before another table of the BDI), then the one with more periods. Before, only the most periods decided,
            # and an annex that reproduced a BDI row was hidden by a BDI twin that matched in as many or more periods.
            best, matched = max(qualifying, key=lambda kv: (_kind_rank(kv[0]), len(kv[1])))
            status = "verified"
        if status == "no_control" and counts:
            best, matched = max(counts.items(), key=lambda kv: len(kv[1]))
        rows.append({"source": source, "row_id": row_id, "table_id": table_id, "points": len(evidence),
                     "matched": len(matched), "counterpart": best if status == "verified" else "", "status": status})
    return pd.DataFrame(rows, columns=list(CONTROL_COLUMNS))
