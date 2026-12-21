"""Audited statements (PDF): debt by instrument and by currency (I80, I81). No network except the marked test.

Fixture: the full text of the 16 table pages of the eight real PDFs (2018-2025), at their real page numbers
(tests/fixtures/statements_debt_tables.json; no PDF in the repo). The library returns the printed cells and adds
nothing: every sum below is made HERE, by the test, and compared with the figure the same page prints. The constants
were typed from a second reading of the real PDFs with pdftotext (all 484 extracted cells were also found on the same
page by pdftotext), not from the library.
"""
import json
import re
import socket
import warnings
from collections import Counter
from pathlib import Path

import pytest

import pypemex as pm
from pdf_builder import build_pdf
from pypemex.extract.pemex_statement_tables import extract_debt_by_instrument, extract_statement_tables
from pypemex.extract.pemex_statements import StatementFormatError
from pypemex.extract.pemex_annexes import extract_annexes
from pypemex.normalize.pemex_annexes import normalize_annexes
from pypemex.normalize.pemex_statements import normalize_cells
from pypemex.schema import validate_frame
from pypemex.sources.pemex_annexes import SOURCE_DIR
from pypemex.sources.pemex_statements import StatementLink, statement_path
from xls_builder import build_xls

FIXTURES = Path(__file__).parent / "fixtures"

# Printed totals of each year, thousands of pesos (typed from pdftotext).
PRINCIPAL = {2018: 2045835422, 2019: 1947986835, 2020: 2215049262, 2021: 2211928624,
             2022: 2052100699, 2023: 1756904387, 2024: 1940045760, 2025: 1501486616}   # "Total del principal en moneda nacional"
ACCRUED = {2018: 33432631, 2019: 33146807, 2020: 42656852, 2021: 37338471,
           2022: 39363297, 2023: 37565970, 2024: 38726495, 2025: 29811474}             # "Intereses devengados"
CONTRACTORS = {2018: 3018063, 2019: 2040446, 2020: 1021203, 2021: 428799}              # 2022 prints a dash; none afterwards
TOTAL = {2018: 2082286116, 2019: 1983174088, 2020: 2258727317, 2021: 2249695894,
         2022: 2091463996, 2023: 1794470357, 2024: 1978772255, 2025: 1531298090}       # "Total principal e intereses de la deuda"
# By currency: (amount in pesos, amount in that currency); thousands
BY_CURRENCY = {
    2025: {"usd": (1261429484, 70209303), "eur": (51922592, 2461090), "jpy": (9165982, 79982394),
           "mxn": (135830336, None), "udi": (43138222, None)},   # no "Otras monedas" in 2025
    2024: {"usd": (1510380872, 74519366), "eur": (136091806, 6484638), "jpy": (10306353, 79956191),
           "mxn": (230261924, None), "udi": (41592362, None), "other_currencies": (11412443, None)},
    2023: {"usd": (1250184642, 73879248), "eur": (144474240, 7727424), "jpy": (9590744, 79922867),
           "mxn": (303103115, None), "udi": (39871129, None), "other_currencies": (9680517, None)},
}
# The years each PDF yields (its own and the one before it). The 2023 PDF's own table is garbled (SIN EVIDENCIA); the
# 2024 PDF prints 2023 again, readable.
YEARS = {2018: {2018}, 2019: {2019, 2018}, 2020: {2020, 2019}, 2021: {2021, 2020}, 2022: {2022, 2021},
         2023: {2022}, 2024: {2024, 2023}, 2025: {2025, 2024}}
PAGES = {2018: {2018: 102}, 2019: {2019: 88, 2018: 89}, 2020: {2020: 94, 2019: 95}, 2021: {2021: 90, 2020: 91},
         2022: {2022: 83, 2021: 84}, 2023: {2022: 82}, 2024: {2024: 82, 2023: 83}, 2025: {2025: 80, 2024: 81}}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture(scope="module")
def recorded():
    return json.loads((FIXTURES / "statements_debt_tables.json").read_text(encoding="utf-8"))


def pages_of(recorded, year):
    record = recorded[str(year)]
    pages = [""] * record["document_pages"]
    for number, text in record["pages"].items():
        pages[int(number) - 1] = text
    return pages


def read(recorded, year, pages=None):
    """The cells of one PDF, with the warnings it raised."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        cells = extract_debt_by_instrument(pages if pages is not None else pages_of(recorded, year), f"{year}.pdf")
    return cells, [str(w.message) for w in caught]


def table(cells, year):
    """{concept: value} of one fiscal year of one PDF."""
    return {c.concept: c.value for c in cells if c.year == year}


def instrument_sum(values, suffix, group=None):
    return sum(v for k, v in values.items() if k.startswith("debt_by_instrument|") and k.endswith(f"|{suffix}")
               and (group is None or k.split("|")[1] == group))


# ---- the printed totals: the TEST adds, the library only hands over the cells ------------------------------------------

@pytest.mark.parametrize("pdf_year", sorted(YEARS))
def test_the_instruments_add_up_to_the_printed_totals_of_every_year(recorded, pdf_year):
    cells, _ = read(recorded, pdf_year)
    assert {c.year for c in cells} == YEARS[pdf_year]
    for year in YEARS[pdf_year]:
        values = table(cells, year)
        # every instrument row (amounts in pesos) adds up to the printed "Total del principal en moneda nacional" ...
        assert instrument_sum(values, "mxn") == values["debt_totals|principal"] == PRINCIPAL[year], year
        # ... principal + accrued interest (+ contractor notes until 2021) is the printed "Total principal e intereses"
        extra = values.get("debt_totals|contractor_notes", 0)
        assert values["debt_totals|accrued_interest"] == ACCRUED[year]
        assert extra == CONTRACTORS.get(year, 0)
        assert values["debt_totals|principal"] + values["debt_totals|accrued_interest"] + extra == values[
            "debt_totals|principal_and_interest"] == TOTAL[year], year
        # the printed subtotals of the dollar, euro and peso groups equal their rows, in pesos and in the currency
        for group in ("usd", "eur", "mxn"):
            if f"debt_by_currency|{group}|total|mxn" in values:
                assert values[f"debt_by_currency|{group}|total|mxn"] == instrument_sum(values, "mxn", group), (year, group)
                if group != "mxn":
                    # one printed total does not equal its rows: the 2019 PDF prints the euro direct credit as 546,544
                    # (the 2020 PDF prints 546,554 for the same year) and a euro total of 14,444,111; rows add 14,444,101
                    gap = values[f"debt_by_currency|{group}|total|foreign"] - instrument_sum(values, "foreign", group)
                    assert gap == (10 if (pdf_year, year, group) == (2019, 2019, "eur") else 0), (pdf_year, year, group)


def test_the_total_debt_is_the_published_figure_in_every_year(recorded):
    """1,531.3 (2025), 1,794.5 (2023) and the rest: the annex 'Deuda financiera total', in thousands of millions."""
    published = {2025: 1531.3, 2024: 1978.8, 2023: 1794.5, 2022: 2091.5, 2021: 2249.7, 2020: 2258.7, 2019: 1983.2, 2018: 2082.3}
    got = {}
    for pdf_year in YEARS:
        for c in read(recorded, pdf_year)[0]:
            if c.concept == "debt_totals|principal_and_interest":
                got.setdefault(c.year, set()).add(c.value)
    assert {y: {round(v / 1e6, 1) for v in vs} for y, vs in got.items()} == {y: {p} for y, p in published.items()}
    assert all(len(vs) == 1 for vs in got.values())   # a year printed in two PDFs is the same figure


def _annex_totals(tmp_path):
    sample = json.loads((FIXTURES / "annexes_sample.json").read_text(encoding="utf-8"))
    path = tmp_path / "Anexos 4T25D.xls"
    path.write_bytes(build_xls([(sheet, rows) for sheet, rows in sample["Anexos 4T25D.xls"]]))
    frame = normalize_annexes(extract_annexes([path])[0], "all")
    rows = frame[(frame["concept"] == "total_financial_debt") & (frame["period_type"] == "instant")
                 & (frame["currency"] == "MXN")]
    return {int(p): v for p, v in zip(rows["period"], rows["value"])}


def test_the_pdf_total_equals_the_annex_line_in_millions(tmp_path):
    annex = _annex_totals(tmp_path)   # the annex fixture holds 2024 and 2025 (millions of pesos)
    assert set(annex) == {2024, 2025}
    for year in annex:
        assert TOTAL[year] / 1000 == pytest.approx(annex[year], abs=0.001)


# ---- by currency (I81) -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("year", [2025, 2024, 2023])
def test_the_amounts_by_currency_are_the_printed_ones(recorded, year):
    cells, _ = read(recorded, {2025: 2025, 2024: 2024, 2023: 2024}[year])
    values = table(cells, year)
    for group, (pesos, own) in BY_CURRENCY[year].items():
        assert instrument_sum(values, "mxn", group) == pesos, (year, group)
        if own is not None:
            assert instrument_sum(values, "foreign", group) == own, (year, group)
    assert {k.split("|")[1] for k in values if k.startswith("debt_by_instrument")} == set(BY_CURRENCY[year])
    assert not [k for k in values if k.endswith("|foreign") and k.split("|")[1] not in ("usd", "eur", "jpy")]


def test_the_foreign_currency_cells_carry_their_currency_and_nothing_is_converted(recorded):
    cells, _ = read(recorded, 2025)
    for c in cells:
        group = c.concept.split("|")[1] if c.concept.startswith("debt_by") else None
        if c.concept.endswith("|foreign"):
            assert c.currency == {"usd": "USD", "eur": "EUR", "jpy": "JPY"}[group]
        else:
            assert c.currency == "MXN"
        assert c.unit == "thousands" and c.period_type == "instant"
    # the dollar bonds of 2025, as printed: 915,387,717 thousand pesos and 50,949,129 thousand dollars
    got = {c.concept: c for c in cells if c.year == 2025}
    assert got["debt_by_instrument|usd|bonds|mxn"].value == 915387717
    assert got["debt_by_instrument|usd|bonds|foreign"].value == 50949129
    assert got["debt_by_instrument|usd|bonds|foreign"].original_label == "Emisión de bonos"
    # the exchange rate printed in the notes (17.9667) explains the two cells to within 0.001 of a peso per dollar
    assert 915387717 / 50949129 == pytest.approx(17.9667, abs=0.001)


# ---- location by content, comparative years, formats that changed ----------------------------------------------------------

@pytest.mark.parametrize("pdf_year", sorted(YEARS))
def test_each_table_is_found_by_content_at_its_real_page(recorded, pdf_year):
    cells, _ = read(recorded, pdf_year)
    assert {c.year: c.page for c in cells} == PAGES[pdf_year]


def test_a_year_printed_in_two_pdfs_gives_the_same_figures_in_each(recorded):
    by_year = {}
    for pdf_year in YEARS:
        cells, _ = read(recorded, pdf_year)
        for year in {c.year for c in cells}:
            by_year.setdefault(year, []).append((pdf_year, sorted((c.value, c.currency) for c in cells if c.year == year)))
    assert {y: [p for p, _ in v] for y, v in by_year.items()} == {
        2018: [2018, 2019], 2019: [2019, 2020], 2020: [2020, 2021], 2021: [2021, 2022], 2022: [2022, 2023],
        2023: [2024], 2024: [2024, 2025], 2025: [2025]}
    for year, versions in by_year.items():
        if year == 2019:   # the one figure the two PDFs print differently (see the euro direct credit)
            (_, in_2019), (_, in_2020) = versions
            assert sorted(set(in_2019) - set(in_2020)) == [(546544, "EUR")]
            assert sorted(set(in_2020) - set(in_2019)) == [(546554, "EUR")] and len(in_2019) == len(in_2020)
        else:
            assert all(figures == versions[0][1] for _, figures in versions), year   # every figure of the page, as a multiset


def test_labels_that_changed_between_pdfs_are_not_merged(recorded):
    """2018: the 2018 PDF calls the row 'Financiamiento por venta y posterior arrendamiento', the 2019 PDF calls it 'Financiamiento de proyecto'."""
    old = table(read(recorded, 2018)[0], 2018)
    new = table(read(recorded, 2019)[0], 2018)
    assert old["debt_by_instrument|usd|sale_leaseback_financing|mxn"] == new["debt_by_instrument|usd|project_financing_singular|mxn"] == 30903650
    assert "debt_by_instrument|usd|project_financing_singular|mxn" not in old
    assert "debt_by_instrument|usd|sale_leaseback_financing|mxn" not in new


def test_the_2023_table_of_the_2023_pdf_is_sin_evidencia_and_the_2024_pdf_has_it(recorded):
    cells, caught = read(recorded, 2023)
    assert {c.year for c in cells} == {2022}
    assert len(caught) == 1 and "page 81" in caught[0] and "SIN EVIDENCIA" in caught[0]   # the garbled monetization row
    assert table(read(recorded, 2024)[0], 2023)["debt_totals|principal_and_interest"] == TOTAL[2023]


def test_the_2017_table_of_the_2018_pdf_is_not_read(recorded):
    assert "103" in recorded["2018"]["pages"]   # the page is there ...
    assert {c.year for c in read(recorded, 2018)[0]} == {2018}   # ... and ignored: years before 2018 are not read


def test_a_dash_is_not_an_amount_and_a_group_that_is_not_printed_is_not_invented(recorded):
    values = table(read(recorded, 2022)[0], 2022)   # 2022 prints 'Documentos por pagar a contratistas (3) —'
    assert "debt_totals|contractor_notes" not in values
    assert not [k for k in table(read(recorded, 2025)[0], 2025) if "other_currencies" in k]


def _replace_in(pages, old, new):
    pattern = re.compile(r"\s+".join(re.escape(part) for part in old.split(" ")))
    changed = [pattern.sub(new, p) for p in pages]
    assert changed != pages, old
    return changed


def test_a_changed_format_is_sin_evidencia_for_that_year_and_never_forced(recorded):
    pages = pages_of(recorded, 2025)
    own = pages[79]   # page 80 holds 2025; page 81 holds 2024
    broken = {
        "an instrument label that is not a printed one": "Emisión de bonos",
        "an amount the layout splits in two": "915,387,717",
        "the unit line is gone": "(Cifras expresadas en miles de pesos)",
        "a total label changed": "Total principal e intereses de la deuda",
        "the accrued interest wording changed": "Intereses devengados",
    }
    replacements = {
        "an instrument label that is not a printed one": "Emisión de papel",
        "an amount the layout splits in two": "915,387, 717",
        "the unit line is gone": "",
        "a total label changed": "Total de la deuda",
        "the accrued interest wording changed": "Intereses causados",
    }
    for reason, old in broken.items():
        changed = list(pages)
        changed[79] = re.sub(re.escape(old), replacements[reason], own, count=1)
        assert changed[79] != own, reason
        cells, caught = read(recorded, 2025, changed)
        assert {c.year for c in cells} == {2024}, reason         # 2025 skipped, 2024 still read
        assert len(caught) == 1 and "SIN EVIDENCIA" in caught[0], reason


def test_when_no_year_can_be_read_the_function_raises(recorded):
    pages = _replace_in(pages_of(recorded, 2025), "En euros", "En francos")
    with pytest.raises(StatementFormatError):
        extract_debt_by_instrument(pages, "x.pdf")
    with pytest.raises(StatementFormatError, match="no debt table"):
        extract_debt_by_instrument([""] * 5, "x.pdf")
    # the same table printed on two pages with the same year: not certain which one is the table
    pages = pages_of(recorded, 2025)
    pages[80] = pages[79]
    with pytest.raises(StatementFormatError, match="twice"):
        extract_debt_by_instrument(pages, "x.pdf")


def test_one_broken_table_does_not_hide_the_others(tmp_path, recorded, monkeypatch):
    pages = _replace_in(pages_of(recorded, 2025), "En euros", "En francos")
    monkeypatch.setattr("pypemex.extract.pemex_statement_tables.read_pages", lambda path: pages)
    cells, errors = extract_statement_tables(tmp_path / "2025.pdf", ["debt_by_instrument", "debt_interest"])
    assert set(errors) == {"debt_by_instrument", "debt_interest"}   # the fixture has only the two debt pages
    assert cells == []


# ---- normalization and the public function -----------------------------------------------------------------------------

def test_one_row_per_printed_cell_in_the_long_format(recorded):
    cells, _ = read(recorded, 2025)
    frame = normalize_cells(cells, {"2025.pdf": "statements-2025-x"})
    validate_frame(frame)
    assert len(frame) == len(cells) and set(frame["period_type"]) == {"instant"} and not frame["derived"].any()
    assert set(frame["currency"]) == {"MXN", "USD", "EUR", "JPY"} and set(frame["unit"]) == {"thousands"}
    row = frame[(frame["concept"] == "debt_totals|principal_and_interest") & (frame["period"] == "2025")].iloc[0]
    assert row["value"] == 1531298090.0 and str(row["date"].date()) == "2025-12-31"
    assert row["original_label"] == "Total principal e intereses de la deuda"
    assert row["page_or_table"] == "page 80: nota de deuda, instrumentos, monedas y totales"
    usd = frame[(frame["concept"] == "debt_by_instrument|usd|bonds|foreign") & (frame["period"] == "2024")].iloc[0]
    assert usd["value"] == 60095301.0 and usd["currency"] == "USD" and usd["page_or_table"].startswith("page 81")


def _cache(tmp_path, recorded):
    page = ('<html><div class="tab-content"><div id="tab-2025-a" class="tab-pane active"><ul><li>'
            '<a href="/ri/finanzas/Resultados anuales/E.F. Consolidados 2025.pdf">'
            'Estados Financieros Consolidados Dictaminados</a></li></ul></div></div></html>')
    (tmp_path / SOURCE_DIR).mkdir(parents=True)
    (tmp_path / SOURCE_DIR / "resultados_page.html").write_text(page, encoding="utf-8")
    target = statement_path(tmp_path, StatementLink("", "E.F. Consolidados 2025.pdf", 2025))
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(build_pdf([text.split("\n") for text in pages_of(recorded, 2025) if text]))
    return tmp_path


def test_the_public_function_reads_the_real_layout_through_a_pdf(tmp_path, recorded):
    frame = pm.pemex_statement_tables(years=[2025], tables=["debt_by_instrument"], cache_dir=_cache(tmp_path, recorded))
    validate_frame(frame)
    assert set(frame["period"]) == {"2025", "2024"} and set(frame["document"]) == {"E.F. Consolidados 2025.pdf"}
    totals = frame[frame["concept"] == "debt_totals|principal_and_interest"].set_index("period")["value"]
    assert totals["2025"] == 1531298090.0 and totals["2024"] == 1978772255.0
    eur = frame[(frame["concept"] == "debt_by_instrument|eur|bonds|foreign") & (frame["period"] == "2025")]
    assert list(eur["value"]) == [2461090.0] and list(eur["currency"]) == ["EUR"]   # the euro sign survives the round trip


# ---- real download (only with PYPEMEX_RUN_NETWORK=1) ---------------------------------------------------------------------

@pytest.fixture
def real_network(monkeypatch):
    monkeypatch.undo()


@pytest.mark.network
def test_real_pdfs_give_the_printed_debt_and_the_annex_lines(real_network):
    """2018-2025 audited statements and annexes 4T19D-4T25D from pemex.com (cached in .cache\\, git-ignored)."""
    cache = Path(__file__).resolve().parents[1] / ".cache"
    frame = pm.pemex_statement_tables(years=list(range(2018, 2026)), tables=["debt_by_instrument"], cache_dir=cache)
    validate_frame(frame)
    totals = {}
    for r in frame[frame["concept"] == "debt_totals|principal_and_interest"].itertuples():
        totals.setdefault(int(r.period), set()).add(r.value)
    assert totals == {y: {float(v)} for y, v in TOTAL.items()}
    books = ["Anexos 4T25D.xls", "Anexos 4T24_D.xls", "Anexos 4T23_D.xlsx", "Anexos 4T22D.xls", "Anexos 4T21D.xls",
             "Anexos 4T20_D.xls", "Anexos 4T19D.xls"]
    annexes = pm.financials(sources=["pemex_annexes"], cache_dir=cache, annexes=books, version_policy="all")
    debt = annexes[(annexes["concept"] == "total_financial_debt") & (annexes["period_type"] == "instant")
                   & (annexes["currency"] == "MXN")]
    for year, printed in TOTAL.items():   # 7 of 8 years: the PDF total in thousands equals the annex line in millions
        values = list(debt[debt["period"] == str(year)]["value"])
        if year == 2018:   # the 4T19D annex prints 2018 as 2,082,286.428; the audited 2018 statements print 2,082,286,116
            assert values == [pytest.approx(2082286.428, abs=0.001)] and round(values[0] - printed / 1000, 3) == 0.312
            continue
        assert values and all(abs(v - printed / 1000) <= 0.001 for v in values), year
    assert Counter(frame["document"]).keys() >= {"E.F. Consolidados 2025.pdf"}
