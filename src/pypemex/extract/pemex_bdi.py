"""Read the CSV that the BDI exports for one table (annual periodicity).

Layout of the file (verified on the eight tables of docs/bdi_discovery.md):

* lines 1-3: institution, optional department, title; then the unit in parentheses;
* a line ``,"OBSERVADO-ANUAL",...`` and a header line ``,"I/2019","I/2020",...``;
* the rows: label (indented four spaces per level), then one value per year, or ``N/D``
  when the BDI has no figure; a row with no values is a section heading ("Por región")
  or a footnote ("a. Incluye ...", "(1) Incluye propano.");
* a last row with a blank label that repeats the first total (ignored).

Nothing is summed, converted or guessed: a row or a layout this reader does not
recognise raises ``BdiFormatError``.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

_PERIOD = re.compile(r"^I/(\d{4})$")
_NOTE = re.compile(r"^(?:([a-e])\)?\.|\((\d)\))\s")
_ABBREVIATION = re.compile(r"^(\S+)\s+=\s+")
_UNIT = re.compile(r"^\((.+)\)$")
_TRAILING_MARK = re.compile(r"\s+\(?([a-e1-9])\)?$")
_TRAILING_ABBR = re.compile(r"\s*\(([A-Za-z]+)\)$")

# INDI05 prints "Gas natural (3)" with a footnote about measuring conditions and no unit.
# The table header says thousands of barrels per day, which does not apply to natural gas
# (the project this library comes from also left it without a unit), so it gets none.
_NO_UNIT = {("INDI05", "gas_natural")}


class BdiFormatError(ValueError):
    """A BDI export does not follow the recognised layout."""


@dataclass(frozen=True)
class BdiCell:
    """One figure of one table, as printed (``N/D`` cells are not cells)."""

    cvecua: str
    title: str
    unit: str       # as printed, e.g. "millones de dólares"; "" when the table gives none for the row
    year: int
    label: str      # the row label as printed, without its indentation
    concept: str
    value: float
    line: int       # line of the CSV file where the row sits
    document: str


def slug(text: str) -> str:
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _clean_label(label: str, marks: set[str], abbreviations: set[str]) -> tuple[str, str | None]:
    """Strip a footnote mark defined by the table's own notes; return the unit abbreviation if any."""
    clean = label
    mark = _TRAILING_MARK.search(clean)
    if mark and mark.group(1) in marks:
        clean = clean[: mark.start()].rstrip()
    unit = None
    abbr = _TRAILING_ABBR.search(clean)
    if abbr and abbr.group(1) in abbreviations:
        unit = abbr.group(1)
        clean = clean[: abbr.start()].rstrip()
        mark = _TRAILING_MARK.search(clean)
        if mark and mark.group(1) in marks:
            clean = clean[: mark.start()].rstrip()
    return clean, unit


def extract_bdi_table(path_or_text: str | Path, cvecua: str, document: str | None = None,
                      units: dict[tuple[int, int], str] | None = None) -> list[BdiCell]:
    """Every figure of an annual BDI export, with its section path in ``concept``.

    ``units`` maps ``(line, year)`` to the unit the raw layer reads for that cell (F27). It replaces the unit this reader
    would give (the table's unit, or the abbreviation of the row): for the tables that print several units (``Mt`` rows
    under a "miles de barriles diarios" title) the table's unit is wrong for some rows, and the raw layer is the one that
    reads the unit of the row or of its heading. A figure the raw layer does not have makes the table unreadable here.
    """
    if isinstance(path_or_text, Path):
        document = document or path_or_text.name
        text = path_or_text.read_text(encoding="utf-8")
    else:
        text = path_or_text
    document = document or f"{cvecua}.csv"
    rows = list(csv.reader(io.StringIO(text)))
    lines = [(n + 1, r) for n, r in enumerate(rows)]
    header_at = next((i for i, (_, r) in enumerate(lines)
                      if len(r) > 1 and all(_PERIOD.match(c) for c in r[1:] if c) and _PERIOD.match(r[1])), None)
    if header_at is None:
        raise BdiFormatError(f"{cvecua}: no annual header line ('I/2019', 'I/2020', ...) found")
    band = " ".join(c for _, r in lines[:header_at] for c in r if c)
    if "OBSERVADO-ANUAL" not in band:
        raise BdiFormatError(f"{cvecua}: the table is not 'OBSERVADO-ANUAL'")
    head = [r[0] for _, r in lines[:header_at] if len(r) == 1 and r[0].strip()]
    unit_at = next((i for i, h in enumerate(head) if _UNIT.match(h.strip())), None)
    if unit_at is None or unit_at == 0:
        raise BdiFormatError(f"{cvecua}: no unit line '(...)' after the title")
    title, table_unit = head[unit_at - 1].strip(), _UNIT.match(head[unit_at].strip()).group(1)
    years = [int(_PERIOD.match(c).group(1)) for c in lines[header_at][1][1:] if c]
    body = lines[header_at + 1:]

    def values_of(r: list[str]) -> list[str]:
        return [c.strip() for c in r[1:1 + len(years)]]

    marks, abbreviations = set(), set()
    for _, r in body:
        label = r[0].strip() if r else ""
        if r and not any(values_of(r)):
            note = _NOTE.match(label)
            if note:
                marks.add(note.group(1) or note.group(2))
            abbr = _ABBREVIATION.match(label)
            if abbr:
                abbreviations.add(abbr.group(1))

    cells, seen = [], set()
    sections: list[tuple[int, str]] = []  # (indent, slug) of the open section headings
    for line, r in body:
        raw = r[0] if r else ""
        label = raw.strip()
        if not label:
            continue
        vals = values_of(r)
        indent = len(raw) - len(raw.lstrip(" "))
        if not any(vals):
            if _NOTE.match(label) or _ABBREVIATION.match(label) or label.endswith("."):
                continue  # footnote or glossary line
            sections = [s for s in sections if s[0] < indent]
            clean, _ = _clean_label(label, marks, abbreviations)
            sections.append((indent, slug(clean)))
            continue
        if len(vals) < len(years):
            raise BdiFormatError(f"{cvecua} line {line}: {len(vals)} values for {len(years)} years")
        sections = [s for s in sections if s[0] < indent]
        clean, abbr = _clean_label(label, marks, abbreviations)
        concept = "|".join(["bdi", cvecua, *[s[1] for s in sections], slug(clean)])
        if concept in seen:
            raise BdiFormatError(f"{cvecua} line {line}: the concept {concept!r} is not unique")
        seen.add(concept)
        unit = abbr or ("" if (cvecua, slug(clean)) in _NO_UNIT else table_unit)
        for year, value in zip(years, vals, strict=True):
            if value in ("", "N/D"):
                continue
            try:
                number = float(value)
            except ValueError as error:
                raise BdiFormatError(f"{cvecua} line {line}: {value!r} is not a number") from error
            if units is not None:
                if (line, year) not in units:
                    raise BdiFormatError(f"{cvecua} line {line}: the raw layer has no figure for {year}")
                unit = units[(line, year)]
            cells.append(BdiCell(cvecua, title, unit, year, label, concept, number, line, document))
    if not cells:
        raise BdiFormatError(f"{cvecua}: no figures found")
    return cells


# ---- the tree of tables -------------------------------------------------------------------------------

@dataclass(frozen=True)
class BdiTableEntry:
    """One table of the BDI menu: its code, its title and the folders that lead to it."""

    code: str
    title: str
    path: str       # folders joined with " > ", starting at the root of the branch
    in_tree: bool   # False for a code the library reads that the menu does not list


def catalog_entries(tree: dict[str, list[dict]], roots: dict[str, str]) -> list[BdiTableEntry]:
    """Every leaf of the tree under ``roots`` (node id -> its title); folders are not tables.

    A leaf is a child whose ``rel`` is not ``folder``. A code that appears in two folders is
    listed once per folder: the menu repeats some tables and nothing is merged here.
    """
    entries: list[BdiTableEntry] = []

    def walk(node: str, trail: list[str]) -> None:
        for child in tree.get(node, []):
            attr, title = child["attr"], " ".join(str(child["data"]).split())
            if attr.get("rel") == "folder":
                if attr["id"] in tree:
                    walk(attr["id"], [*trail, title])
            else:
                entries.append(BdiTableEntry(attr["id"], title, " > ".join(trail), True))

    for root, name in roots.items():
        walk(root, [name])
    return entries
