"""F30: units proved under headings, the unit audit of every homologated cell (permanent) and the annex units the sheets print.
Offline: hand-made data. With PYPEMEX_RUN_NETWORK=1 the tests read the repository cache (``.cache``)."""
import hashlib
import warnings

import pandas as pd
import pytest

import pypemex as pm
from pypemex.normalize.annex_units import fill_unknown_units, printed_annex_levels, unit_key as annex_key
from pypemex.normalize.printed_units import PROVEN_UNITS, UNIT_TO_CONFIRM, printed_unit, unit_key, unit_to_confirm
from pypemex.validate import unit_audit as ua
from pypemex.validate.unit_proofs import pinned_units, unit_proofs

COLUMNS = ["table_code", "table_title", "section", "original_label", "column_label", "period", "value", "unit", "unit_source",
           "document", "line"]


def raw_rows():
    """A table whose line is volume of liquids, with a block ``Petroquímicos (Mt)`` whose children add up to it, a block
    ``Hidrocarburos totales (Mbpced)`` whose children do not, and a twin of the first block in another table."""
    rows, line = [], 0
    line_unit = "miles de barriles diarios"

    def add(code, section, label, values, unit=line_unit, source="table"):
        nonlocal line
        line += 1
        for year, v in values.items():
            rows.append([code, "t", section, label, "", str(year), float(v), unit, source, f"{code}.csv", line])

    years = range(1990, 2015)
    add("T1", "", "Petroquímicos (Mt)", {y: 30 + 3 * (y - 1990) for y in years}, "Mt", "label")
    add("T1", "Petroquímicos (Mt)", "Etano", {y: 10 + (y - 1990) for y in years})
    add("T1", "Petroquímicos (Mt)", "Azufre", {y: 20 + 2 * (y - 1990) for y in years})
    add("T1", "", "Hidrocarburos totales (Mbpced)", {y: 1000 + y - 1990 for y in years}, "Mbpced", "label")
    add("T1", "Hidrocarburos totales (Mbpced)", "Crudo", {y: 700 + (y - 1990) % 5 for y in years})
    add("T1", "Hidrocarburos totales (Mbpced)", "Otros", {y: 100 + (y - 1990) % 3 for y in years})
    add("T2", "Comercio exterior", "Petroquímicos (Mt)", {y: 5 + y - 1990 for y in years}, "Mt", "label")   # the twin, printed unit
    add("T1", "Comercio exterior > Petroquímicos (Mt)", "Exportaciones", {y: 5 + y - 1990 for y in years})
    return pd.DataFrame(rows, columns=COLUMNS)


def test_children_that_add_up_to_their_heading_take_its_unit_and_the_twin_is_found_in_another_table():
    proofs = unit_proofs(raw_rows()).set_index(["table", "section", "label"])
    assert proofs.loc[("T1", "Petroquímicos (Mt)", "Etano"), ["status", "unit", "sum"]].tolist() == ["corrected", "Mt", "Mt"]
    assert proofs.loc[("T1", "Petroquímicos (Mt)", "Azufre"), "unit"] == "Mt"
    assert proofs.loc[("T1", "Comercio exterior > Petroquímicos (Mt)", "Exportaciones"), ["status", "unit", "twin"]].tolist() == [
        "corrected", "Mt", "Mt"]
    # the children of Hidrocarburos totales do not add up to it and nothing else proves them: they are listed, not guessed
    for label in ("Crudo", "Otros"):
        row = proofs.loc[("T1", "Hidrocarburos totales (Mbpced)", label)]
        assert row["status"] == "to_confirm" and row["unit"] == "miles de barriles diarios"
    assert set(pinned_units(proofs.reset_index())) == {("T1", "Petroquímicos (Mt)", "Etano"), ("T1", "Petroquímicos (Mt)", "Azufre"),
                                                      ("T1", "Comercio exterior > Petroquímicos (Mt)", "Exportaciones")}


def test_printed_unit_uses_the_pinned_proofs_only_for_the_table_they_belong_to():
    table = "miles de barriles diarios"
    key = next(k for k in PROVEN_UNITS if k[0] == "RPETROL")
    assert printed_unit(key[1], key[2] or "x", table, "table", "RPETROL") == PROVEN_UNITS[key]
    assert printed_unit(key[1], key[2] or "x", table, "table") == table                     # no table: nothing proved
    assert printed_unit(key[1], key[2] or "x", table, "table", "OTHER") == table
    assert unit_key("miles de toneladas") == unit_key("Mt") and unit_key("Millones de dólares") == unit_key("MMUS$")
    assert unit_to_confirm("Producción > Hidrocarburos totales (Mbpced)", "Proceso de crudo", "table", "MESTADOP")
    assert not unit_to_confirm("Producción > Hidrocarburos totales (Mbpced)", "Proceso de crudo", "label", "MESTADOP")


def test_pinned_units_and_units_to_confirm_do_not_overlap():
    assert not {k for k in PROVEN_UNITS if k[2] is not None} & set(UNIT_TO_CONFIRM)


def test_judge_rules():
    assert ua.judge("mt", ["mt"], "row") == ("match", "printed in the row")
    assert ua.judge("mt", ["mbd"], "row")[0] == "mismatch"
    assert ua.judge("mt", ["mbd"], "row", farther=("mt",))[0] == "undecidable"      # two printed places compete
    assert ua.judge("mt", ["mmusd", "mt"], "heading")[0] == "undecidable"            # two units in the heading, nothing proves
    assert ua.judge("mt", ["mmusd", "mt"], "heading", proved=True)[0] == "match"
    assert ua.judge("mt", [], "")[0] == "undecidable" and ua.judge("", ["mt"], "row")[0] == "undecidable"
    assert ua.judge("mt", ["mbd"], "carried")[0] == "undecidable"                     # a unit carried from above never contradicts
    assert ua.judge("mt", ["mt"], "row", to_confirm=True)[0] == "undecidable"


def test_audit_bdi_finds_the_cell_and_reports_each_verdict():
    raw = raw_rows()
    mapped = pd.DataFrame({
        "table": ["T1", "T1", "T1"], "concept": ["a", "b", "c"], "value": [10.0, 700.0, 10.0],
        "page_or_table": ["cuadro T1 (t), line 2, column I/1990", "cuadro T1 (t), line 5, column I/1990", "cuadro T1 (t), line 2, column I/1990"],
        "unit": ["Mt", "miles de barriles diarios", "Mbd"]})
    out = ua.audit_bdi(raw, mapped)
    assert out["verdict"].tolist() == ["match", "mismatch", "mismatch"]   # Etano in Mt (heading); Crudo and Mbd contradict the heading and are not flagged


def test_annex_units_read_old_and_new_spellings():
    assert annex_key("(MXN millones)") == annex_key("(Ps. MM)") == annex_key("Valuación (MM$)") == "millions|mxn"
    assert annex_key("(USD millones)") == annex_key("(U.S.$MM)") == "millions|usd"
    assert annex_key("(MMcfd)") == "mmpcd" and annex_key("Gas seco (MMpcd)(3)") == "mmpcd" and annex_key("Ventas") == ""
    grid = {(8, 3): "(Ps. MM)", (8, 6): "(U.S.$MM)", (9, 2): "Ventas", (9, 3): "", (9, 6): ""}
    assert printed_annex_levels(grid, 9, 3, "Ventas")[0] == ("column", "millions|mxn")
    assert printed_annex_levels(grid, 9, 6, "Ventas")[0] == ("column", "millions|usd")


def test_fill_unknown_units_reads_the_header_and_never_a_unit_carried_from_above():
    grid = {(8, 3): "(Ps. MM)", (9, 2): "Ventas", (9, 3): "", (12, 2): "Total (Mt)", (12, 3): "", (13, 2): "Otros", (13, 3): ""}
    rows = [{"unit": "unknown", "currency": None, "original_label": "Ventas", "page_or_table": "sheet 1: T | C9"},
            {"unit": "unknown", "currency": None, "original_label": "Otros", "page_or_table": "sheet 1: T | C13"},
            {"unit": "Mbd", "currency": None, "original_label": "Crudo", "page_or_table": "sheet 1: T | C10"}]
    assert fill_unknown_units(rows, grid) == 2
    assert (rows[0]["unit"], rows[0]["currency"]) == ("millions", "MXN")
    assert rows[1]["unit"] == "millions"           # the column header wins over the label above
    assert rows[2]["unit"] == "Mbd"
    assert fill_unknown_units([{"unit": "unknown", "currency": None, "original_label": "Otros", "page_or_table": "sheet 1: T | C13"}],
                              {(12, 2): "Total (Mt)", (12, 3): "", (13, 2): "Otros", (13, 3): ""}) == 0   # only carried: not used


def test_statements_audit_reads_the_foreign_currency_from_the_block_heading():
    raw = pd.DataFrame({
        "document": ["d.pdf"] * 4, "page": [1] * 4, "table": [1] * 4, "row": [1, 2, 2, 2], "column": [1, 1, 4, 6],
        "original_text": ["En dólares estadounidenses", "Bonos", "100", "50"], "value": [None, None, 100.0, 50.0],
        "unit": ["miles de pesos"] * 4, "header": ["", "", "Moneda nacional", "Moneda extranjera"]})
    mapped = pd.DataFrame({"document": ["d.pdf"] * 2, "page_or_table": ["page 1: x"] * 2, "concept": ["n", "f"], "value": [100.0, 50.0],
                           "unit": ["thousands"] * 2, "currency": ["MXN", "USD"]})
    assert ua.audit_statements(raw, mapped)["verdict"].tolist() == ["match", "match"]


# ---- the repository cache --------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def cache_audit():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return pm.unit_audit(cache_dir=".cache", include_unmapped=True)


@pytest.mark.network
def test_no_homologated_cell_has_a_unit_that_contradicts_what_the_source_prints(cache_audit):
    homologated = cache_audit[cache_audit["source"] != "pemex_bdi_unmapped"]
    bad = homologated[homologated["verdict"] == "mismatch"]
    assert bad.empty, bad.head(10).to_dict("records")
    counts = ua.summary(cache_audit).set_index("source")
    assert counts.loc["pemex_bdi", ["match", "mismatch", "undecidable"]].tolist() == [66805, 0, 459]
    assert counts.loc["pemex_statements", ["match", "mismatch", "undecidable"]].tolist() == [700, 0, 0]
    assert counts.loc["shcp", ["match", "mismatch", "undecidable"]].tolist() == [7790, 0, 0]
    assert counts.loc["pemex_annexes", "mismatch"] == 0 and counts.loc["pemex_annexes", "cells"] == 42385


@pytest.mark.network
def test_every_undecidable_bdi_cell_with_a_heading_conflict_says_so_in_the_mapped_row(cache_audit):
    pending = cache_audit[(cache_audit["source"] == "pemex_bdi") & cache_audit["reason"].str.contains("nothing proves")]
    assert len(pending) == 422 and pending["reference"].str.contains("unit to be confirmed").all()


@pytest.mark.network
def test_the_pinned_proofs_are_the_ones_the_cache_gives():
    raw = pm.pemex_bdi_raw_cells(cache_dir=".cache", progress=False)
    proofs = unit_proofs(raw)
    assert pinned_units(proofs) == PROVEN_UNITS
    pending = proofs[proofs["status"] == "to_confirm"]
    assert set(zip(pending["table"], pending["section"], pending["label"])) == set(UNIT_TO_CONFIRM)
    assert proofs.groupby("status")["cells"].sum().to_dict() == {"corrected": 2424, "to_confirm": 440}


@pytest.mark.network
def test_the_cell_ids_of_the_bdi_did_not_change_with_the_proved_units():
    ids = sorted(pm.normalized_cells(sources=["pemex_bdi"], cache_dir=".cache")["cell_id"])
    assert len(ids) == 86495 and hashlib.sha256("\n".join(ids).encode()).hexdigest() == \
        "f9bab386a71ad8fd3598c6e0fd38e6e7f30954416fdaf3d0976283513c4cd824"
