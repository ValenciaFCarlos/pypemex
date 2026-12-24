"""F24: the normalized layer. Offline: small frames shaped like the raw layers; the real counts are in
docs/normalized_layer.md and in the network test at the end."""
from pathlib import Path

import pandas as pd
import pytest

import pypemex as pm
from pypemex.extract.pemex_annexes import find_tables
from pypemex.normalize.normalized_cells import (
    NORMALIZED_COLUMNS,
    annexes_normalized,
    bdi_normalized,
    currency_of,
    digest,
    statements_normalized,
    unit_in,
    years_in,
)
from pypemex.validate.cell_coverage import (
    add_normalized,
    annex_figure_cells,
    annexes_cell_coverage,
    bdi_cell_coverage,
    cell_coverage_frame,
    coverage_markdown,
    statements_cell_coverage,
)

DOC = "Anexos X.xls"


def annex_cells(sheet_rows, number=1, document=DOC):
    """sheet_rows: {(row, column): value}; text is a str, a number is a float."""
    rows = [(document, number, f"{number}", r, c, _a1(r, c), "text" if isinstance(v, str) else "number",
             v if isinstance(v, str) else repr(float(v))) for (r, c), v in sheet_rows.items()]
    return pd.DataFrame(rows, columns=["document", "sheet_number", "sheet_name", "row", "column", "cell", "cell_type",
                                       "raw_value"])


def _a1(row, column):
    return "ABCDEFGHIJKLMNOP"[column - 1] + str(row)


# a table shaped like the quarterly annexes: a title, a unit line, a band over two year columns and a merged "Variación"
TABLE = {
    (4, 2): "Producción de petrolíferos", (5, 2): "(Mbd)",
    (6, 3): "Del 1 de enero al 31 de diciembre de",
    (7, 3): "2024", (7, 4): "2025", (7, 5): "Variación",
    (8, 2): "Producción total (Mbd)(1)", (8, 3): 944.1, (8, 4): 1057.2, (8, 5): 0.1197, (8, 6): 113.0,
    (9, 2): "Combustóleo", (9, 3): 271.4, (9, 4): 208.2, (9, 5): -0.2329, (9, 6): -63.2,
}


def build_annex(extra=None, number=1, document=DOC):
    cells = annex_cells({**TABLE, **(extra or {})}, number, document)
    mapped = pd.DataFrame(columns=["document", "page_or_table", "concept"])
    return cells, find_tables(cells), mapped


def test_every_figure_gets_an_identifier_and_the_labels_stay_as_published():
    cells, tables, mapped = build_annex()
    frame = annexes_normalized(cells, tables, mapped)
    assert len(frame) == len(annex_figure_cells(cells)) == 8
    assert frame["cell_id"].notna().all() and frame["cell_id"].str.startswith("pemex_annexes:").all()
    assert list(frame.columns) == list(NORMALIZED_COLUMNS)
    first = frame.set_index("location").loc["sheet 1 | C8"]
    assert first["row_label"] == "Producción total (Mbd)(1)"          # as printed, footnote mark included
    assert first["table"] == "Producción de petrolíferos"
    assert first["column_path"] == "Del 1 de enero al 31 de diciembre de | 2024"
    assert first["period"] == "2024" and first["unit"] == "Mbd" and first["unit_source"] == "label"


def test_two_columns_under_one_header_are_told_apart_by_their_slot_and_are_not_ambiguous():
    cells, tables, mapped = build_annex()
    frame = annexes_normalized(cells, tables, mapped).set_index("location")
    percent, amount = frame.loc["sheet 1 | E8"], frame.loc["sheet 1 | F8"]
    assert percent["column_path"] == amount["column_path"] == "Del 1 de enero al 31 de diciembre de | Variación"
    assert (percent["column_slot"], amount["column_slot"]) == (1, 2)
    assert percent["cell_id"] != amount["cell_id"] and not percent["ambiguous"] and not amount["ambiguous"]


def test_no_two_distinct_cells_share_an_identifier_and_ties_carry_the_position():
    # the same label twice under the same heading and column: nothing printed tells them apart but the position
    cells, tables, mapped = build_annex({(10, 2): "Combustóleo", (10, 3): 1.0, (10, 4): 2.0})
    frame = annexes_normalized(cells, tables, mapped)
    assert frame["cell_id"].is_unique
    tied = frame[frame["ambiguous"]]
    assert set(tied["location"]) == {"sheet 1 | C9", "sheet 1 | D9", "sheet 1 | C10", "sheet 1 | D10"}
    assert not frame[~frame["ambiguous"]]["location"].isin(tied["location"]).any()


def test_two_sheets_with_the_same_title_get_different_identifiers():
    one = annex_cells(TABLE, 1)
    two = annex_cells(TABLE, 2)
    cells = pd.concat([one, two], ignore_index=True)
    frame = annexes_normalized(cells, find_tables(cells), pd.DataFrame(columns=["document", "page_or_table", "concept"]))
    assert frame["cell_id"].is_unique and not frame["ambiguous"].any()
    assert set(frame["table_slot"]) == {1, 2}


def test_the_identifier_repeats_between_runs_and_does_not_depend_on_the_sheet_number():
    cells, tables, mapped = build_annex()
    a = annexes_normalized(cells, tables, mapped)
    b = annexes_normalized(cells.sample(frac=1, random_state=3).reset_index(drop=True), tables, mapped)
    assert dict(zip(a["location"], a["cell_id"])) == dict(zip(b["location"], b["cell_id"]))
    moved, moved_tables, _ = build_annex(number=7)   # the same table on another sheet number
    c = annexes_normalized(moved, moved_tables, mapped)
    assert sorted(a["cell_id"]) == sorted(c["cell_id"])


def test_the_curated_concept_is_linked_not_changed():
    cells, tables, _ = build_annex()
    mapped = pd.DataFrame({"document": [DOC, DOC, DOC],
                           "page_or_table": ["sheet 1: Producción de petrolíferos | Producción total | C8"] * 2
                                            + ["sheet 1: Producción de petrolíferos | x | D9 | NOTE year shift: y"],
                           "concept": ["production|total", "production|liquids", "production|fuel_oil"]})
    frame = annexes_normalized(cells, tables, mapped).set_index("location")
    assert frame.loc["sheet 1 | C8", "concept"] == "production|liquids; production|total"   # two concepts, one cell
    assert frame.loc["sheet 1 | D9", "concept"] == "production|fuel_oil"
    assert frame["homologated"].sum() == 2 and pd.isna(frame.loc["sheet 1 | E9", "concept"])
    # the identifier does not depend on the link
    assert annexes_normalized(cells, tables, mapped.iloc[0:0])["cell_id"].tolist() == \
        annexes_normalized(cells, tables, mapped)["cell_id"].tolist()


def test_unit_and_currency_helpers():
    assert unit_in("Producción total (Mbd)(1)") == "Mbd" and unit_in("Gas licuado de petróleo (GLP)(3)") == ""
    assert unit_in("(MXN millones)") == "MXN millones" and unit_in("(1)") == "" and unit_in("Total") == ""
    assert years_in("Al 31 de diciembre de | 2018 | 2017") == "2018/2017" and years_in("Variación") == ""
    assert currency_of("MXN millones") == "MXN" and currency_of("miles de dólares") == "USD" and currency_of("Mbd") == ""
    assert digest(["a", "b"]) == digest(["a ", " b"]) != digest(["a", "B"])   # whitespace is collapsed, case is not


BDI_RAW = pd.DataFrame({
    "table_code": ["INDI01", "INDI01", "INDI01", "RSVANL", "RSVANL"], "table_title": ["T"] * 5,
    "section": ["Producción"] * 3 + ["", ""], "original_label": ["Total (Mbd)", "Total (Mbd)", "Crudo", "Región Sur", "Región Sur"],
    "column_label": ["", "", "", "Crudo MMb", "Crudo MMb"], "period": ["2023", "2024", "2024", "2024", "2024"],
    "value": [1.0, 2.0, 3.0, 4.0, 5.0], "unit": ["Mbd"] * 3 + ["MMb"] * 2, "unit_source": ["label"] * 3 + ["column"] * 2,
    "document": ["INDI01_annual_1960_2026.csv"] * 3 + ["RSVANL_annual_1960_2026.csv"] * 2, "line": [10, 10, 11, 15, 29],
})


def test_bdi_cells_are_identified_by_table_label_column_period_and_unit_and_the_link_is_by_the_mapped_reference():
    mapped = pd.DataFrame({"page_or_table": ["cuadro INDI01 (T), line 10, column I/2024"], "value": [2.0],
                           "concept": ["bdi|INDI01|total"]})
    frame = bdi_normalized(BDI_RAW, mapped)
    assert len(frame) == 5 and frame["cell_id"].is_unique
    assert frame["ambiguous"].tolist() == [False, False, False, True, True]   # the two RSVANL rows print the same of everything
    assert frame["concept"].fillna("").tolist() == ["", "bdi|INDI01|total", "", "", ""]
    # the document name carries the year range of the download, so it is not part of the identifier
    renamed = BDI_RAW.assign(document=BDI_RAW["document"].str.replace("2026", "2027"))
    assert bdi_normalized(renamed, mapped)["cell_id"].tolist() == frame["cell_id"].tolist()


PDF_RAW = pd.DataFrame({
    "document": ["p.pdf"] * 6, "year": [2024] * 6, "page": [5] * 6, "table": [1] * 6, "row": [1, 2, 2, 2, 3, 3],
    "column": [1, 1, 2, 3, 1, 2],
    "header": ["", "", "2024", "2023", "", "2024"], "original_text": ["Activo", "Efectivo", "1,000", "2,000", "Total", "3,000"],
    "value": [None, None, 1000.0, 2000.0, None, 3000.0], "figure": [False, False, True, True, False, True],
    "unit": ["miles de pesos"] * 6, "unit_source": ["above figures"] * 6,
})


def test_pdf_cells_are_the_figures_with_their_row_label_header_and_unit_and_link_the_first_cell_of_the_page():
    mapped = pd.DataFrame({"document": ["p.pdf"], "page_or_table": ["page 5: balance"], "value": [1000.0], "concept": ["bs|cash"]})
    frame = statements_normalized(PDF_RAW, mapped)
    assert len(frame) == 3 and frame["cell_id"].is_unique
    first = frame.iloc[0]
    assert (first["row_label"], first["section"], first["column_path"], first["period"], first["currency"]) == \
        ("Efectivo", "Activo", "2024", "2024", "MXN")
    assert frame["concept"].fillna("").tolist() == ["bs|cash", "", ""]


def test_coverage_columns_count_the_normalized_cells_apart_from_the_homologated_ones():
    cells, tables, mapped = build_annex()
    mapped = pd.DataFrame({"document": [DOC], "page_or_table": ["sheet 1: T | x | C8"], "concept": ["c"]})
    rows = add_normalized(annexes_cell_coverage(cells, mapped), annexes_normalized(cells, tables, mapped), "document")
    total = rows[0]
    assert (total["cells"], total["normalized"], total["homologated"]) == (8, 8, 1)
    assert total["normalized_percent"] == 100.0 and total["percent"] == 12.5
    frame = cell_coverage_frame(rows)
    assert "| `pemex_annexes` | cells | 8 | 8 | 100.00 | 1 | 12.50 |" in coverage_markdown(frame)
    bdi = add_normalized(bdi_cell_coverage(BDI_RAW, pd.DataFrame({"page_or_table": [], "value": []})),
                         bdi_normalized(BDI_RAW, pd.DataFrame({"page_or_table": [], "value": [], "concept": []})), "table")
    assert {r["document"]: r["normalized"] for r in bdi} == {"(all)": 5, "INDI01": 3, "RSVANL": 2}
    pdf = add_normalized(statements_cell_coverage(PDF_RAW, pd.DataFrame({"document": [], "page_or_table": [], "value": []})),
                         statements_normalized(PDF_RAW, pd.DataFrame({"document": [], "page_or_table": [], "value": [],
                                                                      "concept": []})), "document")
    assert pdf[0]["normalized"] == pdf[0]["cells"] == 3


def test_sec_and_shcp_have_no_normalized_figure():
    from pypemex.validate.cell_coverage import edgar_cell_coverage

    frame = cell_coverage_frame(edgar_cell_coverage(pd.DataFrame([{"raw_facts": 4, "mapped_facts": 1}])))
    assert frame["normalized"].isna().all() and "n/a" in coverage_markdown(frame)


def test_unknown_source_is_refused():
    with pytest.raises(ValueError):
        pm.normalized_cells(sources=["sec"])


CACHE = Path(__file__).resolve().parents[1] / ".cache"


@pytest.mark.network
def test_real_annexes_every_figure_has_a_unique_identifier_that_repeats_and_the_curated_concepts_stay(tmp_path):
    first = pm.normalized_cells(sources=["pemex_annexes"], cache_dir=tmp_path)
    again = pm.normalized_cells(sources=["pemex_annexes"], cache_dir=tmp_path)
    assert len(first) == 93848 and first["cell_id"].notna().all() and first["cell_id"].is_unique
    assert first["cell_id"].tolist() == again["cell_id"].tolist()
    assert int(first["homologated"].sum()) == 42383   # F27 (7,655 before); F30: +542, the USD columns "(U.S.$MM)" of the 2010-2013 workbooks keep their unit
    from pypemex.catalog.annex_tables import ANNEX_TABLES
    curated = first["homologated"] & ~first["concept"].fillna("").str.startswith(tuple(f"{t.key}|" for t in ANNEX_TABLES))
    assert int(curated.sum()) == 7704                 # the concepts of before F27 keep their cells
    assert (first.loc[first["homologated"], "concept"].notna()).all()


@pytest.mark.network
@pytest.mark.skipif(not (CACHE / "pemex_statements").exists() or not (CACHE / "pemex_bdi").exists(),
                    reason="needs the repository cache (.cache) with the BDI and the PDFs already read")
def test_real_bdi_and_pdf_every_figure_has_a_unique_identifier():
    frame = pm.normalized_cells(sources=["pemex_bdi", "pemex_statements"], cache_dir=CACHE)
    by_source = frame.groupby("source").size().to_dict()
    assert by_source == {"pemex_bdi": 86495, "pemex_statements": 37869}
    assert frame["cell_id"].is_unique and frame["cell_id"].notna().all()
    assert int(frame["homologated"].sum()) == 67264 + 616   # F28: 62,538 of F27 + 4,726 reserve cells (HCSRSV, RSVANL); + 616 of the PDFs
