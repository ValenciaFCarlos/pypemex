"""From the raw annex cells to the unified long format, for the annex catalog.

Tables and rows are found by content. Values are kept as the annex publishes
them (MXN or USD millions); nothing is converted or calculated. ``period_type``
follows the header of each column: a quarter, a cumulative period (6 or 9
months) or a full year, and ``instant`` for a balance at a closing date.
"""
from __future__ import annotations

import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import date

import pandas as pd

from pypemex.catalog.annexes import (
    ANNEX_CONCEPTS,
    SEGMENT_KEYS,
    SEGMENT_ROWS,
    SEGMENT_TABLE_TITLE,
    SOURCE_ANNEXES,
)
from pypemex.extract.pemex_annexes import find_tables, normalize_text
from pypemex.schema import ATTRIBUTION_PEMEX, COLUMNS, make_frame

VERSION_POLICIES = ("latest", "all")

_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
    "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_MONTH = "(" + "|".join(_MONTHS) + ")"
_RANGE = re.compile(rf"^del (\d{{1,2}}) de {_MONTH} al (\d{{1,2}}) de {_MONTH}(?: de (\d{{4}}))?$")
_TO_DATE = re.compile(rf"^al (\d{{1,2}}) de {_MONTH}(?: de (\d{{4}}))?$")
_YEAR = re.compile(r"^(\d{4})(?:\.0)?$")
_UNIT = re.compile(r"^\((mxn|usd) (millones)\)$")
_DOCUMENT_PERIOD = re.compile(r"(\d)T[_ ]?(\d{2})(_?D)?", re.I)
_SHEET_REFERENCE = re.compile(r"^sheet (\d+):")

_LABEL_COLUMN = 2
_HEADER_ROWS = 14
_GROUP_KEYS = ["concept", "period_type", "period", "date", "currency", "unit"]


@dataclass(frozen=True)
class Span:
    """What a column header says about its period."""

    start_month: int | None  # None for "Al <date>" headers
    end_month: int
    end_day: int
    year: int | None = None  # only when the header itself carries the year


def parse_span(label: str) -> Span | None:
    """Read "Del 1 de enero al 31 de diciembre de" or "Al 30 de septiembre de"."""
    text = normalize_text(label)
    text = re.sub(r"\s+de$", "", text) if not re.search(r"de \d{4}$", text) else text
    match = _RANGE.match(text)
    if match:
        year = int(match.group(5)) if match.group(5) else None
        return Span(_MONTHS[match.group(2)], _MONTHS[match.group(4)], int(match.group(3)), year)
    match = _TO_DATE.match(text)
    if match:
        year = int(match.group(3)) if match.group(3) else None
        return Span(None, _MONTHS[match.group(2)], int(match.group(1)), year)
    return None


def classify_span(span: Span, year: int, kind: str) -> tuple[str, str, date] | None:
    """``(period_type, period, closing_date)`` or None when the duration is odd.

    A "Del ... al ..." header gives the duration. An "Al <date>" header over a
    flow is the year to date (cash-flow tables use it); over a balance it is a
    closing date.
    """
    last_day = min(span.end_day, monthrange(year, span.end_month)[1])
    closing = date(year, span.end_month, last_day)
    quarter = f"{year}Q{(span.end_month - 1) // 3 + 1}"
    if span.start_month is None and kind == "balance":
        year_end = (span.end_month, span.end_day) == (12, 31)
        return "instant", str(year) if year_end else quarter, closing
    months = span.end_month - (span.start_month or 1) + 1
    if months == 12:
        return "annual", str(year), closing
    if months == 3:
        return "quarter", quarter, closing
    if months in (6, 9) and (span.start_month or 1) == 1:
        return "cumulative", f"{year}-{months}M", closing
    return None


def document_rank(document: str) -> int:
    """Order of publication of an annex: later period first, audited above unaudited."""
    match = _DOCUMENT_PERIOD.search(document)
    if not match:
        return 0
    return (2000 + int(match.group(2))) * 100 + int(match.group(1)) * 10 + (1 if match.group(3) else 0)


def _year_of(cell) -> int | None:
    if cell is None:
        return None
    match = _YEAR.match(str(cell[1]).strip())
    return int(match.group(1)) if match else None


@dataclass(frozen=True)
class PeriodColumn:
    column: int
    year: int
    span: Span
    currency: str | None
    unit: str


def _carry(grid: dict, row: int, column: int, accept):
    """The nearest value at or left of ``column`` in ``row`` that ``accept`` converts, else None."""
    for c in range(column, 2, -1):
        cell = grid.get((row, c))
        if cell is not None and cell[0] == "text" and cell[1].strip():
            return accept(cell[1])
    return None


def period_columns(grid: dict) -> tuple[list[PeriodColumn], int]:
    """The columns of a periodic table (years over columns) and the header's last row.

    The year row has year-like cells; the span row above it says "Del ... al ..."
    or "Al ..."; the unit row below it says "(MXN millones)". Spans and units
    apply to the columns on their right until the next one.
    """
    width = max((c for _, c in grid), default=0)
    for row in range(1, _HEADER_ROWS):
        years = {c: _year_of(grid.get((row, c))) for c in range(3, width + 1)}
        years = {c: y for c, y in years.items() if y}
        if not years:
            continue
        span_row = next(
            (r for r in range(row - 1, 0, -1)
             if any(parse_span(cell[1]) for (rr, _), cell in grid.items()
                    if rr == r and cell[0] == "text")), None)
        if span_row is None:
            continue
        columns = []
        for c, year in sorted(years.items()):
            span = _carry(grid, span_row, c, parse_span)
            unit_text = _carry(grid, row + 1, c, lambda t: normalize_text(t))
            match = _UNIT.match(unit_text or "")
            if span is not None:
                columns.append(PeriodColumn(c, year, span, match.group(1).upper() if match else None,
                                            "millions" if match else "unknown"))
        return columns, row + 1
    return [], 0


def _sheet_grids(cells: pd.DataFrame):
    """``{(document, sheet_number): {(row, column): (cell_type, raw_value)}}``."""
    grids: dict = {}
    for r in cells.itertuples(index=False):
        grids.setdefault((r.document, int(r.sheet_number)), {})[(int(r.row), int(r.column))] = (
            r.cell_type, r.raw_value)
    return grids


def _frame_row(document, version, sheet_number, title, cell, concept, label, period, closing,
               period_type, currency, unit, value) -> dict:
    return {
        "date": closing.isoformat(), "period": period, "period_type": period_type,
        "concept": concept, "original_label": label, "unit": unit, "currency": currency,
        "value": float(value), "source": SOURCE_ANNEXES, "document": document,
        "page_or_table": f"sheet {sheet_number}: {title} | {cell}", "version": version,
        "derived": False, "attribution": ATTRIBUTION_PEMEX,
    }


def _periodic_rows(document, version, number, title, grid, concept, counter) -> list[dict]:
    columns, header_end = period_columns(grid)
    if not columns:
        return []
    from pypemex.extract.pemex_annexes import cell_name

    pattern = re.compile(concept.row_label)
    rows = []
    for row in range(header_end + 1, max((r for r, _ in grid), default=0) + 1):
        label = grid.get((row, _LABEL_COLUMN))
        if label is None or label[0] != "text" or not pattern.match(normalize_text(label[1])):
            continue
        for column in columns:
            cell = grid.get((row, column.column))
            if cell is None or cell[0] != "number":
                continue
            classified = classify_span(column.span, column.year, concept.kind)
            if classified is None:
                counter[0] += 1
                continue
            period_type, period, closing = classified
            rows.append(_frame_row(
                document, version, number, title, cell_name(row, column.column), concept.canonical_name,
                label[1].strip(), period, closing, period_type, column.currency, column.unit, cell[1]))
        return rows  # the first matching row of the table
    return rows


def _segment_rows(document, version, number, title, grid, counter) -> list[dict]:
    from pypemex.extract.pemex_annexes import cell_name

    header = next((r for r in range(1, _HEADER_ROWS)
                   if sum(1 for (rr, c), v in grid.items() if rr == r and c >= 3 and v[0] == "text") >= 3), None)
    if header is None:
        return []
    segments = {c: v[1].strip() for (r, c), v in grid.items() if r == header and c >= 3 and v[0] == "text"}
    unit_text = next((normalize_text(v[1]) for (r, c), v in sorted(grid.items())
                      if header < r <= header + 2 and c >= 3 and v[0] == "text"
                      and _UNIT.match(normalize_text(v[1]))), "")
    unit = _UNIT.match(unit_text)
    currency, unit_name = (unit.group(1).upper(), "millions") if unit else (None, "unknown")
    block_span = None
    rows, seen = [], set()
    for row in range(header + 1, max(r for r, _ in grid) + 1):
        label = grid.get((row, _LABEL_COLUMN))
        if label is None or label[0] != "text":
            continue
        span = parse_span(label[1])
        if span is not None and span.year is not None:
            block_span = span
            seen = set()
            continue
        if block_span is None:
            continue
        for concept, _, pattern in SEGMENT_ROWS:
            if concept in seen or not re.match(pattern, normalize_text(label[1])):
                continue
            seen.add(concept)
            classified = classify_span(block_span, block_span.year, "flow")
            if classified is None:
                counter[0] += 1
                continue
            period_type, period, closing = classified
            for column, segment in segments.items():
                cell = grid.get((row, column))
                if cell is None or cell[0] != "number":
                    continue
                key = SEGMENT_KEYS.get(normalize_text(segment)) or re.sub(
                    r"[^a-z0-9]+", "_", normalize_text(segment)).strip("_")
                rows.append(_frame_row(
                    document, version, number, title, cell_name(row, column), f"{concept}|{key}",
                    f"{label[1].strip()} | {segment}", period, closing, period_type, currency,
                    unit_name, cell[1]))
    return rows


def normalize_annexes(
    cells: pd.DataFrame,
    version_policy: str = "latest",
    versions: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Map the raw cells of the annexes to the unified long format.

    ``version_policy``: ``"all"`` keeps what every annex says; ``"latest"``
    keeps, per concept, period and currency, the most recently published annex
    (later period first, audited above unaudited). ``versions`` maps a document
    name to its manifest version; default is the file name without extension.
    Column headers whose duration fits no period type are left out and counted
    in ``frame.attrs["unclassified_columns"]``.
    """
    if version_policy not in VERSION_POLICIES:
        raise ValueError(f"version_policy must be one of {VERSION_POLICIES}, got {version_policy!r}")
    versions = versions or {}
    tables = find_tables(cells)
    titles = {(t.document, int(t.sheet_number)): t.title for t in tables.itertuples(index=False)}
    grids = _sheet_grids(cells)
    rows: list[dict] = []
    counter = [0]
    for (document, number), grid in grids.items():
        title = titles.get((document, number), "")
        normalized_title = normalize_text(title)
        version = versions.get(document) or re.sub(r"\.xlsx?$", "", document, flags=re.I)
        for concept in ANNEX_CONCEPTS:
            if re.match(concept.table_title, normalized_title):
                rows += _periodic_rows(document, version, number, title, grid, concept, counter)
        if re.match(SEGMENT_TABLE_TITLE, normalized_title):
            rows += _segment_rows(document, version, number, title, grid, counter)
    frame = make_frame(rows)
    if not frame.empty:
        frame = frame.drop_duplicates(subset=_GROUP_KEYS + ["document"])
        if version_policy == "latest":
            rank = frame["document"].map(document_rank)
            frame = frame[rank == rank.groupby([frame[k] for k in _GROUP_KEYS], dropna=False).transform("max")]
    frame = frame.assign(_rank=frame["document"].map(document_rank).astype("int64"))
    frame = frame.sort_values(_GROUP_KEYS + ["_rank", "document"]).drop(columns="_rank")
    frame = frame.reset_index(drop=True)[list(COLUMNS)]
    frame.attrs["unclassified_columns"] = counter[0]
    return frame
