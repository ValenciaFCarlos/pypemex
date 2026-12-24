"""F28: the reserve tables HCSRSV and RSVANL (blocks that repeat the same regions) and the SHCP series of Pemex.
Offline: hand-made tables and series. With PYPEMEX_RUN_NETWORK=1 the tests read the repository cache (``.cache``)."""
import re

import pandas as pd
import pytest

import pypemex as pm
from pypemex.catalog.shcp import SHCP_PEMEX_SERIES
from pypemex.normalize.pemex_bdi import normalize_raw_path
from pypemex.sources.pemex_bdi import BDI_BLOCK_HEADS, BDI_RAW_PATH_TABLES
from pypemex.sources.shcp import SHCP_KEYS, SHCP_MAPPED_KEYS
from pypemex.validate.homologation_control import control_kind, shcp_series, verify
from pypemex.validate.topic_coverage import topic_coverage

HEADS = BDI_BLOCK_HEADS["HCSRSV"]
COLUMNS = ["table_code", "table_title", "section", "original_label", "column_label", "period", "value", "unit",
           "unit_source", "source", "document", "version", "partial_period", "read_status", "line", "indent", "attribution"]


def reserves(years=(2024, 2025)):
    """Four blocks (Total, Probadas, Probables, Posibles) that repeat two regions, all at indent 0, as the BDI prints them."""
    rows, line = [], 10
    for head, scale in (("Total", 6), ("Probadas (3)", 3), ("Probables", 2), ("Posibles", 1)):
        for label, share in ((head, 1.0), ("Región Sur", 0.4), ("Región Norte", 0.6)):
            line += 1
            for year in years:
                rows.append(["HCSRSV", "Reservas", "", label, "Crudo MMb", str(year), scale * share * (year - 2000), "MMb",
                             "column", "pemex_bdi", f"HCSRSV_{year}.csv", "", False, "PARTIAL", line, 0, ""])
        line += 1
    return pd.DataFrame(rows, columns=COLUMNS)


def test_the_same_region_under_four_categories_is_refused_without_the_block_and_unique_with_it():
    raw = reserves()
    with pytest.raises(ValueError, match="not unique"):
        normalize_raw_path(raw)
    frame = normalize_raw_path(raw, block_heads=HEADS)
    concepts = set(frame["concept"])
    assert "bdi|HCSRSV|probadas|region_sur|crudo_mmb" in concepts and "bdi|HCSRSV|posibles|region_sur|crudo_mmb" in concepts
    assert "bdi|HCSRSV|total|crudo_mmb" in concepts and "bdi|HCSRSV|probadas|crudo_mmb" in concepts   # the head row itself
    assert len(frame) == len(raw) and not frame.duplicated(["concept", "period"]).any()
    assert sorted(frame["value"]) == sorted(raw["value"]) and set(frame["unit"]) == {"MMb"}


def test_the_block_is_the_nearest_head_above_the_row_per_document():
    raw = reserves()
    raw = raw[raw["line"] != 11]            # the Total row has no figure in this year's file: its regions belong to no block
    frame = normalize_raw_path(raw[raw["line"] >= 15], block_heads=HEADS)
    assert not any("|total|" in c for c in frame["concept"])


def test_footnote_marks_are_left_out_of_the_path_only_for_block_tables():
    raw = reserves()
    raw.loc[raw["column_label"] == "Crudo MMb", "column_label"] = "Líquidos del gas (2) MMb"
    assert any(c.endswith("|liquidos_del_gas_mmb") for c in normalize_raw_path(raw, block_heads=HEADS)["concept"])
    plain = raw[raw["line"].isin([11])]
    assert any(c.endswith("liquidos_del_gas_2_mmb") for c in normalize_raw_path(plain)["concept"])


def test_both_reserve_tables_are_mapped_by_the_raw_layer_with_a_block_head():
    assert {"HCSRSV", "RSVANL"} <= set(BDI_RAW_PATH_TABLES) and {"HCSRSV", "RSVANL"} <= set(BDI_BLOCK_HEADS)
    for label in ("Total", "Total Valores oficiales dictaminados por CNH", "Probadas (c)", "Probables", "Posibles"):
        assert BDI_BLOCK_HEADS["RSVANL"].match(label)
    assert not BDI_BLOCK_HEADS["RSVANL"].match("Subdirección de Producción Región Sur")


# ---- SHCP ------------------------------------------------------------------------------------------------------------

def test_the_36_series_of_pemex_are_named_and_the_six_of_f16_are_kept():
    assert len(SHCP_PEMEX_SERIES) == 36 and all(k.startswith("XKC") for k in SHCP_PEMEX_SERIES)
    assert len({name for name, _ in SHCP_PEMEX_SERIES.values()}) == 36
    assert set(SHCP_KEYS) <= set(SHCP_MAPPED_KEYS) and len(SHCP_MAPPED_KEYS) == 41
    assert all(re.fullmatch(r"[a-z_]+", name) for name, _ in SHCP_PEMEX_SERIES.values())


def month_frame(key, year, value, months=12):
    return pd.DataFrame({"concept": f"shcp|{key}", "period": [f"{year}-{m:02d}" for m in range(1, months + 1)],
                         "value": value})


def test_shcp_annual_series_adds_twelve_months_only_for_the_comparison_and_skips_partial_years():
    frame = pd.concat([month_frame("XKC0106", 2024, 1000.0), month_frame("XKC0106", 2025, 1000.0, months=10)])
    series = shcp_series(frame)
    source, table, points = series["shcp|XKC0106"]
    assert (source, table) == ("shcp", "shcp|file") and points == {("annual", "2024"): [12.0]}   # thousands -> millions


def test_a_shcp_series_is_never_controlled_by_another_shcp_series():
    frame = pd.concat([month_frame(k, y, 1000.0 * (y - 2010)) for k in ("A", "B") for y in range(2011, 2016)])
    assert set(verify(shcp_series(frame))["status"]) == {"no_control"}
    annual = {y: 12.0 * (y - 2010) for y in range(2011, 2016)}
    other = {"annex|x": ("annex", "annex|T", {("annual", str(y)): [v] for y, v in annual.items()})}
    both = verify({**shcp_series(frame.loc[frame["concept"] == "shcp|A"]), **other})
    row = both[both["row_id"] == "shcp|A"].iloc[0]
    assert row["status"] == "verified" and control_kind(row["counterpart"]) == "annex"


def test_topic_coverage_has_a_shcp_source_by_subtema_and_splits_verified_by_kind():
    cells = pd.DataFrame({"document": ["a.xls"], "sheet_number": [1], "cell": ["C9"], "title": ["Impuestos y derechos"]})
    mapped = pd.DataFrame({"concept": [], "currency": [], "unit": [], "document": [], "page_or_table": []})
    raw = pd.DataFrame({"table_code": [], "table_title": [], "line": [], "period": [], "value": []})
    bdi = pd.DataFrame({"table": [], "concept": [], "page_or_table": [], "value": []})
    controls = pd.DataFrame({"row_id": ["shcp|XKC0130", "shcp|XKC0131"], "status": ["verified", "no_control"],
                             "counterpart": ["annex|x|MXN|millions", ""]})
    shcp = {"XAB": ("Ingreso", 190), "XKC0130": ("Gasto", 190), "XKC0131": ("Gasto", 190), "XAA1": ("Gasto", 500)}
    out = topic_coverage(cells, mapped, raw, bdi, controls, shcp).set_index(["source", "topic"])
    gasto = out.loc[("shcp", "expenditure")]
    assert (gasto["cells"], gasto["verified"], gasto["verified_annex"], gasto["no_control"], gasto["open"]) == (880, 190, 190, 190, 500)
    assert out.loc[("shcp", "revenue"), "previous"] == 190
    total = out.loc[("shcp", "(all)")]
    assert total["previous"] + total["verified"] + total["no_control"] == total["homologated"]


# ---- the repository cache --------------------------------------------------------------------------------------------

@pytest.mark.network
def test_reserve_tables_over_the_cache_keep_every_figure_and_add_up_by_arithmetic():
    for code in ("HCSRSV", "RSVANL"):
        raw = pm.pemex_bdi_raw_cells([code], cache_dir=".cache", progress=False)
        frame = pm.pemex_bdi_table(code, first_year=1990, cache_dir=".cache")
        assert len(frame) == len(raw)                                         # every printed figure has a concept
        assert sorted(frame["value"].round(6)) == sorted(raw["value"].round(6))
        assert set(frame["unit"]) == {"MMb", "MMbpce", "MMMpc"}
        year = frame[frame["period"] == "2025"].set_index("concept")["value"]
        cat = {c.split("|")[2]: v for c, v in year.items() if c.endswith("|total_mmbpce") and c.count("|") == 3}
        total = [v for k, v in cat.items() if k.startswith("total_valores") or k == "total"][0]
        parts = [cat[k] for k in cat if k.split("_")[0] in ("probadas", "probables", "posibles")]
        assert len(parts) == 3 and total == pytest.approx(sum(parts), abs=0.01)    # the test adds; the library does not


@pytest.mark.network
def test_the_cell_ids_of_the_reserve_cells_do_not_depend_on_the_concept():
    cells = pm.normalized_cells(sources=["pemex_bdi"], cache_dir=".cache")
    reserve = cells[cells["table"].isin(["HCSRSV", "RSVANL"])]
    assert len(reserve) == 4726 and reserve["cell_id"].is_unique and reserve["homologated"].all()
    assert reserve["ambiguous"].sum() == 3744          # the repeated rows were already told apart by their CSV line


@pytest.mark.network
def test_shcp_coverage_and_controls_over_the_cache():
    total = pm.coverage(sources=["shcp"], cache_dir=".cache").iloc[0]
    assert total["cells"] == 465598 and total["homologated"] == 41 * 190
    topics = pm.coverage_by_topic(cache_dir=".cache")
    shcp = topics[topics["source"] == "shcp"].set_index("topic")
    assert shcp.loc["(all)", "previous"] == 1140 and shcp.loc["(all)", "homologated"] == 7790
    assert (shcp["previous"] + shcp["verified"] + shcp["no_control"] + shcp["open"] == shcp["cells"]).all()
    controls = pm.homologation_controls(cache_dir=".cache")
    verified = controls[controls["status"] == "verified"]
    assert (verified["counterpart"] != "").all()
    own = controls[controls["row_id"].str.startswith("shcp|")]
    assert set(own["row_id"]) == {f"shcp|{k}" for k in SHCP_MAPPED_KEYS}
