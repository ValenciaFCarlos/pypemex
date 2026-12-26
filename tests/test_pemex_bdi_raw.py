"""F20: the raw layer of the BDI (every table that can be read, one row per cell, nothing mapped) and its coverage.

Offline tests use recorded extracts (tests/fixtures/bdi_raw: layout lines, notes and the rows that show each layout, the
last four years of the export; and tests/fixtures/bdi: the eight mapped tables and the two recorded menus). The
network test (PYPEMEX_RUN_NETWORK=1) reads at least ten different tables from ebdi.pemex.com into .cache\\.
"""
import json
import re
import shutil
import socket
import urllib.error
from pathlib import Path

import pandas as pd
import pytest

import pypemex as pm
from pypemex import api
from pypemex.extract.pemex_bdi import extract_bdi_table
from pypemex.extract.pemex_bdi_raw import (
    NOT_READ,
    PARTIAL,
    READ,
    BdiRawError,
    merge_years,
    parse_raw_table,
    read_raw_table,
)
from pypemex.normalize.pemex_bdi_raw import RAW_COLUMNS, raw_frame
from pypemex.schema import ATTRIBUTION_PEMEX
from pypemex.sources.edgar import RateLimiter
from pypemex.sources.manifest import read_manifest
from pypemex.sources.pemex_bdi import (
    BDI_TABLES,
    DOC_ROOTS,
    BdiAccessBlocked,
    BdiDownloadError,
    fetch_bdi_table,
    fetch_bdi_tree,
    table_url,
)
from pypemex.validate.bdi_coverage import coverage_counts, coverage_markdown

FIXTURES = Path(__file__).parent / "fixtures"
RAW = FIXTURES / "bdi_raw"
MAPPED = FIXTURES / "bdi"


def raw_text(name):
    return (RAW / name).read_text(encoding="utf-8")


def read(code, name=None):
    return read_raw_table(raw_text(name or f"{code}_extract.csv"), code, name or f"{code}_extract.csv")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture
def no_wait():
    return RateLimiter(clock=lambda: 0.0, sleep=lambda s: None)


# ---- the raw reader against the mapped reader ---------------------------------------------------------------

@pytest.mark.parametrize("code", sorted(BDI_TABLES))
def test_the_raw_layer_has_the_same_figures_as_the_mapped_reader_for_the_eight_tables(code):
    """Every figure the mapped reader (F14/F15, checked against the annex and the old project) reads is in the raw
    layer with the same value, line and year, and the raw layer has nothing else."""
    text = (MAPPED / f"{code}_annual_2019_2026.csv").read_text(encoding="utf-8")
    mapped = {(c.line, str(c.year)): (c.label, c.value) for c in extract_bdi_table(text, code, f"{code}.csv")}
    table = read_raw_table(text, code, f"{code}.csv")
    raw = {(c.line, c.period): (c.label, c.value) for c in table.cells}
    assert raw == mapped and len(table.cells) == len(mapped) == table.tokens
    assert table.status in (READ, PARTIAL) and table.cells and table.layout == "periods"


def test_control_figures_of_the_pilot_i88_are_in_the_raw_layer():
    """Crude export volume INDI07, 2024 and 2025 equal the annex 4T25D row 'Crudo (Mbd)' (typed by hand)."""
    table = read_raw_table((MAPPED / "INDI07_annual_2019_2026.csv").read_text(encoding="utf-8"), "INDI07")
    got = {(c.label, c.period): c.value for c in table.cells}
    assert got[("Total", "2024")] == pytest.approx(806.126765027322, abs=1e-9)
    assert got[("Total", "2025")] == pytest.approx(580.6207999999999, abs=1e-9)
    assert got[("Maya b", "2025")] == pytest.approx(377.255476712329, abs=1e-9)
    assert table.status == READ and table.unit == "miles de barriles diarios"


# ---- layouts --------------------------------------------------------------------------------------------------

def test_a_row_with_figures_is_the_parent_of_the_rows_below_it():
    table = read("EGASRAI")
    assert table.status == READ and table.tokens == len(table.cells)
    by_label = {c.label: c for c in table.cells if c.period == "2025"}
    assert by_label["Cantarell"].section == "Gas asociado > Región Marina Noreste"
    assert by_label["Región Marina Noreste"].section == "Gas asociado"
    assert by_label["Gas asociado"].section == ""
    assert by_label["Cantarell"].value == pytest.approx(593.6177208246576)
    assert by_label["Cantarell"].unit == "millones de pies cúbicos diarios" and by_label["Cantarell"].unit_source == "table"


def test_a_label_that_repeats_under_the_same_headings_is_partial_and_the_rows_are_kept_apart_by_line():
    table = read("IVOLXCO")
    assert table.status == PARTIAL and "repeat a label under the same headings" in table.reason
    assert len(table.cells) == table.tokens                       # nothing was lost
    america = {c.line for c in table.cells if c.label == "América" and c.period == "2025"}
    assert len(america) >= 4                                      # one per crude type, each with its own line


def test_units_printed_in_the_row_label_are_kept_and_mixed_units_make_the_table_partial():
    table = read("MESTADOP")
    units = {c.label: (c.unit, c.unit_source) for c in table.cells if c.period == "2025"}
    assert units["Hidrocarburos totales (Mbpced)"] == ("Mbpced", "label")
    assert units["Gas natural  (MMpcd)"] == ("MMpcd", "label")
    assert table.status == PARTIAL and "mixed units" in table.reason and table.unit == "miles de barriles diarios"
    assert any(u == ("miles de barriles diarios", "table") for u in units.values())  # a row with no unit of its own


def test_footnote_marks_stay_in_the_label_and_are_not_units():
    table = read("INDI07")
    assert "Istmo a" in {c.label for c in table.cells}
    assert {c.unit_source for c in table.cells} == {"table"}


def test_a_single_row_table_is_read_unless_the_title_announces_a_breakdown():
    table = read("DAPROC")
    assert table.status == READ and table.data_rows == 1 and table.cells
    announced = read_raw_table(raw_text("IVOLXPA_extract.csv"), "IVOLXPA", "x.csv",
                               "Volumen de las exportaciones de petróleo crudo por país de destino")
    assert announced.status == PARTIAL and "announces a breakdown" in announced.reason and announced.cells
    assert read_raw_table(raw_text("IVOLXPA_extract.csv"), "IVOLXPA", "x.csv").status == READ  # no menu title: nothing to compare


def test_dashes_and_nd_are_not_figures_and_a_table_without_figures_is_not_read():
    text = raw_text("DAPROC_extract.csv")
    only_nd = "\n".join(
        '"HIDROCARBUROS LÍQUIDOS","N/D","--","N/D","N/D"' if line.startswith('"HIDROCARBUROS') else line
        for line in text.splitlines())
    table = read_raw_table(only_nd, "DAPROC")
    assert table.status == NOT_READ and not table.cells and "every figure is N/D" in table.reason
    mixed = only_nd.replace('"--","N/D","N/D"', '"--","1.5","N/D"')
    got = read_raw_table(mixed, "DAPROC")
    assert [(c.period, c.value) for c in got.cells] == [("2025", 1.5)]


def test_what_is_not_an_annual_table_is_not_read_with_the_reason_not_an_exception():
    table = read_raw_table('"Pemex"\n"A page"\n', "XYZ")
    assert table.status == NOT_READ and "no annual header" in table.reason
    monthly = raw_text("INDI07_extract.csv").replace("OBSERVADO-ANUAL", "OBSERVADO-MENSUAL")
    assert read_raw_table(monthly, "INDI07").status == NOT_READ
    with pytest.raises(BdiRawError):
        parse_raw_table('"Pemex"\n', "XYZ")


def test_a_row_with_fewer_values_than_years_is_reported_not_guessed():
    text = raw_text("INDI07_extract.csv").replace('"Total","1032.7981315068494","806.1267650273224","580.6208000000001","347.65596712328767"', '"Total","1"')
    assert text != raw_text("INDI07_extract.csv")
    table = read_raw_table(text, "INDI07")
    assert table.status == PARTIAL and "1 values for 4 years (row not read)" in table.reason
    assert "Total" not in {c.label for c in table.cells}


def test_a_table_with_no_unit_line_is_partial_and_its_figures_have_no_unit():
    text = raw_text("DAPROC_extract.csv").replace('"(miles de barriles diarios)"\n', "")
    table = read_raw_table(text, "DAPROC")
    assert table.status == PARTIAL and "no unit" in table.reason
    assert {c.unit for c in table.cells} == {""} and {c.unit_source for c in table.cells} == {"none"}


def test_the_dimension_in_the_columns_layout_is_read_one_period_per_file():
    """REPETRE (refineries in the columns) and HCSRSV (reserve classes in the columns): the export holds one period."""
    table = read("REPETRE", "REPETRE_annual_2025_2025.csv")
    assert table.layout == "columns" and table.status in (READ, PARTIAL) and table.years == [2025] * 8
    total = {c.column: c.value for c in table.cells if c.label == "Total"}
    assert set(total) == {"Total", "Cadereyta", "Dos Bocas", "Madero", "Minatitlán", "Salamanca", "Salina Cruz", "Tula"}
    assert total["Total"] == pytest.approx(1020.0045109506848)
    assert table.tokens == len(table.cells)
    reserves = read("HCSRSV", "HCSRSV_annual_2025_2025.csv")
    units = {c.column: c.unit for c in reserves.cells}
    assert units["Crudo MMb"] == "MMb" and {c.unit_source for c in reserves.cells} == {"column"}
    assert any("MMMpc" == u for u in units.values())    # gas reserves print another unit than the table's unit line


def test_per_year_files_are_merged_without_losing_any_figure():
    a, b = read("REPETRE", "REPETRE_annual_2025_2025.csv"), read("REPETRE", "REPETRE_annual_2025_2025.csv")
    for cell_year, part in (("2024", b),):
        part.cells = [type(c)(**{**c.__dict__, "period": cell_year, "document": "other.csv"}) for c in part.cells]
    merged = merge_years("REPETRE", [a, b])
    assert len(merged.cells) == len(a.cells) + len(b.cells) and {c.period for c in merged.cells} == {"2024", "2025"}
    assert merged.data_rows == a.data_rows and merged.tokens == a.tokens + b.tokens


# ---- the walk year by year ------------------------------------------------------------------------------------

def _fake_years(tmp_path, monkeypatch, figures_from, failing=()):
    """fetch_bdi_table stand-in: the REPETRE fixture for the years from ``figures_from`` on, the same file without
    figures before; ``failing`` years raise like a site that answers wrongly."""
    asked = []
    with_figures = raw_text("REPETRE_annual_2025_2025.csv")
    without = re.sub(r'"-?\d+\.\d+"', '"N/D"', with_figures)

    def fake_fetch(code, first, last, cache_dir=None, refresh=False, **kw):
        asked.append(first)
        if first in failing:
            raise BdiDownloadError("did not return a table")
        path = tmp_path / f"{code}_annual_{first}_{last}.csv"
        text = (with_figures if first >= figures_from else without).replace("I/2025", f"I/{first}")
        path.write_text(text, encoding="utf-8")
        return path

    monkeypatch.setattr(api, "fetch_bdi_table", fake_fetch)
    return asked


def test_a_table_with_one_period_per_export_is_walked_back_year_by_year_and_stops_after_empty_years(tmp_path, monkeypatch):
    asked = _fake_years(tmp_path, monkeypatch, figures_from=2023)
    table = api._bdi_read_by_year("REPETRE", 2000, 2026, tmp_path, False, "")
    assert asked == [2026, 2025, 2024, 2023, 2022, 2021, 2020]      # three consecutive years without a figure end the walk
    assert {c.period for c in table.cells} == {"2026", "2025", "2024", "2023"}
    assert "one period per export" in table.reason and "2020-2026" in table.reason and table.status == READ


def test_a_table_without_any_figure_in_ten_years_is_not_read(tmp_path, monkeypatch):
    asked = _fake_years(tmp_path, monkeypatch, figures_from=2100)
    table = api._bdi_read_by_year("REPETRE", 1990, 2026, tmp_path, False, "")
    assert len(asked) == 10 and table.status == NOT_READ and "every figure is N/D" in table.reason


def test_a_year_that_fails_is_reported_and_the_walk_goes_on(tmp_path, monkeypatch):
    _fake_years(tmp_path, monkeypatch, figures_from=2020, failing=(2024,))
    table = api._bdi_read_by_year("REPETRE", 2018, 2026, tmp_path, False, "")
    assert table.status == PARTIAL and "year not downloaded after retrying (2024" in table.reason
    assert {c.period for c in table.cells} == {"2026", "2025", "2023", "2022", "2021", "2020"}


# ---- the sources: blocked, the codes, one period -------------------------------------------------------------

class Answers:
    """A BDI that answers with a fixed error or page for the table page."""

    def __init__(self, error=None, page=b""):
        self.error, self.page, self.calls = error, page, []

    def __call__(self, request, timeout=None):
        self.calls.append((request.get_method(), request.full_url))
        if self.error:
            raise urllib.error.HTTPError(request.full_url, self.error, "refused", {}, None)
        from tests.test_pemex_bdi import FakeResponse  # noqa: PLC0415
        return FakeResponse(b"" if request.get_method() == "HEAD" else self.page, {"Content-Type": "text/html"})


def test_an_access_control_is_blocked_and_not_insisted_on(tmp_path, no_wait):
    site = Answers(error=403)
    with pytest.raises(BdiAccessBlocked, match="BLOCKED"):
        fetch_bdi_table("INDI07", 2019, 2025, cache_dir=tmp_path, opener=site, limiter=no_wait)
    assert len(site.calls) == 1            # the first answer ended it: no retry, no further request


def test_a_login_page_is_blocked(tmp_path, no_wait):
    site = Answers(page=b"<form><input type='password' name='p'></form>")
    with pytest.raises(BdiAccessBlocked, match="asks for a login"):
        fetch_bdi_table("INDI07", 2019, 2025, cache_dir=tmp_path, opener=site, limiter=no_wait)


def test_codes_with_an_underscore_are_table_codes(tmp_path, no_wait):
    site = Answers(error=404)
    with pytest.raises(BdiDownloadError, match="HTTP 404"):
        fetch_bdi_table("GPROD_G", 2019, 2025, cache_dir=tmp_path, opener=site, limiter=no_wait)


def test_blocked_and_failed_tables_are_not_read_with_the_literal_reason(tmp_path, monkeypatch):
    def fake_fetch(code, first, last, cache_dir=None, refresh=False, **kw):
        raise BdiAccessBlocked("BLOCKED: asks for a login") if code == "A" else BdiDownloadError("HTTP 500 for X")

    monkeypatch.setattr(api, "fetch_bdi_table", fake_fetch)
    got = api._bdi_read_tables(["A", "B"], 2019, 2025, tmp_path, False)
    assert got["A"].status == NOT_READ and got["A"].reason.startswith("BLOCKED: BLOCKED")
    assert got["B"].status == NOT_READ and got["B"].reason == "not downloaded: HTTP 500 for X"


# ---- the frame ------------------------------------------------------------------------------------------------

def test_the_raw_frame_has_the_columns_of_the_mission_and_marks_the_partial_year():
    table = read_raw_table((MAPPED / "INDI08_annual_2019_2026.csv").read_text(encoding="utf-8"), "INDI08", "INDI08_annual_2019_2026.csv")
    frame = raw_frame([table], {"INDI08_annual_2019_2026.csv": "bdi-INDI08-2026-12-21"}, partial_year=2026,
                      titles={"INDI08": "Valor de las exportaciones de petróleo crudo"})
    assert list(frame.columns) == RAW_COLUMNS and len(frame) == len(table.cells)
    assert set(frame["table_code"]) == {"INDI08"} and set(frame["source"]) == {"pemex_bdi"}
    assert set(frame["attribution"]) == {ATTRIBUTION_PEMEX} and set(frame["version"]) == {"bdi-INDI08-2026-12-21"}
    assert set(frame["table_title"]) == {"Valor de las exportaciones de petróleo crudo"}
    assert frame.loc[frame["period"] == "2026", "partial_period"].all()
    assert not frame.loc[frame["period"] != "2026", "partial_period"].any()
    assert frame.attrs["partial_periods"] == ["2026"]
    assert frame["value"].dtype == float and (frame["unit"] == "millones de dólares").all()
    assert not any("concept" in c for c in frame.columns)          # nothing is mapped


def test_the_library_does_not_sum_anything_the_total_is_the_printed_one():
    table = read_raw_table((MAPPED / "INDI07_annual_2019_2026.csv").read_text(encoding="utf-8"), "INDI07")
    frame = raw_frame([table])
    totals = frame[(frame["original_label"] == "Total") & (frame["period"] == "2025")]
    assert len(totals) == 1 and totals["value"].iloc[0] == pytest.approx(580.6207999999999, abs=1e-9)


# ---- the menu, DOCINST and the coverage (a cache built from the recorded files) -----------------------------

def doc_tree():
    return json.loads((MAPPED / "tree_docinst_es.json").read_text(encoding="utf-8"))


class FakeTree:
    def __init__(self, tree):
        self.tree, self.calls = tree, []

    def __call__(self, request, timeout=None):
        from tests.test_pemex_bdi import FakeResponse  # noqa: PLC0415
        method, url = request.get_method(), request.full_url
        self.calls.append((method, url))
        if "action=temas" in url:
            return FakeResponse(b"" if method == "HEAD" else b"<html></html>", {"Content-Type": "text/html"})
        body = json.dumps(self.tree[url.split("node=")[1]], ensure_ascii=False).encode("utf-8")
        return FakeResponse(b"" if method == "HEAD" else body, {"Content-Type": "application/json;charset=UTF-8"})


def test_the_docinst_branch_is_listed_folder_by_folder_and_no_document_or_table_is_downloaded(tmp_path, no_wait):
    site = FakeTree(doc_tree())
    path = fetch_bdi_tree(cache_dir=tmp_path, opener=site, limiter=no_wait, roots=DOC_ROOTS, filename="tree_docinst_es.json")
    assert json.loads(path.read_text(encoding="utf-8")) == doc_tree()
    assert [m for m, _ in site.calls] == ["HEAD", "GET"] * (1 + len(doc_tree()))
    assert not any("cvecua" in u or "exportar" in u for _, u in site.calls)
    entry = read_manifest(tmp_path / "manifest.jsonl")[0]
    assert entry.version.startswith("bdi-doctree-") and "roots=DOCINST" in entry.url


@pytest.fixture
def cache(tmp_path):
    (tmp_path / "pemex_bdi").mkdir()
    shutil.copy(MAPPED / "tree_es.json", tmp_path / "pemex_bdi" / "tree_es.json")
    shutil.copy(MAPPED / "tree_docinst_es.json", tmp_path / "pemex_bdi" / "tree_docinst_es.json")
    return tmp_path


def test_pemex_bdi_documents_lists_what_docinst_contains(cache):
    docs = pm.pemex_bdi_documents(cache_dir=cache)
    assert list(docs.columns) == ["id", "title", "path", "kind"]
    assert len(docs) == 64 and (docs["kind"] == "folder").sum() == 6 and (docs["kind"] == "default").sum() == 58
    by_id = docs.set_index("id")
    assert by_id.loc["ANUA", "path"] == "Documentos e Información Institucional"
    assert by_id.loc["AEPSPEP5", "path"].endswith("Anuario Estadístico > Exploración y Extracción")
    assert by_id.loc["INDI02", "title"] == "Producción de gas natural"


def test_docinst_holds_five_of_the_codes_the_main_menu_does_not_list(cache):
    base = pm.pemex_bdi_catalog(cache_dir=cache)
    full = pm.pemex_bdi_catalog(cache_dir=cache, include_docinst=True)
    assert len(base) == 91 and (~base["in_tree"]).sum() == 5
    assert len(full) == 86 + 58 and full["in_tree"].all()
    docinst = full[full["path"].str.startswith("Documentos e Información Institucional")]
    assert {"INDI01", "INDI07", "INDI08", "INDI09", "INDI12"} <= set(docinst["code"])


def put(cache, code, text, name=None):
    last = pd.Timestamp.today().year
    (cache / "pemex_bdi" / (name or f"{code}_annual_1960_{last}.csv")).write_text(text, encoding="utf-8")


def test_coverage_gives_every_menu_entry_a_state_with_its_reason(cache, monkeypatch):
    put(cache, "INDI07", (MAPPED / "INDI07_annual_2019_2026.csv").read_text(encoding="utf-8"))
    put(cache, "IVOLXCO", raw_text("IVOLXCO_extract.csv"))
    put(cache, "MESTADOP", raw_text("MESTADOP_extract.csv"))
    real = api.fetch_bdi_table

    def only_cached(code, first, last, cache_dir=None, refresh=False, **kw):
        path = Path(cache_dir) / "pemex_bdi" / f"{code}_annual_{first}_{last}.csv"
        if not path.exists():
            raise BdiDownloadError("the export is not in the recorded cache")
        return real(code, first, last, cache_dir=cache_dir, refresh=refresh, **kw)

    monkeypatch.setattr(api, "fetch_bdi_table", only_cached)
    cov = pm.pemex_bdi_coverage(cache_dir=cache)
    assert len(cov) == 86 + 58 and set(cov["status"]) == {READ, PARTIAL, NOT_READ}
    assert (cov["reason"][cov["status"] != READ] != "").all()                 # every state but READ says why
    states = cov.drop_duplicates("code").set_index("code")["status"]
    assert states["INDI07"] == READ and states["IVOLXCO"] == PARTIAL and states["MESTADOP"] == PARTIAL
    assert states["INDI02"] == NOT_READ
    assert set(cov["branch"]) == {"Información estadística por proceso", "Datos Abiertos", "Documentos e Información Institucional"}
    row = cov[cov["code"] == "INDI07"].iloc[0]
    assert row["cells"] > 0 and row["first_period"] <= row["last_period"] and row["mapped"]
    assert row["unit"] == "miles de barriles diarios"
    # the same table in two folders of the menu keeps one state
    assert cov[cov["code"] == "INDI07"]["status"].nunique() == 1
    again = pm.pemex_bdi_coverage(cache_dir=cache, include_docinst=False)
    assert len(again) == 91 and set(again["branch"]) >= {"(not in the menu)"}


def test_the_raw_cells_of_a_cache_carry_the_version_of_each_download(cache, monkeypatch):
    put(cache, "INDI07", (MAPPED / "INDI07_annual_2019_2026.csv").read_text(encoding="utf-8"))
    last = pd.Timestamp.today().year
    from pypemex.sources.manifest import ManifestEntry, append_manifest, sha256_file  # noqa: PLC0415
    file_hash = sha256_file(cache / "pemex_bdi" / f"INDI07_annual_1960_{last}.csv")   # the manifest must match the file
    append_manifest(cache / "manifest.jsonl", ManifestEntry(url=table_url("INDI07", 1960, last), download_date="2026-12-21",
                                                            sha256=file_hash, version="bdi-INDI07-2026-12-21"))
    frame = pm.pemex_bdi_raw_cells(codes=["INDI07"], cache_dir=cache)
    assert set(frame["version"]) == {"bdi-INDI07-2026-12-21"} and set(frame["table_code"]) == {"INDI07"}
    assert set(frame["table_title"]) == {"Volumen de las exportaciones de petróleo crudo"}
    assert frame["partial_period"].sum() == (frame["period"] == str(last)).sum()


def test_the_coverage_report_counts_and_renders_every_state():
    frame = pd.DataFrame([
        {"branch": "A", "code": "X1", "title": "t1", "status": READ, "reason": "", "cells": 10, "rows": 2, "first_period": "2019", "last_period": "2025", "unit": "u"},
        {"branch": "A", "code": "X2", "title": "t|2", "status": PARTIAL, "reason": "mixed units", "cells": 5, "rows": 1, "first_period": "2020", "last_period": "2025", "unit": "u"},
        {"branch": "B", "code": "X1", "title": "t1", "status": READ, "reason": "", "cells": 10, "rows": 2, "first_period": "2019", "last_period": "2025", "unit": "u"},
        {"branch": "B", "code": "X3", "title": "t3", "status": NOT_READ, "reason": "HTTP 500", "cells": 0, "rows": 0, "first_period": "", "last_period": "", "unit": ""},
    ])
    counts = coverage_counts(frame)
    assert counts.set_index(["branch", "status"]).loc[("A", READ), "cells"] == 10
    text = coverage_markdown(frame)
    assert "| READ | 2 | 1 | 10 |" in text and "| NOT READ | 1 | 1 | 0 |" in text and "| **All** | **4** | **3** | **15** |" in text
    assert "t\\|2" in text and "HTTP 500" in text and "## B" in text


# ---- real download (only with PYPEMEX_RUN_NETWORK=1) ------------------------------------------------------------

@pytest.fixture
def real_network(monkeypatch):
    monkeypatch.undo()


@pytest.mark.network
def test_real_bdi_reads_at_least_ten_different_tables_and_the_mapped_ones_keep_their_control_figures(real_network):
    """Twelve tables of the menu from ebdi.pemex.com into .cache\\f20_network (git-ignored), 2019-2025; the raw layer
    holds figures for each, the eight mapped tables still equal the annex 4T25D control figures and the recorded files."""
    cache = Path(__file__).resolve().parents[1] / ".cache" / "f20_network"
    codes = ["INDI07", "INDI08", "INDI01", "INDI09", "INDI04", "INDI06", "INDI12", "INDI05",
             "EGASRAI", "IVOLXCO", "PROCRU18", "QEPTROQ", "DANPZST", "NVISWEB"]
    frame = pm.pemex_bdi_raw_cells(codes=codes, first_year=2019, last_year=2025, cache_dir=cache, refresh=True)
    assert frame["table_code"].nunique() >= 10 and frame["table_code"].nunique() == len(set(frame["table_code"]))
    assert set(frame["table_code"]) >= {"INDI07", "INDI08", "EGASRAI", "IVOLXCO", "PROCRU18"}
    assert (frame["value"].notna()).all() and set(frame["attribution"]) == {ATTRIBUTION_PEMEX}
    assert (frame["version"] != "").all()
    got = {(r.table_code, r.original_label, r.period): r.value for r in frame.itertuples()}
    assert got[("INDI07", "Total", "2024")] == pytest.approx(806.126765027322, abs=1e-9)   # annex 4T25D sheet 16
    assert got[("INDI07", "Total", "2025")] == pytest.approx(580.6207999999999, abs=1e-9)
    assert got[("INDI09", "Total", "2024")] == pytest.approx(70.5653004743088, abs=1e-9)    # annex sheet 18
    assert got[("INDI09", "Total", "2025")] == pytest.approx(61.1110822704118, abs=1e-9)
    partners = [v for (c, label, p), v in got.items() if c == "INDI01" and p == "2024" and label.startswith("Total Hidrocarburos líquidos de PEP (con socios)")]
    assert partners and partners[0] == pytest.approx(1759.04526400273, abs=1e-5)             # annex sheet 1
    for code in sorted(BDI_TABLES):                                                           # the mapped reader agrees
        mapped = pm.pemex_bdi_table(code, 2019, 2025, cache_dir=cache)
        raw = frame[frame["table_code"] == code]
        recorded = {(c.label, str(c.year)): c.value
                    for c in extract_bdi_table((MAPPED / f"{code}_annual_2019_2026.csv").read_text(encoding="utf-8"), code)
                    if c.year <= 2024}
        live = {(r.original_label, r.period): r.value for r in raw.itertuples() if int(r.period) <= 2024}
        for key, expected in recorded.items():
            assert live[key] == pytest.approx(expected, abs=1e-6), (code, key)
        assert len(mapped) == len(raw)


# ---- the other layouts met in the full run -------------------------------------------------------------------

def test_a_table_whose_columns_are_plain_years_and_whose_band_is_only_observado_is_read():
    """The capacity tables (AEPSTRI5...) print '2019' instead of 'I/2019' under the band 'OBSERVADO'."""
    table = read("AEPSTRI5")
    assert table.layout == "periods" and table.years == [2023, 2024, 2025, 2026] and table.tokens == len(table.cells)
    assert table.unit == "miles de barriles diarios" and table.status in (READ, PARTIAL)
    got = {(c.label, c.period): c.value for c in table.cells}
    assert got[("Destilación atmosférica de crudo (b)", "2025")] == pytest.approx(1750.0)


def test_a_row_that_is_only_a_unit_gives_the_unit_of_the_rows_below_it():
    table = read("AEPSPEP10")
    assert table.unit == "" and table.cells
    assert {c.unit for c in table.cells} == {"millones de pies cúbicos diarios"} and {c.unit_source for c in table.cells} == {"section"}
    assert table.status == READ and not any("(millones" in c.label for c in table.cells)


def test_a_unit_line_without_parentheses_is_read_as_the_unit_and_said_so():
    text = raw_text("AEPSTRI5_extract.csv").replace('"(miles de barriles diarios)"', '"miles de barriles diarios"')
    table = read_raw_table(text, "AEPSTRI5")
    assert table.unit == "miles de barriles diarios" and "table" in {c.unit_source for c in table.cells}
    assert table.status == PARTIAL and "not in parentheses" in table.reason


def test_every_figure_has_its_own_identity_in_the_frame_including_the_column_of_a_dimension_table():
    """(document, line, column_label, period) is unique, so tables with a repeated label or a dimension in the columns
    lose nothing in the long frame."""
    tables = [read("REPETRE", "REPETRE_annual_2025_2025.csv"), read("HCSRSV", "HCSRSV_annual_2025_2025.csv"),
              read("IVOLXCO"), read("EGASRAI"), read("MESTADOP")]
    frame = raw_frame(tables)
    assert not frame.duplicated(["document", "line", "column_label", "period"]).any()
    total = frame[(frame["document"] == "REPETRE_annual_2025_2025.csv") & (frame["original_label"] == "Total")]
    assert sorted(total["column_label"]) == sorted(["Total", "Cadereyta", "Dos Bocas", "Madero", "Minatitlán", "Salamanca", "Salina Cruz", "Tula"])
    assert (frame.loc[frame["document"] == "IVOLXCO_extract.csv", "column_label"] == "").all()
