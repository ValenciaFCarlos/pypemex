"""F25: the default ranges reach the earliest year each source offers; the annexes before 2019 are read and said so.

The selection and the defaults are tested offline. The real pre-2019 workbooks run from the repository's ``.cache`` when
they are there (skipped otherwise).
"""
import inspect
from pathlib import Path

import pytest

import pypemex as pm
from pypemex import api
from pypemex.extract.pemex_annexes import extract_annexes
from pypemex.normalize.pemex_annexes import normalize_annexes
from pypemex.sources.pemex_annexes import AnnexLink
from pypemex.sources.pemex_bdi import fetch_bdi_table
from pypemex.validate.coverage import annexes_coverage

REPO_CACHE = Path(__file__).resolve().parents[1] / ".cache" / "pemex_annexes"


def link(name, kind, year, quarter=4):
    return AnnexLink(f"https://example.invalid/{name}", name, kind, year, quarter)


def test_default_annual_annexes_have_no_lower_year():
    links = [link("a09.xls", "annual", 2009), link("a18.xls", "annual", 2018), link("a25.xls", "annual", 2025),
             link("q18.xls", "quarterly", 2018), link("q24.xls", "quarterly", 2024), link("q25.xls", "quarterly", 2025, 1),
             link("noyear.xls", "annual", None), link("a.pdf", "annual", 2020)]
    chosen = [item.filename for item in api._select_annexes(links, None)]
    assert chosen == ["a09.xls", "a18.xls", "a25.xls", "q25.xls"]


def test_a_file_name_listed_twice_is_selected_once(monkeypatch):
    monkeypatch.setattr(api, "DEFAULT_QUARTERLY_FROM", 2024)
    links = [link("q24_d.xls", "quarterly", 2024), link("a24.xls", "annual", 2024), link("q24_d.xls", "annual", 2024)]
    assert [item.filename for item in api._select_annexes(links, None)] == ["q24_d.xls", "a24.xls"]
    assert [item.kind for item in api._select_annexes(links, None)] == ["annual", "annual"]


def test_the_annual_floor_is_only_a_parameter(monkeypatch):
    monkeypatch.setattr(api, "DEFAULT_ANNUAL_FROM", 2019)
    links = [link("a18.xls", "annual", 2018), link("a19.xls", "annual", 2019)]
    assert [item.filename for item in api._select_annexes(links, None)] == ["a19.xls"]


def test_bdi_and_shcp_defaults_reach_the_start_of_the_source():
    assert inspect.signature(pm.pemex_bdi_table).parameters["first_year"].default == 1960
    assert inspect.signature(fetch_bdi_table).parameters["first_year"].default == 1960
    assert inspect.signature(pm.shcp_table).parameters["first_year"].default is None


@pytest.fixture(scope="module")
def annual_2018():
    path = REPO_CACHE / "Anexos 4T18D.xls"
    if not path.exists():
        pytest.skip("the repository cache has no copy of Anexos 4T18D.xls")
    cells, sheets, tables = extract_annexes([path])
    frame = normalize_annexes(cells, "all", {path.name: "v"})
    return sheets, tables, frame


def test_the_2018_annual_annex_is_read_completely(annual_2018):
    sheets, tables, frame = annual_2018
    row = annexes_coverage(sheets, tables, frame).iloc[0]
    assert row["tables_detected"] == row["tables_mapped"] == 33
    assert frame["date"].dt.year.min() == 2014 and frame["date"].dt.year.max() == 2018


def test_the_2009_annual_annex_has_cells_but_no_mapped_table():
    path = REPO_CACHE / "091231_tablas_e.xls"
    if not path.exists():
        pytest.skip("the repository cache has no copy of 091231_tablas_e.xls")
    cells, sheets, tables = extract_annexes([path])
    assert len(cells) > 4000
    assert len(normalize_annexes(cells, "all", {path.name: "v"})) == 0
