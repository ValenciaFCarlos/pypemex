"""Coverage: per document, how many tables were extracted, validated, harmonized.

Skeleton. The input is a table registry with one row per table found in a
document. Nothing is dropped silently: a table that could not be read stays in
the registry with ``extracted=False`` and a ``pending_reason``.
"""
from __future__ import annotations

import re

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


ANNEX_COVERAGE_COLUMNS = (
    "document",
    "sheets_total",
    "sheets_read",
    "tables_detected",
    "tables_mapped",
    "tables_unmapped",
    "unmapped_titles",
    "unreadable_reason",
)

_SHEET_REFERENCE = re.compile(r"^sheet (\d+):")


def annexes_coverage(sheets: pd.DataFrame, tables: pd.DataFrame, mapped: pd.DataFrame) -> pd.DataFrame:
    """Per workbook: sheets read, tables detected, mapped to the catalog, not mapped.

    ``mapped`` must be the unified frame built with ``version_policy="all"``
    (with ``"latest"`` an older annex would look unmapped only because a newer
    one replaced its rows). Index sheets are not counted as tables. A workbook
    that could not be read keeps its reason.
    """
    mapped_sheets: set[tuple[str, int]] = set()
    for document, reference in zip(mapped["document"], mapped["page_or_table"]):
        match = _SHEET_REFERENCE.match(reference)
        if match:
            mapped_sheets.add((document, int(match.group(1))))
    rows = []
    data_tables = tables[tables["kind"] == "table"]
    for document, book in sheets.groupby("document", sort=True):
        own = data_tables[data_tables["document"] == document]
        flags = [(document, int(n)) in mapped_sheets for n in own["sheet_number"]]
        unmapped = [t for t, f in zip(own["title"], flags) if not f]
        reasons = sorted({r for r in book["reason"].dropna() if r})
        rows.append(
            {
                "document": document,
                "sheets_total": int(book["sheet_number"].notna().sum()),
                "sheets_read": int(book["read"].sum()),
                "tables_detected": len(own),
                "tables_mapped": sum(flags),
                "tables_unmapped": len(unmapped),
                "unmapped_titles": "; ".join(dict.fromkeys(unmapped)),
                "unreadable_reason": " | ".join(reasons),
            }
        )
    return pd.DataFrame(rows, columns=list(ANNEX_COVERAGE_COLUMNS))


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
