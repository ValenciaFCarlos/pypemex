"""Audited statements (PDF): simple tables and note sentences, read in one pass. No network except the marked test.

Fixtures: the located pages of the eight real PDFs (2018-2025), trimmed to the relevant lines and recorded with
their real page numbers (tests/fixtures/statements_simple_tables.json, no full PDF in the repo), and tiny PDFs built
by pdf_builder.py. The constants below were typed from a second reading of the real PDFs with pdftotext (each of the
160 extracted figures was also found on the same page by pdftotext), not from the library, so they check it.
"""
import json
import re
import socket
from pathlib import Path

import pytest

import pypemex as pm
from pdf_builder import build_pdf
from pypemex.extract import pdf_text
from pypemex.extract.pdf_text import read_pages, text_cache_path
from pypemex.extract.pemex_statement_tables import (
    TABLES,
    StatementCell,
    extract_cash_flow_lines,
    extract_debt_interest,
    extract_exchange_result,
    extract_exploration_duty,
    extract_extraction_duty,
    extract_statement_tables,
)
from pypemex.extract.pemex_statements import StatementFormatError, find_debt_maturity_horizon
from pypemex.normalize.pemex_annexes import normalize_annexes
from pypemex.extract.pemex_annexes import extract_annexes
from pypemex.normalize.pemex_statements import normalize_cells
from pypemex.schema import ATTRIBUTION_PEMEX, validate_frame
from pypemex.sources.manifest import read_manifest
from pypemex.sources.pemex_annexes import SOURCE_DIR
from pypemex.sources.pemex_statements import StatementLink, statement_path
from xls_builder import build_xls

FIXTURES = Path(__file__).parent / "fixtures"
SIMPLE = [name for name in TABLES if name != "debt_by_instrument"]  # the debt note by instrument has its own test file

# Printed figures of the fiscal year of each PDF, thousands of pesos, sign as printed. Typed from pdftotext.
DUTIES_PAID = {2018: -443785240, 2019: -347515447, 2020: -172369522, 2021: -265883549,
               2022: -431444989, 2023: -234982338, 2024: -109402970}   # cash flow statement
DUTIES_PAID_2025 = -179715074   # "Derechos a la utilidad y Derecho Petrolero del bienestar pagados" (another label and scope)
INTEREST_PAID = {2018: -115289389, 2019: -127945203, 2020: -130989150, 2021: -157256625,
                 2022: -153956690, 2023: -144050336, 2024: -148380958, 2025: -149914573}  # cash flow statement
DEBT_NOTE_INTEREST_PAID = {**INTEREST_PAID, 2022: -154017189, 2023: -144121371}   # debt movement note: differs in 2022, 2023
DEBT_NOTE_INTEREST_ACCRUED = {2018: 120727022, 2019: 128061187, 2020: 144207950, 2021: 162903771,
                              2022: 160020297, 2023: 153446638, 2024: 163614450, 2025: 152373946}
FX_NET = {2018: 23659480, 2019: 86930388, 2020: -128949304, 2021: -45675050,
          2022: 129690090, 2023: 238079042, 2024: -304452236, 2025: 195182398}
FX_DEBT = {2018: 19762208, 2019: 75967395, 2020: -122099058, 2021: -40751264,
           2022: 121255142, 2023: 208865338, 2024: -261416691, 2025: 178825721}
# DEXTH: 2018-2020 the PDF says "pagos netos" (paid), from 2021 "causó" (accrued)
DEXTH = {2018: ("paid_net", 83027015), 2019: ("paid_net", 61371269), 2020: ("paid_net", 37673573),
         2021: ("accrued", 81982589), 2022: ("accrued", 129801061), 2023: ("accrued", 65399868),
         2024: ("accrued", 61062729)}
DEXTH_CREDIT = {2023: 17840810, 2024: 15782932}
DEXTH_NET = {2023: 47559058, 2024: 45279797}
DEXPH = {2018: ("paid", 1027058), 2019: ("paid", 1049713), 2020: ("paid", 1068598),
         2021: ("accrued", 1443437), 2022: ("accrued", 1638913), 2023: ("accrued", 1768612),
         2024: ("accrued", 2437425)}
# real page numbers of each table: cash flow, debt note, exchange sentence, DEXTH, DEXPH
PAGES = {2018: (10, 104, 109, 139, 139), 2019: (11, 90, 97, 125, 125), 2020: (13, 96, 103, 131, 131),
         2021: (13, 92, 100, 129, 129), 2022: (12, 85, 91, 117, 117), 2023: (11, 83, 89, 115, 116),
         2024: (11, 84, 90, 122, 123), 2025: (11, 82, 89, 120, 120)}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture(scope="module")
def recorded():
    return json.loads((FIXTURES / "statements_simple_tables.json").read_text(encoding="utf-8"))


def pages_of(recorded, year):
    """The pages of that year's PDF: empty except the recorded ones, which sit at their real page numbers."""
    record = recorded[str(year)]
    pages = [""] * record["document_pages"]
    for number, text in record["pages"].items():
        pages[int(number) - 1] = text
    return pages


def by_key(cells):
    return {(c.concept, c.year): c for c in cells}


def read_all(recorded, year):
    cells, errors = [], {}
    pages = pages_of(recorded, year)
    for name, function in TABLES.items():
        if name not in SIMPLE:
            continue
        try:
            cells += function(pages, f"{year}.pdf")
        except StatementFormatError as error:
            errors[name] = str(error)
    return cells, errors


# ---- the printed figures, year by year ---------------------------------------------------------------------

@pytest.mark.parametrize("year", range(2018, 2026))
def test_the_recorded_pages_give_the_printed_figures(recorded, year):
    cells, errors = read_all(recorded, year)
    assert errors == {}
    got = by_key(cells)
    if year < 2025:
        assert got[("cash_flow|duties_and_taxes_paid", year)].value == DUTIES_PAID[year]
        assert ("cash_flow|profit_duties_and_welfare_duty_paid", year) not in got
    else:  # the label and the scope changed: another concept, not merged
        assert got[("cash_flow|profit_duties_and_welfare_duty_paid", year)].value == DUTIES_PAID_2025
        assert not [k for k in got if k[0] == "cash_flow|duties_and_taxes_paid"]
    assert got[("cash_flow|interest_paid", year)].value == INTEREST_PAID[year]
    assert got[("debt_movement|interest_paid", year)].value == DEBT_NOTE_INTEREST_PAID[year]
    assert got[("debt_movement|interest_accrued", year)].value == DEBT_NOTE_INTEREST_ACCRUED[year]
    assert got[("exchange_result|net", year)].value == FX_NET[year]
    assert got[("exchange_result|debt", year)].value == FX_DEBT[year]
    if year in DEXTH:
        kind, value = DEXTH[year]
        assert got[(f"extraction_duty_note|{kind}", year)].value == value
        kind, value = DEXPH[year]
        assert got[(f"exploration_duty_note|{kind}", year)].value == value
    else:  # 2025: the duties were replaced by the Derecho Petrolero del Bienestar; only 2024 is told again
        assert not [c for c in cells if c.year == 2025 and c.concept.endswith("_note|accrued")]
    assert {c.unit for c in cells} == {"thousands"} and {c.currency for c in cells} == {"MXN"}
    assert all(c.document == f"{year}.pdf" for c in cells)


@pytest.mark.parametrize("year", range(2018, 2026))
def test_each_table_is_found_by_content_at_its_real_page(recorded, year):
    cells, _ = read_all(recorded, year)
    got = by_key(cells)
    cash, debt, fx, dexth, dexph = PAGES[year]
    assert got[("cash_flow|interest_paid", year)].page == cash
    assert got[("debt_movement|interest_paid", year)].page == debt
    assert got[("exchange_result|debt", year)].page == fx
    if year in DEXTH:
        assert got[(f"extraction_duty_note|{DEXTH[year][0]}", year)].page == dexth
        assert got[(f"exploration_duty_note|{DEXPH[year][0]}", year)].page == dexph


def test_the_comparative_years_printed_in_a_pdf_are_returned_with_that_document(recorded):
    cells, _ = read_all(recorded, 2024)
    got = by_key(cells)
    # the cash flow statement prints three years, the debt note two, the exchange sentence three
    assert [got[("cash_flow|interest_paid", y)].value for y in (2024, 2023, 2022)] == [-148380958, -144050336, -153956690]
    assert got[("debt_movement|interest_paid", 2023)].value == -144121371  # 2024 PDF, debt note, comparative year
    assert [got[("exchange_result|debt", y)].value for y in (2024, 2023, 2022)] == [-261416691, 208865338, 121255142]
    assert got[("extraction_duty_note|accrued", 2023)].value == 65399868
    assert got[("exploration_duty_note|accrued", 2023)].value == 1768612
    cells18, _ = read_all(recorded, 2018)
    assert [c.year for c in cells18 if c.concept == "exchange_result|debt"] == [2018, 2017, 2016]


def test_the_2018_to_2020_duty_notes_say_paid_not_accrued(recorded):
    for year in (2018, 2019, 2020):
        cells, _ = read_all(recorded, year)
        concepts = {c.concept for c in cells if c.concept.startswith(("extraction", "exploration"))}
        assert concepts == {"extraction_duty_note|paid_net", "exploration_duty_note|paid"}, year
        labels = {c.original_label for c in cells if c.concept.startswith(("extraction", "exploration"))}
        assert all("realizó pagos" in label for label in labels), labels
    # 2021 prints the 2020 figure again, now with the word "causó" and the same amount
    cells, _ = read_all(recorded, 2021)
    got = by_key(cells)
    assert got[("extraction_duty_note|accrued", 2020)].value == DEXTH[2020][1]
    assert got[("exploration_duty_note|accrued", 2020)].value == DEXPH[2020][1]


# ---- DEXTH and DEXPH 2024 against the annexes ---------------------------------------------------------------

def _annex_frame(tmp_path):
    sample = json.loads((FIXTURES / "annexes_sample.json").read_text(encoding="utf-8"))
    paths = []
    for name in ("Anexos 4T25D.xls", "Anexos 4T24_D.xls"):
        path = tmp_path / name
        path.write_bytes(build_xls([(sheet, rows) for sheet, rows in sample[name]]))
        paths.append(path)
    return normalize_annexes(extract_annexes(paths)[0], "all")


def annex_values(frame, concept, period, book):
    rows = frame[(frame["concept"] == concept) & (frame["period"] == period) & (frame["period_type"] == "annual")
                 & (frame["document"] == book)]
    return list(rows["value"])


def test_dexth_2024_is_45279_8_million_and_dexph_2024_is_not_2549_3(tmp_path, recorded):
    got = by_key(read_all(recorded, 2024)[0])
    annexes = _annex_frame(tmp_path)
    # DEXTH: the amount left after the decree credit equals the annex line "Derechos a la extracción" (millions)
    net = got[("extraction_duty_note|net_of_credit", 2024)].value
    assert net == 45279797 and round(net / 1000, 1) == 45279.8
    (annex,) = annex_values(annexes, "hydrocarbon_extraction_duty", "2024", "Anexos 4T25D.xls")
    assert net / 1000 == pytest.approx(annex, abs=0.001)
    # DEXPH: the note prints 2,437,425; the annex line "Derechos a la exploración" (and the inventory) say 2,549.3.
    # They differ by 111.9 million; the library prints both as published and merges nothing.
    printed = got[("exploration_duty_note|accrued", 2024)].value
    assert printed == 2437425
    (annex,) = annex_values(annexes, "hydrocarbon_exploration_duty", "2024", "Anexos 4T25D.xls")
    assert round(annex, 1) == 2549.3 and annex - printed / 1000 == pytest.approx(111.86, abs=0.01)


def test_duties_paid_and_the_net_exchange_result_equal_the_annex_lines(tmp_path, recorded):
    annexes = _annex_frame(tmp_path)
    checks = [
        (2024, "Anexos 4T24_D.xls", "shared_profit_duty_paid", "cash_flow|duties_and_taxes_paid", DUTIES_PAID[2024]),
        (2023, "Anexos 4T24_D.xls", "shared_profit_duty_paid", "cash_flow|duties_and_taxes_paid", DUTIES_PAID[2023]),
        (2024, "Anexos 4T25D.xls", "profit_duties_and_welfare_duty_paid", "cash_flow|duties_and_taxes_paid", DUTIES_PAID[2024]),
        (2025, "Anexos 4T25D.xls", "profit_duties_and_welfare_duty_paid", "cash_flow|profit_duties_and_welfare_duty_paid",
         DUTIES_PAID_2025),
    ]
    for year, book, annex_concept, concept, printed in checks:
        assert printed / 1000 in [pytest.approx(v, abs=0.001) for v in annex_values(annexes, annex_concept, str(year), book)], (
            year, book)
    for year, printed in ((2024, FX_NET[2024]), (2025, FX_NET[2025])):
        assert printed / 1000 in [pytest.approx(v, abs=0.001)
                                  for v in annex_values(annexes, "foreign_exchange_result", str(year), "Anexos 4T25D.xls")]


# ---- a changed format is reported and never forced ----------------------------------------------------------

def _replace_in(pages, old, new):
    """Replace text whatever the line breaks of the recorded page (spaces in ``old`` match any whitespace)."""
    pattern = re.compile(r"\s+".join(re.escape(part) for part in old.split(" ")))
    changed = [pattern.sub(new, p) for p in pages]
    assert changed != pages, old
    return changed


def test_a_changed_cash_flow_is_sin_evidencia(recorded):
    pages = pages_of(recorded, 2024)
    broken = {
        "an amount split in two as the PDF layout does elsewhere": _replace_in(pages, "(109,402,970)", "(109,402, 970)"),
        "a year column missing": _replace_in(pages, "(148,380,958) (144,050,336) (153,956,690)", "(148,380,958) (144,050,336)"),
        "the closing years are not printed": _replace_in(pages, "2024, 2023 y 2022", "los tres años"),
        "the unit is not on the page": _replace_in(pages, "(Cifras expresadas en miles de pesos)", ""),
        "the duties row is not recognised": _replace_in(pages, "Derechos e impuestos a la utilidad pagados", "Pagos de derechos"),
    }
    for reason, changed in broken.items():
        with pytest.raises(StatementFormatError):
            extract_cash_flow_lines(changed, "x.pdf")
    twice = list(pages)
    twice[20] = pages[10]  # the statement appears on two pages
    with pytest.raises(StatementFormatError, match="found 2"):
        extract_cash_flow_lines(twice, "x.pdf")


def test_a_changed_debt_note_exchange_sentence_or_duty_note_is_sin_evidencia(recorded):
    pages = pages_of(recorded, 2024)
    with pytest.raises(StatementFormatError):
        extract_debt_interest(_replace_in(pages, "Movimientos de la deuda:", "Movimientos:"), "x.pdf")
    # exchange sentence: one amount fewer than years, wording changed, a negative without the parenthesis closed
    with pytest.raises(StatementFormatError):
        extract_exchange_result(_replace_in(pages, "$238,079,042 y $129,690,090", "$129,690,090"), "x.pdf")
    with pytest.raises(StatementFormatError):
        extract_exchange_result(_replace_in(pages, "que incluye principalmente", "que incluye"), "x.pdf")
    # duty note: the verb is not one of the two known, or the heading is gone
    with pytest.raises(StatementFormatError):
        extract_extraction_duty(_replace_in(pages, "causó este derecho", "reconoció este derecho"), "x.pdf")
    with pytest.raises(StatementFormatError):
        extract_extraction_duty(_replace_in(pages, "(DEXTH)", ""), "x.pdf")
    with pytest.raises(StatementFormatError):
        extract_exploration_duty(_replace_in(pages, "Derecho de Exploración de Hidrocarburos (DEXPH)", "Otro derecho"), "x.pdf")


def test_one_broken_table_does_not_hide_the_others(tmp_path, recorded, monkeypatch):
    pages = _replace_in(pages_of(recorded, 2024), "causó este derecho", "reconoció este derecho")
    monkeypatch.setattr("pypemex.extract.pemex_statement_tables.read_pages", lambda path: pages)
    cells, errors = extract_statement_tables(tmp_path / "2024.pdf", SIMPLE)
    assert set(errors) == {"extraction_duty", "exploration_duty"}
    assert {c.concept.split("|")[0] for c in cells} == {"cash_flow", "debt_movement", "exchange_result"}
    with pytest.raises(ValueError, match="unknown table"):
        extract_statement_tables(tmp_path / "2024.pdf", tables=["nothing"])


# ---- normalization -------------------------------------------------------------------------------------------

def test_one_row_per_printed_figure_in_the_long_format(recorded):
    cells = read_all(recorded, 2024)[0] + read_all(recorded, 2025)[0]
    frame = normalize_cells(cells, {"2025.pdf": "statements-2025-2026-04-27"})
    validate_frame(frame)
    assert len(frame) == len(cells) and set(frame["source"]) == {"pemex_statements"}
    assert set(frame["attribution"]) == {ATTRIBUTION_PEMEX} and not frame["derived"].any()
    assert set(frame["unit"]) == {"thousands"} and set(frame["currency"]) == {"MXN"} and set(frame["period_type"]) == {"annual"}
    row = frame[(frame["concept"] == "extraction_duty_note|net_of_credit") & (frame["period"] == "2024")
                & (frame["document"] == "2024.pdf")].iloc[0]
    assert row["value"] == 45279797.0 and row["original_label"] == "quedando"
    assert row["page_or_table"] == "page 122: nota de impuestos y derechos, DEXTH" and str(row["date"].date()) == "2024-12-31"
    paid = frame[(frame["concept"] == "cash_flow|interest_paid") & (frame["period"] == "2024")]
    assert set(paid["document"]) == {"2024.pdf", "2025.pdf"} and set(paid["value"]) == {-148380958.0}  # same figure, two documents
    assert set(frame[frame["document"] == "2025.pdf"]["version"]) == {"statements-2025-2026-04-27"}
    assert set(frame[frame["document"] == "2024.pdf"]["version"]) == {""}


# ---- one pass: the text of each PDF is read once and kept ---------------------------------------------------------

def _built(recorded, year, path):
    pages = [text.split("\n") for text in pages_of(recorded, year) if text]
    path.write_bytes(build_pdf(pages))
    return path


def test_each_pdf_is_read_once_and_every_table_reads_the_cached_text(tmp_path, recorded, monkeypatch):
    calls = []
    real = pdf_text._read_with_pdfplumber
    monkeypatch.setattr(pdf_text, "_read_with_pdfplumber", lambda path: calls.append(path.name) or real(path))
    pdf = _built(recorded, 2024, tmp_path / "2024_efd_2024.pdf")
    cells, errors = extract_statement_tables(pdf, SIMPLE)    # five tables ...
    assert errors == {} and len(calls) == 1
    extract_statement_tables(pdf, SIMPLE)                   # ... again ...
    find_debt_maturity_horizon_or_none(pdf)                 # ... and the horizon table of the pilot
    assert len(calls) == 1
    saved = json.loads(text_cache_path(pdf).read_text(encoding="utf-8"))
    from pypemex.sources.manifest import sha256_file
    assert saved["sha256"] == sha256_file(pdf) and len(saved["pages"]) == len(read_pages(pdf))
    assert by_key(cells)[("exploration_duty_note|accrued", 2024)].value == 2437425   # round trip through a real PDF
    # a changed PDF has another SHA256 and is read again; so is a damaged cache file
    pdf.write_bytes(build_pdf([["Other text"]]))
    assert read_pages(pdf)[0].startswith("Other text") and len(calls) == 2
    text_cache_path(pdf).write_text("{not json", encoding="utf-8")
    assert read_pages(pdf)[0].startswith("Other text") and len(calls) == 3


def find_debt_maturity_horizon_or_none(pdf):
    """The pilot table reads the same cached text; this PDF has no such table, which is SIN EVIDENCIA."""
    with pytest.raises(StatementFormatError, match="no page holds"):
        find_debt_maturity_horizon(pdf)


# ---- public function ---------------------------------------------------------------------------------------------

PAGE = """
<html><div class="tab-content">
<div id="tab-2025-a" class="tab-pane active"><ul>
<li><a href="/ri/finanzas/Resultados anuales/E.F. Consolidados 2025.pdf">Estados Financieros Consolidados Dictaminados</a></li></ul></div>
<div id="tab-2024-a" class="tab-pane "><ul>
<li><a href="/ri/finanzas/Resultados anuales/efd_2024.pdf">Estados Financieros Consolidados Dictaminados</a></li></ul></div>
<div id="tab-2013-a" class="tab-pane "><ul>
<li><a href="/ri/finanzas/Resultados anuales/131231_EstFin_e.pdf">Estados Financieros Consolidados Dictaminados 2013</a></li></ul></div>
</div></html>
"""


def _cache(tmp_path, recorded):
    (tmp_path / SOURCE_DIR).mkdir(parents=True)
    (tmp_path / SOURCE_DIR / "resultados_page.html").write_text(PAGE, encoding="utf-8")
    for year, filename in ((2025, "E.F. Consolidados 2025.pdf"), (2024, "efd_2024.pdf")):
        target = statement_path(tmp_path, StatementLink("", filename, year))
        target.parent.mkdir(exist_ok=True)
        _built(recorded, year, target)
    return tmp_path


def test_the_public_function_returns_the_long_format(tmp_path, recorded):
    frame = pm.pemex_statement_tables(years=[2025, 2024], tables=SIMPLE, cache_dir=_cache(tmp_path, recorded))
    validate_frame(frame)
    assert set(frame["document"]) == {"E.F. Consolidados 2025.pdf", "efd_2024.pdf"}
    rows = frame[(frame["document"] == "efd_2024.pdf") & (frame["period"] == "2024")].set_index("concept")["value"]
    assert rows["extraction_duty_note|net_of_credit"] == 45279797.0 and rows["cash_flow|interest_paid"] == -148380958.0
    only = pm.pemex_statement_tables(years=[2025], tables=["cash_flow"], cache_dir=tmp_path)
    assert set(only["concept"]) == {"cash_flow|profit_duties_and_welfare_duty_paid", "cash_flow|interest_paid"}
    with pytest.raises(ValueError, match="unknown table"):
        pm.pemex_statement_tables(tables=["nothing"], cache_dir=tmp_path)
    with pytest.raises(ValueError, match="2030"):
        pm.pemex_statement_tables(years=[2030], cache_dir=tmp_path)


def test_years_before_2018_give_a_warning_and_no_rows_and_are_not_downloaded(tmp_path, recorded):
    cache = _cache(tmp_path, recorded)  # 2013 is listed on the page but its PDF is not in the cache: no request is made
    with pytest.warns(UserWarning, match="2013.*SIN EVIDENCIA"):
        frame = pm.pemex_statement_tables(years=[2013], cache_dir=cache)
    assert frame.empty


def test_a_table_that_is_not_recognised_is_skipped_with_a_warning(tmp_path, recorded):
    cache = _cache(tmp_path, recorded)
    statement_path(cache, StatementLink("", "efd_2024.pdf", 2024)).write_bytes(build_pdf([["otra cosa"]]))
    with pytest.warns(UserWarning) as record:
        frame = pm.pemex_statement_tables(years=[2025, 2024], tables=SIMPLE, cache_dir=cache)
    assert sorted(str(w.message).split(":")[0] for w in record) == [
        "2024 cash_flow", "2024 debt_interest", "2024 exchange_result", "2024 exploration_duty", "2024 extraction_duty"]
    assert set(frame["document"]) == {"E.F. Consolidados 2025.pdf"}  # SIN EVIDENCIA for 2024, nothing guessed


# ---- real download (only with PYPEMEX_RUN_NETWORK=1) --------------------------------------------------------------------

@pytest.fixture
def real_network(monkeypatch):
    monkeypatch.undo()


@pytest.mark.network
def test_real_pdfs_give_the_printed_figures_and_the_annex_lines(real_network):
    """2018-2025 audited statements from pemex.com (cached in .cache\\, git-ignored); annexes 2019-2025."""
    cache = Path(__file__).resolve().parents[1] / ".cache"
    frame = pm.pemex_statement_tables(years=list(range(2018, 2026)), cache_dir=cache)
    validate_frame(frame)
    got = {(r.concept, int(r.period), r.document): r.value for r in frame.itertuples()}

    def value(concept, year):
        values = {v for (c, y, _), v in got.items() if c == concept and y == year}
        assert len(values) == 1, (concept, year, values)  # a year printed in two PDFs is the same figure
        return values.pop()

    for year in range(2018, 2025):
        assert value("cash_flow|duties_and_taxes_paid", year) == DUTIES_PAID[year]
    assert value("cash_flow|profit_duties_and_welfare_duty_paid", 2025) == DUTIES_PAID_2025
    for year in range(2018, 2026):
        assert value("cash_flow|interest_paid", year) == INTEREST_PAID[year]
        assert value("exchange_result|net", year) == FX_NET[year]
        assert value("exchange_result|debt", year) == FX_DEBT[year]
        assert value("debt_movement|interest_accrued", year) == DEBT_NOTE_INTEREST_ACCRUED[year]
    for year in range(2018, 2025):
        kind, amount = DEXTH[year]
        assert value(f"extraction_duty_note|{kind}", year) == amount
        kind, amount = DEXPH[year]
        assert value(f"exploration_duty_note|{kind}", year) == amount
    assert value("extraction_duty_note|net_of_credit", 2024) == DEXTH_NET[2024]
    assert value("extraction_duty_note|credit_applied", 2023) == DEXTH_CREDIT[2023]
    assert all(len(e.sha256) == 64 for e in read_manifest(cache / "manifest.jsonl"))
    # the annex lines (millions) equal the PDF lines of duties paid in 2019 and 2021-2024, and the net exchange result in 2018-2025
    books = ["Anexos 4T25D.xls", "Anexos 4T24_D.xls", "Anexos 4T23_D.xlsx", "Anexos 4T22D.xls", "Anexos 4T21D.xls",
             "Anexos 4T20_D.xls", "Anexos 4T19D.xls"]
    annexes = pm.financials(sources=["pemex_annexes"], cache_dir=cache, annexes=books, version_policy="all")
    annual = annexes[annexes["period_type"] == "annual"]

    def annex_has(concept, year, thousands):
        values = list(annual[(annual["concept"] == concept) & (annual["period"] == str(year))]["value"])
        return any(abs(v - thousands / 1000) <= 0.001 for v in values)

    for year in (2019, 2021, 2022, 2023, 2024):
        assert annex_has("shared_profit_duty_paid", year, DUTIES_PAID[year]), year
    assert annex_has("profit_duties_and_welfare_duty_paid", 2025, DUTIES_PAID_2025)
    for year in range(2018, 2026):
        assert annex_has("foreign_exchange_result", year, FX_NET[year]), year
    # 2020 does NOT agree: the PDF prints -172,369,522; the annexes print -153,912,687 (4T20) and -171,210,252 (4T21)
    assert not annex_has("shared_profit_duty_paid", 2020, DUTIES_PAID[2020])


def test_the_source_stays_a_pilot_outside_financials():
    status = dict(zip(pm.sources()["key"], pm.sources()["status"]))
    assert status["pemex_statements"] == "pilot"
    with pytest.raises(ValueError, match="pilot"):
        pm.financials(sources=["pemex_statements"])
    assert StatementCell.__dataclass_fields__["unit"].default == "thousands"
