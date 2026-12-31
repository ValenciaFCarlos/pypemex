"""SHCP series in the unified long format: one row per series and month, as printed.

The period is the month (``period_type`` ``month``, ``period`` "2025-01", ``date`` its last day); the unit is
the one the file prints ("Miles de Pesos"), the currency MXN. The library does not add the 12 months of a year:
the annual figure is a sum made by the user (or by the optional calculations layer). A year the file holds
only in part (the one that is still filling) is marked in ``page_or_table`` (``PARTIAL_YEAR_NOTE``) and listed
in ``frame.attrs["partial_periods"]``; no value is changed.
"""
from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from pypemex.extract.shcp import ShcpCell
from pypemex.normalize.cutoff import downloaded_on
from pypemex.schema import make_frame

SOURCE = "shcp"
PARTIAL_YEAR_NOTE = "partial year: only the months published so far, not annualised"
ATTRIBUTION_SHCP = (
    "Ingreso, gasto, financiamiento y resultados (Estadísticas Oportunas de Finanzas Públicas), SHCP; "
    "https://www.secciones.hacienda.gob.mx/work/models/estadisticas_oportunas/datos_abiertos_eopf/ingreso_gasto_finan.csv"
)


def _currency(unit: str) -> str:
    return "MXN" if "peso" in unit.lower() else ""


def partial_years(cells: list[ShcpCell]) -> list[str]:
    """Years the file holds only up to a month before December (its ``PERIODO_FINAL`` says which)."""
    found = set()
    for cell in cells:
        end_year, end_month = (int(part) for part in cell.period_end.split("-"))
        if cell.year == end_year and end_month < 12:
            found.add(str(end_year))
    return sorted(found)


def normalize_shcp(cells: Iterable[ShcpCell], versions: dict[str, str] | None = None,
                   downloads: dict[str, str] | None = None) -> pd.DataFrame:
    """Long format; ``versions`` maps a document name to its manifest version, ``downloads`` to its download date."""
    versions = versions or {}
    cells = list(cells)
    partial = set(partial_years(cells))
    rows = []
    for cell in cells:
        year = str(cell.year)
        rows.append({
            "date": pd.Timestamp(year=cell.year, month=cell.month, day=1) + pd.offsets.MonthEnd(0),
            "period": f"{cell.year}-{cell.month:02d}", "period_type": "month", "concept": f"shcp|{cell.key}",
            "original_label": cell.label, "unit": cell.unit, "currency": _currency(cell.unit), "value": cell.value,
            "source": SOURCE, "document": cell.document,
            "page_or_table": f"line {cell.line}, sector '{cell.sector}', base '{cell.base}'"
                             + (f" [{PARTIAL_YEAR_NOTE}]" if year in partial else ""),
            "version": versions.get(cell.document, ""), "derived": False, "attribution": ATTRIBUTION_SHCP,
        })
    frame = make_frame(rows)
    frame["cutoff_date"] = downloaded_on(frame["document"], downloads)
    frame.attrs["partial_periods"] = sorted(partial)
    return frame
