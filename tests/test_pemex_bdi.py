"""Pemex BDI pilot: annual tables of ebdi.pemex.com. No network except the marked test.

Fixtures: the eight CSV files exported by the BDI (tests/fixtures/bdi), small public tables. The control
figures below were typed by hand from two other places, not from the library: the annex 'Anexos 4T25D.xls'
(sheet 16, 'Volumen de exportaciones', row 'Crudo (Mbd)') and the CSV files of the project this library comes
from (datos_originales, the same eight tables downloaded by hand on 2026-12-01).
"""
import socket
import urllib.error
import warnings
from datetime import date
from pathlib import Path

import pytest

import pypemex as pm
from pypemex.extract.pemex_bdi import BdiFormatError, extract_bdi_table, slug
from pypemex.normalize.pemex_bdi import currency_of, normalize_bdi
from pypemex.schema import ATTRIBUTION_PEMEX, validate_frame
from pypemex.sources.edgar import RateLimiter
from pypemex.sources.manifest import read_manifest, sha256_file
from pypemex.sources.pemex_bdi import (
    BDI_TABLES,
    BdiDownloadError,
    fetch_bdi_table,
    options_form,
    table_url,
)
from pypemex.sources.registry import AVAILABLE_KEYS

FIXTURES = Path(__file__).parent / "fixtures" / "bdi"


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


def test_other_old_project_figures():
    assert value(cells_of("INDI08"), "bdi|INDI08|total", 2025) == pytest.approx(12951.063398999999, abs=1e-9)
    assert value(cells_of("INDI01"), "bdi|INDI01|total_hidrocarburos_liquidos_de_pep_con_socios", 2019) == pytest.approx(
        1700.6982340931506, abs=1e-9)
    assert value(cells_of("INDI09"), "bdi|INDI09|total", 2022) == pytest.approx(89.23704280051822, abs=1e-9)
    assert value(cells_of("INDI12"), "bdi|INDI12|total", 2020) == pytest.approx(593.7542525074017, abs=1e-9)
    assert value(cells_of("INDI06"), "bdi|INDI06|total_productos_petroliferos", 2022) == pytest.approx(
        1103327.9667153272, abs=1e-6)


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
