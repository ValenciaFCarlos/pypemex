"""SHCP pilot: the open-data CSV "Ingreso, gasto, financiamiento y resultados". No network except the marked tests.

Fixture: an extract of the real file (tests/fixtures/shcp: header plus every row of six series, 2019 to October 2026,
copied from the file downloaded on 2026-12-21; not the whole 140 MB file). The control figures below were typed
by hand from two places that are not the library: the Cuenta Pública 2024 and 2025 (SHCP, Tomo I, 'Ingresos
Presupuestarios', table 'Ingresos ordinarios del sector público presupuestario', millions of pesos) and the
cleaned table of the project this library comes from (shcp_anual_2019_2025.csv, a sum of the twelve months).
"""
import os
import csv
import hashlib
import socket
import urllib.error
import warnings
from pathlib import Path

import pytest

import pypemex as pm
from pypemex.extract.shcp import HEADER, MONTHS, ShcpFormatError, data_through, extract_shcp
from pypemex.normalize.shcp import PARTIAL_YEAR_NOTE, normalize_shcp
from pypemex.schema import validate_frame
from pypemex.sources.edgar import RateLimiter
from pypemex.sources.manifest import read_manifest, sha256_file
from pypemex.sources.registry import AVAILABLE_KEYS
from pypemex.sources.shcp import (
    CSV_URL,
    SHCP_KEYS,
    ShcpDownloadError,
    cached_release,
    csv_path,
    fetch_shcp_csv,
    remote_status,
    update_status,
    version_of,
)

FIXTURE = Path(__file__).parent / "fixtures" / "shcp" / "ingreso_gasto_finan_extract.csv"
REFERENCE_DIR = os.environ.get("PYPEMEX_REFERENCE_DIR")  # see docs/reference_data.md
OLD_ROOT = Path(REFERENCE_DIR or "PYPEMEX_REFERENCE_DIR-not-set")
OLD_FULL = OLD_ROOT / "datos_originales" / "renta petrolera" / "Cuenta_Publica_2011_Actual.csv"
OLD_CLEAN = OLD_ROOT / "trabajo" / "tablas_limpias" / "shcp_anual_2019_2025.csv"
REAL_CACHE = Path(__file__).resolve().parents[1] / ".cache"

# Cuenta Pública 2024 and 2025, millions of pesos (one decimal): (key, year) -> published figure.
PUBLISHED = {
    ("XAB21", 2023): 1_078_964.2, ("XAB21", 2024): 958_914.7, ("XAB21", 2025): 1_221_937.8,   # Petroleros
    ("XAB", 2023): 7_039_359.8, ("XAB", 2024): 7_492_928.9, ("XAB", 2025): 8_228_666.3,        # Total
    ("XAB2120", 2023): 342_412.0, ("XAB2120", 2024): 203_942.4, ("XAB2120", 2025): 239_783.2,  # Gobierno Federal
    ("XNA0101", 2024): 5_529_293.1, ("XNA0101", 2025): 6_019_025.6,                            # Información complementaria
    ("XKC0104", 2024): 754_972.3, ("XKC0104", 2025): 982_154.6,                                # PEMEX
}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture
def no_wait():
    return RateLimiter(clock=lambda: 0.0, sleep=lambda s: None)


def cells(keys=tuple(SHCP_KEYS), first=None, last=None):
    return extract_shcp(FIXTURE, keys, first, last)


def annual_millions(cells_, key, year):
    """What a user would do: add the twelve months (the library does not) and go from thousands to millions."""
    months = [c.value for c in cells_ if c.key == key and c.year == year]
    assert len(months) == 12, (key, year, len(months))
    return sum(months) / 1000


# ---- extraction ------------------------------------------------------------------------------------------

def test_the_six_series_are_read_for_every_month_of_2019_to_october_2026():
    found = cells()
    assert {c.key for c in found} == set(SHCP_KEYS)
    for key in SHCP_KEYS:
        months = sorted((c.year, c.month) for c in found if c.key == key)
        assert months == [(y, m) for y in range(2019, 2027) for m in range(1, 13) if (y, m) <= (2026, 10)]
    assert {c.unit for c in found} == {"Miles de Pesos"} and {c.base for c in found} == {"Pagado"}
    assert {c.period_end for c in found} == {"2026-10"}
    assert data_through(FIXTURE) == "2026-10"


def test_the_keys_are_the_ones_the_data_says_and_xab_is_not_pemex():
    labels = {c.key: (c.label, c.sector) for c in cells()}
    assert labels["XAB21"] == ("Ingresos Petroleros del Sector Público", "Sector Público Federal Presupuestario")
    assert labels["XAB"] == ("Ingresos del Sector Público", "Sector Público Federal Presupuestario")
    assert labels["XKC0104"][1] == "Petróleos Mexicanos (PEMEX)"
    assert all(labels[k][1] != "Petróleos Mexicanos (PEMEX)" for k in ("XAB", "XAB21", "XAB2120", "XNA0101", "XAC"))
    assert {k: label for k, (label, _) in labels.items()} == SHCP_KEYS  # the catalog says what the file says


def test_the_year_range_filters_and_a_series_not_in_the_file_is_an_error():
    only = cells(("XAB21",), 2024, 2025)
    assert {(c.year) for c in only} == {2024, 2025} and len(only) == 24
    with pytest.raises(ShcpFormatError, match="not in the file"):
        extract_shcp(FIXTURE, ["XAB21", "NOPE"])
    with pytest.raises(ValueError):
        extract_shcp(FIXTURE, [])


def write_csv(tmp_path, rows, header=HEADER):
    path = tmp_path / "x.csv"
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def row(key="XAB21", year="2025", month="Enero", value="1.5", end="2025-12"):
    return [year, month, key, "Name", "T", "Ingreso", "S", "Federal", "Flujo", "Pagado", "Miles de Pesos", "2011-01", end,
            "Mensual", "d", value]


def test_a_layout_that_changed_is_an_error_not_a_guess(tmp_path):
    with pytest.raises(ShcpFormatError, match="header"):
        extract_shcp(write_csv(tmp_path, [row()], HEADER[:-1] + ("VALOR",)), ["XAB21"])
    with pytest.raises(ShcpFormatError, match="unknown month"):
        extract_shcp(write_csv(tmp_path, [row(month="Enero 1")]), ["XAB21"])
    with pytest.raises(ShcpFormatError, match="not a number"):
        extract_shcp(write_csv(tmp_path, [row(value="n/d")]), ["XAB21"])
    with pytest.raises(ShcpFormatError, match="appears twice"):
        extract_shcp(write_csv(tmp_path, [row(), row()]), ["XAB21"])
    with pytest.raises(ShcpFormatError, match="columns"):
        extract_shcp(write_csv(tmp_path, [row()[:-1]]), ["XAB21"])


# ---- long format -----------------------------------------------------------------------------------------

def test_long_format_is_one_row_per_series_and_month_as_printed():
    found = cells(("XAB21",), 2025, 2025)
    frame = normalize_shcp(found, {"ingreso_gasto_finan_extract.csv": "v1"})
    validate_frame(frame)
    assert len(frame) == 12 and set(frame["period_type"]) == {"month"} and not frame["derived"].any()
    first = frame.iloc[0]
    assert (first["period"], first["concept"], first["unit"], first["currency"]) == ("2025-01", "shcp|XAB21", "Miles de Pesos", "MXN")
    assert first["original_label"] == "Ingresos Petroleros del Sector Público" and first["source"] == "shcp"
    assert str(first["date"].date()) == "2025-01-31" and first["version"] == "v1"
    assert "Sector Público Federal Presupuestario" in first["page_or_table"] and "Pagado" in first["page_or_table"]
    assert "SHCP" in first["attribution"] and CSV_URL in first["attribution"]
    # as printed: January 2025 is the file's number, untouched
    printed = {(r[1], r[2], r[0]): r[15] for r in csv.reader(open(FIXTURE, encoding="utf-8"))}
    assert float(printed[("Enero", "XAB21", "2025")]) == first["value"]
    assert not frame["concept"].str.startswith("calc_").any()  # no annual figure is made by the library
    assert frame.attrs["partial_periods"] == []


def test_the_year_still_filling_is_marked_and_its_values_are_not_changed():
    frame = normalize_shcp(cells(("XAB21",), 2025, 2026))
    assert frame.attrs["partial_periods"] == ["2026"]
    marked = frame["page_or_table"].str.contains(PARTIAL_YEAR_NOTE, regex=False)
    assert marked.sum() == (frame["period"].str.startswith("2026")).sum() == 10
    assert not frame.loc[frame["period"].str.startswith("2025"), "page_or_table"].str.contains("partial").any()
    assert frame["period"].max() == "2026-10"


# ---- control figures -------------------------------------------------------------------------------------

def test_annual_sums_equal_the_cuenta_publica_figures():
    """Published control: the twelve months added by the test equal the Cuenta Pública tables (millions, one decimal)."""
    found = cells()
    for (key, year), published in PUBLISHED.items():
        assert annual_millions(found, key, year) == pytest.approx(published, abs=0.05), (key, year)


def test_i78_and_i79_series_2023_to_2025():
    found = cells(("XAB21", "XAB"), 2023, 2025)
    assert [round(annual_millions(found, "XAB21", y), 1) for y in (2023, 2024, 2025)] == [1_078_964.2, 958_914.7, 1_221_937.8]
    assert [round(annual_millions(found, "XAB", y), 1) for y in (2023, 2024, 2025)] == [7_039_359.8, 7_492_928.9, 8_228_666.3]


@pytest.mark.skipif(not OLD_CLEAN.exists(), reason="set PYPEMEX_REFERENCE_DIR to the folder with the earlier hand-downloaded reference data (docs/reference_data.md)")
def test_annual_sums_equal_the_old_projects_table_2019_2025():
    """Control 'equal to the dashboard's file' (labelled as such): all five series, 2019-2025, in thousands of pesos."""
    found = cells()
    old = list(csv.DictReader(open(OLD_CLEAN, encoding="utf-8")))
    assert len(old) == 35
    for r in old:
        total = sum(c.value for c in found if c.key == r["clave_shcp"] and c.year == int(r["anio"]))
        assert total == pytest.approx(float(r["valor_miles_mxn"]), abs=1.0), (r["clave_shcp"], r["anio"])
        assert sum(1 for c in found if c.key == r["clave_shcp"] and c.year == int(r["anio"])) == int(r["meses"])


@pytest.mark.skipif(not OLD_FULL.exists(), reason="set PYPEMEX_REFERENCE_DIR to the folder with the earlier hand-downloaded reference data (docs/reference_data.md)")
def test_every_cell_of_the_fixture_equals_the_old_projects_full_file():
    whole = {}
    with open(OLD_FULL, encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        next(reader)
        for r in reader:
            if r[2] in SHCP_KEYS and 2019 <= int(r[0]) <= 2026:
                whole[(r[2], int(r[0]), r[1])] = r
    mine = {(c.key, c.year, c.month): c for c in cells()}
    assert len(mine) == len(whole) == 564
    for (key, year, month), r in whole.items():
        cell = mine[(key, year, MONTHS[month])]
        assert cell.value == float(r[15]) and cell.label == r[3].strip() and cell.period_end == r[12]


# ---- download (offline, a fake server) ----------------------------------------------------------------------

BODY = FIXTURE.read_bytes()
LAST_MODIFIED = "Mon, 30 Nov 2026 20:55:03 GMT"


class FakeResponse:
    def __init__(self, body=b"", headers=None, block=1000):
        self._body, self.headers, self._pos, self._block = body, headers or {}, 0, block

    def read(self, size=-1):
        size = self._block if size is None or size < 0 else min(size, self._block)
        chunk = self._body[self._pos:self._pos + size]
        self._pos += len(chunk)
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeShcp:
    def __init__(self, body=BODY, content_type="text/csv", modified=LAST_MODIFIED, declared=None):
        self.body, self.content_type, self.modified, self.calls = body, content_type, modified, []
        self.declared = len(body) if declared is None else declared

    def __call__(self, request, timeout=None):
        self.calls.append((request.get_method(), request.full_url, request.get_header("User-agent")))
        assert request.full_url == CSV_URL
        headers = {"Content-Type": self.content_type, "Content-Length": str(self.declared),
                   "Last-Modified": self.modified, "ETag": 'W/"1"'}
        return FakeResponse(b"" if request.get_method() == "HEAD" else self.body, headers)


def test_download_is_a_head_then_one_get_in_blocks_with_a_generic_user_agent(tmp_path, no_wait):
    fake = FakeShcp()
    path = fetch_shcp_csv(tmp_path, opener=fake, limiter=no_wait)
    assert path == csv_path(tmp_path) and path.read_bytes() == BODY
    assert [(m, ua) for m, _, ua in fake.calls] == [("HEAD", "pypemex/0.1.0"), ("GET", "pypemex/0.1.0")]
    assert "@" not in fake.calls[0][2]
    entry = read_manifest(tmp_path / "manifest.jsonl")[-1]
    assert (entry.url, entry.sha256) == (CSV_URL, hashlib.sha256(BODY).hexdigest()) and entry.sha256 == sha256_file(path)
    assert entry.version == version_of("2026-11-30T20:55:03Z", len(BODY)) == f"last-modified 2026-11-30T20:55:03Z; {len(BODY)} bytes"
    assert not list(path.parent.glob("*.part"))
    assert cached_release(tmp_path)["last_modified"] == "2026-11-30T20:55:03Z"
    fetch_shcp_csv(tmp_path, opener=fake, limiter=no_wait)  # cached: nothing more is asked
    assert len(fake.calls) == 2
    fetch_shcp_csv(tmp_path, refresh=True, opener=fake, limiter=no_wait)
    assert len(fake.calls) == 4


def test_the_limiter_is_used_for_every_request(tmp_path):
    ticks = []
    limiter = RateLimiter(clock=lambda: 0.0, sleep=lambda s: ticks.append(s))
    fetch_shcp_csv(tmp_path, opener=FakeShcp(), limiter=limiter)
    assert ticks == [1.0]  # HEAD, then GET one full second later


def test_bad_downloads_are_refused_and_leave_no_file(tmp_path, no_wait):
    for fake, message in [
        (FakeShcp(content_type="text/html"), "Content-Type"),
        (FakeShcp(declared=10**10), "size"),
        (FakeShcp(declared=len(BODY) + 5), "HEAD said"),
        (FakeShcp(body=b"<html>no</html>" + BODY), "header"),
        (FakeShcp(modified=""), "Last-Modified"),
    ]:
        with pytest.raises(ShcpDownloadError, match=message):
            fetch_shcp_csv(tmp_path, opener=fake, limiter=no_wait)
        assert not csv_path(tmp_path).exists() and not list(csv_path(tmp_path).parent.glob("*.part"))

    def not_found(request, timeout=None):
        raise urllib.error.HTTPError(CSV_URL, 404, "Not Found", {}, None)

    with pytest.raises(ShcpDownloadError, match="HTTP 404"):
        fetch_shcp_csv(tmp_path, opener=not_found, limiter=no_wait)


def test_update_status_says_not_cached_unchanged_or_changed(tmp_path, no_wait):
    fake = FakeShcp()
    assert update_status(tmp_path, fake, no_wait)["status"] == "not cached"
    fetch_shcp_csv(tmp_path, opener=fake, limiter=no_wait)
    result = update_status(tmp_path, fake, no_wait)
    assert result["status"] == "unchanged" and result["remote"]["size"] == len(BODY)
    newer = FakeShcp(modified="Tue, 30 Dec 2026 21:00:00 GMT")
    assert update_status(tmp_path, newer, no_wait)["status"] == "changed"
    bigger = FakeShcp(declared=len(BODY) + 100)
    assert update_status(tmp_path, bigger, no_wait)["status"] == "changed"
    assert remote_status(fake, no_wait)["last_modified"] == "2026-11-30T20:55:03Z"
    assert [m for m, _, _ in fake.calls].count("GET") == 1  # checking costs HEADs only


# ---- the public functions -----------------------------------------------------------------------------------

@pytest.fixture
def cache(tmp_path):
    target = csv_path(tmp_path)
    target.parent.mkdir(parents=True)
    target.write_bytes(BODY)
    from pypemex.sources.manifest import ManifestEntry, append_manifest

    append_manifest(tmp_path / "manifest.jsonl", ManifestEntry(CSV_URL, "2026-12-21", sha256_file(target),
                                                              version_of("2026-11-30T20:55:03Z", len(BODY))))
    return tmp_path


def test_shcp_table_returns_the_long_format_and_warns_about_the_partial_year(cache):
    with pytest.warns(UserWarning, match="2026.*2026-10"):
        frame = pm.shcp_table(cache_dir=cache, first_year=2024)
    validate_frame(frame)
    assert set(frame["concept"]) == {f"shcp|{k}" for k in SHCP_KEYS}
    assert frame.attrs["partial_periods"] == ["2026"] and frame["version"].iloc[0].startswith("last-modified 2026-11-30")
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # only finished years: no warning
        finished = pm.shcp_table(["XAB21", "XAB"], 2019, 2025, cache_dir=cache)
    assert len(finished) == 2 * 7 * 12 and finished.attrs["partial_periods"] == []
    p = finished[(finished["concept"] == "shcp|XAB21") & (finished["period"].str.startswith("2025"))]
    assert p["value"].sum() / 1000 == pytest.approx(1_221_937.8, abs=0.05)  # the user adds; the library does not


def test_shcp_update_status_one_row(cache, monkeypatch):
    fake = FakeShcp()
    import importlib
    import urllib.request

    monkeypatch.setattr(urllib.request, "urlopen", lambda request, timeout=None, context=None: fake(request, timeout))
    monkeypatch.setattr(importlib.import_module("pypemex.sources.shcp"), "_LIMITER", RateLimiter(clock=lambda: 0.0, sleep=lambda s: None))
    status = pm.shcp_update_status(cache_dir=cache)
    row = status.iloc[0]
    assert len(status) == 1 and row["status"] == "unchanged" and row["data_through"] == "2026-10"
    assert row["remote_last_modified"] == row["cached_last_modified"] == "2026-11-30T20:55:03Z"
    assert row["cached_size"] == row["remote_size"] == len(BODY) and len(row["cached_sha256"]) == 64


def test_shcp_is_a_pilot_not_a_financials_source():
    table = pm.sources()
    assert dict(zip(table["key"], table["status"]))["shcp"] == "pilot"
    assert "shcp" not in AVAILABLE_KEYS
    with pytest.raises(ValueError, match="coming soon or a pilot"):
        pm.financials(sources=["shcp"])


def test_the_csv_is_never_inside_the_repository_files():
    root = Path(__file__).resolve().parents[1]
    big = [p for p in (root / "tests" / "fixtures").rglob("*") if p.is_file() and p.stat().st_size > 1_000_000]
    assert big == []


# ---- real checks (only with PYPEMEX_RUN_NETWORK=1) --------------------------------------------------------------

@pytest.fixture
def real_network(monkeypatch):
    monkeypatch.undo()


@pytest.mark.network
def test_the_file_online_is_the_one_documented_a_single_head(real_network):
    """One HEAD, no download: still a CSV of the size and kind this adapter expects."""
    status = remote_status()
    assert status["content_type"] == "text/csv" and 100_000_000 < status["size"] < 400_000_000
    assert status["last_modified"] >= "2026-11-30T20:55:03Z"  # the release read in F16 or a later one


@pytest.mark.network
@pytest.mark.skipif(not (REAL_CACHE / "shcp" / "ingreso_gasto_finan.csv").exists(),
                    reason="the real file is not in .cache (it is downloaded once, by hand, not by the tests)")
def test_the_real_cached_file_equals_the_published_figures_and_the_old_project(real_network):
    """The whole 140 MB file read in blocks (no download here): published figures, old project, and the fixture rows."""
    path = REAL_CACHE / "shcp" / "ingreso_gasto_finan.csv"
    real = extract_shcp(path, list(SHCP_KEYS), 2019, 2026)
    for (key, year), published in PUBLISHED.items():
        assert annual_millions(real, key, year) == pytest.approx(published, abs=0.05), (key, year)
    if data_through(path) == "2026-10":  # the release the fixture was cut from; a later one may revise values
        assert {(c.key, c.year, c.month): c.value for c in real} == {(c.key, c.year, c.month): c.value for c in cells()}
    assert cached_release(REAL_CACHE)["sha256"] == sha256_file(path)
