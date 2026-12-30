"""Pemex annexes adapter. No network: workbooks are generated from small JSON specs
whose labels and numbers were copied from the real annexes (see xls_builder.py)."""
import hashlib
import json
import re
import socket
import sys
import urllib.error
from pathlib import Path

import pandas as pd
import pytest

import pypemex as pm
from pypemex.catalog import ANNEX_CONCEPTS, get_annex_concept, load_annex_catalog
from pypemex.extract.pemex_annexes import (
    ANNEX_RAW_COLUMNS,
    extract_annexes,
    find_tables,
    normalize_text,
    read_workbook,
)
from pypemex.normalize.pemex_annexes import (
    classify_span,
    document_rank,
    normalize_annexes,
    parse_span,
)
from pypemex.schema import ATTRIBUTION_PEMEX, validate_frame
from pypemex.sources.edgar import RateLimiter
from pypemex.sources.manifest import read_manifest, sha256_file
from pypemex.sources.pemex_annexes import (
    AnnexDownloadError,
    fetch_annex,
    fetch_page,
    list_annexes,
    parse_annex_links,
    user_agent,
)
from xls_builder import build_xls

FIXTURES = Path(__file__).parent / "fixtures"
BOOK_4T25 = "Anexos 4T25D.xls"
BOOK_3T26 = "Anexos 3T26.xls"
BOOK_4T24 = "Anexos 4T24_D.xls"  # fixture holds only its cash-flow sheet
XLS_TYPE = "application/vnd.ms-excel"

PAGE = """
<html><script>
var RESULTS_ARRAY = new Array();
RESULTS_ARRAY.push({type:'anexo_pdf', year:2026, quarter:3,url:'/ri/finanzas/Reporte de Resultados no Dictaminados/Anexos 3T26.pdf' });
RESULTS_ARRAY.push({type:'anexo_xls', year:2026, quarter:3,url:'/ri/finanzas/Reporte de Resultados no Dictaminados/Anexos 3T26.xls' });
RESULTS_ARRAY.push({type:'anexo_xls', year:2025, quarter:3,url:'/ri/finanzas/Reporte de Resultados no Dictaminados/Anexos_3T25.xls' });
</script>
<ul><li><a href="/ri/finanzas/Resultados anuales/Anexos 4T25D.xls" target="_blank">Tablas Anexas (XLS)</a></li>
<li><a href="/ri/finanzas/Resultados anuales/Anexos 4T23_D.xlsx">Tablas Anexas (XLS)</a></li>
<li><a href="/ri/finanzas/Resultados anuales/Anexos 4T22D.xls">Tablas Anexas (XLS)</a></li>
<li><a href="/ri/finanzas/Resultados anuales/161231_tablas_e.xls">Tablas Anexas (XLS)</a></li>
<li><a href="/ri/finanzas/Resultados anuales/Reporte_4T25D.pdf">Reporte</a></li></ul></html>
"""


# ---- helpers -----------------------------------------------------------------

def _sample():
    return json.loads((FIXTURES / "annexes_sample.json").read_text(encoding="utf-8"))


def book_bytes(name, renumber=False):
    """A workbook from the JSON spec. ``renumber`` shifts every sheet number and renames sheets."""
    sheets = [(sheet, rows) for sheet, rows in _sample()[name]]
    if renumber:
        extra = ("Portada", [["PEMEX"], ["Nota", "esta hoja no existía antes"]])
        sheets = [extra] + [(f"T{i}", rows) for i, (_, rows) in enumerate(reversed(sheets), 90)]
    return build_xls(sheets)


@pytest.fixture
def books(tmp_path):
    folder = tmp_path / "books"
    folder.mkdir()
    for name in (BOOK_4T25, BOOK_3T26):
        (folder / name).write_bytes(book_bytes(name))
    return folder


@pytest.fixture
def cells(books):
    return extract_annexes([books / BOOK_4T25, books / BOOK_3T26])[0]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """A test that reaches for the network fails instead of downloading."""
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


class FakeResponse:
    def __init__(self, body=b"", headers=None):
        self._body = body
        self.headers = headers or {}

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeSite:
    """Stands in for urlopen: serves the page and the annex files, records every request."""

    def __init__(self, files, content_type=XLS_TYPE):
        self.files = files  # url -> bytes
        self.content_type = content_type
        self.requests = []

    def __call__(self, request, timeout=None):
        self.requests.append((request.get_method(), request.full_url, request.get_header("User-agent")))
        body = self.files.get(request.full_url)
        if body is None:
            raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, None)
        headers = {"Content-Type": self.content_type, "Content-Length": str(len(body)),
                   "Last-Modified": "Mon, 27 Apr 2026 12:00:00 GMT"}
        return FakeResponse(b"" if request.get_method() == "HEAD" else body, headers)


@pytest.fixture
def no_wait():
    return RateLimiter(clock=lambda: 0.0, sleep=lambda s: None)


URL_4T25 = "https://www.pemex.com/ri/finanzas/Resultados%20anuales/Anexos%204T25D.xls"


def value(frame, concept, period, period_type, currency="MXN", document=None):
    rows = frame[(frame["concept"] == concept) & (frame["period"] == period)
                 & (frame["period_type"] == period_type) & (frame["currency"] == currency)]
    if document:
        rows = rows[rows["document"] == document]
    return list(rows["value"])


def billions(x):
    """Control figures are in thousands of millions of pesos, rounded to 0.1."""
    return round(x / 1000, 1)


# ---- links are read from the page ---------------------------------------------

def test_links_are_read_from_the_page_not_built_from_a_pattern():
    links = {link.filename: link for link in parse_annex_links(PAGE)}
    assert set(links) == {
        "Anexos 3T26.xls", "Anexos_3T25.xls", "Anexos 4T25D.xls", "Anexos 4T23_D.xlsx",
        "Anexos 4T22D.xls", "161231_tablas_e.xls",
    }  # PDFs are not annexes
    assert links["Anexos 4T25D.xls"].url == URL_4T25  # spaces percent-encoded
    assert links["Anexos 4T25D.xls"].kind == "annual" and links["Anexos 4T25D.xls"].year == 2025
    assert links["Anexos 3T26.xls"].kind == "quarterly"
    assert (links["Anexos 3T26.xls"].year, links["Anexos 3T26.xls"].quarter) == (2026, 3)
    assert links["Anexos 4T23_D.xlsx"].suffix == ".xlsx"
    assert links["161231_tablas_e.xls"].year == 2016  # older naming pattern


# ---- download: HEAD first, generic User-Agent, cache, manifest --------------------

def test_user_agent_is_generic_and_has_no_email():
    assert user_agent() == f"pypemex/{pm.__version__}"
    assert "@" not in user_agent()


def test_head_comes_before_get_and_the_agent_has_no_email(tmp_path, no_wait):
    site = FakeSite({URL_4T25: book_bytes(BOOK_4T25)})
    link = next(l for l in parse_annex_links(PAGE) if l.filename == BOOK_4T25)
    path = fetch_annex(link, tmp_path, opener=site, limiter=no_wait)
    assert [m for m, _, _ in site.requests] == ["HEAD", "GET"]
    assert all(agent == user_agent() and "@" not in agent for _, _, agent in site.requests)
    assert path.read_bytes() == book_bytes(BOOK_4T25)


def test_manifest_records_url_date_sha256_and_version(tmp_path, no_wait):
    site = FakeSite({URL_4T25: book_bytes(BOOK_4T25)})
    link = next(l for l in parse_annex_links(PAGE) if l.filename == BOOK_4T25)
    path = fetch_annex(link, tmp_path, opener=site, limiter=no_wait)
    (entry,) = read_manifest(tmp_path / "manifest.jsonl")
    assert entry.url == URL_4T25
    assert entry.sha256 == sha256_file(path) == hashlib.sha256(path.read_bytes()).hexdigest()
    assert entry.download_date and entry.version == "Anexos 4T25D-2026-04-27"


def test_cache_prevents_a_second_download_and_refresh_forces_one(tmp_path, no_wait):
    site = FakeSite({URL_4T25: book_bytes(BOOK_4T25)})
    link = next(l for l in parse_annex_links(PAGE) if l.filename == BOOK_4T25)
    fetch_annex(link, tmp_path, opener=site, limiter=no_wait)
    fetch_annex(link, tmp_path, opener=site, limiter=no_wait)
    assert len(site.requests) == 2  # one HEAD + one GET, nothing more
    fetch_annex(link, tmp_path, refresh=True, opener=site, limiter=no_wait)
    assert len(site.requests) == 4
    assert len(read_manifest(tmp_path / "manifest.jsonl")) == 2


def test_every_request_goes_through_the_one_per_second_limiter(tmp_path):
    waits = []

    class Spy:
        def wait(self):
            waits.append(1)

    site = FakeSite({URL_4T25: book_bytes(BOOK_4T25)})
    link = next(l for l in parse_annex_links(PAGE) if l.filename == BOOK_4T25)
    fetch_annex(link, tmp_path, opener=site, limiter=Spy())
    assert waits == [1, 1]  # HEAD and GET


def test_wrong_type_or_a_file_that_is_not_a_workbook_is_refused(tmp_path, no_wait):
    link = next(l for l in parse_annex_links(PAGE) if l.filename == BOOK_4T25)
    html_site = FakeSite({URL_4T25: b"<html>no</html>"}, content_type="text/html")
    with pytest.raises(AnnexDownloadError, match="Content-Type"):
        fetch_annex(link, tmp_path, opener=html_site, limiter=no_wait)
    fake_site = FakeSite({URL_4T25: b"<html>not a workbook</html>"})
    with pytest.raises(AnnexDownloadError, match="signature"):
        fetch_annex(link, tmp_path, opener=fake_site, limiter=no_wait)
    assert not list(tmp_path.rglob("*.xls"))


def _zip_workbook_bytes(tmp_path):
    """A small xlsx (ZIP container) with invented labels, to be served under an .xls name."""
    import openpyxl

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "1"
    sheet["B3"], sheet["B4"], sheet["C8"] = "PEMEX", "Title of a table", 1.5
    path = tmp_path / "zip.xlsx"
    workbook.save(path)
    return path.read_bytes()


def test_a_zip_workbook_published_under_an_xls_name_is_downloaded_and_read(tmp_path, no_wait):
    """Anexo_1T16.xls is a ZIP (xlsx) container under an .xls name: the signature decides, not the extension."""
    body = _zip_workbook_bytes(tmp_path)
    url = "https://www.pemex.com/ri/finanzas/Reporte%20de%20Resultados%20no%20Dictaminados/Anexo_1T16.xls"
    page = PAGE.replace("</script>", "RESULTS_ARRAY.push({type:'anexo_xls', year:2016, quarter:1,url:"
                        "'/ri/finanzas/Reporte de Resultados no Dictaminados/Anexo_1T16.xls' });</script>")
    site = FakeSite({url: body, "https://www.pemex.com/ri/finanzas/Paginas/resultados.aspx": page.encode()})
    link = next(l for l in parse_annex_links(page) if l.filename == "Anexo_1T16.xls")
    path = fetch_annex(link, tmp_path / "cache", opener=site, limiter=no_wait)
    cells, sheets = read_workbook(path)
    assert path.suffix == ".xls" and sheets["read"].all() and len(cells) == 3
    assert find_tables(cells)["title"].tolist() == ["Title of a table"]


def test_a_zip_workbook_is_still_refused_when_it_is_not_a_workbook(tmp_path, no_wait):
    link = next(l for l in parse_annex_links(PAGE) if l.filename == BOOK_4T25)
    with pytest.raises(AnnexDownloadError, match="signature"):
        fetch_annex(link, tmp_path, opener=FakeSite({URL_4T25: b"MZ not a workbook"}), limiter=no_wait)


def test_page_is_cached_and_listed(tmp_path, no_wait):
    page_url = "https://www.pemex.com/ri/finanzas/Paginas/resultados.aspx"
    site = FakeSite({page_url: PAGE.encode("utf-8")})
    first = list_annexes(tmp_path, opener=site, limiter=no_wait)
    second = list_annexes(tmp_path, opener=site, limiter=no_wait)
    assert first == second and len(first) == 6
    assert len(site.requests) == 1
    assert fetch_page(tmp_path, opener=site, limiter=no_wait).exists()


# ---- raw layer: every sheet, every cell ---------------------------------------------

def test_every_sheet_and_every_cell_with_a_value_is_read(books):
    cells, sheets = read_workbook(books / BOOK_4T25)
    spec = _sample()[BOOK_4T25]
    assert len(sheets) == len(spec) and sheets["read"].all()
    expected = sum(1 for _, rows in spec for row in rows for v in row if v not in (None, ""))
    assert len(cells) == expected == sheets["cells_with_value"].sum()
    assert list(cells.columns) == list(ANNEX_RAW_COLUMNS)
    assert set(cells["document"]) == {BOOK_4T25}


def test_each_cell_keeps_book_sheet_row_column_and_the_raw_value(books):
    cells, _ = read_workbook(books / BOOK_4T25)
    debt = cells[(cells["sheet_name"] == "28") & (cells["row"] == 9) & (cells["column"] == 4)]
    assert len(debt) == 1
    row = debt.iloc[0]
    assert (row["cell"], row["cell_type"], row["sheet_number"]) == ("D9", "number", 4)
    assert float(row["raw_value"]) == pytest.approx(1531298.09)
    label = cells[(cells["sheet_name"] == "28") & (cells["cell"] == "B9")].iloc[0]
    assert label["cell_type"] == "text" and label["raw_value"] == "Deuda financiera total"


def test_what_cannot_be_read_is_registered_with_its_reason(tmp_path):
    xlsx = tmp_path / "Anexos 4T23_D.xlsx"
    xlsx.write_bytes(b"PK\x03\x04 not really read")
    broken = tmp_path / "Anexos broken.xls"
    broken.write_bytes(b"this is not a workbook")
    cells, sheets = extract_annexes([xlsx, broken])[:2]
    assert cells.empty
    reasons = dict(zip(sheets["document"], sheets["reason"]))
    assert "could not open" in reasons["Anexos 4T23_D.xlsx"]
    assert "could not open" in reasons["Anexos broken.xls"]
    assert not sheets["read"].any()


def test_xlsx_is_read_with_openpyxl_and_matches_the_xls_reader(books, tmp_path):
    """The same sheets saved as .xlsx give the same cells as the .xls reader."""
    import openpyxl

    xlsx = tmp_path / "Anexos 4T25D.xlsx"
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for name, rows in _sample()[BOOK_4T25]:
        sheet = workbook.create_sheet(name)
        for r, row in enumerate(rows, start=1):
            for c, cell in enumerate(row, start=1):
                if cell not in (None, ""):
                    sheet.cell(row=r, column=c, value=cell)
    workbook.create_sheet("Hidden").sheet_state = "hidden"
    workbook.save(xlsx)

    from_xls, sheets_xls = read_workbook(books / BOOK_4T25)
    from_xlsx, sheets_xlsx = read_workbook(xlsx)
    columns = ["sheet_number", "sheet_name", "row", "column", "cell", "cell_type"]
    assert from_xlsx[columns].reset_index(drop=True).equals(from_xls[columns].reset_index(drop=True))
    numbers = from_xls["cell_type"] == "number"
    assert (from_xlsx["raw_value"][~numbers].values == from_xls["raw_value"][~numbers].values).all()
    assert from_xlsx["raw_value"][numbers].astype(float).tolist() == pytest.approx(
        from_xls["raw_value"][numbers].astype(float).tolist(), rel=1e-12)
    assert sheets_xlsx["read"].all() and len(sheets_xlsx) == len(sheets_xls) + 1
    assert sheets_xlsx.iloc[-1]["visibility"] == 1 and sheets_xlsx.iloc[-1]["cells_with_value"] == 0


# ---- tables are found by content, never by sheet number ------------------------------

def test_tables_are_found_by_title_with_sheet_range_and_title(cells):
    tables = find_tables(cells)
    debt = tables[(tables["document"] == BOOK_4T25) & (tables["title"] == "Deuda financiera consolidada total")]
    assert len(debt) == 1
    assert debt.iloc[0]["sheet_name"] == "28" and debt.iloc[0]["range"] == "A1:G14"


def test_the_same_table_is_found_when_sheet_numbers_change(tmp_path):
    plain, shifted = tmp_path / "plain.xls", tmp_path / "shifted.xls"
    plain.write_bytes(book_bytes(BOOK_4T25))
    shifted.write_bytes(book_bytes(BOOK_4T25, renumber=True))
    a = find_tables(read_workbook(plain)[0]).set_index("title")
    b = find_tables(read_workbook(shifted)[0]).set_index("title")
    title = "Estados consolidados de flujo de efectivo"
    assert a.loc[title, "sheet_number"] != b.loc[title, "sheet_number"]
    assert a.loc[title, "range"] == b.loc[title, "range"]
    for title in ("Deuda financiera consolidada total", "Estado de resultados consolidado"):
        assert a.loc[title, "range"] == b.loc[title, "range"]


def test_mapping_does_not_depend_on_sheet_numbers(tmp_path):
    (tmp_path / "plain").mkdir()
    (tmp_path / "shifted").mkdir()
    plain, shifted = tmp_path / "plain" / BOOK_4T25, tmp_path / "shifted" / BOOK_4T25
    plain.write_bytes(book_bytes(BOOK_4T25))
    shifted.write_bytes(book_bytes(BOOK_4T25, renumber=True))
    a = normalize_annexes(read_workbook(plain)[0], "all")
    b = normalize_annexes(read_workbook(shifted)[0], "all")
    keys = ["concept", "period", "period_type", "currency", "value", "original_label"]
    pd.testing.assert_frame_equal(
        a[keys].sort_values(keys).reset_index(drop=True), b[keys].sort_values(keys).reset_index(drop=True))
    assert not (a["page_or_table"] == b["page_or_table"]).all()  # only the traceability differs


# ---- periods ------------------------------------------------------------------------

@pytest.mark.parametrize(
    "label, year, kind, expected",
    [
        ("Del 1 de enero al 31 de diciembre de", 2025, "flow", ("annual", "2025")),
        ("Del 1 de octubre al 31 de diciembre de", 2025, "flow", ("quarter", "2025Q4")),
        ("Del 1 de julio al 30 de septiembre de", 2026, "flow", ("quarter", "2026Q3")),
        ("Del 1 de enero al 30 de septiembre de", 2026, "flow", ("cumulative", "2026-9M")),
        ("Del 1 de enero al 30 de junio de", 2026, "flow", ("cumulative", "2026-6M")),
        ("Del 1 de enero al 31 de marzo de", 2026, "flow", ("quarter", "2026Q1")),
        ("Al 31 de diciembre de", 2025, "balance", ("instant", "2025")),
        ("Al 30 de septiembre de", 2026, "balance", ("instant", "2026Q3")),
        ("Al 30 de septiembre de", 2026, "flow", ("cumulative", "2026-9M")),   # cash flow, year to date
        ("Al 31 de diciembre de", 2025, "flow", ("annual", "2025")),
    ],
)
def test_period_type_follows_the_header_as_published(label, year, kind, expected):
    result = classify_span(parse_span(label), year, kind)
    assert result[:2] == expected


def test_odd_durations_are_not_guessed():
    assert classify_span(parse_span("Del 1 de febrero al 28 de febrero de"), 2025, "flow") is None
    assert parse_span("Variación") is None


def test_document_rank_orders_by_period_then_audited():
    assert document_rank("Anexos 4T25D.xls") > document_rank("Anexo 4T25.xls") > document_rank("Anexos 3T25.xls")
    assert document_rank("Anexos 1T26.xls") > document_rank("Anexos 4T25D.xls")
    assert document_rank("Anexos 4T24_D.xls") == 2024 * 100 + 41


# ---- unified format: control figures ---------------------------------------------------

def test_frame_follows_the_unified_format(cells):
    frame = normalize_annexes(cells, "all")
    validate_frame(frame)
    assert not frame["derived"].any()
    assert (frame["attribution"] == ATTRIBUTION_PEMEX).all()
    shares = frame["concept"].str.startswith("debt_exposure")  # F7: percentages have no currency
    money = frame["unit"] == "millions"  # F22: operations tables carry their own unit (Mbd, MMpcd, ...)
    assert set(frame[money]["currency"]) == {"MXN", "USD"}
    assert (frame[shares]["unit"] == "percent").all() and frame[shares]["currency"].isna().all()
    assert {"quarter", "cumulative", "annual", "instant"} == set(frame["period_type"])
    # the two annual Deer Park columns start on 20 January ("Del 20 de enero al 31 de diciembre"): left out, counted
    assert frame.attrs["unclassified_columns"] == 2


def test_control_figures_debt_2025(cells):
    frame = normalize_annexes(cells, "all")
    (total,) = value(frame, "total_financial_debt", "2025", "instant", document=BOOK_4T25)
    (short,) = value(frame, "short_term_debt", "2025", "instant", document=BOOK_4T25)
    (long_,) = value(frame, "long_term_debt", "2025", "instant", document=BOOK_4T25)
    assert (billions(total), billions(short)) == (1531.3, 345.2)
    assert short + long_ == pytest.approx(total)
    assert value(frame, "total_financial_debt", "2025", "instant", "USD", BOOK_4T25) == [pytest.approx(85229.791)]


def test_control_figures_gross_debt_to_ebitda_and_net_flow_with_the_government_2025(cells):
    frame = normalize_annexes(cells, "all")
    (debt,) = value(frame, "total_financial_debt", "2025", "instant", document=BOOK_4T25)
    (ebitda,) = value(frame, "ebitda", "2025", "annual", document=BOOK_4T25)
    assert round(debt / ebitda, 2) == 5.39  # inventory: Deuda / EBITDA 2025 (the test divides, the library does not)
    (contributions,) = value(frame, "federal_government_contributions", "2025", "annual", document=BOOK_4T25)
    (paid,) = value(frame, "profit_duties_and_welfare_duty_paid", "2025", "annual", document=BOOK_4T25)
    assert round((contributions + paid) / 1e3, 1) == 215.6  # inventory: Flujo neto con el Gobierno 2025


def test_control_figures_government_contributions(cells):
    frame = normalize_annexes(cells, "all")
    assert [billions(v) for v in value(frame, "federal_government_contributions", "2025", "annual")] == [395.3]
    assert [billions(v) for v in value(frame, "federal_government_contributions", "2024", "annual")] == [156.5]


def test_every_reported_concept_is_mapped_with_the_label_the_annex_prints(cells, books):
    (books / BOOK_4T24).write_bytes(book_bytes(BOOK_4T24))
    frame = normalize_annexes(extract_annexes([books / BOOK_4T25, books / BOOK_3T26, books / BOOK_4T24])[0], "all")
    labels = dict(zip(frame["concept"], frame["original_label"]))
    for concept in ANNEX_CONCEPTS:
        assert concept.canonical_name in labels, concept.canonical_name
    assert labels["federal_government_contributions"] == "Incremento a las aportaciones del Gobierno Federal"
    assert labels["ebitda"].endswith("(EBITDA)") or labels["ebitda"].startswith("Ingresos antes de intereses")
    assert (value(frame, "ebitda", "2025", "annual", document=BOOK_4T25)
            == [pytest.approx(284103.964281)])


def test_income_statement_rows_and_a_row_that_shares_a_name_with_another_table(cells):
    frame = normalize_annexes(cells, "all")
    assert value(frame, "domestic_sales", "2025", "annual") == [pytest.approx(987969.196)]
    assert value(frame, "export_sales", "2025", "annual") == [pytest.approx(537845.526)]
    assert value(frame, "services_income", "2025", "annual") == [pytest.approx(2700.973)]
    assert value(frame, "direct_cost_of_sales", "2025", "annual") == [pytest.approx(1260520.966)]
    assert value(frame, "distribution_costs", "2025", "annual") == [pytest.approx(15798.218)]
    assert value(frame, "other_income", "2025Q4", "quarter") == [pytest.approx(7560.934)]


def test_quarterly_annex_keeps_quarter_and_cumulative_as_published(cells):
    frame = normalize_annexes(cells, "all")
    both = frame[(frame["document"] == BOOK_3T26) & (frame["concept"] == "ebitda") & (frame["currency"] == "MXN")]
    published = {(r.period, r.period_type): r.value for r in both.itertuples()}
    assert published[("2026Q3", "quarter")] == pytest.approx(123822.861)
    assert published[("2025Q3", "quarter")] == pytest.approx(58359.120)
    assert published[("2026-9M", "cumulative")] == pytest.approx(385842.065)
    flows = frame[(frame["document"] == BOOK_3T26) & (frame["concept"] == "federal_government_contributions")
                  & (frame["currency"] == "MXN")]
    assert set(flows["period_type"]) == {"cumulative"}  # the cash-flow table says "Al 30 de septiembre"
    assert sorted(flows["date"].dt.strftime("%Y-%m-%d")) == ["2025-09-30", "2026-09-30"]


def test_segments_are_mapped_per_segment(cells):
    frame = normalize_annexes(cells, "all")
    assert value(frame, "segment_sales|exploration_and_production", "2025", "annual") == [pytest.approx(334876.904)]
    assert value(frame, "segment_sales|total", "2025", "annual") == [pytest.approx(1528515.726)]
    assert value(frame, "segment_operating_income|industrial_transformation", "2024", "annual") == [
        pytest.approx(-280117.794)]
    assert value(frame, "segment_sales|deer_park", "2025", "annual") == [pytest.approx(168028.304)]


def test_segment_sales_is_the_row_ventas_totales_not_the_external_customers_row(cells):
    """I71: 'Ventas totales' is not 'Clientes externos' (third parties): it adds intersegment sales and services.

    The segment table prints, per column, 'Ventas totales', then 'Clientes externos', 'Intersegmentos' and
    'Ingresos por servicios'. The library maps both rows as separate concepts: F10 added 'Clientes externos'
    as ``segment_external_sales`` (the next test says which one the dashboard reads).
    """
    frame = normalize_annexes(cells, "all")
    doc = cells[cells["document"] == BOOK_4T25]
    wanted = {"ventas totales", "clientes externos", "intersegmentos", "ingresos por servicios"}
    labelled = doc[(doc["column"] == 2) & doc["raw_value"].map(lambda v: normalize_text(v) in wanted)]
    sheet = labelled[labelled["raw_value"].map(normalize_text) == "clientes externos"]["sheet_number"].iloc[0]
    doc = doc[doc["sheet_number"] == sheet]
    first_block = {}  # the first block of the sheet is the year 2025
    for r in labelled[labelled["sheet_number"] == sheet].sort_values("row").itertuples():
        first_block.setdefault(normalize_text(r.raw_value), r.row)
    rows = first_block
    assert set(rows) == wanted

    def printed(label, column):  # column 3 = Exploración y Extracción, column 11 = Total
        (cell,) = doc[(doc["row"] == rows[label]) & (doc["column"] == column)]["raw_value"]
        return float(cell)

    for column in (3, 4, 11):
        # the test adds: total = external + intersegment + services, in every column it checks
        assert (printed("clientes externos", column) + printed("intersegmentos", column)
                + printed("ingresos por servicios", column)) == pytest.approx(printed("ventas totales", column), abs=0.01)
    (library,) = value(frame, "segment_sales|exploration_and_production", "2025", "annual", document=BOOK_4T25)
    assert library == pytest.approx(printed("ventas totales", 3))
    assert library != pytest.approx(printed("clientes externos", 3))  # 334,876.9 vs 222,212.0


def test_segment_external_sales_is_the_row_the_dashboard_reads(cells):
    """I71: the dashboard's SegVentas is 'Clientes externos', not 'Ventas totales'.

    The dashboard's 2025 Exploración y Producción value is 222,212,028,757 pesos; the annex 4T25D prints
    222,212.02875704 million in the row 'Clientes externos' (334,876.9 in 'Ventas totales'). The comparison was
    made in F10 on the dashboard's cleaned table; the same cell is asserted here.
    """
    frame = normalize_annexes(cells, "all")
    (e_and_p,) = value(frame, "segment_external_sales|exploration_and_production", "2025", "annual", document=BOOK_4T25)
    assert e_and_p == pytest.approx(222212.02875704)
    assert round(e_and_p * 1e6) == 222_212_028_757  # the dashboard's figure, in pesos
    assert value(frame, "segment_external_sales|industrial_transformation", "2025", "annual", document=BOOK_4T25) == [
        pytest.approx(597903.91702988)]
    assert value(frame, "segment_external_sales|deer_park", "2025", "annual", document=BOOK_4T25) == [
        pytest.approx(149654.15528379)]
    assert value(frame, "segment_external_sales|total", "2025", "annual", document=BOOK_4T25) == [
        pytest.approx(1525814.7529166832)]
    # the library does not mix the two rows
    (total_row,) = value(frame, "segment_sales|exploration_and_production", "2025", "annual", document=BOOK_4T25)
    assert total_row != pytest.approx(e_and_p)


BOOK_4T22 = "Anexos 4T22D.xls"


def test_fuel_incentive_segment_of_2022_is_mapped_and_absent_in_2025(books, cells):
    """I72: in 2022 the table prints 'Incentivo a los combustibles automotrices' (Federal Government)."""
    (books / BOOK_4T22).write_bytes(book_bytes(BOOK_4T22))
    cells22 = extract_annexes([books / BOOK_4T22])[0]
    frame = normalize_annexes(cells22, "all")
    assert value(frame, "segment_fuel_incentive|industrial_transformation", "2022", "annual") == [
        pytest.approx(111863.95613118928)]
    assert value(frame, "segment_fuel_incentive|total", "2022", "annual") == [pytest.approx(111863.95613118928)]
    assert value(frame, "segment_fuel_incentive|exploration_and_production", "2022", "annual") == [0.0]
    # the dashboard's SegVentas|Incentivo a combustibles (Gobierno Federal) 2022 is 111,863,956,131 pesos
    assert round(value(frame, "segment_fuel_incentive|total", "2022", "annual")[0] * 1e6) == 111_863_956_131
    # the test adds: total sales = external + incentive + services (intersegment is zero in the Total column)
    services = 5385.349678146622  # 'Ingresos por servicios', Total column, printed in the same block
    parts = (value(frame, "segment_external_sales|total", "2022", "annual")[0]
             + value(frame, "segment_fuel_incentive|total", "2022", "annual")[0] + services)
    assert parts == pytest.approx(value(frame, "segment_sales|total", "2022", "annual")[0], abs=0.01)
    # the 2025 workbook prints no such row: nothing is invented
    assert not normalize_annexes(cells, "all")["concept"].str.startswith("segment_fuel_incentive").any()


def test_the_first_four_maturity_buckets_equal_the_published_horizon(books, cells):
    """I84: the dashboard's V1..V4 are annex buckets (pesos + other currencies); V5 + V6 is the last annex bucket.

    The audited financial statements print six yearly buckets (V1..V6: 2026 ... 2030, 2031 onward), the annex
    five (the last one 'enero 2030 en adelante'). The library delivers the cells per currency block; the sums
    below are made by the test, not by the library. Published figures: thousands of pesos from the note
    'horizonte de vencimientos' (2025: 345,227,971 / 84,555,621 / 158,916,761 / 99,401,877 / 141,672,702 /
    701,523,158; 2024: 425,218,517 / 320,150,123 / 153,134,281 / 113,244,101 / 76,325,207 / 890,700,026).
    """
    (books / BOOK_4T24).write_bytes(book_bytes(BOOK_4T24))
    frame = normalize_annexes(pd.concat([cells, extract_annexes([books / BOOK_4T24])[0]], ignore_index=True), "all")

    def bucket(book, year, label):
        parts = [value(frame, f"debt_maturity|{block}|{label}", year, "instant", document=book)
                 for block in ("pesos", "other_currencies")]
        assert all(len(p) == 1 for p in parts), (book, year, label)
        return parts[0][0] + parts[1][0]

    published_2025 = {"2026-01_2026-12": 345227.971, "2027-01_2027-12": 84555.621, "2028-01_2028-12": 158916.761,
                      "2029-01_2029-12": 99401.877}
    for label, expected in published_2025.items():
        assert bucket(BOOK_4T25, "2025", label) == pytest.approx(expected, abs=0.002), label
    # the last annex bucket is V5 + V6 of the financial statements; the annex does not split it
    assert bucket(BOOK_4T25, "2025", "2030-01_onward") == pytest.approx(141672.702 + 701523.158, abs=0.003)
    labels = {c.split("|", 2)[2] for c in frame[frame["document"] == BOOK_4T25]["concept"]
              if c.startswith("debt_maturity|pesos|")}
    assert labels == {"year_2025", "2026-01_2026-12", "2027-01_2027-12", "2028-01_2028-12", "2029-01_2029-12",
                      "2030-01_onward", "total"}  # five buckets and the already-due row; no 2031 split
    published_2024 = {"2025-01_2025-12": 425218.517, "2026-01_2026-12": 320150.123, "2027-01_2027-12": 153134.281,
                      "2028-01_2028-12": 113244.101}
    for label, expected in published_2024.items():
        assert bucket(BOOK_4T24, "2024", label) == pytest.approx(expected, abs=0.002), label
    assert bucket(BOOK_4T24, "2024", "2029-01_onward") == pytest.approx(76325.207 + 890700.026, abs=0.003)


def test_year_to_date_table_concepts_equal_the_3t26_annex(cells):
    """I49: the dashboard's year-to-date table reads five concepts, 2025 against 2026 January-September (3T26).

    Published figures of the 3T26 annex, MXN million (unaudited). The variation is a calculation, not delivered here.
    """
    frame = normalize_annexes(cells, "all")
    published = {  # concept: (2025 Jan-Sep, 2026 Jan-Sep)
        "total_sales_and_services_income": (1166091.081, 1362917.604),
        "operating_income": (39603.410, 222580.146),
        "ebitda": (258701.606, 385842.065),
        "net_result": (-45054.993, -38763.657),
        "operating_cash_flow": (155651.901, 171325.368),
    }
    for concept, (y2025, y2026) in published.items():
        assert value(frame, concept, "2025-9M", "cumulative", document=BOOK_3T26) == [
            pytest.approx(y2025, abs=0.001)], concept
        assert value(frame, concept, "2026-9M", "cumulative", document=BOOK_3T26) == [
            pytest.approx(y2026, abs=0.001)], concept


def test_version_policies(cells):
    everything = normalize_annexes(cells, "all")
    latest = normalize_annexes(cells, "latest")
    debt_all = value(everything, "total_financial_debt", "2025", "instant")
    debt_latest = latest[(latest["concept"] == "total_financial_debt") & (latest["period"] == "2025")
                         & (latest["currency"] == "MXN")]
    assert len(debt_all) == 2          # 4T25D and 3T26 (as comparative) both carry it
    assert list(debt_latest["document"]) == [BOOK_3T26]  # the most recently published annex wins
    assert len(latest) < len(everything)
    keys = ["concept", "period_type", "period", "date", "currency", "unit"]
    assert not latest.duplicated(subset=keys).any()
    with pytest.raises(ValueError, match="version_policy"):
        normalize_annexes(cells, "newest")


def test_versions_come_from_the_manifest_when_given(cells):
    frame = normalize_annexes(cells, "all", {BOOK_4T25: "Anexos 4T25D-2026-04-27"})
    assert set(frame[frame["document"] == BOOK_4T25]["version"]) == {"Anexos 4T25D-2026-04-27"}
    assert set(frame[frame["document"] == BOOK_3T26]["version"]) == {"Anexos 3T26"}


# ---- coverage ----------------------------------------------------------------------------

def test_coverage_counts_sheets_tables_mapped_and_unmapped(books, tmp_path):
    xlsx = books / "Anexos 4T23_D.xlsx"
    xlsx.write_bytes(b"PK\x03\x04")
    cells, sheets, tables = extract_annexes([books / BOOK_4T25, books / BOOK_3T26, xlsx])
    from pypemex.validate.coverage import annexes_coverage

    report = annexes_coverage(sheets, tables, normalize_annexes(cells, "all")).set_index("document")
    row = report.loc[BOOK_4T25]
    assert (row["sheets_total"], row["sheets_read"], row["tables_detected"]) == (35, 35, 35)
    # the trimmed sheet "1" of the fixture (INDI01 rows only) has no 'Total de hidrocarburos' row: it stays unmapped
    assert row["tables_mapped"] == 34 and row["tables_unmapped"] == 1
    assert "Principales estadísticas de producción" in row["unmapped_titles"]
    assert report.loc[BOOK_3T26, "tables_mapped"] == 11 and report.loc[BOOK_3T26, "tables_unmapped"] == 0
    book = report.loc["Anexos 4T23_D.xlsx"]
    assert (book["sheets_read"], book["tables_detected"]) == (0, 0)
    assert "could not open" in book["unreadable_reason"]
    assert (report["tables_mapped"] + report["tables_unmapped"] == report["tables_detected"]).all()


# ---- concepts added in F5: each against a figure the annex publishes ----------------------------
# Control figures come from the local data inventory (not in the repository), section 8.

def test_income_statement_concepts_match_the_published_annex_figures(cells):
    frame = normalize_annexes(cells, "all")
    published = {
        "total_sales_and_services_income": 1528515.694,
        "gross_profit": 259917.279,
        "operating_income": 34194.748,
        "administrative_expenses": 194961.619,
        "finance_cost": -149980.626,
        "foreign_exchange_result": 195182.398,
        "net_result": -81665.463,
    }
    for concept, figure in published.items():
        assert value(frame, concept, "2025", "annual", document=BOOK_4T25) == [pytest.approx(figure)], concept
    labels = dict(zip(frame["concept"], frame["original_label"]))
    assert labels["total_sales_and_services_income"] == "Ingresos totales por ventas y servicios"
    assert labels["net_result"] == "Rendimiento (pérdida) neta del ejercicio"


def test_control_figures_net_margin_and_exchange_loss_2024(cells):
    frame = normalize_annexes(cells, "all")
    (net,) = value(frame, "net_result", "2024", "annual", document=BOOK_4T25)
    (revenue,) = value(frame, "total_sales_and_services_income", "2024", "annual", document=BOOK_4T25)
    assert round(net / revenue * 100, 1) == -46.7  # inventory: Margen neto 2024 = -46.7 %
    assert [billions(v) for v in value(frame, "foreign_exchange_result", "2024", "annual",
                                       document=BOOK_4T25)] == [-304.5]  # Perdida cambiaria neta 2024


def test_balance_sheet_concepts_are_balances_at_the_closing_date(cells):
    frame = normalize_annexes(cells, "all")
    rows = frame[(frame["document"] == BOOK_4T25) & (frame["concept"] == "total_equity")
                 & (frame["currency"] == "MXN")]
    assert set(rows["period_type"]) == {"instant"}
    assert sorted(rows["date"].dt.strftime("%Y-%m-%d")) == ["2024-12-31", "2025-12-31"]
    assert value(frame, "cash_and_cash_equivalents", "2025", "instant", document=BOOK_4T25) == [
        pytest.approx(162651.289)]
    assert value(frame, "current_assets", "2025", "instant", document=BOOK_4T25) == [pytest.approx(502236.041)]
    assert value(frame, "current_liabilities", "2025", "instant", document=BOOK_4T25) == [
        pytest.approx(1032777.060)]
    assert value(frame, "total_equity", "2025", "instant", "USD", BOOK_4T25) == [pytest.approx(-106074.358)]


def test_control_figures_equity_and_current_ratio(cells):
    frame = normalize_annexes(cells, "all")

    def closing(concept, year):
        return value(frame, concept, year, "instant", document=BOOK_4T25)[0]

    assert round(closing("total_equity", "2024") / 1e6, 2) == -1.98  # Patrimonio 2024, billones
    assert round(closing("total_equity", "2025") / 1e6, 2) == -1.91  # Patrimonio 2025
    for year, ratio in (("2024", 0.36), ("2025", 0.49)):  # Razon circulante
        assert round(closing("current_assets", year) / closing("current_liabilities", year), 2) == ratio


def test_operating_cash_flow_and_welfare_duty_lines(cells):
    frame = normalize_annexes(cells, "all")
    assert value(frame, "operating_cash_flow", "2025", "annual", document=BOOK_4T25) == [pytest.approx(155222.641)]
    assert value(frame, "operating_cash_flow", "2024", "annual", document=BOOK_4T25) == [pytest.approx(322908.564)]
    # control figure: DerechosImpuestosPagados 2025 = 179.7 (the annex prints it negative, as a payment)
    paid = value(frame, "profit_duties_and_welfare_duty_paid", "2025", "annual", document=BOOK_4T25)
    assert [billions(v) for v in paid] == [-179.7]
    assert value(frame, "petroleum_welfare_duty", "2025", "annual", document=BOOK_4T25) == [pytest.approx(194573.038)]


# ---- F9: D&A, investing and financing flows; verification of four mapped concepts -----------------
# Figures are the cells printed by Anexos 4T25D (MXN millions). 2024 values coincide with the
# 20-F of accession 0000932782-25-000008 (SEC companyfacts), which is an independent publication.

def test_depreciation_and_cash_flow_investing_and_financing_match_the_published_cells(cells):
    frame = normalize_annexes(cells, "all")
    published = {
        ("depreciation_and_amortisation", "2025"): 153518.664,
        ("depreciation_and_amortisation", "2024"): 146850.208,  # 20-F: 146,850,208,000
        ("investing_cash_flow", "2025"): -235277.388737,
        ("investing_cash_flow", "2024"): -272318.906896,        # 20-F: -272,318,907,000
        ("financing_cash_flow", "2025"): 167434.188689,
        ("financing_cash_flow", "2024"): -59733.237,            # 20-F: -59,733,235,000
    }
    for (concept, year), figure in published.items():
        assert value(frame, concept, year, "annual", document=BOOK_4T25) == [pytest.approx(figure)], (concept, year)
    labels = dict(zip(frame["concept"], frame["original_label"]))
    assert labels["depreciation_and_amortisation"] == "Depreciación y amortización"
    assert labels["investing_cash_flow"] == "Flujos netos de efectivo de actividades de inversión"
    assert labels["financing_cash_flow"] == "Flujos netos de efectivo de actividades de financiamiento"


def test_the_three_flows_add_up_to_the_published_net_change_in_cash_2025(cells):
    frame = normalize_annexes(cells, "all")
    (operating,) = value(frame, "operating_cash_flow", "2025", "annual", document=BOOK_4T25)
    (investing,) = value(frame, "investing_cash_flow", "2025", "annual", document=BOOK_4T25)
    (financing,) = value(frame, "financing_cash_flow", "2025", "annual", document=BOOK_4T25)
    # the test adds; the library does not. 87,379.441 is the row 'Incremento (decremento) neto de efectivo'
    assert operating + investing + financing == pytest.approx(87379.440921)


def test_the_new_cash_flow_rows_keep_period_type_and_unit_in_the_quarterly_annex(cells):
    frame = normalize_annexes(cells, "all")
    for concept, figure in (("depreciation_and_amortisation", 135635.43),
                            ("investing_cash_flow", -107511.390311),
                            ("financing_cash_flow", -26153.005)):
        assert value(frame, concept, "2026-9M", "cumulative", document=BOOK_3T26) == [pytest.approx(figure)], concept
    (usd,) = value(frame, "investing_cash_flow", "2026-9M", "cumulative", currency="USD", document=BOOK_3T26)
    assert usd == pytest.approx(-6025.984111)


def test_loan_principal_payments_and_loans_obtained_match_the_published_cells(cells):
    frame = normalize_annexes(cells, "all")
    published = {
        ("loan_principal_payments", "2025"): -1169025.539,
        ("loan_principal_payments", "2024"): -1148872.172,  # 20-F RepaymentsOfBorrowings: 1,148,872,172,000
        ("loans_obtained", "2025"): 891182.703,
        ("loans_obtained", "2024"): 1056523.887,            # 20-F ProceedsFromBorrowings: 1,056,523,887,000
    }
    for (concept, year), figure in published.items():
        assert value(frame, concept, year, "annual", document=BOOK_4T25) == [pytest.approx(figure)], (concept, year)
    labels = dict(zip(frame["concept"], frame["original_label"]))
    assert labels["loan_principal_payments"] == "Pagos de principal de préstamos"
    assert labels["loans_obtained"].strip() == "Préstamos obtenidos a través de instituciones financieras"
    # the row 'Pagos de principal por arrendamientos financieros' (leases) is a different row and is not picked
    assert value(frame, "loan_principal_payments", "2025", "annual", document=BOOK_4T25) != [pytest.approx(-6851.282)]


def test_impairment_and_other_expenses_close_the_published_income_statement_2025(cells):
    frame = normalize_annexes(cells, "all")

    def annual(concept):
        (x,) = value(frame, concept, "2025", "annual", document=BOOK_4T25)
        return x

    assert annual("wells_and_assets_impairment") == pytest.approx(8077.449078)
    assert annual("other_expenses") == pytest.approx(32310.240091)
    # sums made by the test, against figures the annex prints: gross profit and operating result
    assert (annual("total_sales_and_services_income") - annual("direct_cost_of_sales")
            - annual("wells_and_assets_impairment")) == pytest.approx(annual("gross_profit"))
    assert (annual("gross_profit") + annual("other_income") - annual("other_expenses")
            - annual("distribution_costs") - 12931.977890 - annual("administrative_expenses")
            ) == pytest.approx(annual("operating_income"), abs=0.05)
    # the same impairment is printed in the cash-flow statement and the EBITDA reconciliation (8,077.449)
    assert value(frame, "wells_and_assets_impairment", "2024", "annual", document=BOOK_4T25) == [pytest.approx(53477.580456)]
    assert value(frame, "other_expenses", "2024", "annual", document=BOOK_4T25) == [pytest.approx(15545.351576)]


def test_the_shared_profit_duty_line_of_older_annexes_is_its_own_concept(books):
    (books / BOOK_4T24).write_bytes(book_bytes(BOOK_4T24))
    frame = normalize_annexes(extract_annexes([books / BOOK_4T24])[0], "all")
    assert value(frame, "shared_profit_duty_paid", "2024", "annual") == [pytest.approx(-109402.970)]
    assert set(frame["original_label"][frame["concept"] == "shared_profit_duty_paid"]) == {
        "Derechos por la utilidad compartida pagado"}
    assert "profit_duties_and_welfare_duty_paid" not in set(frame["concept"])  # not merged, not guessed


def test_new_concepts_are_found_when_sheet_numbers_change(tmp_path):
    (tmp_path / "plain").mkdir()
    (tmp_path / "shifted").mkdir()
    plain, shifted = tmp_path / "plain" / BOOK_4T25, tmp_path / "shifted" / BOOK_4T25
    plain.write_bytes(book_bytes(BOOK_4T25))
    shifted.write_bytes(book_bytes(BOOK_4T25, renumber=True))
    a = normalize_annexes(extract_annexes([plain])[0], "all")
    b = normalize_annexes(extract_annexes([shifted])[0], "all")
    keep = ["concept", "period", "period_type", "currency", "value", "original_label"]
    assert a[keep].equals(b[keep]) and "total_equity" in set(a["concept"])


# ---- concepts added in F6: duties, interest table, derivatives --------------------------------
# Figures are the audited annex 4T25D as published (MXN millions). The inventory (section 8) has no control
# figure for these concepts, so each test checks the published cell and, where two tables print the same
# line, that they agree.

def test_duty_concepts_match_the_published_figures(cells):
    frame = normalize_annexes(cells, "all")
    for concept, year, figure in (
        ("shared_profit_duty", "2024", 127499.009374),
        ("shared_profit_duty", "2025", 0.0),
        ("hydrocarbon_extraction_duty", "2024", 45279.79719),
        ("hydrocarbon_extraction_duty", "2025", 0.0),
        ("hydrocarbon_exploration_duty", "2024", 2549.28555912),
        ("hydrocarbon_exploration_duty", "2025", 4.818374769999999),
    ):
        assert value(frame, concept, year, "annual", document=BOOK_4T25) == [pytest.approx(figure)], (concept, year)
    labels = dict(zip(frame["concept"], frame["original_label"]))
    assert labels["shared_profit_duty"] == "Derecho por la utilidad compartida"
    assert labels["hydrocarbon_extraction_duty"] == "Derechos a la extracción"
    assert labels["hydrocarbon_exploration_duty"] == "Derechos a la exploración"
    # the "Impuestos a la ..." rows are other lines and are not taken
    assert value(frame, "hydrocarbon_extraction_duty", "2024", "annual", document=BOOK_4T25) != [
        pytest.approx(3622.07704961)]  # "Impuestos a la extracción" 2024


def test_older_annexes_print_the_shared_profit_duty_but_not_the_extraction_and_exploration_duties(books):
    (books / BOOK_4T24).write_bytes(book_bytes(BOOK_4T24))
    frame = normalize_annexes(extract_annexes([books / BOOK_4T24])[0], "all")
    assert value(frame, "shared_profit_duty", "2024", "annual") == [pytest.approx(127499.009374)]
    concepts = set(frame["concept"])
    assert not {"hydrocarbon_extraction_duty", "hydrocarbon_exploration_duty", "petroleum_welfare_duty"} & concepts


def test_the_2026_quarterly_annex_prints_no_shared_profit_or_extraction_duty_row(cells):
    frame = normalize_annexes(cells, "all")
    quarterly = frame[frame["document"] == BOOK_3T26]
    assert "shared_profit_duty" not in set(quarterly["concept"])  # not guessed: the row is not printed
    assert "hydrocarbon_extraction_duty" not in set(quarterly["concept"])
    assert "hydrocarbon_exploration_duty" in set(quarterly["concept"])


def test_interest_table_concepts_match_the_published_figures(cells):
    frame = normalize_annexes(cells, "all")
    published = {
        "net_finance_income_cost": (-143232.06654344106, -138062.0082095294),
        "interest_expense": (-158901.94959165866, -149980.62553500777),
        "interest_income": (15669.883048217602, 11918.617325478384),
        "derivative_instruments_result": (-27594.229620459984, 21587.902867779987),
        "derivatives_cost": (-122493.75475475998, -58236.62854731001),
        "derivatives_income": (94899.5251343, 79824.53141509),
    }
    for concept, (y2024, y2025) in published.items():
        assert value(frame, concept, "2024", "annual", document=BOOK_4T25) == [pytest.approx(y2024)], concept
        assert value(frame, concept, "2025", "annual", document=BOOK_4T25) == [pytest.approx(y2025)], concept
    assert value(frame, "interest_expense", "2025", "annual", "USD", BOOK_4T25) == [pytest.approx(-8347.70021957331)]
    labels = dict(zip(frame["concept"], frame["original_label"]))
    assert labels["derivative_instruments_result"].startswith("Rendimiento (Costo) en instrumentos financieros derivados")
    assert labels["net_finance_income_cost"] == "Ingreso (costo financiero)"


def test_interest_table_agrees_with_the_income_statement_and_the_exchange_loss_control_figure(cells):
    frame = normalize_annexes(cells, "all")
    for year in ("2024", "2025"):  # the same line printed in two tables of the same annex
        assert value(frame, "interest_expense", year, "annual", document=BOOK_4T25) == [
            pytest.approx(value(frame, "finance_cost", year, "annual", document=BOOK_4T25)[0])]
    assert value(frame, "interest_expense", "2025", "annual", document=BOOK_4T25) == [pytest.approx(-149980.626, abs=0.01)]
    # inventory control figure CambiosNeto 2024 = -304.5 mmdp: the interest table prints it too (-304,452.24)
    # but carries no concept of its own for it; the income-statement concept already does
    assert [billions(v) for v in value(frame, "foreign_exchange_result", "2024", "annual", document=BOOK_4T25)] == [-304.5]


def test_derivatives_table_is_a_balance_and_takes_the_first_block_only(cells):
    frame = normalize_annexes(cells, "all")
    rows = frame[(frame["document"] == BOOK_4T25) & (frame["concept"] == "debt_derivatives_mark_to_market")
                 & (frame["currency"] == "MXN")]
    assert set(rows["period_type"]) == {"instant"}
    assert sorted(rows["date"].dt.strftime("%Y-%m-%d")) == ["2024-12-31", "2025-12-31"]
    assert value(frame, "debt_derivatives_mark_to_market", "2025", "instant", document=BOOK_4T25) == [
        pytest.approx(-63571.86473217995)]
    assert value(frame, "debt_derivatives_mark_to_market", "2024", "instant", document=BOOK_4T25) == [
        pytest.approx(-99508.62700440058)]
    assert value(frame, "debt_derivatives_notional_amount", "2025", "instant", document=BOOK_4T25) == [
        pytest.approx(299944.1202405089)]
    assert value(frame, "debt_derivatives_notional_amount", "2025", "instant", "USD", BOOK_4T25) == [
        pytest.approx(16694.44696246439)]
    # the crude and petroleum-products blocks repeat the label ("Valuación a mercado"): one row per period
    assert len(rows) == 2


def test_derivatives_table_keeps_the_quarterly_closing_of_the_2026_annex(cells):
    frame = normalize_annexes(cells, "all")
    quarter = frame[(frame["document"] == BOOK_3T26) & (frame["concept"] == "debt_derivatives_mark_to_market")
                    & (frame["currency"] == "MXN")]
    assert set(quarter["period_type"]) == {"instant"}
    assert "2026Q3" in set(quarter["period"])


def test_f6_concepts_are_found_when_sheet_numbers_change(tmp_path):
    (tmp_path / "plain").mkdir()
    (tmp_path / "shifted").mkdir()
    plain, shifted = tmp_path / "plain" / BOOK_4T25, tmp_path / "shifted" / BOOK_4T25
    plain.write_bytes(book_bytes(BOOK_4T25))
    shifted.write_bytes(book_bytes(BOOK_4T25, renumber=True))
    a = normalize_annexes(extract_annexes([plain])[0], "all")
    b = normalize_annexes(extract_annexes([shifted])[0], "all")
    keep = ["concept", "period", "period_type", "currency", "value", "original_label"]
    f6 = {"shared_profit_duty", "interest_income", "debt_derivatives_mark_to_market"}
    assert f6 <= set(a["concept"]) and a[keep].equals(b[keep])


# ---- concepts added in F7: income tax, maturities by currency, exposure in percent ------------------

def share(frame, concept, period, document=None):
    """Exposure rows have no currency: select them by the empty currency."""
    rows = frame[(frame["concept"] == concept) & (frame["period"] == period) & frame["currency"].isna()]
    if document:
        rows = rows[rows["document"] == document]
    return list(rows["value"])


@pytest.fixture
def frame7(books):
    (books / BOOK_4T24).write_bytes(book_bytes(BOOK_4T24))
    cells7 = extract_annexes([books / BOOK_4T25, books / BOOK_3T26, books / BOOK_4T24])[0]
    return normalize_annexes(cells7, "all")


def test_income_tax_keeps_the_label_each_annex_prints(frame7):
    assert value(frame7, "income_tax", "2025", "annual", document=BOOK_4T25) == [pytest.approx(2194.395049368852)]
    assert value(frame7, "income_tax", "2024", "annual", document=BOOK_4T25) == [pytest.approx(2338.674831279325)]
    assert value(frame7, "income_tax", "2024", "annual", document=BOOK_4T24) == [pytest.approx(2338.6748312793256)]
    labels = frame7[frame7["concept"] == "income_tax"].groupby("document")["original_label"].first()
    assert labels[BOOK_4T25] == "Impuesto sobre la renta"
    assert labels[BOOK_4T24] == "Impuesto sobre la renta y otros"
    assert "2026Q3" in set(frame7[frame7["concept"] == "income_tax"]["period"])


def test_maturities_are_one_row_per_cell_by_denomination_bucket_and_currency(frame7):
    def cell(concept, currency="MXN", document=BOOK_4T25):
        return value(frame7, concept, "2025", "instant", currency, document)

    assert cell("debt_maturity|pesos|2026-01_2026-12") == [pytest.approx(145993.647164)]
    assert cell("debt_maturity|pesos|2026-01_2026-12", "USD") == [pytest.approx(8125.790888922284)]
    assert cell("debt_maturity|other_currencies|2026-01_2026-12") == [pytest.approx(199234.323667)]
    assert cell("debt_maturity|other_currencies|2030-01_onward") == [pytest.approx(833339.890271)]
    assert cell("debt_maturity|pesos|year_2025") == [0.0]
    rows = frame7[(frame7["document"] == BOOK_4T25) & frame7["concept"].str.startswith("debt_maturity")]
    assert set(rows["period_type"]) == {"instant"} and set(rows["unit"]) == {"millions"}
    assert set(rows["date"].dt.strftime("%Y-%m-%d")) == {"2025-12-31"}
    assert set(rows["currency"]) == {"MXN", "USD"}
    labels = dict(zip(rows["concept"], rows["original_label"]))
    assert labels["debt_maturity|pesos|2030-01_onward"] == "enero 2030 en adelante"
    assert labels["debt_maturity|other_currencies|total"] == "En otras monedas"
    assert not rows["derived"].any()


def test_maturity_control_figures_are_the_published_cells_of_the_audited_annex(frame7):
    def mxn(concept):
        (v,) = value(frame7, concept, "2025", "instant", "MXN", BOOK_4T25)
        return v

    # The printed total of the table is the debt of the inventory (1,531.3).
    assert billions(mxn("debt_maturity|total|total")) == 1531.3
    assert mxn("debt_maturity|total|total") == pytest.approx(
        value(frame7, "total_financial_debt", "2025", "instant", document=BOOK_4T25)[0])
    # V1 of the inventory (345.2): the two cells of the first year. The sum is done HERE, in the test, never in the library.
    first_year = mxn("debt_maturity|pesos|2026-01_2026-12") + mxn("debt_maturity|other_currencies|2026-01_2026-12")
    assert billions(first_year) == 345.2
    # The printed subtotals agree with the printed buckets (checked here, not computed by the library).
    for block in ("pesos", "other_currencies"):
        buckets = frame7[(frame7["document"] == BOOK_4T25) & (frame7["currency"] == "MXN")
                         & frame7["concept"].str.startswith(f"debt_maturity|{block}|")
                         & ~frame7["concept"].str.endswith("|total")]
        assert buckets["value"].sum() == pytest.approx(mxn(f"debt_maturity|{block}|total"))


def test_maturity_buckets_follow_each_annex_and_are_not_mixed(frame7):
    concepts = set(frame7[frame7["document"] == BOOK_3T26]["concept"])
    # 3T26 prints rolling windows closing at the quarter, not calendar years
    assert "debt_maturity|pesos|2026-10_2026-12" in concepts
    assert "debt_maturity|pesos|2030-10_onward" in concepts
    assert "debt_maturity|pesos|2026-01_2026-12" not in concepts
    assert value(frame7, "debt_maturity|pesos|2026-10_2026-12", "2026Q3", "instant", "MXN", BOOK_3T26) == [
        pytest.approx(35445.571591)]
    old = frame7[(frame7["document"] == BOOK_4T24) & frame7["concept"].str.startswith("debt_maturity")]
    assert set(old["period"]) == {"2024"}


def test_a_maturity_table_whose_year_cannot_be_trusted_is_not_mapped_nor_guessed(cells):
    table = find_tables(cells)
    sheet = int(table[(table["document"] == BOOK_4T25) & table["title"].str.startswith("Perfil")]["sheet_number"].iloc[0])
    # the header's date is not the end of the quarter named in the workbook
    mask = ((cells["document"] == BOOK_4T25) & (cells["sheet_number"] == sheet)
            & (cells["raw_value"] == "Al 31 de diciembre de"))
    assert mask.any()
    changed = normalize_annexes(cells.assign(raw_value=cells["raw_value"].mask(mask, "Al 30 de septiembre de")), "all")
    maturity = changed[changed["concept"].str.startswith("debt_maturity")]
    assert BOOK_4T25 not in set(maturity["document"]) and BOOK_3T26 in set(maturity["document"])
    assert changed.attrs["unclassified_columns"] >= 1
    # the workbook name carries no period
    nameless = normalize_annexes(
        cells.assign(document=cells["document"].mask(cells["document"] == BOOK_4T25, "Tablas anexas.xls")), "all")
    maturity = nameless[nameless["concept"].str.startswith("debt_maturity")]
    assert set(maturity["document"]) == {BOOK_3T26}
    assert nameless.attrs["unclassified_columns"] >= 1


def test_exposure_is_delivered_as_percent_without_currency(frame7):
    (usd,) = share(frame7, "debt_exposure|by_currency|us_dollars", "2025", BOOK_4T25)
    assert usd == pytest.approx(83.99342021770898)  # the published cell is 0.8399342021770898
    assert round(usd) == 84  # the inventory's "84 % in USD"
    rows = frame7[frame7["concept"].str.startswith("debt_exposure")]
    assert set(rows["unit"]) == {"percent"} and rows["currency"].isna().all()
    assert set(rows["period_type"]) == {"instant"}
    assert share(frame7, "debt_exposure|by_currency|us_dollars", "2024", BOOK_4T25) == [pytest.approx(77.85284775158705)]
    assert share(frame7, "debt_exposure|fixed_rate|total", "2025", BOOK_4T25) == [pytest.approx(82.47409772325976)]
    assert share(frame7, "debt_exposure|floating_rate|total", "2025", BOOK_4T25) == [pytest.approx(17.525902276740238)]
    assert share(frame7, "debt_exposure|by_currency|total", "2025", BOOK_4T25) == [pytest.approx(100.0)]
    label = frame7[(frame7["concept"] == "debt_exposure|by_currency|us_dollars") & (frame7["document"] == BOOK_4T25)]
    assert label["original_label"].iloc[0] == "Dólares de E.U.A. | Por moneda"
    assert "Total | A tasa fija" in set(rows["original_label"])
    assert not rows["derived"].any()


def test_exposure_reads_each_column_with_its_own_closing_date(frame7):
    # 3T26 prints 31 Dec 2025 and 30 Sep 2026 side by side
    assert share(frame7, "debt_exposure|by_currency|us_dollars", "2025", BOOK_3T26) == [pytest.approx(83.99342021770898)]
    assert share(frame7, "debt_exposure|by_currency|us_dollars", "2026Q3", BOOK_3T26) == [pytest.approx(84.21949833288606)]
    quarter = frame7[(frame7["document"] == BOOK_3T26) & (frame7["period"] == "2026Q3")
                     & frame7["concept"].str.startswith("debt_exposure")]
    assert set(quarter["date"].dt.strftime("%Y-%m-%d")) == {"2026-09-30"}


def test_exposure_without_currency_is_deduplicated_by_the_latest_policy(cells):
    latest = normalize_annexes(cells, "latest")
    rows = latest[(latest["concept"] == "debt_exposure|by_currency|us_dollars") & (latest["period"] == "2025")]
    assert len(rows) == 1  # 4T25D and 3T26 both print 31 Dec 2025: only the later annex stays
    assert rows["document"].iloc[0] == BOOK_3T26
    assert rows["value"].iloc[0] == pytest.approx(83.99342021770898)
    everything = normalize_annexes(cells, "all")
    assert len(everything[(everything["concept"] == "debt_exposure|by_currency|us_dollars")
                          & (everything["period"] == "2025")]) == 2


def test_f7_rows_follow_the_unified_schema(frame7):
    validate_frame(frame7)
    assert not frame7["concept"].str.startswith("calc_").any()


def test_f7_tables_are_found_when_sheet_numbers_change(tmp_path):
    (tmp_path / "plain").mkdir()
    (tmp_path / "shifted").mkdir()
    plain, shifted = tmp_path / "plain" / BOOK_4T25, tmp_path / "shifted" / BOOK_4T25
    plain.write_bytes(book_bytes(BOOK_4T25))
    shifted.write_bytes(book_bytes(BOOK_4T25, renumber=True))
    a = normalize_annexes(extract_annexes([plain])[0], "all")
    b = normalize_annexes(extract_annexes([shifted])[0], "all")
    keep = ["concept", "period", "period_type", "currency", "value", "original_label"]
    f7 = a[a["concept"].str.startswith(("debt_maturity", "debt_exposure")) | (a["concept"] == "income_tax")]
    assert len(f7) == 56 and a[keep].equals(b[keep])


# ---- catalog --------------------------------------------------------------------------------

def test_annex_catalog_uses_english_names_and_keeps_the_inventory_name():
    catalog = load_annex_catalog()
    assert len(catalog) == len(ANNEX_CONCEPTS) == 70
    names = [c.canonical_name for c in ANNEX_CONCEPTS]
    assert len(names) == len(set(names))
    assert all(n.isascii() and n == n.lower() and " " not in n for n in names)
    assert get_annex_concept("federal_government_contributions").inventory_name == "AportacionesGF"
    assert get_annex_concept("ebitda").note.startswith("the EBITDA reported by Pemex")
    with pytest.raises(KeyError):
        get_annex_concept("nope")


def test_normalize_text_removes_accents_case_and_footnote_marks():
    assert normalize_text("  Información  por Segmentos (1) ") == "informacion por segmentos"


# ---- public API: no setup, from the cache -----------------------------------------------------

@pytest.fixture
def cache(tmp_path):
    """A cache that already holds the page and two annexes, as after a first download."""
    folder = tmp_path / "cache" / "pemex_annexes"
    folder.mkdir(parents=True)
    (folder / "resultados_page.html").write_text(PAGE, encoding="utf-8")
    (folder / BOOK_4T25).write_bytes(book_bytes(BOOK_4T25))
    (folder / BOOK_3T26).write_bytes(book_bytes(BOOK_3T26))
    return tmp_path / "cache"


def test_pemex_annexes_is_available_with_no_setup():
    table = pm.sources().set_index("key")
    assert table.loc["pemex_annexes", "status"] == "available"
    assert bool(table.loc["pemex_annexes", "requires_setup"]) is False


def test_financials_from_the_annexes_asks_nothing(monkeypatch, cache):
    monkeypatch.setattr(sys, "stdin", None)  # nobody to ask
    monkeypatch.setattr("builtins.input", lambda *a: pytest.fail("a question was asked"))
    frame = pm.financials(sources=["pemex_annexes"], cache_dir=cache,
                          annexes=[BOOK_4T25, BOOK_3T26], from_year=2025, to_year=2025)
    validate_frame(frame)
    assert set(frame["document"]) <= {BOOK_4T25, BOOK_3T26}
    assert (frame["date"].dt.year == 2025).all()
    assert [billions(v) for v in value(frame, "total_financial_debt", "2025", "instant")] == [1531.3]


def test_default_sources_combine_the_sec_and_the_annexes(cache, companyfacts_path):
    from pypemex.sources.edgar import companyfacts_path as cached_json

    target = cached_json(cache)
    target.parent.mkdir(parents=True)
    target.write_bytes(companyfacts_path.read_bytes())
    both = pm.financials(name="Test Organization", email="someone-unique-7431" + "@" + "example.org",
                         cache_dir=cache, annexes=[BOOK_4T25])
    validate_frame(both)
    assert {"SEC EDGAR XBRL companyfacts (CIK 932782)", "Pemex annexes (pemex.com, Excel)"} == set(both["source"])


def test_declining_the_sec_still_returns_the_annexes(monkeypatch, cache, capsys):
    class Terminal:
        def isatty(self):
            return True

    answers = iter(["N"])
    monkeypatch.setattr(sys, "stdin", Terminal())
    monkeypatch.setattr("builtins.input", lambda *a: next(answers))
    frame = pm.financials(cache_dir=cache, annexes=[BOOK_4T25])
    assert set(frame["source"]) == {"Pemex annexes (pemex.com, Excel)"}
    assert "coming in later versions" not in capsys.readouterr().out


def test_unknown_annex_name_is_an_error(cache):
    with pytest.raises(ValueError, match="not listed"):
        pm.financials(sources=["pemex_annexes"], cache_dir=cache, annexes=["Anexos 9T99.xls"])


def test_raw_cells_tables_and_coverage_functions(cache):
    raw = pm.pemex_annexes_raw_cells(annexes=[BOOK_4T25], cache_dir=cache)
    assert list(raw.columns) == list(ANNEX_RAW_COLUMNS) and not raw.empty
    tables = pm.pemex_annexes_tables(annexes=[BOOK_4T25], cache_dir=cache)
    assert "Deuda financiera consolidada total" in set(tables["title"])
    report = pm.pemex_annexes_coverage_report(annexes=[BOOK_4T25], cache_dir=cache)
    assert report.iloc[0]["sheets_read"] == 35


# ---- F22: operations, ratio and cost tables; each concept against a figure the audited annex publishes ----------------
# (period, period_type, currency, unit, value, cell of Anexos 4T25D.xls); the fixture sheets are copies of the real cells.

F22_FIGURES = {
    "total_hydrocarbons_production": ("2025", "annual", None, "Mbpced", 2363.0404802274, "I9"),
    "heavy_crude_production": ("2024", "annual", None, "Mbd", 921.715767789617, "H9"),
    "natural_gas_production_total": ("2025", "annual", None, "MMpcd", 3677.08856569315, "I8"),
    "seismic_3d_surveyed": ("2025", "annual", None, "km2", 1915.36, "I9"),
    "wells_completed": ("2025", "annual", None, "wells", 78.0, "I8"),
    "drilling_rigs_in_operation": ("2025Q4", "quarter", None, "rigs", 32.0, "D9"),
    "crude_oil_processed": ("2025", "annual", None, "Mbd", 1013.8171397424651, "I8"),
    "petroleum_products_production": ("2025", "annual", None, "Mbd", 1057.168155089107, "I8"),
    "natural_gas_processed": ("2025", "annual", None, "MMpcd", 2144.932507769866, "I8"),
    "petrochemicals_production_total": ("2025", "annual", None, "Mt", 1198.2448116189998, "I8"),
    "deer_park_total_processed": ("2025Q4", "quarter", None, "Mbd", 197.67899999999997, "D9"),
    "greenhouse_gas_emissions": ("2025", "annual", None, "MMt", 68.370620481162, "I10"),
    "sulfur_oxides_emissions": ("2025", "annual", None, "Mt", 1342.686767656, "I11"),
    "exploration_production_sales_per_boe": ("2025", "annual", "MXN", "MXN/boe", 388.2586769765047, "D9"),
    "domestic_dry_gas_sales_volume": ("2025", "annual", None, "MMpcd", 1225.6033111091, "I8"),
    "crude_export_volume": ("2025", "annual", None, "Mbd", 580.6207999999999, "I8"),
    "dry_gas_import_volume": ("2025", "annual", None, "MMpcd", 843.119922945113, "I8"),
    "mexican_blend_price": ("2025", "annual", "USD", "USD/b", 61.1110822704118, "I8"),
    "ebitda_to_sales_ratio": ("2025", "annual", None, "ratio", 0.18586918362448868, "H12"),
    "working_capital": ("2025", "instant", "MXN", "millions", -530541.0192908567, "D10"),
    "domestic_gasoline_sales_income": ("2025", "annual", "MXN", "millions", 461340.3204791895, "J13"),
    "operating_costs_and_expenses": ("2025", "annual", "MXN", "millions", 1479358.2228860722, "J9"),
    "products_for_resale_purchases": ("2025Q4", "quarter", "MXN", "millions", 116022.48337382998, "D12"),
    "crude_production_by_block_total": ("2025Q4", "quarter", None, "Mbd", 1647.78277401087, "P9"),
    "natural_gas_production_by_asset_total": ("2025Q4", "quarter", None, "MMpcd", 4790.399262086956, "P9"),
}


@pytest.mark.parametrize("concept", sorted(F22_FIGURES))
def test_f22_concept_matches_the_published_figure_of_the_audited_annex(cells, concept):
    period, period_type, currency, unit, expected, cell = F22_FIGURES[concept]
    frame = normalize_annexes(cells, "all")
    rows = frame[(frame["concept"] == concept) & (frame["document"] == BOOK_4T25) & (frame["period"] == period)
                 & (frame["period_type"] == period_type)]
    if currency:
        rows = rows[rows["currency"] == currency]
    (row,) = rows.itertuples()
    assert row.value == pytest.approx(expected, rel=1e-12)
    assert row.unit == unit and (row.currency == currency if currency else pd.isna(row.currency))
    assert row.page_or_table.endswith(f"| {cell}")


def test_f22_every_new_concept_has_a_figure_and_a_ratio_is_not_turned_into_a_percent():
    new = {c.canonical_name for c in ANNEX_CONCEPTS[45:]}
    assert new == set(F22_FIGURES) and len(new) == 25  # the cap of the mission is 30
    assert get_annex_concept("ebitda_to_sales_ratio").unit == "ratio"  # the fraction as printed (F7 shares: percent)


def test_f22_a_row_that_repeats_per_block_is_read_in_the_block_asked_for(cells):
    """'Gasolinas' is read after 'Ventas en México', in the MXN and the USD columns."""
    frame = normalize_annexes(cells, "all")
    rows = frame[(frame["concept"] == "domestic_gasoline_sales_income") & (frame["document"] == BOOK_4T25)]
    assert {r.page_or_table.split("|")[-1].strip()[-2:] for r in rows.itertuples()} == {"13"}
    assert value(frame, "domestic_gasoline_sales_income", "2025", "annual", "USD", BOOK_4T25) == [
        pytest.approx(25677.52121865393)]


def test_f22_unit_in_the_header_wins_and_per_boe_columns_are_read_in_both_currencies(cells):
    frame = normalize_annexes(cells, "all")
    rows = frame[frame["concept"] == "exploration_production_sales_per_boe"]
    got = {(r.document, r.period, r.period_type, r.currency, r.unit): r.value for r in rows.itertuples()}
    assert got[(BOOK_4T25, "2025", "annual", "USD", "USD/boe")] == pytest.approx(21.60990482261655)
    # 3T26: "Al 30 de septiembre de" over a ratio is nine months to date
    assert got[(BOOK_3T26, "2026-9M", "cumulative", "MXN", "MXN/boe")] == pytest.approx(205.337, abs=1e-3)
    assert got[(BOOK_3T26, "2026-9M", "cumulative", "USD", "USD/boe")] == pytest.approx(11.509, abs=1e-3)
    assert not [k for k in got if k[0] == BOOK_3T26 and k[1] == "2025"]  # the "-" of the 2025 column is no number


def test_f22_quarter_grid_gives_years_then_quarters_as_the_table_prints_them(cells):
    frame = normalize_annexes(cells, "all")
    block = frame[(frame["concept"] == "crude_production_by_block_total") & (frame["document"] == BOOK_4T25)]
    got = {r.period: (r.period_type, r.value) for r in block.itertuples()}
    assert got["2021"] == ("annual", pytest.approx(1756.409724)) and got["2022"][0] == "annual"
    assert got["2023Q1"] == ("quarter", pytest.approx(1872.677479)) and got["2025Q4"][0] == "quarter"
    assert len(got) == 14 and "2023" not in got  # the table has no annual column from 2023 on
    assets = frame[(frame["concept"] == "natural_gas_production_by_asset_total") & (frame["document"] == BOOK_3T26)]
    assert max(assets["period"]) == "2026Q3"
    assert value(frame, "natural_gas_production_by_asset_total", "2026Q3", "quarter", None, BOOK_3T26) == []  # no currency: NaN
    assert list(assets[assets["period"] == "2026Q3"]["value"]) == [pytest.approx(5016.631702, abs=1e-6)]


def test_f22_quarter_grid_whose_years_are_one_behind_its_file_is_not_mapped(books):
    """1T26 and 3T26 print the production-by-block table with every year one behind its data (docs/known_differences.md).
    The same sheet under a 1T26 name has its last labelled quarter (2025Q4) away from the file's (2026Q1): nothing is
    mapped, the table is counted, and the years are not corrected."""
    sheet = next((name, rows) for name, rows in _sample()[BOOK_4T25] if name == "F22-4")
    as_1t26 = books / "Anexos 1T26.xls"
    as_1t26.write_bytes(build_xls([sheet]))
    frame = normalize_annexes(extract_annexes([as_1t26])[0], "all")
    assert frame.empty and frame.attrs["unclassified_columns"] == 1
    as_4t25 = books / "Anexos 4T25D.xls"
    as_4t25.write_bytes(build_xls([sheet]))
    mapped = normalize_annexes(extract_annexes([as_4t25])[0], "all")
    assert (mapped["concept"] == "crude_production_by_block_total").sum() == 14


def test_f22_deer_park_year_to_date_from_20_january_is_not_a_calendar_year(cells):
    frame = normalize_annexes(cells, "all")
    deer = frame[(frame["concept"] == "deer_park_total_processed") & (frame["document"] == BOOK_4T25)]
    assert set(deer["period_type"]) == {"quarter"} and sorted(deer["period"]) == ["2024Q4", "2025Q4"]
    assert frame.attrs["unclassified_columns"] == 2  # the 2024 and 2025 columns "Del 20 de enero al 31 de diciembre"


def test_f22_title_renamed_in_2025_is_one_series_with_equal_2024_figures(books):
    """'Producción de crudo por tipo' (4T24_D) became 'Producción de hidrocarburos líquidos por tipo' (4T25D)."""
    (books / BOOK_4T24).write_bytes(book_bytes(BOOK_4T24))
    frame = normalize_annexes(extract_annexes([books / BOOK_4T24, books / BOOK_4T25])[0], "all")
    heavy = frame[(frame["concept"] == "heavy_crude_production") & (frame["period"] == "2024")
                  & (frame["period_type"] == "annual")]
    assert dict(zip(heavy["document"], heavy["value"])) == {BOOK_4T24: pytest.approx(921.715768),
                                                            BOOK_4T25: pytest.approx(921.715768)}
    titles = " ".join(heavy["page_or_table"])
    assert "crudo por tipo" in titles and "líquidos por tipo" in titles
    emissions = frame[(frame["concept"] == "greenhouse_gas_emissions") & (frame["period"] == "2024")
                      & (frame["period_type"] == "annual")]
    assert dict(zip(emissions["document"], emissions["value"])) == {BOOK_4T24: pytest.approx(57.025947),
                                                                    BOOK_4T25: pytest.approx(57.641081)}  # restated


def test_f22_the_index_sheet_of_4t21d_is_not_a_table(books):
    """Anexos 4T21D has no 'Contenido' title: its index sheet lists the tables and the first listed title was read as
    a table. The sheet is recognised by its name."""
    index = ("Índice", [[None, None, "Índice"], [None, "1", "Principales estadísticas de producción"],
                        [None, "2", "Producción de crudo por tipo"]])
    book = books / "Anexos 4T21D.xls"
    book.write_bytes(build_xls([index]))
    tables = extract_annexes([book])[2]
    assert list(tables["kind"]) == ["index"]


# ---- real download (only with PYPEMEX_RUN_NETWORK=1) ------------------------------------------------

@pytest.fixture
def real_network(monkeypatch):
    monkeypatch.undo()  # undo the offline guard of this module


@pytest.mark.network
def test_real_download_reproduces_control_figures(tmp_path, real_network):
    names = ["Anexos 4T25D.xls", "Anexos 4T24_D.xls", "Anexos 4T22D.xls", "Anexos 4T21D.xls", "Anexos 4T20_D.xls"]
    frame = pm.financials(sources=["pemex_annexes"], cache_dir=tmp_path, annexes=names)
    assert [billions(v) for v in value(frame, "total_financial_debt", "2025", "instant")] == [1531.3]
    assert [billions(v) for v in value(frame, "short_term_debt", "2025", "instant")] == [345.2]
    contributions = {y: [billions(v) for v in value(frame, "federal_government_contributions", str(y), "annual")]
                     for y in range(2019, 2026)}
    assert contributions == {2019: [122.1], 2020: [46.3], 2021: [316.4], 2022: [188.3],
                             2023: [166.6], 2024: [156.5], 2025: [395.3]}
    # F9: loan flows. The inventory's mean net reduction 2019-2025 (section 8) is reproduced by this test's own
    # arithmetic: -principal payments (printed negative) - loans obtained, mean over 7 years, with and without GF.
    def annual(concept):
        return {y: value(frame, concept, str(y), "annual")[0] for y in range(2019, 2026)}

    payments, loans, gf = annual("loan_principal_payments"), annual("loans_obtained"), annual("federal_government_contributions")
    net_reduction = {y: -payments[y] - loans[y] for y in payments}
    assert round(sum(net_reduction.values()) / 7 / 1000, 1) == 66.1
    assert round((sum(net_reduction.values()) - sum(gf.values())) / 7 / 1000, 1) == -132.6
    # F9: D&A and the three cash flows against the 20-F (SEC companyfacts, MXN thousands / 1e3 = millions)
    twenty_f = {  # year: (D&A, investing, financing, repayments, proceeds); 2019 from 4T20_D, 2020 from 4T21D
        2019: (137187.010, -111298.803, 4973.922, 1185042.283, 1167834.946),
        2020: (129631.820, -141139.643, 47224.710, 1151962.147, 1288129.868),
        2021: (133431.365, -262235.558, 99379.591, 1707581.580, 1636216.843),
        2022: (139771.815, -372934.876, 11189.055, 1107159.280, 1064179.416),
        2023: (137555.276, -266971.657, -28762.404, 978854.627, 881401.059),
        2024: (146850.208, -272318.907, -59733.235, 1148872.172, 1056523.887),
    }
    # the annex and the 20-F agree to within 0.06 million (the widest gap: investing 2020, 0.05 million)
    for year, (dna, investing, financing, repayments, proceeds) in twenty_f.items():
        y = str(year)
        assert value(frame, "depreciation_and_amortisation", y, "annual") == [pytest.approx(dna, abs=0.06)], y
        assert value(frame, "investing_cash_flow", y, "annual") == [pytest.approx(investing, abs=0.06)], y
        assert value(frame, "financing_cash_flow", y, "annual") == [pytest.approx(financing, abs=0.06)], y
        assert value(frame, "loan_principal_payments", y, "annual") == [pytest.approx(-repayments, abs=0.06)], y
        assert value(frame, "loans_obtained", y, "annual") == [pytest.approx(proceeds, abs=0.06)], y
    # F5 concepts, audited 4T25D as published (inventory section 8)
    for concept, year, expected in (("total_equity", "2024", -1.98), ("total_equity", "2025", -1.91)):
        assert round(value(frame, concept, year, "instant")[0] / 1e6, 2) == expected
    (assets,) = value(frame, "current_assets", "2025", "instant")
    (liabilities,) = value(frame, "current_liabilities", "2025", "instant")
    assert round(assets / liabilities, 2) == 0.49
    (net,) = value(frame, "net_result", "2024", "annual")
    (revenue,) = value(frame, "total_sales_and_services_income", "2024", "annual")
    assert round(net / revenue * 100, 1) == -46.7
    assert [billions(v) for v in value(frame, "foreign_exchange_result", "2024", "annual")] == [-304.5]
    assert [billions(v) for v in value(frame, "profit_duties_and_welfare_duty_paid", "2025", "annual")] == [-179.7]
    # F6 concepts, audited 4T25D as published (no inventory control figure exists for them)
    assert value(frame, "shared_profit_duty", "2024", "annual") == [pytest.approx(127499.009374)]
    assert value(frame, "hydrocarbon_extraction_duty", "2024", "annual") == [pytest.approx(45279.79719)]
    assert value(frame, "hydrocarbon_exploration_duty", "2024", "annual") == [pytest.approx(2549.28555912)]
    assert value(frame, "interest_expense", "2025", "annual") == [pytest.approx(-149980.62553500777)]
    assert value(frame, "interest_income", "2025", "annual") == [pytest.approx(11918.617325478384)]
    assert value(frame, "derivative_instruments_result", "2025", "annual") == [pytest.approx(21587.902867779987)]
    assert value(frame, "debt_derivatives_mark_to_market", "2025", "instant") == [pytest.approx(-63571.86473217995)]
    # F7: maturities, exposure and income tax, audited 4T25D as published
    assert [billions(v) for v in value(frame, "debt_maturity|total|total", "2025", "instant")] == [1531.3]
    first_year = (value(frame, "debt_maturity|pesos|2026-01_2026-12", "2025", "instant")[0]
                  + value(frame, "debt_maturity|other_currencies|2026-01_2026-12", "2025", "instant")[0])
    assert billions(first_year) == 345.2  # V1; the sum is made by the test, not by the library
    usd = frame[(frame["concept"] == "debt_exposure|by_currency|us_dollars") & (frame["period"] == "2025")]
    assert [round(v) for v in usd["value"]] == [84]
    assert value(frame, "income_tax", "2024", "annual") == [pytest.approx(2338.674831279325)]
    assert value(frame, "income_tax", "2025", "annual") == [pytest.approx(2194.395049368852)]
    (ebitda,) = value(frame, "ebitda", "2025", "annual")
    (debt,) = value(frame, "total_financial_debt", "2025", "instant")
    assert round(debt / ebitda, 2) == 5.39
    manifest = read_manifest(tmp_path / "manifest.jsonl")
    assert all(len(e.sha256) == 64 for e in manifest)


@pytest.mark.network
def test_real_download_reproduces_the_f10_annex_gaps(tmp_path, real_network):
    """I71, I72, I84 and I49 against the real annexes (audited 4T22D, 4T24_D, 4T25D; unaudited 3T26)."""
    names = ["Anexos 4T25D.xls", "Anexos 4T24_D.xls", "Anexos 4T23_D.xlsx", "Anexos 4T22D.xls", "Anexos 3T26.xls"]
    # "all": each year is read from its own annex, as the dashboard does (the default keeps the newest one)
    frame = pm.financials(sources=["pemex_annexes"], cache_dir=tmp_path, annexes=names, version_policy="all")

    def of(book, concept, period, period_type):
        (v,) = value(frame, concept, period, period_type, document=book)
        return v

    # I71: 'Clientes externos' of the year's own annex (the dashboard takes each year from its own 4T annex)
    assert of("Anexos 4T25D.xls", "segment_external_sales|exploration_and_production", "2025", "annual") == pytest.approx(222212.02875704)
    assert round(of("Anexos 4T24_D.xls", "segment_external_sales|exploration_and_production", "2024", "annual") * 1e6) == 347_550_311_888
    assert round(of("Anexos 4T22D.xls", "segment_external_sales|exploration_and_production", "2022", "annual") * 1e6) == 580_722_598_546
    # I72: the 2022 fuel incentive, only in Transformación Industrial and in the Total column
    assert round(of("Anexos 4T22D.xls", "segment_fuel_incentive|total", "2022", "annual") * 1e6) == 111_863_956_131
    assert of("Anexos 4T22D.xls", "segment_fuel_incentive|industrial_transformation", "2022", "annual") == pytest.approx(111863.95613118928)
    # I84: V1..V4 (annex buckets, pesos + other currencies, summed by the test) against the financial statements
    def bucket(book, year, label):
        return sum(of(book, f"debt_maturity|{block}|{label}", year, "instant") for block in ("pesos", "other_currencies"))

    for label, expected in (("2026-01_2026-12", 345227.971), ("2027-01_2027-12", 84555.621),
                            ("2028-01_2028-12", 158916.761), ("2029-01_2029-12", 99401.877)):
        assert bucket("Anexos 4T25D.xls", "2025", label) == pytest.approx(expected, abs=0.002), label
    for label, expected in (("2025-01_2025-12", 425218.517), ("2026-01_2026-12", 320150.123),
                            ("2027-01_2027-12", 153134.281), ("2028-01_2028-12", 113244.101)):
        assert bucket("Anexos 4T24_D.xls", "2024", label) == pytest.approx(expected, abs=0.002), label
    assert bucket("Anexos 4T25D.xls", "2025", "2030-01_onward") == pytest.approx(141672.702 + 701523.158, abs=0.003)
    # 2023 (notes of the 2024 financial statements): V1 also holds the already-due row 'year_2023'
    past_due = of("Anexos 4T23_D.xlsx", "debt_maturity|other_currencies|year_2023", "2023", "instant")
    assert bucket("Anexos 4T23_D.xlsx", "2023", "2024-01_2024-12") + past_due == pytest.approx(477221.594, abs=0.002)
    for label, expected in (("2025-01_2025-12", 115915.343), ("2026-01_2026-12", 177380.059),
                            ("2027-01_2027-12", 128553.270)):
        assert bucket("Anexos 4T23_D.xlsx", "2023", label) == pytest.approx(expected, abs=0.002), label
    assert bucket("Anexos 4T23_D.xlsx", "2023", "2028-01_onward") == pytest.approx(85575.793 + 809824.298, abs=0.003)
    # I49: the five concepts of the year-to-date table, 3T26
    for concept, (y2025, y2026) in {
            "total_sales_and_services_income": (1166091.081, 1362917.604), "operating_income": (39603.410, 222580.146),
            "ebitda": (258701.606, 385842.065), "net_result": (-45054.993, -38763.657),
            "operating_cash_flow": (155651.901, 171325.368)}.items():
        assert of("Anexos 3T26.xls", concept, "2025-9M", "cumulative") == pytest.approx(y2025, abs=0.001), concept
        assert of("Anexos 3T26.xls", concept, "2026-9M", "cumulative") == pytest.approx(y2026, abs=0.001), concept


F22_BOOKS = ["Anexos 4T19D.xls", "Anexos 4T20_D.xls", "Anexos 4T21D.xls", "Anexos 4T22D.xls", "Anexos 4T23_D.xlsx", "Anexos 4T24_D.xls", "Anexos 4T25D.xls", "Anexo 4T25.xls", "Anexos 1T25.xls", "Anexos 2T25.xls", "Anexos_3T25.xls", "Anexos 1T26.xls", "Anexos 2T26.xls", "Anexos 3T26.xls"]   # the 14 default annexes of F22; F25 added the ten annual annexes before 2019


@pytest.mark.network
def test_real_download_f22_coverage_and_figures_of_the_fourteen_default_annexes(tmp_path, real_network):
    """F22 against the real annexes: 472 of 478 tables mapped, the six that are not, and figures of the audited 4T25D."""
    report = pm.pemex_annexes_coverage_report(annexes=F22_BOOKS, cache_dir=tmp_path)
    assert report["tables_detected"].sum() == 478 and report["tables_mapped"].sum() == 473  # 472 before F27
    left = {row.document: row.unmapped_titles for row in report.itertuples() if row.tables_unmapped}
    # F27 reads every row of the Deer Park table, so 4T22D has no unmapped table any more
    assert set(left) == {"Anexo 4T25.xls", "Anexos 1T26.xls", "Anexos 3T26.xls", "Anexos 4T23_D.xlsx"}
    assert left["Anexos 1T26.xls"] == left["Anexos 3T26.xls"] == "Producción de hidrocarburos líquidos por bloques"
    assert left["Anexos 4T23_D.xlsx"] == "Operating Offshore Platforms"
    frame = pm.financials(sources=["pemex_annexes"], annexes=F22_BOOKS, cache_dir=tmp_path, version_policy="all")
    for concept, (period, period_type, currency, unit, expected, _cell) in F22_FIGURES.items():
        rows = frame[(frame["concept"] == concept) & (frame["document"] == BOOK_4T25) & (frame["period"] == period)
                     & (frame["period_type"] == period_type)]
        if currency:
            rows = rows[rows["currency"] == currency]
        assert list(rows["value"]) == [pytest.approx(expected, rel=1e-12)], concept
    # the 1T26 and 3T26 block tables are not mapped, so the default delivery keeps the audited 2022 figure
    latest = pm.financials(sources=["pemex_annexes"], cache_dir=tmp_path)
    (block_2022,) = latest[(latest["concept"] == "crude_production_by_block_total")
                           & (latest["period"] == "2022")]["value"]
    assert block_2022 == pytest.approx(1784.584471, abs=1e-6)
    # every quarter-grid table ends on the quarter of its own file
    quarters = frame[(frame["period_type"] == "quarter") & frame["concept"].isin(
        ["crude_production_by_block_total", "natural_gas_production_by_asset_total"])]
    for document, rows in quarters.groupby("document"):
        quarter, year = re.search(r"(\d)T[_ ]?(\d{2})", document).groups()
        assert max(rows["period"]) == f"20{year}Q{quarter}", document
