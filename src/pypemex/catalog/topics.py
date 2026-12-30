"""Topics a user searches first (F27) and the rule that assigns a BDI table or an annex table to one.

A topic is only a way to group tables and cells for the coverage report and the homologation plan
(``docs/homologation_plan.md``); it is not a concept and nothing is published under it. The rules read the printed
title of the table, compared without accents and case.
"""
from __future__ import annotations

import re
import unicodedata

TOPICS = {
    "debt": "Short- and long-term debt: financial debt, maturities, currency exposure, interest, derivatives",
    "cash_flow": "Cash flow statement",
    "revenue": "Income statement, sales revenue, costs and expenses, EBITDA, financial ratios, segments",
    "taxes_duties": "Taxes and duties (ISR, DUC, DEXTH, DEXPH, Derecho petrolero del bienestar)",
    "production": "Crude oil and natural gas production, wells, rigs, seismic",
    "refining_gasoline": "Refining, fuels (gasoline, diesel, jet fuel, LPG), processing, domestic sales volume",
    "trade": "Exports and imports (volume, value, price)",
    "reserves": "Hydrocarbon reserves",
    "financial_position": "Balance sheet (assets, liabilities, equity)",
    "other": "Everything else (safety, environment, petrochemicals, human resources, visits)",
}

_RULES = (
    ("reserves", r"reservas"),
    ("trade", r"comercio exterior|exportacion|importacion|balanza de divisas|precio promedio del petroleo crudo exportado"),
    ("debt", r"deuda|consolidated total financial debt|vencimientos|instrumentos financieros derivados|intereses a cargo|resultado integral de financiamiento|rendimiento \(costo\) financiero"),
    ("cash_flow", r"flujo de efectivo"),
    ("taxes_duties", r"impuestos y derechos|impuestos, derechos y aprovechamientos"),
    ("financial_position", r"situacion financiera|balance general|^patrimonio"),
    ("revenue", r"estado de resultados|ingresos por ventas|costos y gastos|reconciliacion de los ingresos|"
                r"indicadores financieros|indicadores seleccionados|ebitda anual|otros resultados integrales|rendimiento \(perdida\) neto ajustado|"
                r"informacion por segmentos|business segment|"
                r"valor de (las )?ventas internas|valor de ventas internas|tipos de cambio y precios|informacion de referencia"),
    ("production", r"produccion de (hidrocarburos|petroleo|gas natural|crudo)|principales estadisticas de produccion|"
                   r"produccion y distribucion de gas|distribucion de gas natural|pozos|equipos de perforacion|"
                   r"perforacion|sismica|estadisticas operativas|asignaciones seleccionadas|campos seleccionados|"
                   r"produccion de gas|produccion de crudo|activo integral|plataformas en operacion|operating offshore platforms"),
    ("refining_gasoline", r"productos petroliferos|proceso de (petroleo )?crudo|proceso de gas|capacidad de proceso|"
                          r"gasolina|estructura de precios|volumen de (las )?ventas|balance de gas|petroliferos|"
                          r"refiner|elaboracion de productos|estaciones de servicio|complejos procesadores|"
                          r"produccion de petroliferos|fraccionamiento|gas licuado|capacidad por complejo"),
)


def plain(text: str) -> str:
    text = unicodedata.normalize("NFD", str(text))
    return "".join(c for c in text if unicodedata.category(c) != "Mn").lower().strip()


def topic_of(title: str) -> str:
    """The topic of a table by its printed title; ``other`` when no rule reads it."""
    text = plain(title)
    for topic, pattern in _RULES:
        if re.search(pattern, text):
            return topic
    return "other"
