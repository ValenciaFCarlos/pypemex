"""Raw layer of the audited statements (PDF) in a long frame: one row per cell of every table, not mapped."""
from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from pypemex.extract.pemex_statement_raw import RawPdf
from pypemex.schema import ATTRIBUTION_PEMEX

SOURCE = "pemex_statements"
STATEMENT_RAW_COLUMNS = [
    "document", "year", "page", "table", "row", "column", "header", "original_text", "value", "figure", "unit",
    "unit_source", "source", "version", "attribution",
]
COVERAGE_COLUMNS = ["document", "year", "pages", "pages_with_tables", "tables", "cells", "figures", "figures_in_tables",
                    "figures_not_in_tables", "pages_with_figures_not_in_tables"]
PAGE_COVERAGE_COLUMNS = ["document", "year", "page", "words", "tables", "cells", "figures", "figures_in_tables",
                         "figures_not_in_tables"]


def raw_cells_frame(pdfs: Iterable[tuple[int, RawPdf]], versions: dict[str, str] | None = None) -> pd.DataFrame:
    """``pdfs`` are (fiscal year of the PDF, its raw read); ``versions`` maps a document name to its manifest version."""
    versions = versions or {}
    rows = []
    for year, pdf in pdfs:
        for c in pdf.cells:
            rows.append({
                "document": pdf.document, "year": year, "page": c.page, "table": c.table, "row": c.row, "column": c.column,
                "header": c.header, "original_text": c.text, "value": c.value, "figure": c.figure, "unit": c.unit,
                "unit_source": c.unit_source, "source": SOURCE, "version": versions.get(pdf.document, ""),
                "attribution": ATTRIBUTION_PEMEX,
            })
    frame = pd.DataFrame(rows, columns=STATEMENT_RAW_COLUMNS)
    frame["value"] = frame["value"].astype("float64")
    return frame


def coverage_frame(pdfs: Iterable[tuple[int, RawPdf]], by_page: bool = False) -> pd.DataFrame:
    """What was found and what was left out, per PDF (or per page): the figures are the formatted amounts printed."""
    rows = []
    for year, pdf in pdfs:
        if by_page:
            rows += [{"document": pdf.document, "year": year, "page": p.page, "words": p.words, "tables": p.tables,
                      "cells": p.cells, "figures": p.figures, "figures_in_tables": p.figures_in_tables,
                      "figures_not_in_tables": p.figures - p.figures_in_tables} for p in pdf.pages]
            continue
        rows.append({
            "document": pdf.document, "year": year, "pages": len(pdf.pages),
            "pages_with_tables": sum(1 for p in pdf.pages if p.tables), "tables": sum(p.tables for p in pdf.pages),
            "cells": sum(p.cells for p in pdf.pages), "figures": sum(p.figures for p in pdf.pages),
            "figures_in_tables": sum(p.figures_in_tables for p in pdf.pages),
            "figures_not_in_tables": sum(p.figures - p.figures_in_tables for p in pdf.pages),
            "pages_with_figures_not_in_tables": sum(1 for p in pdf.pages if p.figures > p.figures_in_tables),
        })
    return pd.DataFrame(rows, columns=PAGE_COVERAGE_COLUMNS if by_page else COVERAGE_COLUMNS)
