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

from collections.abc import Iterable

import pandas as pd

from pypemex.extract.pemex_bdi import BdiCell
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
        })
    frame = make_frame(rows)
    frame.attrs["partial_periods"] = [str(partial_year)] if partial_year in {c.year for c in cells_list} else []
    return frame
