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
_DEBT = r"(deuda financiera consolidada total|consolidated total financial debt)"  # 2T19 prints it in English
_EBITDA = r"reconciliacion de los ingresos antes de intereses"
_BALANCE = r"(estado de situacion financiera|balance general consolidado)"
_DUTIES = r"impuestos y derechos"
_INTEREST = (r"(intereses a cargo e intereses a favor|rendimiento \(costo\) financiero|\(costo\) rendimiento financiero)")
# EXP-1: the 2013 annexes call this table 'Rendimiento (costo) financiero' (units "(Ps. MM)", "(U.S.$MM)")
_DERIVATIVES = r"instrumentos financieros derivados$"
# F22: operations, ratios and cost tables. Units are given by the concept because these tables print none.
_PRODUCTION_STATS = r"principales estadisticas de produccion"
_CRUDE_BY_TYPE = r"produccion de (crudo|hidrocarburos liquidos) por tipo"  # renamed in the 2025 annexes, same figures
_CRUDE_BY_BLOCK = r"produccion de (crudo|hidrocarburos liquidos) por (bloques|subdireccion y activos)"
_GAS_BY_ASSET = r"produccion de gas (natural )?por (activo integral|bloques?|subdireccion y activos)"  # 1T18 and 3T19 print "por bloque"
_GAS_PRODUCTION = r"produccion de gas natural y envio de gas a la atmosfera"
_SEISMIC = r"informacion sismica"
_WELLS = r"pozos terminados y en operacion"
_RIGS = r"equipos de perforacion en operacion promedio"
_CRUDE_PROCESS = r"proceso de crudo"
_PRODUCTS = r"produccion de petroliferos"
_GAS_PROCESS = r"proceso de gas natural y produccion"
_PETROCHEMICALS = r"produccion de petroquimicos"
_DEER_PARK = r"principales estadisticas deer park"
_SAFETY = r"seguridad industrial y proteccion ambiental"
_SALES_VOLUME = r"volumen de ventas en el pais"
_EXPORT_VOLUME = r"volumen de exportaciones"
_IMPORT_VOLUME = r"volumen de importaciones"
_PRICES = r"tipos de cambio y precios de referencias promedio"
_RATIOS = r"indicadores financieros$"
_SELECTED_FINANCIAL = r"indicadores financieros seleccionados"
_REVENUE = r"ingresos por ventas y servicios"
_COSTS = r"costos y gastos de operacion"
_SELECTED = r"indicadores seleccionados"
# EXP-1: tables of the 2013-2018 annexes that later annexes print under another title or not at all.
_CRUDE_BY_ASSET = r"(pemex )?produccion de crudo por activo"   # the 2013-2017 title of the table later called "por bloques"
_PLATFORMS = r"(plataformas en operacion|operating offshore platforms)"
_REFERENCE = r"informacion de referencia"                      # the 2013-2015 table of reference prices
_EBITDA_ANNUAL = r"ebitda anual"                               # 4T17: "EBITDA anual 2012-2017"


@dataclass(frozen=True)
class AnnexConcept:
    canonical_name: str
    inventory_name: str  # the name used by the earlier Power BI project
    table_title: str     # regex, matched at the start of the normalized table title
    row_label: str       # regex, matched at the start of the normalized row label
    kind: str            # "flow" (a period) or "balance" (a closing date)
    source: str = SOURCE_ANNEXES
    note: str = ""
    # F22: tables of operations and ratios print no "(MXN millones)" row; the unit is then the one the label prints.
    unit: str = ""       # overrides the unit read from the header ("Mbd", "ratio", ...); empty = read it
    currency: str = ""   # overrides the currency read from the header; empty = read it
    after: str = ""      # regex: the row counts only after a row with this label (the same label repeats per block)
    layout: str = "periods"  # "periods" (years over columns) or "quarters" (a year, then 1T..4T; see _quarter_rows)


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
    # Income statement lines (4T25D prints them in this order; found by label, not by row).
    AnnexConcept("total_sales_and_services_income", "Revenue", _INCOME,
                 r"ingresos totales por ventas y servicios", "flow"),
    AnnexConcept("gross_profit", "GrossProfit", _INCOME, r"rendimiento \(perdida\) bruto", "flow"),
    AnnexConcept("operating_income", "ProfitLossFromOperatingActivities", _INCOME,
                 r"rendimiento \(perdida\) de operacion$", "flow",
                 note="before the Derecho petrolero del bienestar line"),
    AnnexConcept("administrative_expenses", "AdministrativeExpense", _INCOME,
                 r"gastos de administracion", "flow"),
    AnnexConcept("finance_cost", "FinanceCosts", _INCOME, r"costo financiero", "flow"),
    AnnexConcept("foreign_exchange_result", "CambiosNeto", _INCOME,
                 r"utilidad \(perdida\) en cambios", "flow"),
    AnnexConcept("net_result", "ProfitLoss", _INCOME, r"rendimiento \(perdida\) neta del ejercicio", "flow",
                 note="whole-group result, before the split into controlling and non-controlling"),
    # Balance sheet: closing balances.
    AnnexConcept("cash_and_cash_equivalents", "CashAndCashEquivalents", _BALANCE,
                 r"efectivo y equivalentes de efectivo", "balance"),
    AnnexConcept("current_assets", "CurrentAssets", _BALANCE, r"activo circulante", "balance"),
    AnnexConcept("current_liabilities", "CurrentLiabilities", _BALANCE, r"pasivo a corto plazo", "balance"),
    AnnexConcept("total_equity", "Equity", _BALANCE, r"total patrimonio", "balance",
                 note="includes the non-controlling interest, as the annex prints it"),
    AnnexConcept("operating_cash_flow", "CashFlowsFromUsedInOperatingActivities", _CASH_FLOW,
                 r"flujos netos de efectivo de actividades de operacion", "flow"),
    AnnexConcept("depreciation_and_amortisation", "DepreciationAndAmortisationExpense", _CASH_FLOW,
                 r"depreciacion y amortizacion$", "flow",
                 note="the adjustment row of the cash-flow statement ('Partidas relacionadas con actividades de "
                      "inversion'). The costs table and the EBITDA reconciliation print other D&A figures "
                      "(docs/known_differences.md); not mapped"),
    AnnexConcept("investing_cash_flow", "CashFlowsFromUsedInInvestingActivities", _CASH_FLOW,
                 r"flujos netos de efectivo de actividades de inversion", "flow",
                 note="as printed (negative when cash is spent)"),
    AnnexConcept("financing_cash_flow", "CashFlowsFromUsedInFinancingActivities", _CASH_FLOW,
                 r"flujos netos de efectivo de actividades de financiamiento", "flow"),
    # The cash-flow line for duties paid changed scope and wording between annexes: two concepts, no merge.
    AnnexConcept("shared_profit_duty_paid", "DerechosImpuestosPagados", _CASH_FLOW,
                 r"derechos por la utilidad compartida pagados?", "flow",
                 note="shared-profit duty only; later annexes print the line below instead"),
    AnnexConcept("profit_duties_and_welfare_duty_paid", "DerechosImpuestosPagados", _CASH_FLOW,
                 r"derechos a la utilidad y derecho del bienestar pagados?", "flow",
                 note="shared-profit duty plus Derecho petrolero del bienestar"),
    AnnexConcept("petroleum_welfare_duty", "DPB", _DUTIES, r"derecho petrolero del bienestar", "flow",
                 note="accrued; first appears in the 2025 annexes"),
    # F6: duties table (found by title; the row exists only in the annexes that print it).
    AnnexConcept("shared_profit_duty", "DUC", _DUTIES, r"derecho por la utilidad compartida", "flow",
                 note="accrued; printed from 4T19D to 4T25D, absent from the 2026 quarterly annexes"),
    AnnexConcept("hydrocarbon_extraction_duty", "DEXTH", _DUTIES, r"derechos a la extraccion$", "flow",
                 note="accrued; printed only from the 2025 annexes. That it is the inventory's DEXTH is a "
                      "reading by label, not checked against the financial statements; absent from the 2026 quarterly annexes"),
    AnnexConcept("hydrocarbon_exploration_duty", "DEXPH", _DUTIES, r"derechos a la exploracion$", "flow",
                 note="accrued; printed only from the 2025 annexes. That it is the inventory's DEXPH is a "
                      "reading by label, not checked against the financial statements"),
    # F7: income tax. The printed label lost "y otros" in the 4T25D annex; the 2024 figure is the same in both.
    AnnexConcept("income_tax", "ISR", _DUTIES, r"impuesto sobre la renta( y otros)?$", "flow",
                 note="accrued; labelled 'Impuesto sobre la renta y otros' up to 4T24_D and 'Impuesto sobre la renta' "
                      "from 4T25D. Same 2024 figure in both; that the scope is the same is not verified"),
    # F6: interest table. The same figures also appear in the income statement; each table keeps its own concept.
    AnnexConcept("net_finance_income_cost", "ResultadoFinanciero", _INTEREST, r"ingreso \(costo financiero\)", "flow",
                 note="the line the annex prints first; not calculated here"),
    AnnexConcept("interest_expense", "CostoFinanciero", _INTEREST, r"costo financiero$", "flow",
                 note="negative as printed; same label as the income-statement line mapped as finance_cost"),
    AnnexConcept("interest_income", "IngresoFinanciero", _INTEREST, r"ingreso financiero$", "flow"),
    AnnexConcept("derivative_instruments_result", "DerivadosFinancieros", _INTEREST,
                 r"rendimiento \(costo\) en instrumentos financieros derivados", "flow"),
    AnnexConcept("derivatives_cost", "CostoDerivadosFinancieros", _INTEREST,
                 r"costo por derivados financieros", "flow"),
    AnnexConcept("derivatives_income", "IngresoDerivadosFinancieros", _INTEREST,
                 r"ingreso por derivados financieros", "flow"),
    # F6: derivatives table. Labels repeat per block; the first one is the block associated with debt and assets.
    AnnexConcept("debt_derivatives_mark_to_market", "ValuacionDerivadosDeuda", _DERIVATIVES,
                 r"valuacion a mercado \(mxn millones\)", "balance",
                 note="first block of the table (derivatives associated with debt and assets)"),
    AnnexConcept("debt_derivatives_notional_amount", "MontoNominalDerivadosDeuda", _DERIVATIVES,
                 r"monto nominal \(mxn millones\)", "balance",
                 note="first block of the table (derivatives associated with debt and assets)"),
    AnnexConcept("total_financial_debt", "DeudaFinancieraTotal", _DEBT, r"deuda financiera total", "balance"),
    AnnexConcept("short_term_debt", "DeudaCortoPlazo", _DEBT, r"deuda corto plazo", "balance"),
    AnnexConcept("long_term_debt", "DeudaLargoPlazo", _DEBT, r"largo plazo", "balance"),
    # F22: one row per title, to read the tables that were not mapped. Production, processing, trade and safety rows
    # are operations data; the BDI is the inventory's source for them (docs/unmapped_annex_tables.md).
    AnnexConcept("total_hydrocarbons_production", "", _PRODUCTION_STATS, r"total de hidrocarburos", "flow",
                 unit="Mbpced",
                 note="the 2022 and 2023 figures of 4T23_D print the unit as MMbpced; the magnitude is the same"),
    AnnexConcept("heavy_crude_production", "", _CRUDE_BY_TYPE, r"pesado$", "flow", unit="Mbd",
                 note="the table is titled 'Producción de crudo por tipo' up to 4T24_D and 'Producción de hidrocarburos "
                      "líquidos por tipo' from the 2025 annexes; the 2024 figures are equal in both"),
    AnnexConcept("natural_gas_production_total", "", _GAS_PRODUCTION, r"total \(mmpcd\)", "flow", unit="MMpcd"),
    AnnexConcept("seismic_3d_surveyed", "", _SEISMIC, r"3d \(km2?\)", "flow", unit="km2",
                 note="4T19D prints the unit as km (3D (km)); the later annexes print km2, same magnitude"),
    AnnexConcept("wells_completed", "", _WELLS, r"pozos terminados$", "flow", unit="wells"),
    AnnexConcept("drilling_rigs_in_operation", "", _RIGS, r"total$", "flow", unit="rigs"),
    AnnexConcept("crude_oil_processed", "", _CRUDE_PROCESS, r"proceso total", "flow", unit="Mbd"),
    AnnexConcept("petroleum_products_production", "", _PRODUCTS, r"produccion total", "flow", unit="Mbd"),
    AnnexConcept("natural_gas_processed", "", _GAS_PROCESS, r"proceso de gas \(mmpcd\)", "flow", unit="MMpcd"),
    AnnexConcept("petrochemicals_production_total", "", _PETROCHEMICALS, r"produccion total", "flow", unit="Mt"),
    AnnexConcept("deer_park_total_processed", "", _DEER_PARK, r"total procesado", "flow", unit="Mbd",
                 note="the annual column of the annexes starts on 20 January (the table says so): not a calendar "
                      "year, so only the quarters are delivered"),
    AnnexConcept("greenhouse_gas_emissions", "", _SAFETY, r"emisiones de dioxido de carbono equivalente", "flow",
                 unit="MMt", note="4T22D and earlier print the unit as Mt, the later annexes as MMt; the magnitude "
                                  "(about 68 for 2022 in both) is the same"),
    AnnexConcept("sulfur_oxides_emissions", "", _SAFETY, r"emisiones de oxidos de azufre", "flow", unit="Mt"),
    AnnexConcept("exploration_production_sales_per_boe", "", _SELECTED,
                 r"ventas totales / produccion de hidrocarburos", "flow", unit="MXN/boe", currency="MXN",
                 note="the MXN column takes its unit from the row label '(MXN/bpce)'; the USD column prints "
                      "'(USD/bpce)' in 4T19D and '(USD/boe)' later (same unit, delivered as USD/boe). The segment is "
                      "named 'Pemex-Exploración y Producción' up to 4T24_D and 'Pemex segmento de Exploración y "
                      "Extracción' from 2025"),
    AnnexConcept("domestic_dry_gas_sales_volume", "", _SALES_VOLUME, r"gas seco \(mmpcd\)", "flow", unit="MMpcd"),
    AnnexConcept("crude_export_volume", "", _EXPORT_VOLUME, r"crudo \(mbd\)", "flow", unit="Mbd"),
    AnnexConcept("dry_gas_import_volume", "", _IMPORT_VOLUME, r"gas seco \(mmpcd\)", "flow", unit="MMpcd"),
    AnnexConcept("mexican_blend_price", "", _PRICES, r"mezcla mexicana \(usd/b\)", "flow", unit="USD/b",
                 currency="USD"),
    AnnexConcept("ebitda_to_sales_ratio", "", _RATIOS, r"ebitda / ventas totales", "flow", unit="ratio",
                 note="a fraction as printed (0.1859), not in percent"),
    AnnexConcept("working_capital", "", _SELECTED_FINANCIAL, r"capital de trabajo", "balance", unit="millions",
                 currency="MXN", note="negative when current liabilities exceed current assets, as printed"),
    AnnexConcept("domestic_gasoline_sales_income", "", _REVENUE, r"gasolinas$", "flow", after=r"ventas en mexico"),
    AnnexConcept("operating_costs_and_expenses", "", _COSTS, r"costos y gastos de operacion", "flow"),
    AnnexConcept("products_for_resale_purchases", "", _COSTS, r"compra de productos para reventa", "flow"),
    AnnexConcept("crude_production_by_block_total", "", _CRUDE_BY_BLOCK, r"total$", "flow", unit="Mbd",
                 layout="quarters", note="titled 'por bloques' with crude up to 4T24_D and with liquid hydrocarbons "
                                         "from the 2025 annexes"),
    AnnexConcept("natural_gas_production_by_asset_total", "", _GAS_BY_ASSET, r"total$", "flow", unit="MMpcd",
                 layout="quarters"),
)

# Segment tables: the columns are segments, the rows are items; each block of
# rows has a header such as "Del 1 de enero al 31 de diciembre de 2025".
# (4T24_D prints this title in English.)
SEGMENT_TABLE_TITLE = r"(informacion por segmentos|business segment information)"
# The dashboard's "SegVentas" is the row 'Clientes externos' (third parties), checked in F10 against the dashboard's
# 2025 E&P value (222,212.0 million). 'Ventas totales' adds intersegment sales and services; the dashboard does not read it.
# In 2022 only, the table prints one more row between 'Clientes externos' and 'Intersegmentos': the fuel incentive
# of the Federal Government (the dashboard's "SegVentas|Incentivo a combustibles (Gobierno Federal)").
SEGMENT_ROWS = (
    ("segment_sales", "", r"ventas totales$"),
    ("segment_external_sales", "SegVentas", r"clientes externos$"),
    ("segment_fuel_incentive", "SegVentas|Incentivo a combustibles (Gobierno Federal)",
     r"incentivo a los combustibles automotrices$"),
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


# F7: two table shapes that are not "one concept per row" (see docs/maturities_exposure_design.md).
# Maturities: closing balance, two unit columns, rows in blocks by denomination; the year is not in the table.
MATURITY_TABLE_TITLE = r"perfil de vencimientos de la deuda( financiera)?"   # without "financiera" in the 2013 annexes
MATURITY_CONCEPT = "debt_maturity"
MATURITY_INVENTORY_NAME = "VencimientosDeuda"
MATURITY_DENOMINATIONS = {"en pesos mexicanos": "pesos", "en otras monedas": "other_currencies"}
MATURITY_TOTAL_LABEL = r"deuda (financiera )?total"
# Exposure: shares per column group (by currency, fixed rate, floating rate), delivered in percent.
EXPOSURE_TABLE_TITLE = r"exposicion del principal de la deuda( financiera)?"
EXPOSURE_CONCEPT = "debt_exposure"
EXPOSURE_INVENTORY_NAME = "ExposicionDeuda"
EXPOSURE_GROUPS = {"por moneda": "by_currency", "a tasa fija": "fixed_rate", "a tasa flotante": "floating_rate",
                   "by currency": "by_currency", "at fixed rate": "fixed_rate", "at floating rate": "floating_rate"}  # 4T19 prints English headers
EXPOSURE_ROWS = {
    "total": "total",
    "dolares de e.u.a.": "us_dollars",
    "dolar de e.u.a.": "us_dollars",       # singular in the 2013 annexes
    "peso mexicano": "mexican_pesos",
    "euro": "euros",
    "yen": "yen",
    "pesos mexicanos": "mexican_pesos",
    "euros": "euros",
    "francos": "francs",
    "libras": "pounds",
    "yenes": "yen",
    "udis": "udis",
}


def load_annex_catalog() -> pd.DataFrame:
    """The annex concepts as a DataFrame, one row per concept."""
    return pd.DataFrame([asdict(c) for c in ANNEX_CONCEPTS])


def get_annex_concept(canonical_name: str) -> AnnexConcept:
    for concept in ANNEX_CONCEPTS:
        if concept.canonical_name == canonical_name:
            return concept
    raise KeyError(canonical_name)
