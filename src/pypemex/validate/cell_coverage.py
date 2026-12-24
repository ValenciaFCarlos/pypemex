"""Coverage by cells: of the cells with a figure in the raw layer, how many a harmonized concept covers.

One definition for every source. A cell is *harmonized* (homologated) when a row of the unified long format built
from the library's own mappers points at it and carries its figure; a cell counts once however many concepts take
it. A cell the library reads but no concept takes is *not* harmonized: it is in the raw layer only. The figures are
those of the raw layer; nothing is estimated.

Per source, what is a cell and what covers it:

* ``pemex_annexes``: a numeric cell of a sheet, outside the label columns (A to B) and not a printed year header
  (an integer from 1990 to 2100 in the first 14 rows). Covered: a row of ``normalize_annexes(version_policy="all")``
  names the sheet and the cell in ``page_or_table``.
* ``pemex_bdi``: one figure of the raw frame (table, line, column, period). Covered: ``pemex_bdi_table`` returns it
  (the eight mapped tables), found by table, line, year and value.
* ``pemex_statements``: a formatted amount of a detected table (``figure``). Covered: a row of the PDF mappers
  (``pemex_statement_tables``, ``pemex_debt_maturity_horizon``) has the same document, page and value; each distinct
  (document, page, value) covers one cell, the first one on the page.
* ``sec``: a fact of ``companyfacts`` (all taxonomies). Covered: a fact the catalog maps (``edgar_coverage``).
* ``shcp``: a row of the CSV with a figure. Covered: a row of one of the series the library maps.
"""
from __future__ import annotations

import re

import pandas as pd

CELL_COVERAGE_COLUMNS = ("source", "scope", "document", "unit", "cells", "normalized", "homologated", "percent",
                         "normalized_percent", "pemex_cells", "pemex_homologated", "pemex_percent")

_ANNEX_LABEL_COLUMNS = 2
_ANNEX_HEADER_ROWS = 14
_YEAR_RANGE = (1990, 2100)
_ANNEX_CELL = re.compile(r"^sheet (\d+): .* \| ([A-Z]+[0-9]+)(?: \| NOTE.*)?$")
_BDI_CELL = re.compile(r"^cuadro (\w+) \(.*\), line (\d+), column I/(\d{4})")
_STATEMENT_PAGE = re.compile(r"^page (\d+)")
ANNEX_CELL, BDI_CELL, STATEMENT_PAGE = _ANNEX_CELL, _BDI_CELL, _STATEMENT_PAGE  # the references of the mapped rows


def _row(source: str, document: str, unit: str, cells: int, homologated: int, scope: str = "document") -> dict:
    percent = round(100.0 * homologated / cells, 2) if cells else 0.0
    return {"source": source, "scope": scope, "document": document, "unit": unit, "cells": int(cells),
            "homologated": int(homologated), "percent": percent}


def _with_total(source: str, unit: str, rows: list[dict]) -> list[dict]:
    """The per-document rows plus the one row of the source."""
    total = _row(source, "(all)", unit, sum(r["cells"] for r in rows), sum(r["homologated"] for r in rows), "source")
    return [total, *rows]


def annex_figure_cells(cells: pd.DataFrame) -> pd.DataFrame:
    """The numeric cells of the annexes that count as figures (see the module docstring)."""
    numbers = cells[cells["cell_type"] == "number"]
    value = pd.to_numeric(numbers["raw_value"], errors="coerce")
    year_header = (value == value.round()) & value.between(*_YEAR_RANGE) & (numbers["row"] <= _ANNEX_HEADER_ROWS)
    return numbers[(numbers["column"] > _ANNEX_LABEL_COLUMNS) & ~year_header]


def annexes_cell_coverage(cells: pd.DataFrame, mapped: pd.DataFrame) -> list[dict]:
    """``mapped`` is the frame of ``normalize_annexes(cells, "all")``."""
    covered = set()
    for document, reference in zip(mapped["document"], mapped["page_or_table"]):
        match = _ANNEX_CELL.match(reference)
        if match:
            covered.add((document, int(match.group(1)), match.group(2)))
    figures = annex_figure_cells(cells)
    hit = [(d, int(s), c) in covered for d, s, c in zip(figures["document"], figures["sheet_number"], figures["cell"])]
    figures = figures.assign(hit=hit)
    rows = [_row("pemex_annexes", document, "cells", len(group), int(group["hit"].sum()))
            for document, group in figures.groupby("document", sort=True)]
    return _with_total("pemex_annexes", "cells", rows)


def bdi_cell_coverage(raw: pd.DataFrame, mapped: pd.DataFrame) -> list[dict]:
    """``raw`` is ``pemex_bdi_raw_cells()``; ``mapped`` the concatenated ``pemex_bdi_table`` frames of the mapped codes.

    The BDI raw layer has one document per table and year range, so the rows are per table code.
    """
    covered = set()
    for reference, value in zip(mapped["page_or_table"], mapped["value"]):
        match = _BDI_CELL.match(reference)
        if match:
            covered.add((match.group(1), int(match.group(2)), match.group(3), round(float(value), 6)))
    hit = [(c, int(line), p, round(float(v), 6)) in covered
           for c, line, p, v in zip(raw["table_code"], raw["line"], raw["period"], raw["value"])]
    frame = raw.assign(hit=hit)
    rows = [_row("pemex_bdi", code, "cells", len(group), int(group["hit"].sum()))
            for code, group in frame.groupby("table_code", sort=True)]
    return _with_total("pemex_bdi", "cells", rows)


def statements_cell_coverage(raw: pd.DataFrame, mapped: pd.DataFrame) -> list[dict]:
    """``raw`` is ``pemex_statements_raw_cells()``; ``mapped`` the rows of the PDF mappers (tables and horizon)."""
    pages = mapped["page_or_table"].map(lambda r: int(_STATEMENT_PAGE.match(r).group(1)))
    keys = set(zip(mapped["document"], pages, mapped["value"].round(6)))
    figures = raw[raw["figure"] & raw["value"].notna()].copy()
    figures["key"] = list(zip(figures["document"], figures["page"], figures["value"].round(6)))
    figures["hit"] = False
    first = figures[figures["key"].isin(keys)].drop_duplicates("key")
    figures.loc[first.index, "hit"] = True
    rows = [_row("pemex_statements", document, "cells", len(group), int(group["hit"].sum()))
            for document, group in figures.groupby("document", sort=True)]
    return _with_total("pemex_statements", "cells", rows)


def edgar_cell_coverage(coverage: pd.DataFrame) -> list[dict]:
    """``coverage`` is the one-row frame of ``edgar_coverage``: facts instead of cells."""
    row = coverage.iloc[0]
    return [_row("sec", "companyfacts", "facts", row["raw_facts"], row["mapped_facts"], "source")]


def shcp_cell_coverage(total_rows: int, mapped_rows: int, document: str, pemex_rows: int | None = None,
                       pemex_mapped: int | None = None) -> list[dict]:
    """The whole file is the denominator of ``percent``. With ``pemex_rows`` the row also carries the Pemex-only denominator:
    ``pemex_cells`` (rows of the series ``XKC...``), ``pemex_homologated`` (those a mapped series covers), ``pemex_percent``."""
    row = _row("shcp", document, "rows", total_rows, mapped_rows, "source")
    if pemex_rows is not None:
        row.update(pemex_cells=int(pemex_rows), pemex_homologated=int(pemex_mapped),
                   pemex_percent=round(100.0 * pemex_mapped / pemex_rows, 2) if pemex_rows else 0.0)
    return [row]


def add_normalized(rows: list[dict], normalized: pd.DataFrame, by: str) -> list[dict]:
    """Fill ``normalized`` (cells with an identifier, F24) and ``normalized_percent`` of the rows of one source.

    ``normalized`` is the frame of ``normalized_cells`` for that source; ``by`` the column that holds the document of each
    row (``document``, or ``table`` for the BDI, whose documents are table codes).
    """
    counts = normalized.loc[normalized["cell_id"].notna()].groupby(by).size()
    for row in rows:
        done = len(normalized) - int(normalized["cell_id"].isna().sum()) if row["scope"] == "source"             else int(counts.get(row["document"], 0))
        row["normalized"] = done
        row["normalized_percent"] = round(100.0 * done / row["cells"], 2) if row["cells"] else 0.0
    return rows


def cell_coverage_frame(*parts: list[dict]) -> pd.DataFrame:
    rows = [r for part in parts for r in part]
    frame = pd.DataFrame(rows, columns=list(CELL_COVERAGE_COLUMNS))
    frame["normalized"] = frame["normalized"].astype("Int64")   # not applicable (sec, shcp) stays missing
    for column in ("pemex_cells", "pemex_homologated"):          # only the SHCP row has the Pemex-only denominator
        frame[column] = frame[column].astype("Int64")
    return frame


def _cell(value, template: str) -> str:
    return "n/a" if pd.isna(value) else template.format(value)


def coverage_markdown(frame: pd.DataFrame) -> str:
    """The summary table per source and one table per source with its documents."""
    head = "| Cells | Normalized | % | Harmonized | % |"
    out = ["| Source | Unit | Cells (raw layer) | Normalized | % | Harmonized | % |", "|---|---|---:|---:|---:|---:|---:|"]
    for r in frame[frame["scope"] == "source"].itertuples():
        out.append(f"| `{r.source}` | {r.unit} | {r.cells:,} | {_cell(r.normalized, '{:,}')} | "
                   f"{_cell(r.normalized_percent, '{:.2f}')} | {r.homologated:,} | {r.percent:.2f} |")
    for source in dict.fromkeys(frame["source"]):
        part = frame[(frame["source"] == source) & (frame["scope"] == "document")]
        if part.empty:
            continue
        label = "table code" if source == "pemex_bdi" else "document"
        out += ["", f"### {source}", "", f"| {label.capitalize()} {head}", "|---|---:|---:|---:|---:|---:|"]
        out += [f"| {r.document} | {r.cells:,} | {_cell(r.normalized, '{:,}')} | {_cell(r.normalized_percent, '{:.2f}')} | "
                f"{r.homologated:,} | {r.percent:.2f} |" for r in part.itertuples()]
    return "\n".join(out) + "\n"
