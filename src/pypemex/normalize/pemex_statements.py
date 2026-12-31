"""Debt maturity horizon of the audited statements in the unified long format.

One row per published cell: the six buckets and the total, as printed, in thousands
of pesos. The library does not sum, split or convert anything: V5 and V6 of the
dashboard are the fifth and sixth printed columns; the first four buckets and the
annexes' own buckets are compared in the tests, not merged here.
"""
from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from pypemex.extract.pemex_statement_tables import StatementCell
from pypemex.extract.pemex_statements import DebtMaturityHorizon
from pypemex.normalize.cutoff import downloaded_on
from pypemex.schema import ATTRIBUTION_PEMEX, make_frame

SOURCE = "pemex_statements"
CONCEPT = "debt_maturity_horizon"


def bucket_key(header: str) -> str:
    """'2026' -> '2026'; '2031 en adelante' -> '2031_onward'; 'Total' -> 'total'."""
    if header.lower() == "total":
        return "total"
    year, *rest = header.split()
    return f"{year}_onward" if rest else year


def normalize_horizon(tables: Iterable[DebtMaturityHorizon], versions: dict[str, str] | None = None,
                      downloads: dict[str, str] | None = None) -> pd.DataFrame:
    """Long format; ``versions`` maps a PDF file name to its manifest version, ``downloads`` to its download date."""
    versions = versions or {}
    rows = []
    for table in tables:
        closing = pd.Timestamp(year=table.fiscal_year, month=12, day=31)
        for header, value in zip(table.headers, table.values, strict=True):
            rows.append({
                "date": closing, "period": str(table.fiscal_year), "period_type": "instant",
                "concept": f"{CONCEPT}|{bucket_key(header)}",
                "original_label": f"{table.row_label} | {header}",
                "unit": table.unit, "currency": table.currency, "value": float(value),
                "source": SOURCE, "document": table.document,
                "page_or_table": f"page {table.page}: horizonte de vencimientos de la deuda | {header}",
                "version": versions.get(table.document, ""), "derived": False,
                "attribution": ATTRIBUTION_PEMEX,
            })
    frame = make_frame(rows)
    frame["cutoff_date"] = downloaded_on(frame["document"], downloads)
    return frame


_TABLE_NAMES = {
    "cash_flow": "estado de flujo de efectivo",
    "debt_movement": "nota de deuda, movimientos de la deuda",
    "exchange_result": "nota de riesgos, resultado cambiario",
    "extraction_duty_note": "nota de impuestos y derechos, DEXTH",
    "exploration_duty_note": "nota de impuestos y derechos, DEXPH",
    "debt_by_instrument": "nota de deuda, instrumentos, monedas y totales",
    "debt_by_currency": "nota de deuda, instrumentos, monedas y totales",
    "debt_totals": "nota de deuda, instrumentos, monedas y totales",
}


def normalize_cells(cells: Iterable[StatementCell], versions: dict[str, str] | None = None,
                    downloads: dict[str, str] | None = None) -> pd.DataFrame:
    """Long format for the simple tables and note sentences: one row per printed figure and year.

    ``original_label`` is the wording as printed; the sign is the printed one. The same
    year can appear in two PDFs (as a comparative column); the rows differ in ``document``.
    """
    versions = versions or {}
    rows = []
    for cell in cells:
        table = cell.concept.split("|")[0]
        rows.append({
            "date": pd.Timestamp(year=cell.year, month=12, day=31), "period": str(cell.year),
            "period_type": cell.period_type, "concept": cell.concept, "original_label": cell.original_label,
            "unit": cell.unit, "currency": cell.currency, "value": float(cell.value),
            "source": SOURCE, "document": cell.document,
            "page_or_table": f"page {cell.page}: {_TABLE_NAMES[table]}",
            "version": versions.get(cell.document, ""), "derived": False, "attribution": ATTRIBUTION_PEMEX,
        })
    frame = make_frame(rows)
    frame["cutoff_date"] = downloaded_on(frame["document"], downloads)
    return frame
