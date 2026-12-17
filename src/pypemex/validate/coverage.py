"""Coverage: per document, how many tables were extracted, validated, harmonized.

Skeleton. The input is a table registry with one row per table found in a
document. Nothing is dropped silently: a table that could not be read stays in
the registry with ``extracted=False`` and a ``pending_reason``.
"""
from __future__ import annotations

import pandas as pd

TABLE_REGISTRY_COLUMNS = (
    "document",
    "table_id",
    "extracted",
    "validated",
    "harmonized",
    "pending_reason",
)

COVERAGE_COLUMNS = (
    "document",
    "tables_total",
    "tables_extracted",
    "tables_validated",
    "tables_harmonized",
    "tables_pending",
)


def coverage_report(registry: pd.DataFrame) -> pd.DataFrame:
    """Count tables per document: total, extracted, validated, harmonized, pending."""
    missing = [c for c in TABLE_REGISTRY_COLUMNS if c not in registry.columns]
    if missing:
        raise ValueError(f"table registry is missing columns: {missing}")
    if registry.empty:
        return pd.DataFrame(columns=list(COVERAGE_COLUMNS))
    flags = registry.assign(
        tables_total=1,
        tables_extracted=registry["extracted"].astype(bool).astype(int),
        tables_validated=registry["validated"].astype(bool).astype(int),
        tables_harmonized=registry["harmonized"].astype(bool).astype(int),
        tables_pending=(~registry["extracted"].astype(bool)).astype(int),
    )
    report = flags.groupby("document", as_index=False)[list(COVERAGE_COLUMNS[1:])].sum()
    return report[list(COVERAGE_COLUMNS)]
