"""F29: the unit a row prints in its own label or heading (RSVREG and the value/price blocks of three tables) and the
Pemex-only denominator of the SHCP. Offline: hand-made exports. With PYPEMEX_RUN_NETWORK=1 the tests read the cache (``.cache``)."""
import csv
import hashlib
from pathlib import Path

import pandas as pd
import pytest

import pypemex as pm
from pypemex.extract.pemex_bdi_raw import parse_raw_table
from pypemex.normalize.normalized_cells import bdi_normalized
from pypemex.normalize.pemex_bdi import normalize_raw_path
from pypemex.normalize.pemex_bdi_raw import raw_frame
from pypemex.normalize.printed_units import printed_unit
from pypemex.validate.cell_coverage import shcp_cell_coverage

RSVREG_TEXT = "\n".join([
    '"Petróleos Mexicanos"', '"Dirección de Planeación, Coordinación, Desempeño y Sostenibilidad"',
    '"Reservas y producción de hidrocarburos totales (a)(b)"', '"(millones de barriles de petróleo crudo equivalente)"', '""',
    ',"OBSERVADO","","",""', '""', ',"2024","2025"',
    '"Probadas (c)","7488.8","7450.6"',
    '"    Subdirección de Producción Región Sur","1.0","2.0"', '"",,',
    '"Memorandum",,', '"",,',
    '"Reservas de gas  seco (MMMpc)","22318.8","21381.3"',
    '"        Subdirección de Producción Región Sur","3.0","4.0"', '"",,',
    '"Producción de hidrocarburos (d) (Mmbpce)","10.0","11.0"', '"",,',
    '"(a) Cifras al 1 de enero."',
]) + "\n"


def rsvreg():
    # the export lists the years in the columns as I/<year>; the tests only need the rows, so the years are read from the header
    return parse_raw_table(RSVREG_TEXT.replace(',"2024","2025"', ',"I/2024","I/2025"'), "RSVREG", "RSVREG.csv")


def test_the_gas_row_of_rsvreg_takes_the_unit_its_label_prints_and_the_rest_keeps_the_table_unit():
    table = rsvreg()
    raw = raw_frame([table])
    assert set(raw["unit"]) == {"millones de barriles de petróleo crudo equivalente"} and set(raw["unit_source"]) == {"table"}
    frame = normalize_raw_path(raw)
    gas = frame[frame["original_label"].str.contains("MMMpc")]
    assert len(gas) == 2 and set(gas["unit"]) == {"MMMpc"}
    under = frame[frame["concept"].str.contains("reservas_de_gas_seco_mmmpc")]
    assert len(under) == 4 and set(under["unit"]) == {"MMMpc"}      # the regions under the gas row are in the same unit
    rest = frame[~frame["concept"].str.contains("reservas_de_gas_seco_mmmpc")]
    assert set(rest["unit"]) == {"millones de barriles de petróleo crudo equivalente"}   # Mmbpce is the table's unit, not changed
    assert sorted(frame["value"]) == sorted(raw["value"])


def test_the_normalized_layer_and_its_cell_ids_do_not_see_the_corrected_unit():
    raw = raw_frame([rsvreg()])
    mapped = normalize_raw_path(raw).assign(table="RSVREG")
    cells = bdi_normalized(raw, mapped)
    assert set(cells["unit"]) == {"millones de barriles de petróleo crudo equivalente"}   # the hash input is the raw unit
    assert cells["cell_id"].is_unique and cells["homologated"].all()


def test_printed_unit_rules():
    table = "miles de barriles diarios"
    assert printed_unit("Comercio exterior > Valor (MMUS$) > Total", "Exportaciones", table, "table") == "MMUS$"
    assert printed_unit("Ventas internas > Valor (MM$)", "Gas natural", table, "table") == "MM$"
    assert printed_unit("Comercio exterior > Precios (US$/b) > Importación", "Gas natural (US$/MMBtu)", table, "table") == "US$/MMBtu"
    assert printed_unit("", "Reservas de gas  seco (MMMpc)", "x", "table") == "MMMpc"
    assert printed_unit("Comercio exterior > Valor (MMUS$) > Petroquímicos (Mt)", "Importaciones", table, "table") == table   # conflict
    assert printed_unit("Valor (MM$) > Total (MMUS$)", "A", table, "table") == table                                         # two units
    assert printed_unit("Valor (MM$)", "A (MMpcd)", "MMpcd", "label") == "MMpcd"                  # a unit the raw layer read stays
    assert printed_unit("", "Mezcla (pesado)", table, "table") == table and printed_unit("", "Total (3)", table, "table") == table


def test_coverage_row_of_the_shcp_has_both_denominators_and_other_rows_have_none():
    row = shcp_cell_coverage(1000, 100, "f.csv", pemex_rows=200, pemex_mapped=150)[0]
    assert (row["percent"], row["pemex_cells"], row["pemex_homologated"], row["pemex_percent"]) == (10.0, 200, 150, 75.0)
    assert "pemex_cells" not in shcp_cell_coverage(1000, 100, "f.csv")[0]


# ---- the repository cache --------------------------------------------------------------------------------------------

CACHE_BDI = Path(".cache/pemex_bdi")
CELL_ID_DIGEST = "f9bab386a71ad8fd3598c6e0fd38e6e7f30954416fdaf3d0976283513c4cd824"   # sha256 of the sorted 86,495 cell_id of F28


@pytest.mark.network
def test_the_86495_cell_ids_of_the_bdi_are_the_ones_of_f28():
    ids = sorted(pm.normalized_cells(sources=["pemex_bdi"], cache_dir=".cache")["cell_id"])
    assert len(ids) == 86495 and hashlib.sha256("\n".join(ids).encode()).hexdigest() == CELL_ID_DIGEST


@pytest.mark.network
def test_every_corrected_unit_is_printed_in_the_csv_line_or_in_a_row_above_it():
    from pypemex.api import _bdi_inputs

    raw, mapped = _bdi_inputs(".cache", False, False)
    by_cell = raw.drop_duplicates(["table_code", "line"]).set_index(["table_code", "line"])
    corrected = {"MMMpc": 115, "MM$": 1020, "MMUS$": 717, "US$/b": 582, "US$/MMBtu": 37}
    cells = mapped[mapped["unit"].isin(corrected) & mapped["table"].isin(["RSVREG", "MESTADOP", "DAESOPS", "AEPSPMX1"])]
    assert cells.groupby("unit").size().to_dict() == corrected
    texts: dict[str, list[str]] = {}
    for code, line, unit in set(zip(cells["table"], cells["page_or_table"].str.extract(r"line (\d+)")[0].astype(int), cells["unit"])):
        document = by_cell.loc[(code, line), "document"]
        if document not in texts:
            texts[document] = [r[0] for r in csv.reader(open(CACHE_BDI / document, encoding="utf-8")) if r]
        printed = texts[document]
        assert any(f"({unit})" in text for text in printed), (code, line, unit)   # the export itself prints "(<unit>)"


@pytest.mark.network
def test_rsvreg_gas_row_is_the_memorandum_column_of_hcsrsv_in_mmmpc():
    mapped = pm.pemex_bdi_table("HCSRSV", first_year=1990, cache_dir=".cache")
    memo = mapped[(mapped["unit"] == "MMMpc") & (mapped["concept"].str.count(r"\|") == 3) & mapped["concept"].str.startswith("bdi|HCSRSV|total|")]
    memo = dict(zip(memo["period"], memo["value"]))
    raw = pm.pemex_bdi_raw_cells(["RSVREG"], cache_dir=".cache", progress=False)
    gas = raw[raw["original_label"].str.contains("MMMpc") & (raw["section"] == "")]
    pairs = [(memo[p], v) for p, v in zip(gas["period"], gas["value"]) if p in memo]
    assert len(pairs) >= 20 and all(a == pytest.approx(b, abs=0.01) for a, b in pairs)


@pytest.mark.network
def test_shcp_coverage_has_the_whole_file_and_the_pemex_only_denominator():
    row = pm.coverage(sources=["shcp"], cache_dir=".cache").iloc[0]
    assert (row["cells"], row["homologated"], row["percent"]) == (465598, 41 * 190, 1.67)
    assert (row["pemex_cells"], row["pemex_homologated"], row["pemex_percent"]) == (6840, 36 * 190, 100.0)
