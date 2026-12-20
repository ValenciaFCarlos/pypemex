"""Debt maturity horizon of the audited statements in the unified long format.

One row per published cell: the six buckets and the total, as printed, in thousands
of pesos. The library does not sum, split or convert anything: V5 and V6 of the
dashboard are the fifth and sixth printed columns; the first four buckets and the
annexes' own buckets are compared in the tests, not merged here.
"""
from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from pypemex.extract.pemex_statements import DebtMaturityHorizon
from pypemex.schema import ATTRIBUTION_PEMEX, make_frame

SOURCE = "pemex_statements"
CONCEPT = "debt_maturity_horizon"


def bucket_key(header: str) -> str:
    """'2026' -> '2026'; '2031 en adelante' -> '2031_onward'; 'Total' -> 'total'."""
    if header.lower() == "total":
        return "total"
    year, *rest = header.split()
    return f"{year}_onward" if rest else year


def normalize_horizon(tables: Iterable[DebtMaturityHorizon], versions: dict[str, str] | None = None) -> pd.DataFrame:
    """Long format; ``versions`` maps a PDF file name to its manifest version."""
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
    return make_frame(rows)
