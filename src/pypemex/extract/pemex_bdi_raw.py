"""Raw layer of the BDI: every figure of every exported table, one row per cell, nothing mapped.

``extract/pemex_bdi.py`` reads the eight mapped tables and refuses what it does not recognise (a concept must be
unique, units come from the table). This module is the opposite choice for the exhaustive layer (F20): it keeps what
is printed. A row is identified by its line in the CSV, so a label repeated under another heading (the blocks of
``IVOLXCO``) is not a conflict; the headings above a row are kept as printed in ``section``; the unit is the one the
table prints, and a row that prints its own unit in its label ("Gas natural (MMpcd)") says so. Nothing is summed,
converted, mapped to a concept or guessed; ``N/D`` is not a cell.

Every table ends in one of three states (``classify``): READ (every printed figure became a cell and nothing about the
layout is ambiguous), PARTIAL (read, with a limitation that is written down) or NOT READ (with the reason).
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from pathlib import Path

READ, PARTIAL, NOT_READ = "READ", "PARTIAL", "NOT READ"

_PERIOD = re.compile(r"^(?:I/)?(\d{4})$")
_NOTE = re.compile(r"^(?:\(?[a-z0-9]{1,2}\)\.?|[a-z]\.|\(\d{1,2}\))\s")
_ABBREVIATION = re.compile(r"^(\S+)\s+=\s+")
_UNIT_LINE = re.compile(r"^\((.+)\)$")
_MARK = re.compile(r"\s*\((?:\d{1,2}|[a-z])\)")           # (1) (11) (a): a footnote mark, not a unit
_BAND = re.compile(r"^OBSERVADO(?:-ANUAL)?\s+(?:I/)?(\d{4})$")          # "OBSERVADO 2025": one period only
_UNIT_WORDS = re.compile(r"^(plazas|miles|millones|número|numero|pozos|barriles|toneladas|pesos|dólares|dolares|metros|kilo)", re.I)
_COLUMN_UNIT = re.compile(r"^M{0,3}[A-Za-z]{1,6}$")
_FIGURE = re.compile(r"^-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?$")


class BdiRawError(ValueError):
    """The file is not an annual BDI export this reader can open at all."""


@dataclass(frozen=True)
class RawCell:
    """One printed figure: the table, the headings above its row, its label, its period and its unit as published."""

    cvecua: str
    section: str        # headings above the row as printed, joined with " > " ("" when the row is at the top level)
    label: str          # the row label as printed, without its indentation
    period: str         # the year of the annual column, e.g. "2024"
    value: float
    unit: str           # the table's printed unit, or the one the row or column prints
    unit_source: str    # "table" | "section" | "label" | "column" | "none"
    line: int           # line of the CSV file where the row sits
    document: str
    indent: int = 0     # spaces before the label as printed (the BDI is not consistent: the hierarchy is a best effort)
    column: str = ""    # column header as printed, for tables with a dimension in the columns ("" otherwise)


@dataclass
class RawTable:
    cvecua: str
    document: str
    title: str                      # the printed title (the line before the unit line)
    header: list[str]               # every line printed above the column header, as printed
    unit: str                       # the printed unit of the table ("" when it prints none)
    years: list[int]
    cells: list[RawCell] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    data_rows: int = 0              # rows that print at least one figure
    empty_rows: int = 0             # rows with a label and only N/D
    tokens: int = 0                 # printed numeric tokens in the figure columns
    issues: list[str] = field(default_factory=list)   # limitations of the reading (PARTIAL)
    duplicates: list[tuple[str, int, int]] = field(default_factory=list)   # (label, first line, repeated line)
    status: str = READ
    reason: str = ""
    layout: str = "periods"         # "periods" (years in the columns) | "columns" (one period, a dimension in the columns)


def _abbreviations(body: list[tuple[int, list[str]]], width: int) -> set[str]:
    found = set()
    for _, r in body:
        label = r[0].strip() if r else ""
        if label and not any(c.strip() for c in r[1:1 + width]):
            abbr = _ABBREVIATION.match(label)
            if abbr:
                found.add(abbr.group(1))
    return found


def _column_label(text: str) -> tuple[str, str | None]:
    """A column header as printed ("Crudo<BR>MMb") -> (label, the unit its last line prints, if it looks like one)."""
    parts = [" ".join(p.split()) for p in re.split(r"<BR>", text, flags=re.I) if p.strip()]
    unit = parts[-1] if len(parts) > 1 and _COLUMN_UNIT.match(parts[-1]) else None
    return " ".join(parts), unit


def parse_raw_table(text: str, cvecua: str, document: str | None = None) -> RawTable:
    """Read an export as printed. Two layouts are known: periods in the columns (``I/2019``, ``I/2020``, ...: the
    annual range of most tables) and one period with a dimension in the columns (``OBSERVADO 2025`` and the
    refineries or reserve classes as columns: the export holds the first year of the range only).
    Raises ``BdiRawError`` when the file is neither."""
    document = document or f"{cvecua}.csv"
    lines = [(n + 1, r) for n, r in enumerate(csv.reader(io.StringIO(text)))]
    header_at = next((i for i, (_, r) in enumerate(lines)
                      if len(r) > 1 and not r[0].strip() and r[1].strip()
                      and all(_PERIOD.match(c.strip()) for c in r[1:] if c.strip())), None)
    layout = "periods"
    if header_at is None:
        band_at = next((i for i, (_, r) in enumerate(lines) if r and _BAND.match(r[0].strip())), None)
        header_at = next((i for i in range(band_at + 1, len(lines)) if len(lines[i][1]) > 2
                          and not lines[i][1][0].strip() and any(c.strip() for c in lines[i][1][1:])), None)             if band_at is not None else None
        if header_at is None:
            raise BdiRawError(f"{cvecua}: no annual header line ('I/2019', 'I/2020', ...) found")
        layout = "columns"
    elif not re.search(r"OBSERVADO(-ANUAL)?$", " ".join(c for _, r in lines[:header_at] for c in r if c).strip()):
        raise BdiRawError(f"{cvecua}: the table is not 'OBSERVADO-ANUAL' (nor 'OBSERVADO')")
    head = [r[0].strip() for _, r in lines[:header_at] if len(r) == 1 and r[0].strip() and not _BAND.match(r[0].strip())]
    unit_at = next((i for i, h in enumerate(head) if _UNIT_LINE.match(h)), None)
    unit = _UNIT_LINE.match(head[unit_at]).group(1).strip() if unit_at is not None else ""
    title = head[unit_at - 1] if unit_at else (head[1] if len(head) > 1 else (head[0] if head else ""))
    if layout == "periods":
        specs = [(str(int(_PERIOD.match(c.strip()).group(1))), "", None) for c in lines[header_at][1][1:] if c.strip()]
    else:
        band = next(_BAND.match(r[0].strip()) for _, r in lines[:header_at] if r and _BAND.match(r[0].strip()))
        specs = [(band.group(1), *_column_label(c)) for c in lines[header_at][1][1:] if c.strip()]
    years = [int(p) for p, _, _ in specs]
    table = RawTable(cvecua, document, title, head, unit, years, layout=layout)
    if unit_at is None and len(head) >= 3 and _UNIT_WORDS.match(head[-1]):
        unit = table.unit = head[-1]
        table.issues.append(f"the unit line is not in parentheses: the last header line {head[-1]!r} is read as the unit")
    body = lines[header_at + 1:]
    width = len(years)
    abbreviations = _abbreviations(body, width)
    seen: dict[tuple[str, str], int] = {}
    sections: list[tuple[int, str]] = []
    section_unit = ""
    for line, r in body:
        raw = r[0] if r else ""
        label = raw.strip()
        if not label:
            continue
        vals = [c.strip() for c in r[1:1 + width]]
        indent = len(raw) - len(raw.lstrip(" "))
        sections = [s for s in sections if s[0] < indent]
        if not any(vals):
            as_unit = _UNIT_LINE.match(label)
            if as_unit:                         # a row that is only "(unit)" gives the unit of the rows below it
                section_unit = as_unit.group(1).strip()
                continue
            if _NOTE.match(label) or _ABBREVIATION.match(label) or label.endswith("."):
                table.notes.append(label)
                continue
            sections.append((indent, label))   # a heading with no figures
            continue
        if len(vals) < width:
            table.issues.append(f"line {line}: {len(vals)} values for {width} years (row not read)")
            continue
        section = " > ".join(s[1] for s in sections)   # the printed hierarchy above the row (indent decides)
        row_unit, source = (section_unit, "section") if section_unit else (unit, "table" if unit else "none")
        for found in re.finditer(r"\(([^()]+)\)", label):
            token = found.group(1).strip()
            if token in abbreviations or token in _UNIT_TOKENS:
                row_unit, source = token, "label"
        key = (section, label)
        if key in seen:
            table.duplicates.append((label, seen[key], line))
        seen.setdefault(key, line)
        made = 0
        for (period, column, column_unit), value in zip(specs, vals, strict=True):
            if value in ("", "N/D", "--"):   # N/D: the BDI has no figure; "--": printed dash, not a figure
                continue
            table.tokens += 1
            if not _FIGURE.match(value):
                table.issues.append(f"line {line}, {column or period}: {value!r} is not a number (cell not read)")
                continue
            cell_unit, cell_source = (column_unit, "column") if column_unit and source != "label" else (row_unit, source)
            table.cells.append(RawCell(cvecua, section, label, period, float(value), cell_unit, cell_source, line,
                                       document, indent, column))
            made += 1
        sections.append((indent, label))
        if made:
            table.data_rows += 1
        else:
            table.empty_rows += 1
    return table


# Unit abbreviations that appear in row labels of the BDI ("Gas natural (MMpcd)"). An abbreviation is also taken when
# the table's own notes define it ("MMpcd = Millones de pies cúbicos diarios"). Anything else in parentheses is a
# footnote or part of the name and stays in the label.
_UNIT_TOKENS = {"Mbpced", "Mbd", "MMpcd", "Mt", "Mb", "MMb", "MMpc", "bpced", "Mm3", "MMUSD", "MMpesos", "bd", "pcd",
                "Mpcd", "Mbpd", "MMbd", "MMbpced", "Mmpcd", "Mbced", "Mbpc", "Mm3d", "t", "m3", "Mmbd"}


def classify(table: RawTable, menu_title: str = "") -> RawTable:
    """Set ``status`` and ``reason``: READ, PARTIAL (a limitation written down) or NOT READ (the reason).

    ``menu_title`` is the title the BDI menu gives the table: when it announces a breakdown ("... por país de
    destino") and the export holds the Total row only, the table is PARTIAL (what came is the Total).
    """
    if not table.cells:
        table.status = NOT_READ
        table.reason = ("every figure is N/D: the BDI has no data for this table in the annual view"
                        if table.data_rows == 0 and table.empty_rows else "no figures found in the export")
        return table
    if len(table.cells) != table.tokens:
        table.issues.append(f"{table.tokens - len(table.cells)} printed figures were not read as cells")
    if table.data_rows == 1 and re.search(r"\bpor\b", menu_title, re.I):
        table.issues.append(f"only one row came with the export, but the title announces a breakdown ({menu_title!r}): "
                            "the detail rows are not in the annual export")
    units = {c.unit for c in table.cells}
    if len(units) > 1:
        table.issues.append("mixed units: " + ", ".join(sorted(u or "(none)" for u in units))
                            + " (a row without its own unit carries the table's unit line)")
    if any(c.unit_source == "none" for c in table.cells):
        table.issues.append(f"no unit printed for {sum(c.unit_source == 'none' for c in table.cells)} figures "
                            "(the table has no unit line)")
    if table.duplicates:
        label, first, again = table.duplicates[0]
        table.issues.append(
            f"{len(table.duplicates)} rows repeat a label under the same headings (the first: {label!r}, lines {first} "
            f"and {again}): the printed indentation does not tell the blocks apart; rows are kept apart by line")
    table.status = PARTIAL if table.issues else READ
    table.reason = "; ".join(dict.fromkeys(table.issues))
    return table


def read_raw_table(path_or_text: str | Path, cvecua: str, document: str | None = None, menu_title: str = "") -> RawTable:
    """Parse and classify. A file that is not an annual table is a NOT READ table, not an exception."""
    if isinstance(path_or_text, Path):
        document = document or path_or_text.name
        text = path_or_text.read_text(encoding="utf-8")
    else:
        text = path_or_text
    try:
        return classify(parse_raw_table(text, cvecua, document), menu_title)
    except BdiRawError as error:
        table = RawTable(cvecua, document or f"{cvecua}.csv", "", [], "", [])
        table.status, table.reason = NOT_READ, str(error)
        return table


def merge_years(cvecua: str, parts: list[RawTable]) -> RawTable:
    """One table out of the per-year exports of a table that holds a single period per export.

    The cells keep the document (file) of their year; a row is the same row in every year (same line), so
    ``data_rows`` counts distinct rows, not rows per file. Not classified: call ``classify`` on the result.
    """
    first = parts[0]
    merged = RawTable(cvecua, first.document, first.title, first.header, first.unit,
                      sorted({y for p in parts for y in p.years}), layout="columns")
    for part in parts:
        merged.cells += part.cells
        merged.tokens += part.tokens
        merged.empty_rows = max(merged.empty_rows, part.empty_rows)
        merged.notes += [n for n in part.notes if n not in merged.notes]
        merged.issues += [i for i in part.issues if i not in merged.issues]
        merged.duplicates += [d for d in part.duplicates if d not in merged.duplicates]
    merged.data_rows = len({(c.section, c.label, c.line) for c in merged.cells})
    return merged
