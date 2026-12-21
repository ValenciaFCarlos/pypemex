"""The raw layer of the BDI as one long frame: one row per printed figure, nothing mapped to a concept.

Columns: ``table_code`` (the ``cvecua``), ``table_title``, ``section`` (headings above the row, as printed),
``original_label``, ``column_label`` (the column header as printed, for the tables that have a dimension such as
refineries or reserve classes in the columns; empty for the others), ``period`` (year of the annual column), ``value``, ``unit`` (as the table or the row prints it),
``unit_source`` (``table``, ``section``, ``label``, ``column`` or ``none``), ``source``, ``document``, ``version`` (manifest version of the
download), ``partial_period`` (True for the calendar year the BDI is still filling: the months published so far,
never annualised), ``read_status`` (READ or PARTIAL, with the limitation in the coverage report), ``line``, ``indent``
(spaces before the printed label) and ``attribution``. A figure is identified by (``document``, ``line``, ``column_label``, ``period``).
"""
from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from pypemex.extract.pemex_bdi_raw import RawTable
from pypemex.schema import ATTRIBUTION_PEMEX

SOURCE = "pemex_bdi"
RAW_COLUMNS = ["table_code", "table_title", "section", "original_label", "column_label", "period", "value", "unit", "unit_source",
               "source", "document", "version", "partial_period", "read_status", "line", "indent", "attribution"]


def raw_frame(tables: Iterable[RawTable], versions: dict[str, str] | None = None,
              partial_year: int | None = None, titles: dict[str, str] | None = None) -> pd.DataFrame:
    """Long frame of the cells of ``tables``; ``versions`` maps a document name to its manifest version and
    ``titles`` a code to the title of the menu (the printed title is used when the code is not there)."""
    versions, titles = versions or {}, titles or {}
    rows = []
    for table in tables:
        for c in table.cells:
            rows.append({
                "table_code": c.cvecua, "table_title": titles.get(c.cvecua, table.title), "section": c.section,
                "original_label": c.label, "column_label": c.column, "period": c.period, "value": float(c.value), "unit": c.unit,
                "unit_source": c.unit_source, "source": SOURCE, "document": c.document,
                "version": versions.get(c.document, ""), "partial_period": c.period == str(partial_year),
                "read_status": table.status, "line": c.line, "indent": c.indent, "attribution": ATTRIBUTION_PEMEX,
            })
    frame = pd.DataFrame(rows, columns=RAW_COLUMNS)
    frame.attrs["partial_periods"] = [str(partial_year)] if partial_year is not None and (
        frame["period"] == str(partial_year)).any() else []
    return frame
