"""SHCP series of Pemex (F28): the 36 series of the unit "Petróleos Mexicanos (PEMEX)" of the open-data file.

The file "Ingreso, gasto, financiamiento y resultados" prints one sector or institutional unit per series. The unit
``Petróleos Mexicanos (PEMEX)`` holds 36 series (keys ``XKC...``); the same keys with ``XKB`` belong to the rest of the
direct-control paraestatal sector *without* Pemex and are not Pemex. The data dictionary of the SHCP defines the columns
of the file (unit "Miles de pesos", base "Pagado" = cash or equivalents, monthly) and the sectors; it does **not** define
the series: for what a series measures the only evidence is its printed ``NOMBRE``. The English name below comes from a
rule (the printed text without its prefix "Ingreso/Gasto/... de Finanzas Públicas" and without the suffix "(Pemex)"); it is
a name, not a definition. Nothing is summed: the file already holds each series, and the library adds nothing.
"""
from __future__ import annotations

# key -> (English name, SUBTEMA as printed). The printed label is read from the file (``original_label``).
SHCP_PEMEX_SERIES = {
    "XKC0000": ("financial_balance", "Resultado"),
    "XKC0101": ("primary_balance", "Resultado"),
    "XKC0102": ("balance_before_transfers", "Resultado"),
    "XKC0104": ("own_revenue", "Ingreso"),
    "XKC0105": ("net_sales_of_goods_and_services", "Ingreso"),
    "XKC0106": ("sales_of_goods_and_services", "Ingreso"),
    "XKC0113": ("duties_and_enteros", "Gasto"),
    "XKC0114": ("social_security_contributions", "Ingreso"),
    "XKC0115": ("social_security_contributions_imss", "Ingreso"),
    "XKC0116": ("social_security_contributions_issste", "Ingreso"),
    "XKC0122": ("transfers_total", "Ingreso"),
    "XKC0123": ("transfers_current", "Ingreso"),
    "XKC0126": ("transfers_capital", "Ingreso"),
    "XKC0130": ("total_expenditure", "Gasto"),
    "XKC0131": ("programmable_expenditure", "Gasto"),
    "XKC0133": ("operating_expenditure", "Gasto"),
    "XKC0134": ("personal_services", "Gasto"),
    "XKC0139": ("pensions", "Gasto"),
    "XKC0143": ("other_outlays", "Gasto"),
    "XKC0144": ("third_party_outlays_net", "Gasto"),
    "XKC0145": ("capital_expenditure", "Gasto"),
    "XKC0146": ("physical_investment", "Gasto"),
    "XKC0154": ("financial_investment", "Gasto"),
    "XKC0155": ("recoverable_outlays_net", "Gasto"),
    "XKC0156": ("financial_investment_other", "Gasto"),
    "XKC0157": ("net_financial_cost_interest", "Gasto"),
    "XKC0160": ("net_financing", "Financiamiento"),
    "XKC0161": ("net_borrowing", "Financiamiento"),
    "XKC0168": ("change_in_cash_balances", "Financiamiento"),
    "XKC0171": ("own_revenue_excluding_statutory", "Ingreso"),
    "XKC0174": ("other_operating_expenditure", "Gasto"),
    "XKC0177": ("domestic_sales_of_goods_and_services", "Ingreso"),
    "XKC0178": ("external_sales_of_goods_and_services", "Ingreso"),
    "XKC0179": ("miscellaneous_revenue", "Ingreso"),
    "XKC0180": ("materials_and_supplies_with_pidiregas", "Gasto"),
    "XKC0181": ("general_services_with_pidiregas", "Gasto"),
}

SHCP_UNIT = "Miles de Pesos"
SHCP_BASE = "Pagado"
SHCP_SUBTOPIC = {"Ingreso": "revenue", "Gasto": "expenditure", "Financiamiento": "financing", "Resultado": "balance"}
