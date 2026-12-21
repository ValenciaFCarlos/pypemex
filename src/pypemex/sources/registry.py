"""The sources pypemex knows about and their status."""
from __future__ import annotations

import pandas as pd

SOURCES_COLUMNS = ("key", "source", "status", "requires_setup", "setup")

_SOURCES = (
    ("sec", "SEC EDGAR (Pemex 20-F and 6-K XBRL data)", "available", True,
     "asks for a name and an email the first time it is used"),
    ("pemex_annexes", "Pemex quarterly and annual report annexes (pemex.com, Excel)", "available", False,
     "no setup needed"),
    ("pemex_statements", "Pemex audited financial statements (pemex.com, PDF): pilot tables (debt maturity horizon, duties and interest paid, exchange result of debt, DEXTH, DEXPH)", "pilot", False,
     "no setup needed; use pemex_debt_maturity_horizon() and pemex_statement_tables(), not financials()"),
    ("bdi", "Pemex Base de Datos Institucional (BDI, ebdi.pemex.com): pilot annual tables (production, exports, imports, internal sales)", "pilot", False,
     "no setup needed; use pemex_bdi_table(), not financials()"),
    ("shcp", "SHCP Estadísticas Oportunas de Finanzas Públicas (hacienda.gob.mx, open-data CSV): pilot monthly series (public-sector and petroleum revenue)", "pilot", False,
     "no setup needed; use shcp_table() (downloads one file of about 140 MB the first time), not financials()"),
    ("banxico", "Banxico economic data", "coming soon", False, ""),
    ("inegi", "INEGI statistics", "coming soon", False, ""),
    ("eia", "EIA energy data", "coming soon", False, ""),
)

AVAILABLE_KEYS = tuple(row[0] for row in _SOURCES if row[2] == "available")
KNOWN_KEYS = tuple(row[0] for row in _SOURCES)


def list_sources() -> pd.DataFrame:
    """One row per source: key, name, status and whether it needs setup."""
    return pd.DataFrame(_SOURCES, columns=list(SOURCES_COLUMNS))
