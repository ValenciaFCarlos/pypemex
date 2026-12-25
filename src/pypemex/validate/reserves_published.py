"""F31: published reserve totals of Pemex, kept as fixed values, to control the reserve columns of the BDI.

The figures were read (pdfplumber, 2026-12-25) from the official publications listed in ``SOURCES``; the library does not
download or ship those files, and nothing here depends on them. Every figure is the **Pemex total remanent reserve in
millions of barrels of crude oil equivalent (MMbpce)** of one category at 1 January of ``year``, as printed. Nothing is
summed or derived: a figure that is not printed clearly is not in the table.

``control`` compares the figures with the BDI columns ``total_mmbpce`` of HCSRSV, RSVANL and RSVREG. A concept is
``verified_official`` only when at least ``MIN_YEARS`` years match the printed figure to its printed decimal; every other
reserve concept keeps the weak control the BDI gives itself (the three tables repeat the same figures).
"""
from __future__ import annotations

import pandas as pd

SOURCES = {
    "P2015": "Pemex, Reservas de hidrocarburos al 1 de enero de 2015, Cuadro A4 (PDF page 16)",
    "P2019": "Pemex, Evaluacion de las reservas de hidrocarburos al 1 de enero de 2019, Cuadros 3.1, 3.3, 3.9, 3.11 (PDF pages 33, 36, 44, 46)",
    "P2020": "Pemex, Evaluacion de las reservas de hidrocarburos al 1 de enero de 2020, Cuadros 3.1, 3.3, 3.11 (PDF pages 35, 39, 50) and text of PDF page 45 (probables)",
}

CATEGORIES = ("total", "probadas", "probables", "posibles")

# (category, year): (value MMbpce, source key). 2016-2018 come from the 2019 publication (the cut-off date is printed for the
# publication, 1 January 2019, not row by row); 2019 is printed by both publications (same figure).
OFFICIAL = {
    ("total", 2015): (37404.8, "P2015"), ("probadas", 2015): (13017.4, "P2015"),
    ("probables", 2015): (9966.1, "P2015"), ("posibles", 2015): (14421.3, "P2015"),
    ("total", 2016): (22223.0, "P2019"), ("probadas", 2016): (9632.0, "P2019"),
    ("probables", 2016): (6452.2, "P2019"), ("posibles", 2016): (6138.9, "P2019"),
    ("total", 2017): (22148.5, "P2019"), ("probadas", 2017): (8561.8, "P2019"),
    ("probables", 2017): (6566.6, "P2019"), ("posibles", 2017): (7020.1, "P2019"),
    ("total", 2018): (21088.9, "P2019"), ("probadas", 2018): (7694.7, "P2019"),
    ("probables", 2018): (6529.1, "P2019"), ("posibles", 2018): (6865.1, "P2019"),
    ("total", 2019): (20452.6, "P2019"), ("probadas", 2019): (7010.3, "P2019"),
    ("probables", 2019): (6605.6, "P2019"), ("posibles", 2019): (6836.7, "P2019"),
    # 2020, "Valores Oficiales CNH" (row a). The probables row of Cuadro 3.9 repeats the probadas figures (printed
    # error); the probables figure is the one the text of the same publication prints.
    ("total", 2020): (17962.0, "P2020"), ("probadas", 2020): (7041.9, "P2020"),
    ("probables", 2020): (6143.3, "P2020"), ("posibles", 2020): (4776.8, "P2020"),
}

# 2020, "Valores Pemex" (row b): kept next to the official ones; the BDI column of 2020 does not carry them.
PEMEX_OWN_2020 = {"total": 19534.9, "probadas": 7216.2, "probables": 6395.6, "posibles": 5923.1}

# National totals (all operators, not Pemex alone), MMbpce, 1P / 2P / 3P. Not comparable with the Pemex columns.
NATIONAL = {
    2021: {"1P": 7985.2, "2P": 15248.8, "3P": 22847.0},   # CNH, Analisis de Reservas 1P, 2P y 3P al 1 de enero de 2021, Tabla 2 (PDF page 11)
    2023: {"1P": 8162.4, "2P": 15137.6, "3P": 23080.8},   # CNH, Resolucion CNH.E.06.01-2023, PDF pages 9 and 10
}

MIN_YEARS = 5
TOLERANCE = 0.051   # the figures print one decimal

# BDI concept per category (``total_mmbpce`` column of the Pemex total row, or the RSVREG row without a column)
CONCEPTS = {
    "total": ("bdi|HCSRSV|total|total_mmbpce", "bdi|RSVANL|total_valores_oficiales_dictaminados_por_cnh|total_mmbpce",
              "bdi|RSVREG|probadas_probables_posibles"),
    "probadas": ("bdi|HCSRSV|probadas|total_mmbpce", "bdi|RSVANL|probadas|total_mmbpce", "bdi|RSVREG|probadas_c"),
    "probables": ("bdi|HCSRSV|probables|total_mmbpce", "bdi|RSVANL|probables|total_mmbpce", "bdi|RSVREG|probables"),
    "posibles": ("bdi|HCSRSV|posibles|total_mmbpce", "bdi|RSVANL|posibles|total_mmbpce", "bdi|RSVREG|posibles"),
}

CONTROL_COLUMNS = ("concept", "category", "years", "matched", "differing", "status")


def control(mapped: pd.DataFrame) -> pd.DataFrame:
    """One line per reserve concept with a published counterpart: the years compared, those that match, those that differ.

    ``status``: ``verified_official`` (at least ``MIN_YEARS`` matched and none differs) or ``weak`` (anything else).
    """
    rows = []
    for category, concepts in CONCEPTS.items():
        for concept in concepts:
            frame = mapped[mapped["concept"] == concept]
            bdi = {int(str(p)[:4]): float(v) for p, v in zip(frame["period"], frame["value"])}
            years = sorted(year for (cat, year) in OFFICIAL if cat == category and year in bdi)
            ok = [y for y in years if abs(bdi[y] - OFFICIAL[(category, y)][0]) <= TOLERANCE]
            bad = [y for y in years if y not in ok]
            status = "verified_official" if len(ok) >= MIN_YEARS and not bad else "weak"
            rows.append({"concept": concept, "category": category, "years": len(years), "matched": len(ok),
                         "differing": ",".join(map(str, bad)), "status": status})
    return pd.DataFrame(rows, columns=list(CONTROL_COLUMNS))
