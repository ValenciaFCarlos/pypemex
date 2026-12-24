"""pypemex: extracts public Pemex data into one unified format.

Not official and not affiliated with Petróleos Mexicanos.
The core never imports pypemex.calculations (optional, user-replaceable).
"""
from pypemex.api import (
    coverage,
    coverage_by_topic,
    edgar_coverage_report,
    edgar_raw_facts,
    financials,
    homologation_controls,
    normalized_cells,
    pemex_annexes_coverage_report,
    pemex_annexes_raw_cells,
    pemex_annexes_tables,
    pemex_annexes_year_shifts,
    pemex_bdi_catalog,
    pemex_bdi_coverage,
    pemex_bdi_documents,
    pemex_bdi_raw_cells,
    pemex_bdi_table,
    pemex_debt_maturity_horizon,
    pemex_statement_tables,
    pemex_statements_raw_cells,
    pemex_statements_raw_coverage,
    shcp_table,
    shcp_update_status,
    sources,
)
from pypemex.schema import (
    ATTRIBUTION_PEMEX,
    COLUMNS,
    RAW_COLUMNS,
    SchemaError,
    make_frame,
    make_raw_frame,
    validate_frame,
    validate_raw_frame,
)
from pypemex.timeseries import series

__version__ = "0.1.0"

__all__ = [
    "ATTRIBUTION_PEMEX",
    "COLUMNS",
    "RAW_COLUMNS",
    "SchemaError",
    "__version__",
    "coverage",
    "coverage_by_topic",
    "edgar_coverage_report",
    "financials",
    "edgar_raw_facts",
    "make_frame",
    "homologation_controls",
    "make_raw_frame",
    "normalized_cells",
    "pemex_annexes_coverage_report",
    "pemex_annexes_raw_cells",
    "pemex_annexes_tables",
    "pemex_annexes_year_shifts",
    "pemex_bdi_catalog",
    "pemex_bdi_coverage",
    "pemex_bdi_documents",
    "pemex_bdi_raw_cells",
    "pemex_bdi_table",
    "pemex_debt_maturity_horizon",
    "pemex_statement_tables",
    "pemex_statements_raw_cells",
    "pemex_statements_raw_coverage",
    "shcp_table",
    "series",
    "shcp_update_status",
    "validate_frame",
    "sources",
    "validate_raw_frame",
]
