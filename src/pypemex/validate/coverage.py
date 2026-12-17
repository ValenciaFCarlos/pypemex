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


EDGAR_COVERAGE_COLUMNS = (
    "source",
    "raw_facts",
    "mapped_facts",
    "catalog_concepts",
    "concepts_without_data",
    "concepts_without_data_names",
    "latest_annual_fiscal_year",
    "note",
)

EDGAR_ANNUAL_2025_NOTE = (
    "The annual 2025 closing is NOT in companyfacts: the latest 20-F with financial "
    "statement data is for fiscal year 2024. A 20-F filed for 2025 may appear, but "
    "only with a few supplementary facts (oil and gas disclosures), not the statements. "
    "Quarterly 6-K data for 2025 is present."
)


def edgar_coverage(raw: pd.DataFrame) -> pd.DataFrame:
    """One-row coverage report for the SEC EDGAR raw facts.

    Counts the raw facts, how many map to a catalog concept, and which catalog
    concepts have no data at all. ``latest_annual_fiscal_year`` is the latest
    year-end of a catalog concept reported in a 20-F (not any 20-F fact).
    """
    from pypemex.catalog.concepts import CONCEPTS, SOURCE_EDGAR, SOURCE_TAXONOMY

    labels = {c.source_label: c.canonical_name for c in CONCEPTS if c.source == SOURCE_EDGAR}
    in_taxonomy = raw["taxonomy"] == SOURCE_TAXONOMY
    mapped = raw[in_taxonomy & raw["tag"].isin(labels)]
    present = set(mapped["tag"])
    missing = sorted(name for label, name in labels.items() if label not in present)
    annual = mapped[(mapped["form"] == "20-F") & (mapped["fp"] == "FY")]
    last_year = int(annual["end"].str[:4].astype(int).max()) if not annual.empty else None
    return pd.DataFrame(
        [
            {
                "source": "SEC EDGAR companyfacts",
                "raw_facts": len(raw),
                "mapped_facts": len(mapped),
                "catalog_concepts": len(labels),
                "concepts_without_data": len(missing),
                "concepts_without_data_names": ", ".join(missing),
                "latest_annual_fiscal_year": last_year,
                "note": EDGAR_ANNUAL_2025_NOTE,
            }
        ],
        columns=list(EDGAR_COVERAGE_COLUMNS),
    )
