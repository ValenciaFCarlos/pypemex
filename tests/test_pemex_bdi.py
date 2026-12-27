"""Pemex BDI pilot: annual tables of ebdi.pemex.com. No network except the marked test.

Fixtures: excerpts of the eight CSV files exported by the BDI (tests/fixtures/bdi: the layout lines, the notes and
the rows an indicator reads; not whole files) and the recorded tree of the menu. The control
figures below were typed by hand from two other places, not from the library: the annex 'Anexos 4T25D.xls'
(sheet 16, 'Volumen de exportaciones', row 'Crudo (Mbd)') and the CSV files of the project this library comes
from (datos_originales, the same eight tables downloaded by hand on 2026-12-01).
"""
import os
import json
import json
import socket
import urllib.error
import warnings
from datetime import date
from pathlib import Path

import pytest

import pypemex as pm
from pypemex.extract.pemex_bdi import BdiFormatError, catalog_entries, extract_bdi_table, slug
from pypemex.normalize.pemex_bdi import PARTIAL_YEAR_NOTE, currency_of, normalize_bdi
from pypemex.schema import ATTRIBUTION_PEMEX, validate_frame
from pypemex.sources.edgar import RateLimiter
from pypemex.sources.manifest import read_manifest, sha256_file
from pypemex.sources.pemex_bdi import (
    BDI_TABLES,
    TREE_ROOTS,
    BdiDownloadError,
    fetch_bdi_table,
    fetch_bdi_tree,
    options_form,
    table_url,
)
from pypemex.sources.registry import AVAILABLE_KEYS

FIXTURES = Path(__file__).parent / "fixtures" / "bdi"
REFERENCE_DIR = os.environ.get("PYPEMEX_REFERENCE_DIR")  # see docs/reference_data.md
OLD_PROJECT = Path(REFERENCE_DIR or "PYPEMEX_REFERENCE_DIR-not-set") / "datos_originales" / "producción"


def fixture_text(code):
    return (FIXTURES / f"{code}_annual_2019_2026.csv").read_text(encoding="utf-8")


def cells_of(code):
    return extract_bdi_table(fixture_text(code), code, f"{code}.csv")


def value(cells, concept, year):
    found = [c.value for c in cells if c.concept == concept and c.year == year]
    assert len(found) == 1, (concept, year, found)
    return found[0]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture
def no_wait():
    return RateLimiter(clock=lambda: 0.0, sleep=lambda s: None)


# ---- extraction: the eight tables ------------------------------------------------------------------

def test_the_eight_tables_are_read_and_have_their_unit():
    units = {"INDI01": "miles de barriles diarios", "INDI04": "miles de barriles diarios",
             "INDI05": "miles de barriles diarios", "INDI06": "millones de pesos",
             "INDI07": "miles de barriles diarios", "INDI08": "millones de dólares",
             "INDI09": "dólares por barril", "INDI12": "miles de barriles diarios"}
    assert set(units) == set(BDI_TABLES)
    for code, unit in units.items():
        cells = cells_of(code)
        assert {c.year for c in cells} == set(range(2019, 2027))
        assert unit in {c.unit for c in cells}
        assert all(c.cvecua == code and c.value == c.value for c in cells)


def test_control_figures_of_the_pilot_i88_equal_the_annex_and_the_old_project():
    """Crude export volume (INDI07, I88). 2024 and 2025 equal the annex 4T25D row 'Crudo (Mbd)' and its types."""
    cells = cells_of("INDI07")
    # annex 4T25D, sheet 16, columns 'Del 1 de enero al 31 de diciembre' 2024 / 2025 (mbd, as printed)
    annex = {"total": (806.126765027322, 580.6207999999999), "istmo": (231.414196721311, 114.79882739726),
             "olmeca": (42.6149180327869, 74.3084876712328), "zapoteco": (55.069631147541, 14.2580082191781),
             "maya": (477.028019125683, 377.255476712329)}
    for key, (y2024, y2025) in annex.items():
        assert value(cells, f"bdi|INDI07|{key}", 2024) == pytest.approx(y2024, abs=1e-9), key
        assert value(cells, f"bdi|INDI07|{key}", 2025) == pytest.approx(y2025, abs=1e-9), key
    # the old project's CSV (typed from its file)
    assert value(cells, "bdi|INDI07|total", 2019) == pytest.approx(1103.3339534246575, abs=1e-9)
    assert value(cells, "bdi|INDI07|total", 2026) == pytest.approx(347.65596712328767, abs=1e-9)


def test_imports_lpg_and_fuel_oil_equal_the_annex_but_gasolines_and_diesel_do_not():
    """INDI12 (I91) against annex 4T25D sheet 17 'Volumen de importaciones', years 2024 and 2025 (typed by hand)."""
    cells = cells_of("INDI12")
    annex = {"gas_licuado": (82.0110601568389, 83.4764194312548), "combustoleo": (0.600166775956284, 4.11033692328767)}
    for key, (y2024, y2025) in annex.items():
        assert value(cells, f"bdi|INDI12|{key}", 2024) == pytest.approx(y2024, abs=1e-6), key
        assert value(cells, f"bdi|INDI12|{key}", 2025) == pytest.approx(y2025, abs=1e-6), key
    # Not equal (the annex prints 138.296 / 81.438 for diesel and 396.873 / 343.776 for automotive gasolines):
    assert value(cells, "bdi|INDI12|diesel", 2025) != pytest.approx(81.4382726027397, abs=0.1)
    assert value(cells, "bdi|INDI12|gasolinas", 2025) != pytest.approx(343.77625349589, abs=0.1)


# ---- one test per table: the old project's file and, where one exists, the annex -------------------------

OLD_KEYS = json.loads((FIXTURES / "old_project_key_values.json").read_text(encoding="utf-8"))["tables"]

# Annex 4T25D (audited), 'Del 1 de enero al 31 de diciembre' 2024 / 2025, typed by hand from the sheet:
# (table, printed BDI row label, annex sheet and row, 2024, 2025). The annex rounds some figures at the
# 7th decimal, hence the tolerance. Tables with no row here (INDI06, INDI08) have no published figure:
# their control is "equal to the dashboard's file".
ANNEX = [
    ("INDI01", "Total Hidrocarburos líquidos de PEP (con socios) (a)", "sheet 1 'Hidrocarburos líquidos (Mbd)'",
     1759.04526400273, 1635.48571310411),
    ("INDI01", "Total Hidrocarburos Líquidos de PEP (sin socios) (c)", "sheet 1 'Producción de PEMEX'",
     1741.06315180328, 1618.54135306027),
    ("INDI01", "Pesado", "sheet 2 'Pesado'", 921.715767789617, 816.566350531507),
    ("INDI04", "Diesel (2)", "sheet 10 'Diésel'", 179.974010008197, 227.802820720548),
    ("INDI04", "Combustóleo", "sheet 10 'Combustóleo'", 271.41453481694, 208.211895383562),
    ("INDI05", "Total productos petrolíferos", "sheet 15 'Petrolíferos (Mbd)'", 1315.5862826531063, 1303.7745479554699),
    ("INDI05", "Gas natural (3)", "sheet 15 'Gas seco (MMpcd)'", 1335.50969894528, 1225.6033111091),
    ("INDI07", "Total", "sheet 16 'Crudo (Mbd)'", 806.126765027322, 580.6207999999999),
    ("INDI07", "Maya b", "sheet 16 'Maya'", 477.028019125683, 377.255476712329),
    ("INDI07", "Istmo a", "sheet 16 'Istmo'", 231.414196721311, 114.79882739726),
    ("INDI07", "Olmeca", "sheet 16 'Olmeca'", 42.6149180327869, 74.3084876712328),
    ("INDI07", "Zapoteco", "sheet 16 'Zapoteca'", 55.069631147541, 14.2580082191781),
    ("INDI09", "Total", "sheet 18 'Mezcla mexicana (USD/b)'", 70.5653004743088, 61.1110822704118),
    ("INDI12", "Gas licuado a", "sheet 17 'GLP'", 82.0110601568389, 83.4764194312548),
    ("INDI12", "Combustóleo", "sheet 17 'Combustóleo'", 0.600166775956284, 4.11033692328767),
    ("INDI12", "Gas natural  (MMpcd) d", "sheet 17 'Gas seco (MMpcd)'", 737.747392235058, 843.119922945113),
]


def by_label(cells, label):
    return {c.year: c.value for c in cells if c.label == label}


@pytest.mark.parametrize("code", sorted(BDI_TABLES))
def test_each_table_equals_the_old_projects_file_on_its_key_rows(code):
    """Control: equal to the dashboard's file (2019, 2024, 2025 and the partial 2026; N/D stays no row)."""
    cells = cells_of(code)
    assert set(OLD_KEYS) == set(BDI_TABLES)
    for label, years in OLD_KEYS[code].items():
        got = by_label(cells, label)
        assert got or set(years.values()) == {"N/D"}, (code, label)
        for year, printed in years.items():
            if printed == "N/D":
                assert int(year) not in got, (code, label, year)
            else:
                assert got[int(year)] == pytest.approx(float(printed), abs=1e-9), (code, label, year)


@pytest.mark.parametrize("code,label,where,y2024,y2025", ANNEX)
def test_published_annex_figures_equal_the_bdi_row(code, label, where, y2024, y2025):
    got = by_label(cells_of(code), label)
    assert got[2024] == pytest.approx(y2024, abs=1e-5), (code, label, where)
    assert got[2025] == pytest.approx(y2025, abs=1e-5), (code, label, where)


@pytest.mark.parametrize("code", sorted(BDI_TABLES))
def test_each_table_in_long_format_has_one_row_per_figure_and_marks_the_partial_year(code):
    cells = cells_of(code)
    frame = normalize_bdi(cells, partial_year=2026)
    validate_frame(frame)
    assert len(frame) == len(cells) and not frame.duplicated(["concept", "period"]).any()
    assert set(frame["period_type"]) == {"annual"} and not frame["derived"].any()
    assert frame.attrs["partial_periods"] == ["2026"]
    partial = frame["page_or_table"].str.contains(PARTIAL_YEAR_NOTE, regex=False)
    assert partial.equals(frame["period"] == "2026")
    clean = normalize_bdi(cells)  # no partial year asked: nothing is marked
    assert clean.attrs["partial_periods"] == [] and not clean["page_or_table"].str.contains("partial").any()
    assert (clean["value"].to_numpy() == frame["value"].to_numpy()).all()  # the mark changes no number


@pytest.mark.skipif(not OLD_PROJECT.exists(), reason="set PYPEMEX_REFERENCE_DIR to the folder with the earlier hand-downloaded reference data (docs/reference_data.md)")
@pytest.mark.parametrize("code", sorted(BDI_TABLES))
def test_the_excerpts_agree_with_the_whole_old_files(code):
    """Every figure of an excerpt is the same cell (label, year, value, unit) of the whole file the old project holds."""
    whole = extract_bdi_table(next(OLD_PROJECT.glob(f"*_{code}_*.csv")), code)
    known = {(c.concept, c.year): (c.label, c.value, c.unit) for c in whole}
    for c in cells_of(code):
        assert known[(c.concept, c.year)] == (c.label, c.value, c.unit), (code, c.concept, c.year)


def test_no_data_is_not_a_row_and_nothing_is_filled_in():
    cells = cells_of("INDI07")
    assert not [c for c in cells if c.concept == "bdi|INDI07|olmeca" and c.year < 2023]  # N/D until 2022
    assert not [c for c in cells if "africa" in c.concept]  # Africa is N/D every year


def test_sections_and_footnote_marks_in_the_concepts_but_the_label_stays_as_printed():
    cells = cells_of("INDI07")
    labels = {c.concept: c.label for c in cells}
    assert labels["bdi|INDI07|istmo"] == "Istmo a"            # printed label keeps the footnote mark
    assert labels["bdi|INDI07|por_region|lejano_oriente"] == "Lejano Oriente c"
    assert labels["bdi|INDI07|por_region|america"] == "América"
    prod = {c.concept for c in cells_of("INDI01")}
    assert "bdi|INDI01|por_tipo|pesado" in prod and "bdi|INDI01|por_regiones|marinas" in prod
    assert "bdi|INDI01|total_hidrocarburos_liquidos_de_pemex_pep_ptri" in prod  # closes both sections


def test_units_printed_in_the_row_and_the_row_with_no_unit():
    imports = {c.concept: c.unit for c in cells_of("INDI12")}
    assert imports["bdi|INDI12|gas_natural"] == "MMpcd" and imports["bdi|INDI12|petroquimicos"] == "Mt"
    assert imports["bdi|INDI12|gasolinas"] == "miles de barriles diarios"
    sales = {c.concept: c.unit for c in cells_of("INDI05")}
    assert sales["bdi|INDI05|gas_natural"] == ""  # the table prints no unit for natural gas


def test_a_layout_that_is_not_recognised_is_refused_not_guessed():
    text = fixture_text("INDI08")
    with pytest.raises(BdiFormatError, match="not 'OBSERVADO-ANUAL'"):
        extract_bdi_table(text.replace("OBSERVADO-ANUAL", "OBSERVADO-MENSUAL"), "INDI08")
    with pytest.raises(BdiFormatError, match="no annual header"):
        extract_bdi_table(text.replace('"I/2019"', '"Ene/2019"'), "INDI08")
    with pytest.raises(BdiFormatError, match="not a number"):
        extract_bdi_table(text.replace("22361.36253148", "22,361"), "INDI08")
    with pytest.raises(BdiFormatError, match="not unique"):
        extract_bdi_table(text.replace('"    Maya b"', '"    Istmo a"'), "INDI08")
    with pytest.raises(BdiFormatError, match="no unit line"):
        extract_bdi_table(text.replace('"(millones de dólares)"', '""'), "INDI08")


def test_slug_drops_accents():
    assert slug("Combustóleo (PEP + PTRI)") == "combustoleo_pep_ptri"


# ---- long format -----------------------------------------------------------------------------------

def test_long_format_is_valid_and_carries_the_attribution_and_the_origin_of_each_figure():
    frame = normalize_bdi(cells_of("INDI08"), {"INDI08.csv": "bdi-INDI08-2026-12-21"})
    validate_frame(frame)
    row = frame[(frame["concept"] == "bdi|INDI08|total") & (frame["period"] == "2025")].iloc[0]
    assert row["value"] == pytest.approx(12951.063398999999) and row["unit"] == "millones de dólares"
    assert row["currency"] == "USD" and row["period_type"] == "annual" and not row["derived"]
    assert str(row["date"].date()) == "2025-12-31" and row["source"] == "pemex_bdi"
    assert row["attribution"] == ATTRIBUTION_PEMEX and row["version"] == "bdi-INDI08-2026-12-21"
    assert "cuadro INDI08" in row["page_or_table"] and "I/2025" in row["page_or_table"]
    assert row["original_label"] == "Total"


def test_currency_comes_only_from_the_printed_unit():
    assert (currency_of("millones de pesos"), currency_of("dólares por barril"),
            currency_of("miles de barriles diarios"), currency_of("")) == ("MXN", "USD", "", "")


def test_the_library_does_not_sum_the_total_is_the_printed_one():
    """The five crude types and the printed total differ by what the BDI does not classify; nothing is added here."""
    frame = normalize_bdi(cells_of("INDI07"))
    assert not frame["concept"].str.startswith("calc_").any()
    assert not frame["derived"].any()


# ---- source: the three requests, HEAD before GET ----------------------------------------------------

class FakeResponse:
    def __init__(self, body=b"", headers=None):
        self._body, self.headers = body, headers or {}

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeBdi:
    """The BDI as the live site behaved: open the table, POST the options, export the current table."""

    def __init__(self, csv, content_type="text/csv;charset=UTF-8", page=b"<table id='cuadroTable'></table>"):
        self.csv, self.content_type, self.page, self.calls = csv, content_type, page, []

    def __call__(self, request, timeout=None):
        method, url = request.get_method(), request.full_url
        self.calls.append((method, url.split("do?")[1], request.get_header("User-agent"), request.data))
        if "subAction=applyOptions" in url:
            assert method == "POST"
            return FakeResponse(b"<html></html>", {"Content-Type": "text/html"})
        if "subAction=exportar" in url:
            headers = {"Content-Type": self.content_type, "Content-Length": str(len(self.csv))}
            return FakeResponse(b"" if method == "HEAD" else self.csv, headers)
        if "cvecua=" in url:
            return FakeResponse(b"" if method == "HEAD" else self.page, {"Content-Type": "text/html"})
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)


def csv_bytes(code="INDI08"):
    return fixture_text(code).encode("utf-8")


def test_fetch_follows_open_options_export_with_a_head_before_each_get(tmp_path, no_wait):
    site = FakeBdi(csv_bytes())
    path = fetch_bdi_table("INDI08", 2019, 2026, cache_dir=tmp_path, opener=site, limiter=no_wait)
    assert path == tmp_path / "pemex_bdi" / "INDI08_annual_2019_2026.csv"
    assert path.read_bytes() == csv_bytes()
    assert [(m, u.split("&", 1)[1] if "&" in u else u) for m, u, _, _ in site.calls] == [
        ("HEAD", "cvecua=INDI08"), ("GET", "cvecua=INDI08"),
        ("POST", "subAction=applyOptions"),
        ("HEAD", "subAction=exportar&format=csv"), ("GET", "subAction=exportar&format=csv")]
    assert {agent for _, _, agent, _ in site.calls} == {f"pypemex/{pm.__version__}"}
    posted = site.calls[2][3].decode("ascii")
    assert "periodicidad=12" in posted and "anoini=2019" in posted and "anofin=2026" in posted
    assert "lineaParametros=ANUAL%2C01%2F2019-12%2F2026%2CREALES" in posted


def test_fetch_writes_a_manifest_line_and_does_not_download_twice(tmp_path, no_wait):
    site = FakeBdi(csv_bytes())
    path = fetch_bdi_table("INDI08", 2019, 2026, cache_dir=tmp_path, opener=site, limiter=no_wait)
    entry = read_manifest(tmp_path / "manifest.jsonl")[0]
    assert entry.url == table_url("INDI08", 2019, 2026) and entry.sha256 == sha256_file(path)
    assert entry.version.startswith("bdi-INDI08-")
    before = len(site.calls)
    assert fetch_bdi_table("INDI08", 2019, 2026, cache_dir=tmp_path, opener=site, limiter=no_wait) == path
    assert len(site.calls) == before
    fetch_bdi_table("INDI08", 2019, 2026, cache_dir=tmp_path, refresh=True, opener=site, limiter=no_wait)
    assert len(site.calls) == before + 5


def test_fetch_refuses_what_is_not_the_csv_of_a_table(tmp_path, no_wait):
    with pytest.raises(BdiDownloadError, match="Content-Type"):
        fetch_bdi_table("INDI08", 2019, 2026, cache_dir=tmp_path, limiter=no_wait,
                        opener=FakeBdi(csv_bytes(), content_type="text/html"))
    with pytest.raises(BdiDownloadError, match="did not return a table"):  # retried once, then refused
        fetch_bdi_table("INDI08", 2019, 2026, cache_dir=tmp_path, limiter=no_wait,
                        opener=FakeBdi(csv_bytes(), page=b"<html>no such table</html>"))
    with pytest.raises(BdiDownloadError, match="does not look like"):
        fetch_bdi_table("INDI08", 2019, 2026, cache_dir=tmp_path, limiter=no_wait,
                        opener=FakeBdi(b"<html>error</html>"))
    assert not list(tmp_path.rglob("*.csv"))


def test_an_export_that_does_not_match_its_head_is_retried_once_then_refused(tmp_path, no_wait):
    class Flaky(FakeBdi):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.exports = 0

        def __call__(self, request, timeout=None):
            if "subAction=exportar" in request.full_url and request.get_method() == "GET":
                self.exports += 1
                if self.exports == 1:  # the first body is a monthly view, longer than the HEAD announced
                    return FakeResponse(b'"x"' * 50, {"Content-Type": "text/csv"})
            return super().__call__(request, timeout)

    site = Flaky(csv_bytes())
    path = fetch_bdi_table("INDI08", 2019, 2026, cache_dir=tmp_path, opener=site, limiter=no_wait)
    assert path.read_bytes() == csv_bytes() and site.exports == 2
    monthly = FakeBdi(csv_bytes().replace(b"OBSERVADO-ANUAL", b"OBSERVADO-MENSUAL"))
    with pytest.raises(BdiDownloadError, match="not the annual table"):
        fetch_bdi_table("INDI07", 2019, 2026, cache_dir=tmp_path, opener=monthly, limiter=no_wait)
    assert not (tmp_path / "pemex_bdi" / "INDI07_annual_2019_2026.csv").exists()


def test_a_redirect_answer_is_retried_with_a_new_session_and_refused_after_three(tmp_path, no_wait):
    """F15: the live site answered HTTP 302 to the open-table request once, and the same request worked a minute later."""
    class Redirects(FakeBdi):
        def __init__(self, *a, times=1, **k):
            super().__init__(*a, **k)
            self.left = times

        def __call__(self, request, timeout=None):
            if request.get_method() == "GET" and "cvecua=" in request.full_url and self.left:
                self.left -= 1
                raise urllib.error.HTTPError(request.full_url, 302, "Found", {}, None)
            return super().__call__(request, timeout)

    path = fetch_bdi_table("INDI08", 2019, 2026, cache_dir=tmp_path, opener=Redirects(csv_bytes()), limiter=no_wait)
    assert path.read_bytes() == csv_bytes()
    with pytest.raises(BdiDownloadError, match="redirect"):  # three times in a row (F33: up to 3 attempts): refused, nothing cached
        fetch_bdi_table("INDI07", 2019, 2026, cache_dir=tmp_path, opener=Redirects(csv_bytes(), times=3), limiter=no_wait)
    assert not (tmp_path / "pemex_bdi" / "INDI07_annual_2019_2026.csv").exists()


def test_fetch_turns_http_errors_into_one_error(tmp_path, no_wait):
    def down(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 503, "Unavailable", {}, None)

    with pytest.raises(BdiDownloadError, match="HTTP 503"):
        fetch_bdi_table("INDI08", 2019, 2026, cache_dir=tmp_path, opener=down, limiter=no_wait)


def test_fetch_checks_the_code_and_the_years_before_any_request(tmp_path):
    for bad in ("indi08", "INDI08&x=1", "", "../x"):
        with pytest.raises(ValueError, match="BDI table code"):
            fetch_bdi_table(bad, cache_dir=tmp_path)
    with pytest.raises(ValueError, match="years must satisfy"):
        fetch_bdi_table("INDI08", 2027, 2026, cache_dir=tmp_path)


def test_the_options_form_is_what_the_page_sends():
    form = options_form(2019, 2026)
    assert form["lineaParametros"] == "ANUAL,01/2019-12/2026,REALES"
    assert form["lineaParametrosLabel"] == "ANUAL,01/2019-12/2026,OBSERVADO"
    assert (form["datosde"], form["periodicidad"], form["mesini"], form["mesfin"]) == ("REALES", "12", "01", "12")


# ---- the public function ----------------------------------------------------------------------------

def test_pemex_bdi_table_returns_the_long_format_and_warns_for_the_partial_year(tmp_path, monkeypatch):
    target = tmp_path / "pemex_bdi" / "INDI07_annual_2019_2026.csv"
    target.parent.mkdir(parents=True)
    target.write_bytes(csv_bytes("INDI07"))
    monkeypatch.setattr("pypemex.api.date", type("D", (), {"today": staticmethod(lambda: date(2026, 12, 21))}))
    with pytest.warns(UserWarning, match="only the months published so far"):
        frame = pm.pemex_bdi_table("INDI07", 2019, 2026, cache_dir=tmp_path)
    validate_frame(frame)
    assert set(frame["period"]) == {str(y) for y in range(2019, 2027)}
    assert frame.attrs["partial_periods"] == ["2026"]  # the current year is marked, not changed
    assert frame["page_or_table"].str.contains(PARTIAL_YEAR_NOTE, regex=False).sum() == (frame["period"] == "2026").sum() > 0
    (tmp_path / "pemex_bdi" / "INDI07_annual_2019_2025.csv").write_bytes(csv_bytes("INDI07"))
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # asking only for finished years: no warning
        pm.pemex_bdi_table("INDI07", 2019, 2025, cache_dir=tmp_path)


def test_bdi_is_a_pilot_not_a_financials_source():
    table = pm.sources()
    assert dict(zip(table["key"], table["status"]))["bdi"] == "pilot"
    assert "bdi" not in AVAILABLE_KEYS
    with pytest.raises(ValueError, match="coming soon or a pilot"):
        pm.financials(sources=["bdi"])


# ---- real download (only with PYPEMEX_RUN_NETWORK=1) -------------------------------------------------------

@pytest.fixture
def real_network(monkeypatch):
    monkeypatch.undo()


@pytest.mark.network
def test_real_bdi_tables_equal_the_annex_and_the_recorded_files(real_network):
    """INDI07 and INDI08 from ebdi.pemex.com into .cache\\ (git-ignored); finished years equal the fixtures."""
    cache = Path(__file__).resolve().parents[1] / ".cache"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        volume = pm.pemex_bdi_table("INDI07", 2019, 2026, cache_dir=cache, refresh=True)
        worth = pm.pemex_bdi_table("INDI08", 2019, 2026, cache_dir=cache, refresh=True)
    got = {(r.concept, r.period): r.value for r in volume.itertuples()}
    assert got[("bdi|INDI07|total", "2025")] == pytest.approx(580.6207999999999, abs=1e-9)  # annex 4T25D
    assert got[("bdi|INDI07|total", "2024")] == pytest.approx(806.126765027322, abs=1e-9)
    assert got[("bdi|INDI07|istmo", "2025")] == pytest.approx(114.79882739726, abs=1e-9)
    recorded = {(c.concept, str(c.year)): c.value for c in cells_of("INDI08")}
    live = {(r.concept, r.period): r.value for r in worth.itertuples()}
    for key, expected in recorded.items():
        if key[1] != "2026":  # the current year keeps moving
            assert live[key] == pytest.approx(expected, abs=1e-6), key
    manifest = read_manifest(cache / "manifest.jsonl")
    assert any(e.url == table_url("INDI08", 2019, 2026) and len(e.sha256) == 64 for e in manifest)


@pytest.mark.network
def test_real_bdi_catalog_and_the_two_annex_controls_of_f15(real_network):
    """The menu is read without downloading a table; INDI01 (I87) and INDI09 (I90) of 2024 and 2025 equal the annex."""
    cache = Path(__file__).resolve().parents[1] / ".cache"
    catalog = pm.pemex_bdi_catalog(cache_dir=cache, refresh=True)
    assert len(catalog) > 50 and catalog["in_tree"].sum() > 50
    row = catalog[catalog["code"] == "INDI04"].iloc[0]
    assert row["path"].endswith("Petróleos Mexicanos") and row["read"]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        production = pm.pemex_bdi_table("INDI01", 2019, 2025, cache_dir=cache, refresh=True)
        price = pm.pemex_bdi_table("INDI09", 2019, 2025, cache_dir=cache, refresh=True)
    got = {(r.concept, r.period): r.value for r in production.itertuples()}
    partners = "bdi|INDI01|total_hidrocarburos_liquidos_de_pep_con_socios"
    assert got[(partners, "2024")] == pytest.approx(1759.04526400273, abs=1e-5)  # annex 4T25D sheet 1
    assert got[(partners, "2025")] == pytest.approx(1635.48571310411, abs=1e-5)
    got = {(r.concept, r.period): r.value for r in price.itertuples()}
    assert got[("bdi|INDI09|total", "2024")] == pytest.approx(70.5653004743088, abs=1e-9)  # annex sheet 18
    assert got[("bdi|INDI09|total", "2025")] == pytest.approx(61.1110822704118, abs=1e-9)


# ---- the catalog: the tree of tables, nothing downloaded ---------------------------------------------------

def tree():
    return json.loads((FIXTURES / "tree_es.json").read_text(encoding="utf-8"))


class FakeTree:
    """The menu as the site answers: JSON children of a folder; the first page opens the session."""

    def __init__(self, tree, content_type="application/json;charset=UTF-8"):
        self.tree, self.content_type, self.calls = tree, content_type, []

    def __call__(self, request, timeout=None):
        method, url = request.get_method(), request.full_url
        self.calls.append((method, url))
        if "action=temas" in url:
            return FakeResponse(b"" if method == "HEAD" else b"<html></html>", {"Content-Type": "text/html"})
        node = url.split("node=")[1]
        body = json.dumps(self.tree[node], ensure_ascii=False).encode("utf-8")
        return FakeResponse(b"" if method == "HEAD" else body, {"Content-Type": self.content_type})


def test_the_recorded_tree_gives_every_table_with_its_path():
    entries = catalog_entries(tree(), TREE_ROOTS)
    assert len(entries) == 86 and len({e.code for e in entries}) == 85  # HCSRSV sits in two folders
    by_code = {e.code: e for e in entries}
    assert by_code["INDI04"].title == "Elaboración de productos petrolíferos"
    assert by_code["INDI04"].path == "Información estadística por proceso > Petróleos Mexicanos"
    assert by_code["IVOLXPA"].path.endswith("Comercio Internacional")
    assert by_code["DAVAEXPCDG"].path == "Datos Abiertos"
    assert by_code["PROCRU18"].path.endswith("Petróleo crudo > Vigente a partir de 2018 a la fecha")
    assert not {"EXTWEB", "PMXWEB", "DATABR"} & set(by_code)  # folders are not tables
    assert not {"INDI01", "INDI07", "INDI08", "INDI09", "INDI12"} & set(by_code)  # read by the library, not in the menu


def test_the_tree_is_read_folder_by_folder_with_a_head_before_each_get(tmp_path, no_wait):
    site = FakeTree(tree())
    path = fetch_bdi_tree(cache_dir=tmp_path, opener=site, limiter=no_wait)
    assert json.loads(path.read_text(encoding="utf-8")) == tree()
    assert len(site.calls) == 2 + 2 * len(tree())  # the session page, then a HEAD and a GET per folder
    assert [m for m, _ in site.calls] == ["HEAD", "GET"] * (1 + len(tree()))
    assert not any("cvecua" in u for _, u in site.calls)  # no table is downloaded
    entry = read_manifest(tmp_path / "manifest.jsonl")[0]
    assert entry.sha256 == sha256_file(path) and entry.version.startswith("bdi-tree-")
    before = len(site.calls)
    assert fetch_bdi_tree(cache_dir=tmp_path, opener=site, limiter=no_wait) == path and len(site.calls) == before


def test_a_tree_that_is_not_json_children_is_refused(tmp_path, no_wait):
    class Broken(FakeTree):
        def __call__(self, request, timeout=None):
            if "node=" in request.full_url:
                return FakeResponse(b"<html>login</html>" if request.get_method() == "GET" else b"",
                                    {"Content-Type": "text/html"})
            return super().__call__(request, timeout)

    with pytest.raises(BdiDownloadError, match="did not return JSON"):
        fetch_bdi_tree(cache_dir=tmp_path, opener=Broken(tree()), limiter=no_wait)
    assert not list(tmp_path.rglob("tree_es.json"))


def test_pemex_bdi_catalog_marks_what_the_library_reads(tmp_path):
    (tmp_path / "pemex_bdi").mkdir()
    (tmp_path / "pemex_bdi" / "tree_es.json").write_text(json.dumps(tree(), ensure_ascii=False), encoding="utf-8")
    frame = pm.pemex_bdi_catalog(cache_dir=tmp_path)
    assert list(frame.columns) == ["code", "title", "path", "in_tree", "read"]
    assert len(frame) == 91 and frame["read"].sum() == 8 and (~frame["in_tree"]).sum() == 5
    flags = frame.set_index("code")
    assert flags.loc["INDI04", "read"] and flags.loc["INDI04", "in_tree"]
    assert flags.loc["INDI07", "read"] and not flags.loc["INDI07", "in_tree"]
    assert not flags.loc["MESTADOP", "read"] and not flags.loc["IVOLXCO", "read"]
    assert set(frame.loc[frame["read"], "code"]) == set(BDI_TABLES)
