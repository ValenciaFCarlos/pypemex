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
    EXPOSURE_CONCEPT,
    EXPOSURE_GROUPS,
    EXPOSURE_ROWS,
    EXPOSURE_TABLE_TITLE,
    MATURITY_CONCEPT,
    MATURITY_DENOMINATIONS,
    MATURITY_TABLE_TITLE,
    MATURITY_TOTAL_LABEL,
    SEGMENT_KEYS,
    SEGMENT_ROWS,
    SEGMENT_TABLE_TITLE,
    SOURCE_ANNEXES,
)
from pypemex.catalog.annex_tables import ANNEX_TABLES, AnnexTable
from pypemex.extract.pemex_annexes import find_tables, normalize_text
from pypemex.normalize.annex_units import fill_unknown_units, text_grid, unit_key
from pypemex.normalize.cutoff import downloaded_on
from pypemex.schema import ATTRIBUTION_PEMEX, COLUMNS, make_frame

VERSION_POLICIES = ("latest", "all")

_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
    "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_MONTH = "(" + "|".join(_MONTHS) + ")"
_MONTHS_EN = {"january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "august": 8,
              "september": 9, "october": 10, "november": 11, "december": 12}
_AS_OF = re.compile(r"^as of (" + "|".join(_MONTHS_EN) + r") (\d{1,2}),?(?: (\d{4}))?$")  # 4T23_D prints this table in English
_RANGE = re.compile(rf"^del (\d{{1,2}}) de {_MONTH} al (\d{{1,2}}) de {_MONTH}(?: de (\d{{4}}))?$")
_TO_DATE = re.compile(rf"^al (\d{{1,2}}) de {_MONTH}(?: de (\d{{4}}))?$")
_YEAR = re.compile(r"^(\d{4})(?:\.0)?$")
_UNIT = re.compile(r"^\((mxn|usd) (millones)\)$")
_UNIT_PER_BOE = re.compile(r"^\(usd/(boe|bpce)\)$")  # "bpce" is the older spelling of the same unit
_DOCUMENT_PERIOD = re.compile(r"(\d)T[_ ]?(\d{2})(_?D)?", re.I)
_DOCUMENT_DATE = re.compile(r"^(\d{2})(\d{2})\d{2}_")
_SHEET_REFERENCE = re.compile(r"^sheet (\d+):")
_CELL_OF_ROW = re.compile(r"^sheet \d+: .* \| ([A-Z]+[0-9]+)(?: \| .*)?$")
_SHEET_TITLE = re.compile(r"^sheet (\d+): (.*) \| [A-Z]+\d+(?: \| .*)?$")
_BUCKET_YEAR = re.compile(r"^(\d{4})(?:\.0)?$")
_BUCKET_RANGE = re.compile(rf"^{_MONTH} ?(\d{{4}}) - {_MONTH} ?(\d{{4}})$")
_BUCKET_OPEN = re.compile(rf"^{_MONTH} ?(\d{{4}}) en adelante$")

_LABEL_COLUMN = 2
_HEADER_ROWS = 14
YEAR_SHIFT_NOTE = ("NOTE year shift: the annex prints this year one off from its data (the figure equals the figure "
                   "that the other annexes print for the adjacent year); value and period kept as printed, not corrected")
_SHIFT_TOLERANCE = 1e-6  # relative; the same figure differs by about 1e-10 between annexes
_GROUP_KEYS = ["concept", "period_type", "period", "date", "currency", "unit"]


@dataclass(frozen=True)
class Span:
    """What a column header says about its period."""

    start_month: int | None  # None for "Al <date>" headers
    end_month: int
    end_day: int
    year: int | None = None  # only when the header itself carries the year
    start_day: int = 1


def parse_span(label: str) -> Span | None:
    """Read "Del 1 de enero al 31 de diciembre de" or "Al 30 de septiembre de"."""
    text = normalize_text(label)
    text = re.sub(r"\s+de$", "", text) if not re.search(r"de \d{4}$", text) else text
    match = _RANGE.match(text)
    if match:
        year = int(match.group(5)) if match.group(5) else None
        return Span(_MONTHS[match.group(2)], _MONTHS[match.group(4)], int(match.group(3)), year,
                    int(match.group(1)))
    match = _TO_DATE.match(text)
    if match:
        year = int(match.group(3)) if match.group(3) else None
        return Span(None, _MONTHS[match.group(2)], int(match.group(1)), year)
    match = _AS_OF.match(text.rstrip(","))
    if match:
        year = int(match.group(3)) if match.group(3) else None
        return Span(None, _MONTHS_EN[match.group(1)], int(match.group(2)), year)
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
    if span.start_day != 1:
        return None  # e.g. Deer Park, "Del 20 de enero al ...": not a calendar period, not guessed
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
        # F30: the workbooks of 2010-2016 are named after their closing date (101231_tablas_e.xls = 31 December 2010)
        dated = _DOCUMENT_DATE.match(document)
        if dated:
            return (2000 + int(dated.group(1))) * 100 + ((int(dated.group(2)) - 1) // 3 + 1) * 10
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
            per_boe = _UNIT_PER_BOE.match(unit_text or "")
            if span is not None:
                columns.append(PeriodColumn(
                    c, year, span, "USD" if per_boe else match.group(1).upper() if match else None,
                    "USD/boe" if per_boe else "millions" if match else "unknown"))
        # Tables of operations print no unit row: the row under the years is then already a data row (it has a label).
        below = grid.get((row + 1, _LABEL_COLUMN))
        return columns, row if below is not None and below[0] == "text" and below[1].strip() else row + 1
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
    after = re.compile(concept.after) if concept.after else None
    rows = []
    for row in range(header_end + 1, max((r for r, _ in grid), default=0) + 1):
        label = grid.get((row, _LABEL_COLUMN))
        if label is None or label[0] != "text":
            continue
        if after is not None:
            after = None if after.match(normalize_text(label[1])) else after
            continue
        if not pattern.match(normalize_text(label[1])):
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
            known = column.unit != "unknown"  # the unit the header prints wins over the concept's
            rows.append(_frame_row(
                document, version, number, title, cell_name(row, column.column), concept.canonical_name,
                label[1].strip(), period, closing, period_type,
                column.currency if known else concept.currency or None,
                column.unit if known else concept.unit or "unknown", cell[1]))
        return rows  # the first matching row of the table
    return rows


_QUARTER = re.compile(r"^([1-4])t$")


def _quarter_columns(document, grid, counter, allow_shifted=False):
    """``(year_row, {column: (period_type, period, closing_date)})`` of a table with a year over each group of columns
    and ``1T..4T`` below it, or None (no such header, or the table prints every year one behind its data)."""
    width = max((c for _, c in grid), default=0)
    year_row = next((r for r in range(1, _HEADER_ROWS)
                     if sum(1 for c in range(3, width + 1) if _year_of(grid.get((r, c)))) >= 3
                     and any(grid.get((r + 1, c)) and _QUARTER.match(normalize_text(grid[(r + 1, c)][1]))
                             for c in range(3, width + 1))), None)
    if year_row is None:
        return None
    labels = {}
    for c in range(3, width + 1):
        year = next((_year_of(grid.get((year_row, k))) for k in range(c, 2, -1) if _year_of(grid.get((year_row, k)))), None)
        quarter = grid.get((year_row + 1, c))
        match = _QUARTER.match(normalize_text(quarter[1])) if quarter and quarter[0] == "text" else None
        if match and year:
            q = int(match.group(1))
            labels[c] = ("quarter", f"{year}Q{q}", date(year, 3 * q, monthrange(year, 3 * q)[1]))
        elif _year_of(grid.get((year_row, c))):
            year = _year_of(grid.get((year_row, c)))
            labels[c] = ("annual", str(year), date(year, 12, 31))
    expected = _DOCUMENT_PERIOD.search(document)
    # The annexes print 1T..4T over every year, also over the quarters that have not happened yet, and fill those columns
    # with zeros: a quarter column after the last one that holds a figure other than zero is not data and is dropped.
    nonzero = {c for (r, c), cell in grid.items() if r > year_row + 1 and cell[0] == "number" and float(cell[1]) != 0.0}
    last = max((c for c, (t, _, _) in labels.items() if t == "quarter" and c in nonzero), default=None)
    if last is not None:
        labels = {c: label for c, label in labels.items() if label[0] != "quarter" or c <= last}
    quarters = [p for t, p, _ in labels.values() if t == "quarter"]
    if (expected and quarters and max(quarters) != f"{2000 + int(expected.group(2))}Q{expected.group(1)}"
            and not allow_shifted):
        # The last quarter the table labels is not the quarter of the file (1T26 and 3T26 print every year one
        # behind their data: docs/known_differences.md). Not mapped, not corrected. ``allow_shifted`` is for the
        # shift report, which counts the rows the table would have delivered.
        counter[0] += 1
        return None
    return year_row, labels


def _quarter_rows(document, version, number, title, grid, concept, counter, allow_shifted=False) -> list[dict]:
    """Tables with a year over each group of columns and ``1T..4T`` below it (production by block or asset).

    A column with a quarter label is that quarter of the nearest year to its left; a column with a year and no
    quarter label is the year (the older columns of the table). The unit row is not read: the concept gives it.
    """
    from pypemex.extract.pemex_annexes import cell_name

    header = _quarter_columns(document, grid, counter, allow_shifted)
    if header is None:
        return []
    year_row, labels = header
    pattern = re.compile(concept.row_label)
    for row in range(year_row + 2, max(r for r, _ in grid) + 1):
        label = grid.get((row, _LABEL_COLUMN))
        if label is None or label[0] != "text" or not pattern.match(normalize_text(label[1])):
            continue
        rows = []
        for column, (period_type, period, closing) in sorted(labels.items()):
            cell = grid.get((row, column))
            if cell is not None and cell[0] == "number":
                rows.append(_frame_row(
                    document, version, number, title, cell_name(row, column), concept.canonical_name,
                    label[1].strip(), period, closing, period_type, concept.currency or None,
                    concept.unit or "unknown", cell[1]))
        return rows
    return []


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


def maturity_bucket(label: str) -> str | None:
    """A maturity row label as ISO months: ``2026-01_2026-12``, ``2030-01_onward`` or ``year_2025``."""
    text = normalize_text(label)
    match = _BUCKET_YEAR.match(text)
    if match:
        return f"year_{match.group(1)}"
    match = _BUCKET_RANGE.match(text)
    if match:
        return (f"{match.group(2)}-{_MONTHS[match.group(1)]:02d}_"
                f"{match.group(4)}-{_MONTHS[match.group(3)]:02d}")
    match = _BUCKET_OPEN.match(text)
    if match:
        return f"{match.group(2)}-{_MONTHS[match.group(1)]:02d}_onward"
    return None


def _document_quarter(document: str) -> tuple[int, int] | None:
    """``(quarter, year)`` of an annex from its name: ``Anexos 4T25D.xls`` or the closing date of ``141231_anexos_e.xls``."""
    named = _DOCUMENT_PERIOD.search(document)
    if named:
        return int(named.group(1)), 2000 + int(named.group(2))
    dated = _DOCUMENT_DATE.match(document)
    return ((int(dated.group(2)) - 1) // 3 + 1, 2000 + int(dated.group(1))) if dated else None


def _label_text(cell) -> str | None:
    """A row label; a bare year printed as a number (``2020.0``) counts as text."""
    if cell is None:
        return None
    if cell[0] == "number":
        return f"{float(cell[1]):.0f}"
    return cell[1].strip() if cell[0] == "text" and cell[1].strip() else None


def _maturity_rows(document, version, number, title, grid, counter) -> list[dict]:
    """Maturities of the financial debt: one row per published cell and unit column.

    The header gives only "Al 31 de diciembre de": the year is the one in the
    workbook name, and the table is kept only when the header's day and month
    are the end of that quarter. Nothing is summed: subtotals are the printed ones.
    """
    from pypemex.extract.pemex_annexes import cell_name

    document_period = _document_quarter(document)
    span = next((parse_span(v[1]) for (r, c), v in sorted(grid.items())
                 if r < _HEADER_ROWS and c >= 3 and v[0] == "text" and parse_span(v[1])), None)
    units = {}
    unit_row = None
    for (r, c), v in sorted(grid.items()):
        if r >= _HEADER_ROWS or c < 3 or v[0] != "text":
            continue
        match = _UNIT.match(normalize_text(v[1]))
        # the 2013 annexes print "(Ps. MM)" and "(U.S.$MM)"
        legacy = unit_key(v[1]) if not match and re.match(r"^\s*\(.*\)\s*$", v[1]) else ""
        if match or legacy.startswith("millions|"):
            units[c] = match.group(1).upper() if match else legacy.split("|")[1].upper()
            unit_row = r if unit_row is None else unit_row
    if document_period is None or span is None or span.start_month is not None or not units:
        counter[0] += 1
        return []
    quarter, year = document_period
    if span.end_month != 3 * quarter or span.end_day != monthrange(year, span.end_month)[1]:
        counter[0] += 1
        return []
    period_type, period, closing = classify_span(span, year, "balance")
    rows, block = [], None
    for row in range(unit_row + 1, max(r for r, _ in grid) + 1):
        label = _label_text(grid.get((row, _LABEL_COLUMN)))
        if label is None:
            continue
        key = normalize_text(label)
        if key in MATURITY_DENOMINATIONS:
            block, part = MATURITY_DENOMINATIONS[key], "total"
        elif re.match(MATURITY_TOTAL_LABEL, key):
            block, part = "total", "total"
        elif block is None or block == "total":
            continue
        else:
            part = maturity_bucket(label)
            if part is None:
                counter[0] += 1
                continue
        for column, currency in sorted(units.items()):
            cell = grid.get((row, column))
            if cell is None or cell[0] != "number":
                continue
            rows.append(_frame_row(
                document, version, number, title, cell_name(row, column),
                f"{MATURITY_CONCEPT}|{block}|{part}", label, period, closing, period_type,
                currency, "millions", cell[1]))
    return rows


def _exposure_rows(document, version, number, title, grid, counter) -> list[dict]:
    """Shares of the principal of the financial debt, delivered in percent (the cell times 100)."""
    from pypemex.extract.pemex_annexes import cell_name

    columns, header_end = period_columns(grid)
    if not columns:
        return []
    groups = {}
    for column in columns:
        printed = _carry(grid, header_end, column.column, lambda text: text.strip())
        groups[column.column] = (EXPOSURE_GROUPS.get(normalize_text(printed or "")), printed)
    rows = []
    for row in range(header_end + 1, max(r for r, _ in grid) + 1):
        label = _label_text(grid.get((row, _LABEL_COLUMN)))
        if label is None or label.startswith("("):
            continue
        item = EXPOSURE_ROWS.get(normalize_text(label)) or re.sub(r"[^a-z0-9]+", "_", normalize_text(label)).strip("_")
        for column in columns:
            group, printed = groups[column.column]
            cell = grid.get((row, column.column))
            if cell is None or cell[0] != "number" or group is None or (group != "by_currency" and item != "total"):
                continue
            classified = classify_span(column.span, column.year, "balance")
            if classified is None:
                counter[0] += 1
                continue
            period_type, period, closing = classified
            concept = f"{EXPOSURE_CONCEPT}|{group}|{item if group == 'by_currency' else 'total'}"
            rows.append(_frame_row(
                document, version, number, title, cell_name(row, column.column), concept,
                f"{label} | {printed}", period, closing, period_type, None, "percent", float(cell[1]) * 100))
    return rows


_NOTE_ROW = re.compile(r"^\(\d+\)|^(nota|notas|fuente|note|source)\b")
_UNITS = ("mbd|mbpced|mmbpced|mmbpce|mmpcd|mpcd|mt|mmt|km2?|mmb|mmbarriles|mmbtu|mmmbtu|pj|%|"
          "(?:mxn|usd) ?/ ?\\w+|(?:mxn|usd) millones")
_LABEL_UNIT = re.compile(rf"\(({_UNITS})\)(?:\s*\(\d+\))*\s*$", re.I)
_TRAILING_MARKS = re.compile(r"(?:\s*\(\d+\))+$")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def _row_name(label: str, rules) -> tuple[str, str]:
    """``(English name, or the slug of the printed label, and the unit the label prints or "")``."""
    found = _LABEL_UNIT.search(label.strip())
    unit = re.sub(r"\s+", "", found.group(1)) if found and "/" in found.group(1) else found.group(1) if found else ""
    key = _TRAILING_MARKS.sub("", normalize_text(label))
    key = _TRAILING_MARKS.sub("", re.sub(rf"\(({_UNITS})\)$", "", key)).strip()
    for pattern, name in rules:
        if re.match(pattern, key):
            return name, unit
    return _slug(key), unit


def _heading(grid, row) -> str | None:
    """The text of a row that prints no figure (a heading), read from the first two columns."""
    for column in (_LABEL_COLUMN, 1):
        cell = grid.get((row, column))
        if cell is not None and cell[0] == "text" and cell[1].strip():
            text = normalize_text(cell[1])
            return None if _NOTE_ROW.match(text) or len(text) > 90 else text
    return None


def _table_rows(document, version, number, title, grid, table: AnnexTable, taken: set, counter) -> list[dict]:
    """Every row of a registered table (``catalog.annex_tables``) that prints a figure under a period column."""
    from pypemex.extract.pemex_annexes import cell_name

    labels, by_column = {}, {}
    if table.layout == "quarters":
        header = _quarter_columns(document, grid, counter)
        if header is None:
            return []
        header_end, labels = header[0] + 1, header[1]
        columns = list(labels)
    else:
        found, header_end = period_columns(grid)
        if not found:
            return []
        columns = [c.column for c in found]
        by_column = {c.column: c for c in found}
    width = max((c for _, c in grid), default=0)
    rows, used, section, carried, skipped = [], {}, None, "", set()
    for row in range(header_end + 1, max((r for r, _ in grid), default=0) + 1):
        label = grid.get((row, _LABEL_COLUMN))
        numbers = [c for c in columns if grid.get((row, c)) is not None and grid[(row, c)][0] == "number"]
        if not numbers:
            if any(grid.get((row, c)) is not None for c in range(3, width + 1)):
                continue  # a row with something other than a figure under the period columns ("N/A", a note) is no heading
            heading = _heading(grid, row)
            if heading:
                section = next((name for pattern, name in table.sections if re.match(pattern, heading)), _slug(heading))
            continue
        if label is None or label[0] != "text" or not label[1].strip() or _NOTE_ROW.match(normalize_text(label[1])):
            continue
        name, printed_unit = _row_name(label[1], table.names)
        opens = next((block for pattern, block in table.sections if re.match(pattern, normalize_text(label[1]))), None)
        if printed_unit:
            carried = printed_unit
        ratio = " / " in label[1]
        concept = "|".join(x for x in (table.key, None if opens is not None else section, name) if x)
        pending = []
        for column in numbers:
            ref = cell_name(row, column)
            if ref in taken:
                continue
            if table.layout == "quarters":
                period_type, period, closing = labels[column]
                currency, unit = None, printed_unit or table.unit or "unknown"
            else:
                col = by_column[column]
                classified = classify_span(col.span, col.year, table.kind)
                if classified is None:
                    if column not in skipped:  # a column counts once per table, not once per row
                        skipped.add(column)
                        counter[0] += 1
                    continue
                period_type, period, closing = classified
                # The unit a row prints in its own label wins over the header's; then the header's; then the rows above.
                unit = printed_unit or (col.unit if col.unit != "unknown" else "") or (
                    "ratio" if ratio else carried if table.carry_unit else "") or table.unit or "unknown"
                currency = col.currency if unit == col.unit else None
                if re.match(r"^(mxn|usd) millones$", unit, re.I):
                    currency, unit = unit[:3].upper(), "millions"
                elif re.match(r"^(mxn|usd) ?/", unit, re.I):
                    currency = unit[:3].upper()
            pending.append(_frame_row(document, version, number, title, ref, concept, label[1].strip(), period, closing,
                                      period_type, currency, unit, grid[(row, column)][1]))
        if not pending:
            if opens is not None:
                section = opens or None
            continue
        used[concept] = used.get(concept, 0) + 1
        if used[concept] > 1:
            for item in pending:
                item["concept"] = f"{concept}|{used[concept]}"
        rows += pending
        if opens is not None:  # a row that opens a block (sales in Mexico, exports): the rows below belong to it
            section = opens or None
    return rows


def _annex_rows(cells: pd.DataFrame, versions: dict[str, str]) -> tuple[list[dict], int]:
    """Every mapped row of the annexes (all versions) and the count of columns or tables left out."""
    tables = find_tables(cells)
    titles = {(t.document, int(t.sheet_number)): t.title for t in tables.itertuples(index=False)}
    grids = _sheet_grids(cells)
    rows: list[dict] = []
    counter = [0]
    for (document, number), grid in grids.items():
        title = titles.get((document, number), "")
        normalized_title = normalize_text(title)
        sheet_start = len(rows)
        version = versions.get(document) or re.sub(r"\.xlsx?$", "", document, flags=re.I)
        for concept in ANNEX_CONCEPTS:
            if re.match(concept.table_title, normalized_title):
                reader = _quarter_rows if concept.layout == "quarters" else _periodic_rows
                rows += reader(document, version, number, title, grid, concept, counter)
        if re.match(SEGMENT_TABLE_TITLE, normalized_title):
            rows += _segment_rows(document, version, number, title, grid, counter)
        if re.match(MATURITY_TABLE_TITLE, normalized_title):
            rows += _maturity_rows(document, version, number, title, grid, counter)
        if re.match(EXPOSURE_TABLE_TITLE, normalized_title):
            rows += _exposure_rows(document, version, number, title, grid, counter)
        for table in ANNEX_TABLES:
            if re.match(table.table_title, normalized_title):
                taken = {m.group(1) for r in rows[sheet_start:] if (m := _CELL_OF_ROW.match(r["page_or_table"]))}
                # a column already counted by the curated concepts of the same table is not counted twice
                curated = any(re.match(c.table_title, normalized_title) for c in ANNEX_CONCEPTS)
                rows += _table_rows(document, version, number, title, grid, table, taken, [0] if curated else counter)
                break
        fill_unknown_units(rows[sheet_start:], text_grid(grid))   # F30: a unit the sheet prints for the figure but no reader read
    return rows, counter[0]


def _adjacent_periods(period_type: str, period: str) -> list[str]:
    """The same period one year before and one year after (annual ``2023``, quarter ``2023Q1``)."""
    if period_type == "annual" and period.isdigit():
        return [str(int(period) - 1), str(int(period) + 1)]
    match = re.match(r"^(\d{4})(Q[1-4])$", period)
    if period_type == "quarter" and match:
        return [f"{int(match.group(1)) + d}{match.group(2)}" for d in (-1, 1)]
    return []


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= _SHIFT_TOLERANCE * max(abs(a), abs(b), 1.0)


def shifted_row_indexes(rows: list[dict]) -> set[int]:
    """Positions of the rows whose figure equals the adjacent year in the other annexes and not the printed one.

    Only the quarters-layout concepts (production by block and by asset) are tested. A row is a candidate when other
    annexes print its concept and period with a different figure, and one of them prints this figure for the year
    before or after. When two annexes accuse each other (A matches B's adjacent year and B matches A's), the one
    contradicted by more annexes at its printed period is the one marked; a tie marks both. Nothing is corrected:
    the caller only marks the rows.
    """
    layout = {c.canonical_name for c in ANNEX_CONCEPTS if c.layout == "quarters"}
    values: dict[tuple, list[tuple[int, str, float]]] = {}
    for index, row in enumerate(rows):
        if row["concept"] in layout:
            values.setdefault((row["concept"], row["currency"], row["period_type"], row["period"]), []).append(
                (index, row["document"], row["value"]))
    candidates: dict[int, tuple[int, list[int]]] = {}  # row -> (annexes contradicting it, rows that match an adjacent year)
    for index, row in enumerate(rows):
        if row["concept"] not in layout:
            continue
        key = (row["concept"], row["currency"], row["period_type"])
        printed = [v for _, d, v in values.get((*key, row["period"]), []) if d != row["document"]]
        if not printed or any(_close(row["value"], v) for v in printed):
            continue
        matches = [i for other in _adjacent_periods(row["period_type"], row["period"])
                   for i, d, v in values.get((*key, other), []) if d != row["document"] and _close(row["value"], v)]
        if matches:
            candidates[index] = (len(printed), matches)
    return {i for i, (count, matches) in candidates.items()
            if all(m not in candidates or candidates[m][0] <= count for m in matches)}


def _sheet_column(row: dict) -> tuple[str, str, str]:
    """``(document, sheet number, column letters)`` of the cell a mapped row points at."""
    sheet = _SHEET_REFERENCE.match(row["page_or_table"]).group(1)
    return row["document"], sheet, re.sub(r"\d+", "", _CELL_OF_ROW.match(row["page_or_table"]).group(1))


def _mark_year_shifts(rows: list[dict]) -> int:
    """Append ``YEAR_SHIFT_NOTE`` to ``page_or_table`` of the shifted rows; return how many."""
    shifted = shifted_row_indexes(rows)
    columns = set()
    for index in shifted:
        columns.add(_sheet_column(rows[index]))
        rows[index]["page_or_table"] += f" | {YEAR_SHIFT_NOTE}"
    # F27: the other rows of a block or asset table, in the same column of the same sheet, print the same shifted year.
    prefixes = tuple(f"{t.key}|" for t in ANNEX_TABLES if t.layout == "quarters")
    for row in rows:
        if (row["concept"].startswith(prefixes) and "NOTE year shift" not in row["page_or_table"]
                and _sheet_column(row) in columns):
            row["page_or_table"] += f" | {YEAR_SHIFT_NOTE}"
    return len(shifted)


YEAR_SHIFT_COLUMNS = ("document", "sheet_number", "table", "rule", "printed", "expected", "rows_affected", "delivered",
                      "note")


def year_shift_report(cells: pd.DataFrame, versions: dict[str, str] | None = None) -> pd.DataFrame:
    """The tables and rows whose printed years do not match their data, one line per table and rule.

    Rule ``table_period``: the last quarter a table labels is not the quarter of the file name (1T26, 3T26); the
    table is not mapped and ``rows_affected`` is what it would have delivered. Rule ``adjacent_year_value``: rows
    delivered whose figure equals what the other annexes print for the adjacent year and not for the printed one
    (1T25); they carry ``YEAR_SHIFT_NOTE`` in ``page_or_table``. Nothing is corrected.
    """
    tables = find_tables(cells)
    titles = {(t.document, int(t.sheet_number)): t.title for t in tables.itertuples(index=False)}
    out = []
    for (document, number), grid in _sheet_grids(cells).items():
        title = titles.get((document, number), "")
        for concept in (c for c in ANNEX_CONCEPTS if c.layout == "quarters"):
            if not re.match(concept.table_title, normalize_text(title)):
                continue
            if _quarter_rows(document, "", number, title, grid, concept, [0]):
                continue  # delivered: the quarter check passed (or the table is empty)
            candidate = _quarter_rows(document, "", number, title, grid, concept, [0], allow_shifted=True)
            if not candidate:
                continue
            expected = _DOCUMENT_PERIOD.search(document)
            out.append({
                "document": document, "sheet_number": number, "table": title, "rule": "table_period",
                "printed": max(r["period"] for r in candidate if r["period_type"] == "quarter"),
                "expected": f"{2000 + int(expected.group(2))}Q{expected.group(1)}",
                "rows_affected": len(candidate), "delivered": "no (table not mapped)",
                "note": "the last quarter printed is not the quarter of the file: every year is one behind its data",
            })
    rows, _ = _annex_rows(cells, {})
    counts: dict[tuple, int] = {}
    for index in shifted_row_indexes(rows):
        sheet, title = _SHEET_TITLE.match(rows[index]["page_or_table"]).groups()
        key = (rows[index]["document"], int(sheet), title)
        counts[key] = counts.get(key, 0) + 1
    for (document, number, title), count in sorted(counts.items()):
        out.append({"document": document, "sheet_number": number, "table": title, "rule": "adjacent_year_value",
                    "printed": "", "expected": "", "rows_affected": count, "delivered": "yes, with note",
                    "note": YEAR_SHIFT_NOTE})
    return pd.DataFrame(out, columns=list(YEAR_SHIFT_COLUMNS))


def select_versions(frame: pd.DataFrame, version_policy: str = "latest") -> pd.DataFrame:
    """Apply ``version_policy`` to rows holding what every annex says: ``"latest"`` keeps, per concept, period and
    currency, the most recently published annex (later period first, audited above unaudited). The result is sorted and
    its index reset."""
    if version_policy not in VERSION_POLICIES:
        raise ValueError(f"version_policy must be one of {VERSION_POLICIES}, got {version_policy!r}")
    if not frame.empty:
        frame = frame.drop_duplicates(subset=_GROUP_KEYS + ["document"])
        if version_policy == "latest":
            rank = frame["document"].map(document_rank)
            frame = frame[rank == rank.groupby([frame[k] for k in _GROUP_KEYS], dropna=False).transform("max")]
    frame = frame.assign(_rank=frame["document"].map(document_rank).astype("int64"))
    frame = frame.sort_values(_GROUP_KEYS + ["_rank", "document"]).drop(columns="_rank")
    return frame.reset_index(drop=True)[list(COLUMNS)]


def normalize_annexes(
    cells: pd.DataFrame,
    version_policy: str = "latest",
    versions: dict[str, str] | None = None,
    downloads: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Map the raw cells of the annexes to the unified long format.

    ``version_policy``: ``"all"`` keeps what every annex says; ``"latest"``
    keeps, per concept, period and currency, the most recently published annex
    (later period first, audited above unaudited). ``versions`` maps a document
    name to its manifest version; default is the file name without extension. ``downloads`` maps it to its
    manifest ``download_date`` (the ``cutoff_date`` of its rows; NaT without it).
    Column headers whose duration fits no period type are left out and counted
    in ``frame.attrs["unclassified_columns"]``. A row whose printed year is one
    off from its data (``YEAR_SHIFT_NOTE``) keeps its value and period and
    carries the note in ``page_or_table``; ``frame.attrs["year_shift_rows"]``
    counts them before ``version_policy`` filters.
    """
    if version_policy not in VERSION_POLICIES:
        raise ValueError(f"version_policy must be one of {VERSION_POLICIES}, got {version_policy!r}")
    rows, unclassified = _annex_rows(cells, versions or {})
    shifted = _mark_year_shifts(rows)
    frame = make_frame(rows)
    frame["cutoff_date"] = downloaded_on(frame["document"], downloads)
    frame = select_versions(frame, version_policy)
    frame.attrs["unclassified_columns"] = unclassified
    frame.attrs["year_shift_rows"] = shifted
    return frame
