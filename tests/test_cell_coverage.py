"""F23: coverage by cells, one definition for every source. Offline: small frames; the real figures are in
docs/coverage_by_cells.md and in the network test at the end."""
import pandas as pd
import pytest

import pypemex as pm
from pypemex.validate.cell_coverage import (
    CELL_COVERAGE_COLUMNS,
    annex_figure_cells,
    annexes_cell_coverage,
    bdi_cell_coverage,
    cell_coverage_frame,
    coverage_markdown,
    edgar_cell_coverage,
    statements_cell_coverage,
)


def raw_cells(rows):
    return pd.DataFrame(rows, columns=["document", "sheet_number", "row", "column", "cell", "cell_type", "raw_value"])


def mapped(document, sheet, cell, note=""):
    return {"document": document, "page_or_table": f"sheet {sheet}: A title | with a bar | {cell}" + note}


def test_annex_figure_cells_leave_out_labels_and_year_headers():
    cells = raw_cells([
        ("a.xls", 1, 3, 2, "B3", "number", "2020.0"),   # a bucket label in the label column
        ("a.xls", 1, 6, 3, "C6", "number", "2021.0"),   # a printed year in the header
        ("a.xls", 1, 9, 3, "C9", "number", "1756.4"),   # a figure
        ("a.xls", 1, 30, 4, "D30", "number", "2021.0"),  # a figure that looks like a year but is below the header
        ("a.xls", 1, 9, 2, "B9", "text", "Total"),
    ])
    assert list(annex_figure_cells(cells)["cell"]) == ["C9", "D30"]


def test_annex_coverage_counts_a_cell_once_and_the_note_does_not_hide_it():
    cells = raw_cells([("a.xls", 1, 9, 3, "C9", "number", "1.0"), ("a.xls", 1, 9, 4, "D9", "number", "2.0"),
                       ("a.xls", 2, 9, 3, "C9", "number", "3.0"), ("b.xls", 1, 9, 3, "C9", "number", "4.0")])
    frame = pd.DataFrame([mapped("a.xls", 1, "C9"), mapped("a.xls", 1, "C9"),  # two concepts take the same cell
                          mapped("a.xls", 1, "D9", " | NOTE year shift: x")])
    rows = {r["document"]: r for r in annexes_cell_coverage(cells, frame)}
    assert (rows["(all)"]["cells"], rows["(all)"]["homologated"], rows["(all)"]["percent"]) == (4, 2, 50.0)
    assert (rows["a.xls"]["cells"], rows["a.xls"]["homologated"]) == (3, 2)  # sheet 2 is not covered
    assert (rows["b.xls"]["cells"], rows["b.xls"]["homologated"]) == (1, 0)
    assert rows["(all)"]["scope"] == "source" and rows["a.xls"]["scope"] == "document"


def test_bdi_coverage_matches_table_line_year_and_value():
    raw = pd.DataFrame({"table_code": ["INDI01", "INDI01", "INDI02"], "line": [3, 3, 3], "period": ["2024", "2025", "2024"],
                        "value": [1.5, 2.5, 9.0]})
    mapped_rows = pd.DataFrame({"page_or_table": ["cuadro INDI01 (A, b (c)), line 3, column I/2024"], "value": [1.5]})
    rows = {r["document"]: r for r in bdi_cell_coverage(raw, mapped_rows)}
    assert (rows["(all)"]["cells"], rows["(all)"]["homologated"]) == (3, 1)
    assert rows["INDI01"]["homologated"] == 1 and rows["INDI02"]["homologated"] == 0


def test_statement_coverage_counts_a_mapped_figure_once_and_only_figures():
    raw = pd.DataFrame({"document": ["p.pdf"] * 4, "page": [5, 5, 5, 6], "value": [100.0, 100.0, 7.0, 100.0],
                        "figure": [True, True, False, True]})
    mapped_rows = pd.DataFrame({"document": ["p.pdf", "p.pdf"], "page_or_table": ["page 5: x", "page 5: y"],
                                "value": [100.0, 100.0]})  # two concepts, one printed figure
    rows = {r["document"]: r for r in statements_cell_coverage(raw, mapped_rows)}
    assert (rows["(all)"]["cells"], rows["(all)"]["homologated"]) == (3, 1)  # the note-like cell (figure False) is out


def test_edgar_coverage_is_facts_not_cells():
    (row,) = edgar_cell_coverage(pd.DataFrame([{"raw_facts": 200, "mapped_facts": 50}]))
    assert row["unit"] == "facts" and row["percent"] == 25.0 and row["scope"] == "source"


def test_frame_columns_and_markdown():
    frame = cell_coverage_frame(edgar_cell_coverage(pd.DataFrame([{"raw_facts": 4, "mapped_facts": 1}])))
    assert list(frame.columns) == list(CELL_COVERAGE_COLUMNS)
    assert "| `sec` | facts | 4 | n/a | n/a | 1 | 25.00 |" in coverage_markdown(frame)


def test_unknown_source_is_refused():
    with pytest.raises(ValueError):
        pm.coverage(sources=["nope"])


@pytest.mark.network
def test_real_coverage_of_the_annexes(tmp_path):
    frame = pm.coverage(sources=["pemex_annexes"], cache_dir=tmp_path)
    (total,) = frame[frame["scope"] == "source"].itertuples()
    # F27: 7,655 (8.16 %) before the rows of 32 tables became concepts
    assert total.cells == 93848 and total.homologated == 42383 and total.percent == pytest.approx(45.16)  # F30: +542 USD columns of the 2010-2013 workbooks (units read from the header)
