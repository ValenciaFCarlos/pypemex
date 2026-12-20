"""Audited financial statements (PDF): the debt maturity horizon. No network except the marked test.

Fixtures: the text of the located page, recorded from the real PDFs (a few lines per year, see
tests/fixtures/statements_debt_horizon.json), and tiny PDFs built by pdf_builder.py. No real PDF is in the repo.
The constants below (V5 and V6 per year) were typed from a second reading of the PDFs with pdftotext, not from
the library, so they check it.
"""
import io
import json
import socket
import urllib.error
from pathlib import Path

import pandas as pd
import pdfplumber
import pytest

import pypemex as pm
from pdf_builder import build_pdf
from pypemex.extract.pemex_annexes import extract_annexes
from pypemex.extract.pemex_statements import (
    StatementFormatError,
    find_debt_maturity_horizon,
    parse_horizon_text,
)
from pypemex.normalize.pemex_annexes import normalize_annexes
from pypemex.normalize.pemex_statements import bucket_key, normalize_horizon
from pypemex.schema import ATTRIBUTION_PEMEX, validate_frame
from pypemex.sources.edgar import RateLimiter
from pypemex.sources.manifest import read_manifest, sha256_file
from pypemex.sources.pemex_annexes import SOURCE_DIR
from pypemex.sources.registry import AVAILABLE_KEYS
from pypemex.sources.pemex_statements import (
    StatementDownloadError,
    StatementLink,
    fetch_statement,
    parse_statement_links,
    statement_path,
)
from xls_builder import build_xls

FIXTURES = Path(__file__).parent / "fixtures"
PDF_TYPE = "application/pdf"

# Printed figures, thousands of pesos: (V1, V2, V3, V4, V5, V6, total). Typed from pdftotext.
PRINTED = {
    2019: (244924185, 123198628, 112871443, 125320439, 171955593, 1204903800, 1983174088),
    2020: (391097267, 117932866, 131155018, 181061085, 114228026, 1323253055, 2258727317),
    2021: (492283613, 153052257, 182065735, 101083584, 173687822, 1147522883, 2249695894),
    2022: (465947683, 250055685, 92786910, 165272035, 146108988, 971292695, 2091463996),
    2023: (477221594, 115915343, 177380059, 128553270, 85575793, 809824298, 1794470357),
    2024: (425218517, 320150123, 153134281, 113244101, 76325207, 890700026, 1978772255),
    2025: (345227971, 84555621, 158916761, 99401877, 141672702, 701523158, 1531298090),
}

# 2018 is read and checked only against the real PDF (no recorded page in the fixtures).
PRINTED_2018 = (191795709, 189948833, 184328985, 171607627, 168577397, 1176027565, 2082286116)

PAGE = """
<html><div class="tab-content">
<div id="tab-2025-a" class="tab-pane active"><p>Reportes de 2025</p><ul>
<li><a href="/ri/finanzas/Resultados anuales/Reporte_4T25D.pdf">Reporte de Resultados Dictaminados</a></li>
<li><a href="/ri/finanzas/Resultados anuales/Anexos 4T25D.pdf">Tablas Anexas (PDF)</a></li>
<li><a href="/ri/finanzas/Resultados anuales/E.F. Consolidados 2025.pdf" target="_blank">Estados Financieros Consolidados Dictaminados</a></li></ul></div>
<div id="tab-2024-a" class="tab-pane "><ul>
<li><a href="/ri/finanzas/Resultados anuales/efd_2024.pdf">Estados Financieros Consolidados Dictaminados</a></li>
<li><a href="/ri/finanzas/Resultados anuales/Anexos 4T24_D.xls">Tablas Anexas (XLS)</a></li></ul></div>
<div id="tab-2013-a" class="tab-pane "><ul>
<li><a href="/ri/finanzas/Resultados anuales/131231_EstFin_e.pdf">Estados Financieros Consolidados Dictaminados 2013</a></li></ul></div>
</div></html>
"""
URL_2025 = "https://www.pemex.com/ri/finanzas/Resultados%20anuales/E.F.%20Consolidados%202025.pdf"
URL_2024 = "https://www.pemex.com/ri/finanzas/Resultados%20anuales/efd_2024.pdf"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture
def no_wait():
    return RateLimiter(clock=lambda: 0.0, sleep=lambda s: None)


@pytest.fixture(scope="module")
def recorded():
    return json.loads((FIXTURES / "statements_debt_horizon.json").read_text(encoding="utf-8"))


def pdf_with_table(recorded, year, before=2, after=2):
    """A small PDF with the recorded table page in the middle of filler pages."""
    filler = [["Notas a los estados financieros consolidados", "Nada que ver con la deuda"]]
    return build_pdf(filler * before + [recorded[str(year)]["text"].split("\n")] + filler * after)


class FakeResponse:
    def __init__(self, body=b"", headers=None):
        self._body, self.headers = body, headers or {}

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeSite:
    def __init__(self, files, content_type=PDF_TYPE):
        self.files, self.content_type, self.requests = files, content_type, []

    def __call__(self, request, timeout=None):
        self.requests.append((request.get_method(), request.full_url, request.get_header("User-agent")))
        body = self.files.get(request.full_url)
        if body is None:
            raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, None)
        headers = {"Content-Type": self.content_type, "Content-Length": str(len(body)),
                   "Last-Modified": "Mon, 27 Apr 2026 12:00:00 GMT"}
        return FakeResponse(b"" if request.get_method() == "HEAD" else body, headers)


# ---- source: links are read from the page ---------------------------------------------------------

def test_only_the_audited_statements_are_listed_with_the_year_of_their_tab():
    links = parse_statement_links(PAGE)
    assert [(link.year, link.filename) for link in links] == [
        (2025, "E.F. Consolidados 2025.pdf"), (2024, "efd_2024.pdf"), (2013, "131231_EstFin_e.pdf")]
    assert links[0].url == URL_2025  # absolute and percent-encoded; the file names follow no pattern


def test_a_pdf_with_other_link_text_or_no_year_tab_is_not_listed():
    page = ('<a href="/x/Reporte_4T25D.pdf">Reporte de Resultados Dictaminados</a>'
            '<a href="/x/orphan.pdf">Estados Financieros Consolidados Dictaminados</a>')
    assert parse_statement_links(page) == []


# ---- source: download -------------------------------------------------------------------------------

def test_download_does_head_then_get_registers_sha256_and_uses_the_cache(tmp_path, no_wait, recorded):
    body = pdf_with_table(recorded, 2025)
    site = FakeSite({URL_2025: body})
    link = StatementLink(URL_2025, "E.F. Consolidados 2025.pdf", 2025)
    path = fetch_statement(link, tmp_path, opener=site, limiter=no_wait)
    assert path == statement_path(tmp_path, link) and path.read_bytes() == body
    assert [m for m, _, _ in site.requests] == ["HEAD", "GET"]
    assert {agent for _, _, agent in site.requests} == {f"pypemex/{pm.__version__}"}
    (entry,) = read_manifest(tmp_path / "manifest.jsonl")
    assert entry.url == URL_2025 and entry.sha256 == sha256_file(path) and len(entry.sha256) == 64
    assert entry.version == "statements-2025-2026-04-27"
    fetch_statement(link, tmp_path, opener=site, limiter=no_wait)
    assert len(site.requests) == 2  # cached: nothing downloaded twice


def test_download_refuses_a_wrong_type_a_missing_signature_and_a_size_mismatch(tmp_path, no_wait):
    link = StatementLink(URL_2025, "E.F. Consolidados 2025.pdf", 2025)
    with pytest.raises(StatementDownloadError, match="Content-Type"):
        fetch_statement(link, tmp_path, opener=FakeSite({URL_2025: b"%PDF-1"}, "text/html"), limiter=no_wait)
    with pytest.raises(StatementDownloadError, match="not a PDF"):
        fetch_statement(link, tmp_path, opener=FakeSite({URL_2025: b"<html>"}), limiter=no_wait)
    assert not statement_path(tmp_path, link).exists()

    class Short(FakeSite):
        def __call__(self, request, timeout=None):
            response = super().__call__(request, timeout)
            if request.get_method() == "GET":
                response._body = response._body[:-1]
            return response

    with pytest.raises(StatementDownloadError, match="HEAD said"):
        fetch_statement(link, tmp_path, opener=Short({URL_2025: b"%PDF-1.4 body"}), limiter=no_wait)


def test_http_errors_become_a_clear_error(tmp_path, no_wait):
    link = StatementLink(URL_2025, "E.F. Consolidados 2025.pdf", 2025)
    with pytest.raises(StatementDownloadError, match="HTTP 404"):
        fetch_statement(link, tmp_path, opener=FakeSite({}), limiter=no_wait)


# ---- extraction: the table is read, as printed --------------------------------------------------------

@pytest.mark.parametrize("year", sorted(PRINTED))
def test_the_recorded_pages_give_the_printed_figures(recorded, year):
    table = parse_horizon_text(recorded[str(year)]["text"], "x.pdf", recorded[str(year)]["page"])
    assert table.values == PRINTED[year]
    assert table.fiscal_year == year and (table.unit, table.currency) == ("thousands", "MXN")
    assert table.headers == tuple(str(year + k) for k in range(1, 6)) + (f"{year + 6} en adelante", "Total")
    # V5 and V6 are the fifth and sixth printed columns (what the annexes merge into one bucket)
    assert table.values[4:6] == PRINTED[year][4:6]
    assert sum(table.values[:6]) == table.values[6]  # the six buckets add to the printed total


def test_the_table_is_found_by_its_content_whatever_the_page(tmp_path, recorded):
    for before, after in ((0, 4), (3, 1), (6, 0)):
        path = tmp_path / f"statements_{before}.pdf"
        path.write_bytes(pdf_with_table(recorded, 2025, before, after))
        table = find_debt_maturity_horizon(path)
        assert table.values == PRINTED[2025] and table.page == before + 1
        assert table.document == path.name


def test_built_pdfs_round_trip_the_recorded_text(recorded):
    with pdfplumber.open(io.BytesIO(pdf_with_table(recorded, 2019, 1, 0))) as pdf:
        table = parse_horizon_text(pdf.pages[1].extract_text())
    assert table.values == PRINTED[2019]  # headers split over two lines, row label over six


def test_a_pdf_without_the_table_or_with_it_twice_is_sin_evidencia(tmp_path, recorded):
    nothing = tmp_path / "nothing.pdf"
    nothing.write_bytes(build_pdf([["Estado de situacion financiera"], ["Notas"]]))
    with pytest.raises(StatementFormatError, match="no page holds"):
        find_debt_maturity_horizon(nothing)
    twice = tmp_path / "twice.pdf"
    page = recorded["2025"]["text"].split("\n")
    twice.write_bytes(build_pdf([page, ["otra"], page]))
    with pytest.raises(StatementFormatError, match="more than one page"):
        find_debt_maturity_horizon(twice)


def test_a_changed_format_is_reported_and_never_forced(recorded):
    text = recorded["2025"]["text"]
    broken = {
        "the buckets do not add to the printed total": text.replace("84,555,621", "84,555,622"),
        "a column is missing": text.replace("2031 en\n2026 2027 2028 2029 2030 adelante Total",
                                            "2026 2027 2028 2029 adelante Total"),
        "the last column is not 'en adelante'": text.replace("adelante Total", "Total").replace("2031 en", "2031"),
        "the years are not consecutive": text.replace("2029 2030", "2029 2032"),
        "an amount is missing": text.replace(" 99,401,877", ""),
        "the unit is not on the page": text.replace("(Cifras expresadas en miles de pesos)", ""),
        "the row label changed": text.replace("deuda (en moneda\nnacional)", "deuda (en pesos)"),
    }
    for reason, changed in broken.items():
        assert changed != text, reason
        with pytest.raises(StatementFormatError):
            parse_horizon_text(changed)


def test_the_unit_line_must_be_thousands_of_pesos(recorded):
    other = recorded["2025"]["text"].replace("miles de pesos", "millones de pesos")
    with pytest.raises(StatementFormatError, match="unit"):
        parse_horizon_text(other)


# ---- normalization ----------------------------------------------------------------------------------------

def test_one_row_per_published_cell_in_the_long_format(recorded):
    tables = [parse_horizon_text(recorded[str(y)]["text"], f"{y}.pdf", recorded[str(y)]["page"]) for y in (2024, 2025)]
    frame = normalize_horizon(tables, {"2025.pdf": "statements-2025-2026-04-27"})
    validate_frame(frame)
    assert len(frame) == 14 and set(frame["source"]) == {"pemex_statements"}
    assert set(frame["attribution"]) == {ATTRIBUTION_PEMEX} and not frame["derived"].any()
    assert set(frame["unit"]) == {"thousands"} and set(frame["currency"]) == {"MXN"}
    assert set(frame["period_type"]) == {"instant"}
    rows = frame[frame["period"] == "2025"].set_index("concept")
    assert list(rows.index) == [f"debt_maturity_horizon|{k}" for k in
                                ("2026", "2027", "2028", "2029", "2030", "2031_onward", "total")]
    assert rows.loc["debt_maturity_horizon|2031_onward", "value"] == 701523158.0
    assert rows.loc["debt_maturity_horizon|2031_onward", "original_label"].endswith("| 2031 en adelante")
    assert rows.loc["debt_maturity_horizon|2031_onward", "page_or_table"].startswith("page 82:")
    assert set(rows["version"]) == {"statements-2025-2026-04-27"}
    assert set(rows["date"]) == {pd.Timestamp("2025-12-31")}
    assert [bucket_key(h) for h in ("2026", "2031 en adelante", "Total")] == ["2026", "2031_onward", "total"]


# ---- V2 to V4 against the annexes, V5 and V6 against the printed figure ----------------------------------

def _annex_frame(tmp_path):
    sample = json.loads((FIXTURES / "annexes_sample.json").read_text(encoding="utf-8"))
    paths = []
    for name in ("Anexos 4T25D.xls", "Anexos 4T24_D.xls"):
        path = tmp_path / name
        path.write_bytes(build_xls([(sheet, rows) for sheet, rows in sample[name]]))
        paths.append(path)
    return normalize_annexes(extract_annexes(paths)[0], "all")


def annex_bucket(frame, book, year, label):
    """One annex bucket, pesos + other currencies, in millions (the sum is made by the test)."""
    parts = []
    for block in ("pesos", "other_currencies"):
        rows = frame[(frame["concept"] == f"debt_maturity|{block}|{label}") & (frame["period"] == str(year))
                     & (frame["document"] == book) & (frame["currency"] == "MXN")]
        assert len(rows) == 1, (book, block, label)
        parts.append(rows["value"].iloc[0])
    return sum(parts)


def test_v2_to_v4_equal_the_annex_buckets_and_v5_plus_v6_equals_the_annex_last_bucket(tmp_path, recorded):
    annexes = _annex_frame(tmp_path)
    books = {2025: "Anexos 4T25D.xls", 2024: "Anexos 4T24_D.xls"}
    for year, book in books.items():
        table = parse_horizon_text(recorded[str(year)]["text"])
        thousands = dict(zip(table.headers, table.values))
        for k in range(1, 5):  # V1 .. V4: one annex bucket per calendar year
            label = f"{year + k}-01_{year + k}-12"
            assert annex_bucket(annexes, book, year, label) == pytest.approx(
                thousands[str(year + k)] / 1000, abs=0.002), (year, k)
        # the annex prints one last bucket "<year + 5>-01_onward" = V5 + V6 of the statements
        merged = annex_bucket(annexes, book, year, f"{year + 5}-01_onward")
        assert merged == pytest.approx((table.values[4] + table.values[5]) / 1000, abs=0.003), year
        assert table.values[4] / 1000 != pytest.approx(merged, abs=1)  # the annex cannot give V5 alone


# ---- public function ---------------------------------------------------------------------------------------

def _cache(tmp_path, recorded):
    (tmp_path / SOURCE_DIR).mkdir(parents=True)
    (tmp_path / SOURCE_DIR / "resultados_page.html").write_text(PAGE, encoding="utf-8")
    for year, filename in ((2025, "E.F. Consolidados 2025.pdf"), (2024, "efd_2024.pdf")):
        link = StatementLink("", filename, year)
        target = statement_path(tmp_path, link)
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(pdf_with_table(recorded, year, 2, 1))
    return tmp_path


def test_the_public_function_returns_the_long_format(tmp_path, recorded):
    frame = pm.pemex_debt_maturity_horizon(years=[2025, 2024], cache_dir=_cache(tmp_path, recorded))
    validate_frame(frame)
    by = {(r.period, r.concept): r.value for r in frame.itertuples()}
    # V5 and V6 as printed, one value each per year
    assert by[("2025", "debt_maturity_horizon|2030")] == 141672702.0
    assert by[("2025", "debt_maturity_horizon|2031_onward")] == 701523158.0
    assert by[("2024", "debt_maturity_horizon|2029")] == 76325207.0
    assert by[("2024", "debt_maturity_horizon|2030_onward")] == 890700026.0
    assert set(frame["document"]) == {"E.F. Consolidados 2025.pdf", "efd_2024.pdf"}


def test_a_year_that_is_not_listed_is_an_error_and_an_unreadable_one_is_skipped(tmp_path, recorded):
    cache = _cache(tmp_path, recorded)
    with pytest.raises(ValueError, match="2030"):
        pm.pemex_debt_maturity_horizon(years=[2030], cache_dir=cache)
    link = StatementLink("", "efd_2024.pdf", 2024)
    statement_path(cache, link).write_bytes(build_pdf([["otra cosa"]]))
    with pytest.warns(UserWarning, match="2024"):
        frame = pm.pemex_debt_maturity_horizon(years=[2025, 2024], cache_dir=cache)
    assert set(frame["period"]) == {"2025"}  # SIN EVIDENCIA for 2024: no row, no guess


def test_the_source_is_a_pilot_and_does_not_enter_financials_by_default():
    status = dict(zip(pm.sources()["key"], pm.sources()["status"]))
    assert status["pemex_statements"] == "pilot"
    with pytest.raises(ValueError, match="pilot"):
        pm.financials(sources=["pemex_statements"])
    assert "pemex_statements" not in AVAILABLE_KEYS


# ---- real download (only with PYPEMEX_RUN_NETWORK=1) -------------------------------------------------------

@pytest.fixture
def real_network(monkeypatch):
    monkeypatch.undo()


@pytest.mark.network
def test_real_pdfs_v5_and_v6_equal_the_printed_figures_and_v2_to_v4_the_annexes(real_network):
    """2018-2025 audited statements read from pemex.com into .cache\\ (git-ignored); annexes of 2022-2025."""
    cache = Path(__file__).resolve().parents[1] / ".cache"
    frame = pm.pemex_debt_maturity_horizon(years=list(range(2018, 2026)), cache_dir=cache)
    by = {(r.period, r.concept): r.value for r in frame.itertuples()}
    for year in range(2018, 2026):
        printed = PRINTED_2018 if year == 2018 else PRINTED[year]
        keys = [str(year + k) for k in range(1, 6)] + [f"{year + 6}_onward", "total"]
        got = tuple(by[(str(year), f"debt_maturity_horizon|{k}")] for k in keys)
        assert got == tuple(float(v) for v in printed), year
    manifest = read_manifest(cache / "manifest.jsonl")
    assert all(len(e.sha256) == 64 for e in manifest)
    # V2 to V4 against the real annexes (the annex prints one bucket per calendar year, pesos + other currencies)
    names = {2025: "Anexos 4T25D.xls", 2024: "Anexos 4T24_D.xls", 2023: "Anexos 4T23_D.xlsx", 2022: "Anexos 4T22D.xls"}
    annexes = pm.financials(sources=["pemex_annexes"], cache_dir=cache, annexes=list(names.values()),
                            version_policy="all")
    for year, book in names.items():
        for k in (2, 3, 4):
            label = f"{year + k}-01_{year + k}-12"
            assert annex_bucket(annexes, book, year, label) == pytest.approx(PRINTED[year][k - 1] / 1000, abs=0.002), (
                year, k)
