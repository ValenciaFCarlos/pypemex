"""BDI tables in the unified long format: one row per printed figure and year.

The unit is the one the table prints ("millones de dólares", "miles de barriles
diarios"); ``currency`` is filled only when that text names dollars or pesos. The
period is the year of an annual column; the current year of the BDI is not a full
year (it holds the months published so far, see docs/bdi_discovery.md), and that
is stated in the documentation and by a warning of the API, not by changing a number.
"""
from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from pypemex.extract.pemex_bdi import BdiCell
from pypemex.schema import ATTRIBUTION_PEMEX, make_frame

SOURCE = "pemex_bdi"


def currency_of(unit: str) -> str:
    text = unit.lower()
    if "dólar" in text or "dolar" in text:
        return "USD"
    if "peso" in text:
        return "MXN"
    return ""


def normalize_bdi(cells: Iterable[BdiCell], versions: dict[str, str] | None = None) -> pd.DataFrame:
    """Long format; ``versions`` maps a document name to its manifest version."""
    versions = versions or {}
    rows = []
    for cell in cells:
        rows.append({
            "date": pd.Timestamp(year=cell.year, month=12, day=31), "period": str(cell.year),
            "period_type": "annual", "concept": cell.concept, "original_label": cell.label,
            "unit": cell.unit, "currency": currency_of(cell.unit), "value": float(cell.value),
            "source": SOURCE, "document": cell.document,
            "page_or_table": f"cuadro {cell.cvecua} ({cell.title}), line {cell.line}, column I/{cell.year}",
            "version": versions.get(cell.document, ""), "derived": False, "attribution": ATTRIBUTION_PEMEX,
        })
    return make_frame(rows)
