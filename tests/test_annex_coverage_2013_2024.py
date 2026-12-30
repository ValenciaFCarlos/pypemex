"""EXP-1: the annex tables of the 2013-2024 workbooks that earlier mappings left out.

The rule tests build small invented sheets (invented labels and numbers, no Pemex figure). The structure tests read the
workbooks of the repository's ``.cache`` when they are there and check sheets, titles and counts only, never a figure; each
is skipped when its workbook is not in the cache.
"""
import re
from pathlib import Path

import pandas as pd
import pytest

from pypemex.extract.pemex_annexes import (
    ANNEX_RAW_COLUMN_DTYPES,
    extract_annexes,
    find_tables,
)
from pypemex.normalize.pemex_annexes import _document_quarter, normalize_annexes, parse_span

REPO_CACHE = Path(__file__).resolve().parents[1] / ".cache" / "pemex_annexes"


def cells_of(document, sheet_number, grid):
    """``grid``: ``{"B4": "text" | number}`` -> the raw-cells frame of one sheet."""
    rows = []
    for ref, value in grid.items():
        column = 0
        for letter in re.match(r"[A-Z]+", ref).group():
            column = column * 26 + ord(letter) - 64
        number = isinstance(value, (int, float))
        rows.append({"document": document, "sheet_number": sheet_number, "sheet_name": str(sheet_number),
                     "row": int(re.search(r"\d+", ref).group()), "column": column, "cell": ref,
                     "cell_type": "number" if number else "text", "raw_value": repr(float(value)) if number else value})
    return pd.DataFrame(rows).astype(ANNEX_RAW_COLUMN_DTYPES)


def asset_sheet(figures):
    """The shape of 'Producción de crudo por activo': a year over 1T..4T, one row per region, a unit row."""
    grid = {"B3": "PEMEX\nProducción de crudo por activo", "C6": 2015, "D6": 2016, "E6": 2017,
            "E7": "1T", "F7": "2T", "G7": "3T", "H7": "4T", "C8": "(Mbd)", "B9": "Total", "B10": "Región Norte"}
    for row in (9, 10):
        for column, value in zip("CDEFGH", figures):
            if value is not None:
                grid[f"{column}{row}"] = value
    return grid


# ---- rules, on invented sheets -------------------------------------------------

def test_quarters_after_the_last_one_with_a_figure_are_zero_placeholders_and_are_not_data():
    cells = cells_of("Anexo 2T17.xls", 4, asset_sheet([100.0, 110.0, 120.0, 130.0, 0.0, 0.0]))
    mapped = normalize_annexes(cells, "all")
    rows = mapped[mapped["concept"].str.startswith("crude_production_by_asset|")]
    assert not rows.empty
    assert set(rows[rows["period_type"] == "quarter"]["period"]) == {"2017Q1", "2017Q2"}
    assert (rows["value"] != 0).all()


def test_a_table_whose_last_figure_is_not_the_quarter_of_the_book_is_still_not_mapped():
    # the book is 1T17 but the last quarter with a figure is the second: nothing is guessed or corrected
    cells = cells_of("Anexo 1T17.xls", 4, asset_sheet([100.0, 110.0, 120.0, 130.0, 0.0, 0.0]))
    mapped = normalize_annexes(cells, "all")
    assert not mapped["concept"].str.startswith("crude_production_by_asset|").any()
    assert mapped.attrs["unclassified_columns"] >= 1


def test_the_older_title_of_production_by_asset_is_its_own_table_not_the_blocks_table():
    cells = cells_of("Anexo 2T17.xls", 4, asset_sheet([100.0, 110.0, 120.0, 130.0, 0.0, 0.0]))
    concepts = set(normalize_annexes(cells, "all")["concept"])
    assert "crude_production_by_asset|total" in concepts
    assert "crude_production_by_asset|northern_region" in concepts
    assert not any(c.startswith("crude_production_by_block") for c in concepts)


def test_an_english_as_of_header_is_a_closing_date():
    span = parse_span("As of December 31,")
    assert (span.start_month, span.end_month, span.end_day, span.year) == (None, 12, 31, None)
    assert parse_span("As of June 30, 2020").year == 2020


def test_a_cell_with_only_spaces_is_not_the_title_of_a_sheet():
    cells = cells_of("Anexos 3T19.xls", 12, {"B3": "  ", "B4": "Proceso de gas natural y producción", "C8": 1.0})
    assert find_tables(cells)["title"].tolist() == ["Proceso de gas natural y producción"]


def test_the_period_of_a_book_is_read_from_its_name_or_from_its_closing_date():
    assert _document_quarter("Anexos 4T25D.xls") == (4, 2025)
    assert _document_quarter("Anexo_1T16.xls") == (1, 2016)
    assert _document_quarter("141231_anexos_e.xls") == (4, 2014)
    assert _document_quarter("resultados_page.html") is None


def test_the_2013_style_maturity_table_is_read_with_its_old_units():
    grid = {"B3": "PEMEX", "B4": "Perfil de vencimientos de la deuda", "C6": "Al 31 de diciembre de 2014",
            "C7": "(Ps. MM)", "D7": "(U.S.$MM)", "B8": "Deuda total", "C8": 3.0, "D8": 0.25,
            "B9": "En pesos mexicanos", "C9": 2.0, "D9": 0.2, "B10": 2015, "C10": 1.0, "D10": 0.1,
            "B11": "2019 en adelante", "C11": 1.0, "D11": 0.1}
    mapped = normalize_annexes(cells_of("141231_anexos_e.xls", 30, grid), "all")
    rows = mapped[mapped["concept"].str.startswith("debt_maturity|")]
    assert set(rows["currency"]) == {"MXN", "USD"} and set(rows["unit"]) == {"millions"}
    assert {"debt_maturity|total|total", "debt_maturity|pesos|year_2015"} <= set(rows["concept"])
    assert set(rows["period"]) == {"2014"}


def test_the_english_exposure_headers_of_4t19_are_read():
    grid = {"B3": "PEMEX", "B4": "Exposición del principal de la deuda financiera(1)", "C6": "Al 31 de diciembre de",
            "E6": "Al 31 de diciembre de", "C7": 2018, "D7": 2019, "E7": 2018, "F7": 2019,
            "C8": "By currency", "E8": "At fixed rate", "B9": "Total", "C9": 1.0, "D9": 1.0, "E9": 0.5, "F9": 0.5}
    rows = normalize_annexes(cells_of("Anexos 4T19.xls", 30, grid), "all")
    concepts = set(rows[rows["concept"].str.startswith("debt_exposure|")]["concept"])
    assert concepts == {"debt_exposure|by_currency|total", "debt_exposure|fixed_rate|total"}


# ---- the real workbooks: structure only ----------------------------------------

def book(name):
    path = REPO_CACHE / name
    if not path.exists():
        pytest.skip(f"{name} is not in the repository cache")
    return path


@pytest.mark.parametrize("name", ["Anexo_1T16.xls", "Anexo 4T16.xls", "Anexos 4T17.xls", "Anexos 4T19.xls", "Anexos 4T24.xls"])
def test_a_workbook_of_each_period_is_read_sheet_by_sheet(name):
    cells, sheet_table, tables = extract_annexes([book(name)])
    assert sheet_table["read"].all() and (sheet_table["cells_with_value"] > 0).all()
    assert len(sheet_table) == len(tables)                  # every sheet gets a table or index row
    assert 30 <= (tables["kind"] == "table").sum() <= 36    # 32 to 34 tables plus the index in these workbooks


@pytest.mark.parametrize("name, expected", [
    ("Anexo_1T16.xls", {"crude_production_by_asset", "offshore_platforms", "reference_information", "debt_maturity"}),
    ("Anexo 4T16.xls", {"crude_production_by_asset", "offshore_platforms", "debt_maturity", "debt_exposure"}),
    ("141231_anexos_e.xls", {"crude_production_by_asset", "offshore_platforms", "reference_information",
                              "debt_maturity", "debt_exposure"}),
    ("Anexos 4T17.xls", {"crude_production_by_asset", "offshore_platforms", "ebitda_annual_history", "debt_maturity"}),
    ("Anexos 4T19.xls", {"debt_exposure", "debt_maturity", "natural_gas_production_by_asset_total"}),
    ("Anexos 4T23_D.xlsx", {"offshore_platforms", "debt_maturity", "debt_exposure"}),
])
def test_the_tables_added_for_2013_2024_deliver_rows_from_the_real_workbooks(name, expected):
    cells = extract_annexes([book(name)])[0]
    mapped = normalize_annexes(cells, "all")
    delivered = {c.split("|")[0] for c in mapped["concept"]}
    assert expected <= delivered, f"{name}: missing {sorted(expected - delivered)}"


@pytest.mark.parametrize("name", ["Anexo_1T16.xls", "Anexos 2T15.xls", "Anexo 2T18.xls", "Anexos 2T21.xls", "Anexos 3T24.xls",
                                  "140930_anexos_e.xls"])
def test_no_row_of_a_workbook_is_dated_after_its_own_quarter(name):
    quarter = _document_quarter(name)
    cells = extract_annexes([book(name)])[0]
    rows = normalize_annexes(cells, "all")
    quarters = rows[rows["period_type"] == "quarter"]["period"]
    last = f"{quarter[1]}Q{quarter[0]}"
    assert quarters.empty or quarters.max() <= last
