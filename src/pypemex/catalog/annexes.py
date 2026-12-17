"""Catalog of the Pemex annex concepts.

A concept is found by CONTENT: the title of the table and the label of the row
(both compared without accents and case), never by sheet number. The label kept
in the output is the one the annex prints. Nothing is calculated: EBITDA is the
figure Pemex reports in the reconciliation table.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

SOURCE_ANNEXES = "Pemex annexes (pemex.com, Excel)"

_INCOME = r"estado de resultados consolidado"
_CASH_FLOW = r"estados consolidados de flujo de efectivo"
_DEBT = r"deuda financiera consolidada total"
_EBITDA = r"reconciliacion de los ingresos antes de intereses"


@dataclass(frozen=True)
class AnnexConcept:
    canonical_name: str
    inventory_name: str  # the name used by the earlier Power BI project
    table_title: str     # regex, matched at the start of the normalized table title
    row_label: str       # regex, matched at the start of the normalized row label
    kind: str            # "flow" (a period) or "balance" (a closing date)
    source: str = SOURCE_ANNEXES
    note: str = ""


ANNEX_CONCEPTS = (
    AnnexConcept("ebitda", "EBITDA", _EBITDA,
                 r"ingresos antes de intereses, impuestos, depreciacion y amortizacion", "flow",
                 note="the EBITDA reported by Pemex, not calculated"),
    AnnexConcept("distribution_costs", "DistributionCosts", _INCOME,
                 r"gastos de distribucion, transportacion y venta", "flow"),
    AnnexConcept("domestic_sales", "VentasMexico", _INCOME, r"ventas en mexico", "flow"),
    AnnexConcept("export_sales", "VentasExportacion", _INCOME, r"ventas de exportacion", "flow"),
    AnnexConcept("services_income", "IngresosServicios", _INCOME, r"ingresos por servicios", "flow"),
    AnnexConcept("wells_and_assets_impairment", "DeterioroPozos", _INCOME,
                 r"deterioro( \(reversa\))? de pozos", "flow"),
    AnnexConcept("direct_cost_of_sales", "CostoVentasDirecto", _INCOME, r"costo de ventas", "flow"),
    AnnexConcept("other_income", "OtrosIngresos", _INCOME, r"otros ingresos", "flow"),
    AnnexConcept("other_expenses", "OtrosGastos", _INCOME, r"otros gastos", "flow"),
    AnnexConcept("federal_government_contributions", "AportacionesGF", _CASH_FLOW,
                 r"incremento a las aportaciones del gobierno federal", "flow",
                 note="cash capital contributions only"),
    AnnexConcept("loan_principal_payments", "PagosPrincipal", _CASH_FLOW,
                 r"pagos de principal de prestamos", "flow"),
    AnnexConcept("loans_obtained", "PrestamosObtenidos", _CASH_FLOW,
                 r"prestamos obtenidos a traves de instituciones financieras", "flow"),
    AnnexConcept("total_financial_debt", "DeudaFinancieraTotal", _DEBT, r"deuda financiera total", "balance"),
    AnnexConcept("short_term_debt", "DeudaCortoPlazo", _DEBT, r"deuda corto plazo", "balance"),
    AnnexConcept("long_term_debt", "DeudaLargoPlazo", _DEBT, r"largo plazo", "balance"),
)

# Segment tables: the columns are segments, the rows are items; each block of
# rows has a header such as "Del 1 de enero al 31 de diciembre de 2025".
# (4T24_D prints this title in English.)
SEGMENT_TABLE_TITLE = r"(informacion por segmentos|business segment information)"
SEGMENT_ROWS = (
    ("segment_sales", "SegVentas", r"ventas totales$"),
    ("segment_operating_income", "SegRendOper", r"rendimiento \(perdida\) de operacion$"),
)
# Segment names as printed (normalized) -> English key.
SEGMENT_KEYS = {
    "exploracion y produccion": "exploration_and_production",
    "exploracion y extraccion": "exploration_and_production",
    "transformacion industrial": "industrial_transformation",
    "logistica": "logistics",
    "deer park r.l.p.": "deer_park",
    "deer park": "deer_park",
    "comercializadoras": "trading_companies",
    "corporativo": "corporate",
    "corporativo y otros": "corporate",
    "otras companias subsidiarias": "other_subsidiaries",
    "eliminaciones": "eliminations",
    "total": "total",
}


def load_annex_catalog() -> pd.DataFrame:
    """The annex concepts as a DataFrame, one row per concept."""
    return pd.DataFrame([asdict(c) for c in ANNEX_CONCEPTS])


def get_annex_concept(canonical_name: str) -> AnnexConcept:
    for concept in ANNEX_CONCEPTS:
        if concept.canonical_name == canonical_name:
            return concept
    raise KeyError(canonical_name)
