"""Raw layer of the audited statements (PDF): every table, one row per cell, not mapped. No network except the marked test.

Offline: tiny PDFs built by pdf_builder.py (words separated by wide gaps are separate cells). The marked test reads
the eight real PDFs (2018-2025, cached in .cache\\) and checks that the figures the mapped tables return (F11-F13)
are in the raw layer, on the same page and with the same value.
"""
import inspect
import socket
from pathlib import Path

import pandas as pd
import pytest

import pypemex as pm
from pdf_builder import build_pdf
from pypemex import api
from pypemex.extract import pemex_statement_raw as raw
from pypemex.extract.pemex_statement_raw import figures_in, is_figure, parse_value, read_raw_pdf
from pypemex.normalize.pemex_statement_raw import COVERAGE_COLUMNS, STATEMENT_RAW_COLUMNS
from pypemex.sources.pemex_annexes import SOURCE_DIR
from pypemex.sources.pemex_bdi import BdiDownloadError
from pypemex.sources.pemex_statements import StatementLink, statement_path

PROSE = ("Durante 2024 Pemex Exploración y Producción causó este derecho por un total de $61,062,729 y realizó pagos "
         "provisionales mensuales durante el ejercicio")
PAGE_1 = [
    "Estados consolidados del flujo de efectivo",
    "(Cifras expresadas en miles de pesos)",
    [(300, "2024"), (400, "2023")],
    "Actividades de operación:",
    [(40, "Intereses pagados"), (300, "(148,380,958)"), (400, "(144,050,336)")],
    [(40, "Impuestos pagados"), (300, "109,402,970"), (400, "234,982,338")],
    [(40, "Cancelación"), (300, "—"), (400, "$ 1,500.25")],
    [(40, "Reserva (1)"), (300, "(2)"), (400, "7")],
    "", "", "", "", "",
    PROSE,
]
PAGE_2 = ["Notas a los estados financieros", "", "", "Texto sin cifras, solo palabras y un año 2024."]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture
def pdf(tmp_path):
    path = tmp_path / "built.pdf"
    path.write_bytes(build_pdf([PAGE_1, PAGE_2]))
    return path


# ---- the figures --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text, value", [
    ("1,234", 1234.0), ("(1,234)", -1234.0), ("$ 1,234,567", 1234567.0), ("$ (780,587,954)", -780587954.0),
    ("$(2,170,129,285)", -2170129285.0), ("-153,956,690", -153956690.0), ("12.5%", 12.5), ("20.2683", 20.2683),
    ("2024", 2024.0), ("(1)", None), ("(12)", None), ("—", None), ("-", None), ("N/D", None), ("", None),
    ("2024 2023", None), ("Intereses", None), ("(123)", -123.0),
])
def test_a_cell_has_a_value_only_if_the_text_is_a_figure(text, value):
    assert parse_value(text) == value


def test_a_formatted_amount_has_a_thousands_separator_or_a_decimal_point():
    assert is_figure("$ (1,234)") and is_figure("0.5%") and not is_figure("2024") and not is_figure("(1)")
    assert figures_in("Durante 2024 causó $61,062,729 y $(1,900,454), el 5.35% y 2025") == [
        "$61,062,729", "$(1,900,454)", "5.35%"]


# ---- the tables of a page -----------------------------------------------------------------------------------

def test_a_table_is_found_by_the_alignment_and_every_cell_keeps_its_row_column_header_unit_and_text(pdf):
    result = read_raw_pdf(pdf)
    cells = {(c.page, c.table, c.row, c.column): c for c in result.cells}
    assert {c.table for c in result.cells if c.page == 1} == {1}
    interest = [c for c in result.cells if c.text.startswith("Intereses pagados")][0]
    row = [c for c in result.cells if c.page == 1 and c.row == interest.row]
    assert [(c.column, c.text, c.value) for c in row] == [(1, "Intereses pagados", None), (2, "(148,380,958)", -148380958.0),
                                                           (3, "(144,050,336)", -144050336.0)]
    assert cells[(1, 1, interest.row, 2)].header == "2024" and cells[(1, 1, interest.row, 3)].header == "2023"
    assert {(c.unit, c.unit_source) for c in result.cells if c.page == 1} == {("miles de pesos", "above figures")}
    assert cells[(1, 1, 1, 1)].text == "Estados consolidados del flujo de efectivo"   # the title is a cell, with no value
    dash = [c for c in result.cells if c.text == "—"][0]
    assert dash.value is None and not dash.figure                                  # a dash is not a figure, nor zero
    amount = [c for c in result.cells if c.text == "$ 1,500.25"][0]
    assert amount.value == 1500.25 and amount.figure
    notes = [c for c in result.cells if c.text in ("(2)", "(1)")]
    assert notes and all(c.value is None for c in notes if c.text == "(2)")      # a note reference is not a number


def test_a_sentence_with_figures_is_not_a_table_and_the_loss_is_counted_not_hidden(pdf):
    result = read_raw_pdf(pdf)
    first, second = result.pages
    assert first.tables == 1 and first.cells == len([c for c in result.cells if c.page == 1])
    assert first.figures == first.figures_in_tables + 1                              # only the sentence's $61,062,729
    assert len(first.lost) == 1 and "61,062,729" in first.lost[0]
    assert second.tables == 0 and second.cells == 0 and second.figures == 0 and second.lost == []
    assert not any("61,062,729" in c.text for c in result.cells)


def test_the_pdf_is_read_once_and_a_changed_pdf_is_read_again(pdf, monkeypatch):
    first = read_raw_pdf(pdf)
    assert raw.raw_cache_path(pdf).exists()
    import pdfplumber

    def refuse(*args, **kwargs):
        raise AssertionError("the PDF was read again")

    monkeypatch.setattr(pdfplumber, "open", refuse)
    again = read_raw_pdf(pdf)
    assert again.cells == first.cells and again.pages == first.pages and again.sha256 == first.sha256
    monkeypatch.undo()
    pdf.write_bytes(build_pdf([PAGE_2]))                                             # another SHA256: read again
    assert len(read_raw_pdf(pdf).pages) == 1


def test_the_progress_callback_gets_every_page_only_when_the_pdf_is_read(pdf):
    seen = []
    read_raw_pdf(pdf, progress=lambda page, total: seen.append((page, total)))
    assert seen == [(1, 2), (2, 2)]
    read_raw_pdf(pdf, progress=lambda page, total: seen.append("cache"))
    assert seen == [(1, 2), (2, 2)]


# ---- the public functions -----------------------------------------------------------------------------------

PAGE_HTML = """
<html><div class="tab-content">
<div id="tab-2025-a" class="tab-pane active"><ul>
<li><a href="/ri/finanzas/Resultados anuales/E.F. Consolidados 2025.pdf">Estados Financieros Consolidados Dictaminados</a></li></ul></div>
<div id="tab-2024-a" class="tab-pane "><ul>
<li><a href="/ri/finanzas/Resultados anuales/efd_2024.pdf">Estados Financieros Consolidados Dictaminados</a></li></ul></div>
<div id="tab-2013-a" class="tab-pane "><ul>
<li><a href="/ri/finanzas/Resultados anuales/131231_EstFin_e.pdf">Estados Financieros Consolidados Dictaminados 2013</a></li></ul></div>
</div></html>
"""


@pytest.fixture
def cache(tmp_path):
    (tmp_path / SOURCE_DIR).mkdir(parents=True)
    (tmp_path / SOURCE_DIR / "resultados_page.html").write_text(PAGE_HTML, encoding="utf-8")
    for year, filename in ((2025, "E.F. Consolidados 2025.pdf"), (2024, "efd_2024.pdf")):
        target = statement_path(tmp_path, StatementLink("", filename, year))
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(build_pdf([PAGE_1, PAGE_2]))
    return tmp_path


def test_the_raw_cells_frame_has_the_columns_of_the_mission_one_row_per_cell(cache):
    frame = pm.pemex_statements_raw_cells(years=[2024, 2025], cache_dir=cache, progress=False)
    assert list(frame.columns) == STATEMENT_RAW_COLUMNS
    assert set(frame["document"]) == {"E.F. Consolidados 2025.pdf", "efd_2024.pdf"} and set(frame["year"]) == {2024, 2025}
    assert not frame.duplicated(["document", "page", "table", "row", "column"]).any()
    assert frame["value"].dtype == "float64" and (frame["source"] == "pemex_statements").all()
    row = frame[(frame["year"] == 2025) & (frame["original_text"] == "(148,380,958)")].iloc[0]
    assert (row["page"], row["table"], row["value"], row["header"], row["unit"]) == (1, 1, -148380958.0, "2024", "miles de pesos")
    assert len(frame[frame["year"] == 2025]) == len(frame[frame["year"] == 2024])   # nothing is summed, merged or dropped


def test_the_coverage_counts_what_is_found_and_what_is_left_out(cache):
    cov = pm.pemex_statements_raw_coverage(years=[2025], cache_dir=cache, progress=False)
    assert list(cov.columns) == COVERAGE_COLUMNS
    row = cov.iloc[0]
    assert (row["pages"], row["pages_with_tables"], row["tables"]) == (2, 1, 1)
    assert row["figures_not_in_tables"] == 1 and row["pages_with_figures_not_in_tables"] == 1
    assert row["figures"] == row["figures_in_tables"] + row["figures_not_in_tables"]
    pages = pm.pemex_statements_raw_coverage(years=[2025], cache_dir=cache, by_page=True, progress=False)
    assert list(pages["page"]) == [1, 2] and list(pages["figures_not_in_tables"]) == [1, 0]


def test_years_before_2018_are_not_read_and_an_unlisted_year_is_an_error(cache):
    with pytest.warns(UserWarning, match="SIN EVIDENCIA"):
        frame = pm.pemex_statements_raw_cells(years=[2013, 2025], cache_dir=cache, progress=False)
    assert set(frame["year"]) == {2025}
    with pytest.raises(ValueError, match="2030"):
        pm.pemex_statements_raw_cells(years=[2030], cache_dir=cache, progress=False)


def test_progress_is_shown_on_stderr_and_can_be_silenced(cache, capsys):
    pm.pemex_statements_raw_cells(years=[2024, 2025], cache_dir=cache, progress=False)
    assert capsys.readouterr().err == ""
    shutil_cache = raw.raw_cache_path(statement_path(cache, StatementLink("", "efd_2024.pdf", 2024)))
    shutil_cache.unlink()                                                             # 2024 is read again, 2025 comes from the cache
    pm.pemex_statements_raw_cells(years=[2024, 2025], cache_dir=cache)
    err = capsys.readouterr().err
    assert "statements 1/2 2024" in err and "statements 2/2 2025" in err and "reading page 2/2" in err


def test_the_bdi_functions_show_progress_by_default_and_are_silenced_by_a_parameter(tmp_path, monkeypatch, capsys):
    def fails(code, first, last, cache_dir=None, refresh=False, **kw):
        raise BdiDownloadError("not in the offline test")

    monkeypatch.setattr(api, "fetch_bdi_table", fails)
    api._bdi_read_tables(["AAA", "BBB", "CCC"], 2020, 2021, tmp_path, False, progress=True)
    assert capsys.readouterr().err.splitlines() == ["BDI 1/3 AAA", "BDI 2/3 BBB", "BDI 3/3 CCC"]
    api._bdi_read_tables(["AAA"], 2020, 2021, tmp_path, False)
    assert capsys.readouterr().err == ""                                              # the internal default is silent
    for function in (pm.pemex_bdi_raw_cells, pm.pemex_bdi_coverage, pm.pemex_statements_raw_cells,
                     pm.pemex_statements_raw_coverage):
        assert inspect.signature(function).parameters["progress"].default is True


# ---- the real PDFs ------------------------------------------------------------------------------------------

@pytest.fixture
def real_network(monkeypatch):
    monkeypatch.undo()


@pytest.mark.network
def test_the_figures_of_the_mapped_tables_are_in_the_raw_layer_of_the_real_pdfs(real_network):
    """F11-F13 tables: every figure they return is a cell of the raw layer, same page and value. The sentences
    (exchange result, DEXTH, DEXPH) are prose, not tables: their figures are in the lines the layer reports as left out."""
    cache = Path(__file__).resolve().parents[1] / ".cache"
    years = list(range(2018, 2026))
    cells = pm.pemex_statements_raw_cells(years=years, cache_dir=cache, progress=False)
    index = {(d, p): set(g["value"].dropna()) for (d, p), g in cells.groupby(["document", "page"])}
    mapped = pm.pemex_statement_tables(years=years, cache_dir=cache)
    horizon = pm.pemex_debt_maturity_horizon(years=years, cache_dir=cache)
    sentences = ("exchange_result|", "extraction_duty_note|", "exploration_duty_note|")
    lost_text = {}
    for year in years:
        link = [link for link in api.list_statements(cache) if link.year == year][0]
        for page in read_raw_pdf(statement_path(cache, link)).pages:
            lost_text[(link.filename, page.page)] = " ".join(page.lost)
    missing, checked, from_sentences = [], 0, 0
    for frame in (mapped, horizon):
        for r in frame.itertuples():
            page = int(r.page_or_table.split(":")[0].split()[1])
            if r.concept.startswith(sentences):
                from_sentences += 1
                digits = f"{abs(int(r.value)):,}"
                assert digits in lost_text[(r.document, page)] or digits in lost_text[(r.document, page + 1)], r
                continue
            checked += 1
            if r.value not in index.get((r.document, page), set()):
                missing.append((r.document, page, r.concept, r.value))
    assert not missing, missing[:10]
    assert checked >= 600 and from_sentences >= 50          # 620 table figures and the sentence figures of 2018-2025
    assert cells["year"].nunique() == 8 and len(cells) > 70000
