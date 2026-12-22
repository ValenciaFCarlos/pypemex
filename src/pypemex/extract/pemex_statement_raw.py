"""Raw layer of the audited statements (PDF): every table of every page, one row per cell, not mapped.

The statements are typeset without ruling lines, so tables are found by the alignment of the words: the words of a
page are grouped into lines (same baseline) and the words of a line into cells (a gap of at least ``CELL_GAP`` points
starts a new cell). A *table* is a run of lines that holds figures in two or more cells (or a lone figure), together
with the lines between them and the short lines right above the first one (headings and wrapped column titles). Long
single-cell lines are prose and end a table. Nothing is interpreted: no label is matched, no concept assigned.

Per cell: page, table number on the page (top to bottom), row, column (columns are the horizontal extents the figures
and the first cell of each row share), the column ``header`` (the text above the first row that holds a formatted amount,
over the same columns; empty if there is none), the text as printed, the numeric value if the text is a figure, and the
unit if the page prints one (the nearest "miles de pesos" line above the figures of the table, else one inside it, else the first of the page).

What it does not find is measured, not hidden: for every page the formatted amounts (``1,234``, ``(1,234)``, ``12.5``)
in the page are counted, and those that are not inside a detected table are listed as ``lost`` lines (prose sentences with
figures, for example). The text of each PDF is read once and kept in the cache keyed by its SHA256.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

RAW_FORMAT = 11
RAW_DIR = "pemex_statements_raw"
CELL_GAP = 8.0         # points: a larger horizontal gap between two words starts a new cell
LINE_TOLERANCE = 3.0   # points: words whose tops differ by less are on the same line
BLOCK_GAP = 30.0       # points: vertical distance between two figure lines that still belong to one table
HEADER_ROWS = 8        # rows above the first amount row that may hold the column headers
HEADER_REACH = 4       # lines above the first figure line that may be the heading of the table
PROSE_WIDTH = 0.55     # a single-cell line wider than this share of the page, with PROSE_WORDS words, is prose
PROSE_WORDS = 8
JUSTIFIED_CELLS = 8     # a line of this many cells with more words than figures is a justified sentence
SENTENCE_WORDS = 6     # a cell of this many words that holds an amount is a sentence, not a row label

_FIGURE = re.compile(r"^\(?[-−–]?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+)\)?%?$")  # a formatted amount, "$" and spaces removed
_NUMERIC = re.compile(r"^\(?[-−–]?\d(?:[\d,]*\d)?(?:\.\d+)?\)?%?$")                                        # any number, a year too
_CURRENCY_MARK = re.compile(r"^(?:U\.?S\.?\$?|[$€¥£\ufffd])$")   # "$", "US$", "U.S.", a euro or yen sign (the PDF font can
# print it as U+FFFD): printed apart from the amount
_AMOUNT_WITH_SEPARATOR = re.compile(r"\d{1,3}(?:,\d{3})+")
_FIGURE_IN_TEXT = re.compile(r"(?:\$\s?)?(?:\(\s*)?[-−–]?(?:\$\s?)?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+)(?:\s*\))?%?")
_UNIT = re.compile(
    r"\b((?:miles|millones)\s+de\s+(?:pesos|d[óo]lares|euros|yenes|libras|barriles|pies\s+c[úu]bicos|unidades)[\w ]{0,20}?)"
    r"(?=\)|,|\.|\s*$|\s+(?:excepto|salvo|y\b))", re.I)
_DASHES = "-−–—"


@dataclass(frozen=True)
class RawStatementCell:
    """One cell of one table, as printed. ``value`` is None unless the text is a figure."""

    page: int           # 1-based
    table: int          # number on the page, top to bottom, 1-based
    row: int            # 1-based, within the table
    column: int         # 1-based, within the table
    header: str         # column header over this cell ('' in the header rows and when the table has none)
    text: str           # as printed (words joined by one space)
    value: float | None
    unit: str           # as printed ('' if the page prints none)
    unit_source: str    # 'above figures', 'in table', 'page' or ''
    figure: bool        # the text is a formatted amount (thousands separator or decimal point)


@dataclass
class PageStats:
    page: int
    words: int = 0
    tables: int = 0
    cells: int = 0
    figures: int = 0            # formatted amounts printed in the page
    figures_in_tables: int = 0  # ... of them inside a detected table
    lost: list[str] = field(default_factory=list)   # lines outside every table that print a formatted amount


@dataclass
class RawPdf:
    document: str
    sha256: str
    pages: list[PageStats]
    cells: list[RawStatementCell]


def _squash(text: str) -> str:
    # the "$" or "US$" and the space after it, the space inside a parenthesis ("( 180,419,837)"); other spaces keep two numbers apart
    return re.sub(r"(?:U\.?S\.?\s*)?\$\s*|^U\.?S\.?\s+|^[€¥£\ufffd]\s*(?=\d)|(?<=\()\s+|\s+(?=\))", "", text).strip()


def parse_value(text: str) -> float | None:
    """The number a cell prints, or None. Parentheses are negative; ``$`` and ``%`` are dropped; a dash alone is
    not a figure; a parenthesised one- or two-digit integer is a note reference ("(1)") and has no value."""
    s = _squash(text)
    if not s or not _NUMERIC.match(s):
        return None
    negative = (s.startswith("(") and s.endswith(")")) or s[0] in _DASHES
    body = s.strip("()").lstrip(_DASHES).rstrip("%")
    if not re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?", body):
        return None
    if s.startswith("(") and re.fullmatch(r"\d{1,2}", body):
        return None
    number = float(body.replace(",", ""))
    return -number if negative else number


def is_figure(text: str) -> bool:
    return bool(_FIGURE.match(_squash(text)))


def figures_in(text: str) -> list[str]:
    """The formatted amounts of a text, each as printed (used to count and to compare readings)."""
    return [m.group(0).strip() for m in _FIGURE_IN_TEXT.finditer(text)]


def _amount_like(word: str) -> bool:
    """A number with a thousands separator or a decimal point, even if the PDF dropped a digit of it."""
    squashed = _squash(word)   # "$19,762,208," (a comma follows) is a number inside a sentence, not a cell
    return bool(re.fullmatch(r"\(?[-−–]?\d(?:[\d,]*\d)?(?:\.\d+)?\)?%?", squashed)) and ("," in squashed or "." in squashed)


def _lines(words: list[dict]) -> list[list[dict]]:
    lines: list[list[dict]] = []
    for word in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if lines and abs(word["top"] - lines[-1][0]["top"]) <= LINE_TOLERANCE:
            lines[-1].append(word)
        else:
            lines.append([word])
    return [sorted(line, key=lambda w: w["x0"]) for line in lines]


def _cells(line: list[dict]) -> list[dict]:
    cells: list[dict] = []
    for word in line:
        last = cells[-1]["text"].split()[-1] if cells else ""
        # a currency mark ("$", "US$", "U.S.") opens the cell of its amount; two formatted amounts in a row are two cells
        joins = cells and not _CURRENCY_MARK.match(word["text"]) and not (_amount_like(last) and _amount_like(word["text"]))
        reach = 2 * CELL_GAP if cells and _CURRENCY_MARK.match(cells[-1]["text"]) else CELL_GAP   # the mark sits left of its amount
        if joins and word["x0"] - cells[-1]["x1"] < reach:
            cells[-1]["text"] += " " + word["text"]
            cells[-1]["x1"] = max(cells[-1]["x1"], word["x1"])
        else:
            cells.append({"text": word["text"], "x0": word["x0"], "x1": word["x1"]})
    return cells


def _numeric(cell: dict) -> bool:
    """A number in a cell, but not a note reference ("(1)"), which opens footnote lines and is no column."""
    squashed = _squash(cell["text"])
    return bool(_NUMERIC.match(squashed)) and not re.fullmatch(r"\(\d{1,2}\)", squashed)


def _prose(cells: list[dict], page_width: float) -> bool:
    """A long wide line of words in one cell (a sentence), not a row of figures."""
    return (len(cells) == 1 and len(cells[0]["text"].split()) >= PROSE_WORDS
            and cells[0]["x1"] - cells[0]["x0"] >= PROSE_WIDTH * page_width)


def _sentence_cell(cell: dict) -> bool:
    """Words with an amount inside them ("... por un total de $1,443,437 y"): a sentence, whose last amount the
    justified line may have pushed into a cell of its own."""
    return len(cell["text"].split()) >= SENTENCE_WORDS and bool(_AMOUNT_WITH_SEPARATOR.search(cell["text"]))


def _justified(cells: list[dict]) -> bool:
    """A justified sentence: its words are spread into many one-word cells, with more words than figures."""
    words = sum(1 for c in cells if re.search(r"[^\W\d_]{2,}", c["text"]))
    return len(cells) >= JUSTIFIED_CELLS and words > sum(1 for c in cells if _numeric(c))


def _strong(cells: list[dict]) -> bool:
    """A line of a table: figures in a row of cells, or a lone formatted amount. A number that is only part of a
    sentence ("$19,762,208,") is not a figure cell, so a justified sentence is not a table line."""
    if len(cells) == 1:
        return is_figure(cells[0]["text"])
    return (any(_numeric(c) for c in cells) and not any(_sentence_cell(c) for c in cells)
            and not _justified(cells))


def _blocks(rows: list[dict], page_width: float) -> list[tuple[int, int]]:
    """Index ranges [start, end) of the lines that make one table each."""
    strong = [i for i, r in enumerate(rows) if r["strong"]]
    blocks: list[list[int]] = []
    for i in strong:
        if blocks:
            j = blocks[-1][1] - 1
            between = rows[j + 1:i]
            gap = rows[i]["top"] - rows[j]["bottom"]
            if gap <= BLOCK_GAP and not any(_prose(r["cells"], page_width) for r in between):
                blocks[-1][1] = i + 1
                continue
        blocks.append([i, i + 1])
    out: list[tuple[int, int]] = []
    floor = 0
    for start, end in blocks:
        first = start
        while (first > floor and start - first < HEADER_REACH and not _prose(rows[first - 1]["cells"], page_width)
               and not rows[first - 1]["strong"] and rows[first]["top"] - rows[first - 1]["bottom"] <= BLOCK_GAP):
            first -= 1
        out.append((first, end))
        floor = end
    return out


def _merge(spans: list[tuple[float, float]]) -> list[tuple[float, float]]:
    merged: list[list[float]] = []
    for x0, x1 in sorted(spans):
        if merged and x0 <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], x1)
        else:
            merged.append([x0, x1])
    return [(a, b) for a, b in merged]


def _columns(rows: list[dict], data_from: int) -> list[tuple[float, float]]:
    """Horizontal extents of the columns, from every cell of the rows of two or more cells and the lone figures.

    Overlapping cells are one extent, but a long text (a rate, a title) can overlap two columns and join them. So, in
    each extent, the columns are those of the row that has the most cells there (the reference row), plus the cells of
    other rows that do not overlap any of its cells.
    """
    per_row = []
    for r in rows[data_from:]:
        if not r["strong"]:   # a wrapped label or a sentence between the rows says nothing about the columns
            continue
        cells = r["cells"]
        per_row.append([(c["x0"], c["x1"]) for c in cells if len(cells) > 1 or _numeric(c)])
    spans = [span for row in per_row for span in row] or [(c["x0"], c["x1"]) for r in rows for c in r["cells"]]
    columns: list[tuple[float, float]] = []
    for lo, hi in _merge(spans):
        inside = [[s for s in row if s[0] < hi and s[1] > lo] for row in per_row]
        reference = max(inside, key=len)
        others = [s for row in inside for s in row if not any(_overlap(r, *s) > 0 for r in reference)]
        columns += _merge(list(reference) + others)
    return columns


def _overlap(a: tuple[float, float], b0: float, b1: float) -> float:
    return min(a[1], b1) - max(a[0], b0)


def _assign(columns: list[tuple[float, float]], cells: list[dict]) -> list[int]:
    """Column of each cell of a row, left to right: the one it overlaps most, never at or before the column of the
    previous cell (two cells of a row are two columns), unless the table has no column left."""
    taken: list[int] = []
    for c in cells:
        floor = taken[-1] + 1 if taken else 0
        candidates = range(min(floor, len(columns) - 1), len(columns))
        taken.append(max(candidates, key=lambda k: (_overlap(columns[k], c["x0"], c["x1"]),
                                                    -abs((columns[k][0] + columns[k][1]) / 2 - (c["x0"] + c["x1"]) / 2))))
    return taken


def _units(rows: list[dict]) -> list[tuple[float, str]]:
    found = []
    for r in rows:
        match = _UNIT.search(" ".join(c["text"] for c in r["cells"]))
        if match:
            found.append((r["top"], " ".join(match.group(1).lower().split())))
    return found


def _table(rows: list[dict], number: int, page: int, units: list[tuple[float, str]]) -> list[RawStatementCell]:
    first_amount = next((i for i, r in enumerate(rows) if any(is_figure(c["text"]) for c in r["cells"])), 0)
    columns = _columns(rows, first_amount)
    headers = [[] for _ in columns]
    for r in rows[max(0, first_amount - HEADER_ROWS):first_amount]:
        if len(r["cells"]) < 2 and len(columns) > 1:   # a lone cell above the figures is a title, not a column header
            continue
        for c in r["cells"]:
            for k, span in enumerate(columns):
                if _overlap(span, c["x0"], c["x1"]) > 0 and c["text"] not in headers[k]:
                    headers[k].append(c["text"])
    figures_top, bottom = rows[first_amount]["top"], rows[-1]["bottom"]
    above = [u for u in units if u[0] < figures_top]    # the unit line of the heading: the last one above the first figures
    inside = [u for u in units if figures_top <= u[0] <= bottom]
    if above:
        unit, source = above[-1][1], "above figures"
    elif inside:
        unit, source = inside[0][1], "in table"
    elif units:
        unit, source = units[0][1], "page"
    else:
        unit, source = "", ""
    cells: list[RawStatementCell] = []
    for n, r in enumerate(rows, start=1):
        by_column: dict[int, list[str]] = {}
        for c, k in zip(r["cells"], _assign(columns, r["cells"]), strict=True):
            by_column.setdefault(k, []).append(c["text"])
        for k, parts in sorted(by_column.items()):
            text = " ".join(parts)
            header = "" if n <= first_amount else " ".join(headers[k])
            cells.append(RawStatementCell(page, number, n, k + 1, header, text, parse_value(text), unit, source,
                                          is_figure(text)))
    return cells


def read_page(page, number: int) -> tuple[PageStats, list[RawStatementCell]]:
    """The tables of one pdfplumber page and its figure accounting."""
    words = page.extract_words(x_tolerance=3, y_tolerance=3, keep_blank_chars=False)
    stats = PageStats(number, words=len(words))
    rows = []
    for line in _lines(words):
        cells = _cells(line)
        rows.append({"cells": cells, "top": min(w["top"] for w in line), "bottom": max(w["bottom"] for w in line),
                     "strong": _strong(cells)})
    stats.figures = sum(len(figures_in(" ".join(c["text"] for c in r["cells"]))) for r in rows)
    units = _units(rows)
    cells: list[RawStatementCell] = []
    inside: set[int] = set()
    for t, (start, end) in enumerate(_blocks(rows, float(page.width)), start=1):
        cells += _table(rows[start:end], t, number, units)
        inside.update(range(start, end))
    stats.tables = len({c.table for c in cells})
    stats.cells = len(cells)
    # figures counted by line, so the accounting is the same for the table lines and the lines left out
    stats.figures_in_tables = sum(len(figures_in(" ".join(c["text"] for c in rows[i]["cells"]))) for i in inside)
    stats.lost = [" ".join(c["text"] for c in rows[i]["cells"])[:240] for i in range(len(rows))
                  if i not in inside and figures_in(" ".join(c["text"] for c in rows[i]["cells"]))]
    return stats, cells


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def raw_cache_path(pdf_path: str | Path) -> Path:
    path = Path(pdf_path)
    return path.parent / RAW_DIR / f"{path.stem}.json"


def read_raw_pdf(pdf_path: str | Path, progress: Callable[[int, int], None] | None = None) -> RawPdf:
    """Every table of the PDF, read once and cached by SHA256 (a changed PDF or format is read again).

    ``progress(page, pages)`` is called after each page that is read (not when the cache is used).
    """
    import pdfplumber  # imported here: the rest of the library never needs it

    path = Path(pdf_path)
    digest = _sha256(path)
    cache = raw_cache_path(path)
    if cache.exists():
        try:
            saved = json.loads(cache.read_text(encoding="utf-8"))
            if saved.get("format") == RAW_FORMAT and saved.get("sha256") == digest:
                return RawPdf(saved["document"], digest, [PageStats(**p) for p in saved["pages"]],
                              [RawStatementCell(**c) for c in saved["cells"]])
        except (ValueError, KeyError, TypeError, OSError):
            pass
    stats: list[PageStats] = []
    cells: list[RawStatementCell] = []
    with pdfplumber.open(path) as pdf:
        total = len(pdf.pages)
        for number, page in enumerate(pdf.pages, start=1):
            page_stats, page_cells = read_page(page, number)
            stats.append(page_stats)
            cells += page_cells
            page.flush_cache()
            if progress:
                progress(number, total)
    result = RawPdf(path.name, digest, stats, cells)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"format": RAW_FORMAT, "document": path.name, "sha256": digest,
                                 "pages": [asdict(p) for p in stats], "cells": [asdict(c) for c in cells]},
                                ensure_ascii=False), encoding="utf-8")
    return result
