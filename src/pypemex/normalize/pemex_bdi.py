"""BDI tables in the unified long format: one row per printed figure and year.

The unit is the one the table prints ("millones de dólares", "miles de barriles
diarios"); ``currency`` is filled only when that text names dollars or pesos. The
period is the year of an annual column; the current year of the BDI is not a full
year (it holds the months published so far, see docs/bdi_discovery.md), and that
is stated in the documentation and by a warning of the API, not by changing a number; the rows of that
year also say so in ``page_or_table`` (``PARTIAL_YEAR_NOTE``) and the frame lists them in
``frame.attrs["partial_periods"]``.
"""
from __future__ import annotations

import re
from collections.abc import Iterable

import pandas as pd

from pypemex.extract.pemex_bdi import BdiCell, slug
from pypemex.normalize.cutoff import last_iso_date
from pypemex.normalize.printed_units import UNIT_TO_CONFIRM_NOTE, printed_unit, unit_to_confirm
from pypemex.schema import ATTRIBUTION_PEMEX, make_frame

SOURCE = "pemex_bdi"
PARTIAL_YEAR_NOTE = "partial year: only the months published so far, not annualised"


def currency_of(unit: str) -> str:
    text = unit.lower()
    if "dólar" in text or "dolar" in text:
        return "USD"
    if "peso" in text:
        return "MXN"
    return ""


def normalize_bdi(
    cells: Iterable[BdiCell], versions: dict[str, str] | None = None, partial_year: int | None = None,
) -> pd.DataFrame:
    """Long format; ``versions`` maps a document name to its manifest version.

    ``partial_year`` is the calendar year the BDI is still filling (the current one): its rows are marked
    in ``page_or_table`` and listed in ``frame.attrs["partial_periods"]``. Values are never changed.
    """
    versions = versions or {}
    rows = []
    cells_list = list(cells)
    for cell in cells_list:
        rows.append({
            "date": pd.Timestamp(year=cell.year, month=12, day=31), "period": str(cell.year),
            "period_type": "annual", "concept": cell.concept, "original_label": cell.label,
            "unit": cell.unit, "currency": currency_of(cell.unit), "value": float(cell.value),
            "source": SOURCE, "document": cell.document,
            "page_or_table": f"cuadro {cell.cvecua} ({cell.title}), line {cell.line}, column I/{cell.year}"
                             + (f" [{PARTIAL_YEAR_NOTE}]" if cell.year == partial_year else ""),
            "version": versions.get(cell.document, ""), "derived": False, "attribution": ATTRIBUTION_PEMEX,
            "cutoff_date": last_iso_date(versions.get(cell.document, "")),
        })
    frame = make_frame(rows)
    frame.attrs["partial_periods"] = [str(partial_year)] if partial_year in {c.year for c in cells_list} else []
    return frame


_FOOTNOTE_MARK = re.compile(r"\s*\((?:\d{1,2}|[a-z])\)")


def _block_of_lines(raw: pd.DataFrame, block_heads: re.Pattern) -> dict[tuple[str, int], str]:
    """F28: ``{(document, line): label of the block head}`` for the rows of a table whose blocks are not printed as headings.

    The BDI reserve tables print each category (``Total``, ``Probadas``, ``Probables``, ``Posibles``) as a row with
    figures, and the same four regions under each one with no indentation at all (every row is at indent 0). A row that
    matches ``block_heads`` opens a block; the rows after it, in the order of the file, belong to it until the next head.
    The head itself is not in a block. Nothing is read from the figures; the raw layer (and the ``cell_id`` of every cell) is
    untouched: the block is added to the concept only.
    """
    out: dict[tuple[str, int], str] = {}
    rows = raw[["document", "line", "original_label"]].drop_duplicates().sort_values(["document", "line"])
    document, head = None, None
    for doc, line, label in zip(rows["document"], rows["line"], rows["original_label"]):
        if doc != document:
            document, head = doc, None
        if block_heads.match(label):
            head = label
        elif head is not None:
            out[(doc, int(line))] = head
    return out


def normalize_raw_path(raw: pd.DataFrame, partial_year: int | None = None, block_heads: re.Pattern | None = None) -> pd.DataFrame:
    """F27: the cells of tables read by the raw layer, as rows of the unified format with a concept made of the printed path.

    The concept is ``bdi|<code>|<headings>|<row label>|<column header>`` (each part as a slug of what the table prints).
    It is accepted only when it is unique per period inside its table: a table where two rows share heading, label and
    column (the hierarchy is not recoverable from the file) raises ``ValueError`` and is not mapped. The unit is the one
    the raw layer reads for the cell, except (F29) where the label or the headings print a unit the raw layer left under the
    table's unit line (``printed_units.printed_unit``); nothing is summed, converted or guessed.

    F28: ``block_heads`` (a compiled pattern, ``pypemex.sources.pemex_bdi.BDI_BLOCK_HEADS``) is for the tables whose blocks
    repeat the same rows (the reserves: four regions under each category). The head of the block that holds the row (the
    printed label of the nearest row above it that matches, footnote mark removed) goes between the headings and the row
    label, and the footnote marks of the labels and column headers of that table are left out of the path (``(2)``, ``(b)``:
    the two reserve tables print different marks for the same thing). Without ``block_heads`` nothing changes.
    """
    rows = []
    blocks = _block_of_lines(raw, block_heads) if block_heads is not None else {}
    shown = (lambda t: _FOOTNOTE_MARK.sub("", t)) if block_heads is not None else (lambda t: t)
    for cell in raw.itertuples(index=False):
        parts = ["bdi", cell.table_code, *[slug(h) for h in cell.section.split(" > ") if h]]
        if (cell.document, int(cell.line)) in blocks:
            parts.append(slug(shown(blocks[(cell.document, int(cell.line))])))
        parts.append(slug(shown(cell.original_label)))
        if cell.column_label:
            parts.append(slug(shown(cell.column_label)))
        year = int(cell.period)
        unit = printed_unit(cell.section, cell.original_label, cell.unit, cell.unit_source, cell.table_code)
        confirm = unit_to_confirm(cell.section, cell.original_label, cell.unit_source, cell.table_code)
        rows.append({
            "date": pd.Timestamp(year=year, month=12, day=31), "period": str(year), "period_type": "annual",
            "concept": "|".join(parts), "original_label": cell.original_label, "unit": unit,
            "currency": currency_of(unit), "value": float(cell.value), "source": SOURCE, "document": cell.document,
            "page_or_table": f"cuadro {cell.table_code} ({cell.table_title}), line {cell.line}, column I/{year}"
                             + (f" [{PARTIAL_YEAR_NOTE}]" if year == partial_year else "")
                             + (f" [{UNIT_TO_CONFIRM_NOTE}]" if confirm else ""),
            "version": cell.version, "derived": False, "attribution": ATTRIBUTION_PEMEX,
            "cutoff_date": last_iso_date(cell.version),
        })
    frame = make_frame(rows)
    repeated = frame.duplicated(["concept", "period"], keep=False)
    if repeated.any():
        raise ValueError(f"{frame['concept'][repeated].iloc[0]!r} is not unique in its table: the printed path does not tell its rows apart")
    frame.attrs["partial_periods"] = [str(partial_year)] if partial_year in {int(p) for p in raw["period"]} else []
    return frame
