"""F27: the rows of the tables users search first (annexes read row by row, BDI tables by printed path), their controls
and the coverage by topic. Offline: hand-made grids and series. The real figures are in the network tests at the end
(they read the repository cache, ``.cache``, like the F25 tests)."""
import warnings

import pandas as pd
import pytest

import pypemex as pm
from pypemex.catalog.annex_tables import ANNEX_TABLES, AnnexTable
from pypemex.catalog.topics import TOPICS, topic_of
from pypemex.normalize.pemex_annexes import _table_rows, normalize_annexes
from pypemex.normalize.pemex_bdi import normalize_raw_path
from pypemex.validate.homologation_control import verify
from pypemex.validate.topic_coverage import topic_coverage

TABLE = {t.key: t for t in ANNEX_TABLES}


def grid_of(rows):
    """``rows``: list of (row number, label, [figures under C, D]); a figure of None leaves the cell empty."""
    grid = {(3, 3): ("text", "Del 1 de enero al 31 de diciembre de"), (3, 4): ("text", "Del 1 de enero al 31 de diciembre de"),
            (4, 3): ("number", "2024"), (4, 4): ("number", "2025"),
            (5, 3): ("text", "(MXN millones)"), (5, 4): ("text", "(MXN millones)")}
    for number, label, values in rows:
        grid[(number, 2)] = ("text", label)
        for column, value in zip((3, 4), values):
            if value is not None:
                grid[(number, column)] = ("number", str(value))
    return grid


def read(key, rows, taken=frozenset(), document="Anexos 4T25D.xls"):
    return _table_rows(document, "v", 1, "A title", grid_of(rows), TABLE[key], set(taken), [0])


# ---- the row reader -----------------------------------------------------------------------------------------------

def test_every_row_with_a_figure_is_a_concept_named_in_english_or_by_its_printed_label():
    rows = read("income_statement", [(6, "Ingresos financiero", [1, 2]), (7, "Ingreso financiero", [3.5, 4.5]),
                                     (8, "Otra cosa rara (1)", [5, 6])])
    by_concept = {r["concept"]: r for r in rows}
    assert set(by_concept) == {"income_statement|ingresos_financiero", "income_statement|finance_income",
                               "income_statement|otra_cosa_rara"}
    assert by_concept["income_statement|finance_income"]["original_label"] == "Ingreso financiero"
    assert {r["unit"] for r in rows} == {"millions"} and {r["currency"] for r in rows} == {"MXN"}
    assert {r["period"] for r in rows} == {"2024", "2025"} and all(r["period_type"] == "annual" for r in rows)


def test_a_cell_taken_by_a_curated_concept_is_not_read_twice_and_a_repeated_label_gets_an_ordinal():
    rows = read("income_statement", [(6, "Ventas en México", [1, 2]), (7, "Otros", [3, 4]), (8, "Otros", [5, 6])],
                taken={"C6", "D6"})
    assert sorted({r["concept"] for r in rows}) == ["income_statement|otros", "income_statement|otros|2"]
    assert not any(r["page_or_table"].endswith(("C6", "D6")) for r in rows)


def test_a_heading_is_part_of_the_concept_and_a_row_with_only_a_note_is_not_a_heading():
    grid = grid_of([(6, "Gas natural", [1, 2]), (9, "Gas natural", [3, 4])])
    grid[(8, 2)] = ("text", "Memorandum")
    grid[(7, 2)] = ("text", "Nota"); grid[(7, 3)] = ("text", "N/A")   # something under a period column, not a figure
    rows = _table_rows("Anexos 4T25D.xls", "v", 1, "A title", grid, AnnexTable("t", "x", "production"), set(), [0])
    assert [r["concept"] for r in rows if r["page_or_table"].endswith("C6")] == ["t|gas_natural"]
    assert [r["concept"] for r in rows if r["page_or_table"].endswith("C9")] == ["t|memorandum|gas_natural"]


def test_units_come_from_the_label_then_the_header_then_the_row_above_and_a_ratio_is_not_guessed():
    grid = {(3, 3): ("text", "Al 31 de diciembre de"), (3, 4): ("text", "Al 31 de diciembre de"),
            (4, 3): ("number", "2024"), (4, 4): ("number", "2025"),
            (6, 2): ("text", "Crudo (Mbd)"), (6, 3): ("number", "800"), (6, 4): ("number", "700"),
            (7, 2): ("text", "Maya(2)"), (7, 3): ("number", "500"), (7, 4): ("number", "400"),
            (8, 2): ("text", "Gas seco (MMpcd)(3)"), (8, 3): ("number", "0.69"), (8, 4): ("number", "0.66"),
            (9, 2): ("text", "Crudo ligero / proceso total"), (9, 3): ("number", "0.48"), (9, 4): ("number", "0.44")}
    rows = _table_rows("Anexos 4T25D.xls", "v", 1, "T", grid, TABLE["export_volume"], set(), [0])
    unit = {r["concept"].split("|")[-1]: r["unit"] for r in rows}
    assert unit == {"crude_oil": "Mbd", "maya": "Mbd", "dry_gas": "MMpcd", "crudo_ligero_proceso_total": "ratio"}
    assert {r["period"] for r in rows} == {"2024", "2025"}


def test_no_unit_is_made_up_when_nothing_prints_one():
    rows = read("financial_indicators", [(6, "Capital sin etiqueta", [1, 2])])
    assert {r["unit"] for r in rows} == {"millions"}          # the header prints one
    grid = grid_of([(6, "Pozos raros", [1, 2])])
    for key in [(5, 3), (5, 4)]:
        del grid[key]
    rows = _table_rows("Anexos 4T25D.xls", "v", 1, "T", grid, TABLE["export_volume"], set(), [0])
    assert {r["unit"] for r in rows} == {"unknown"} and {r["currency"] for r in rows} == {None}


# ---- topics --------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("title,topic", [
    ("Deuda financiera consolidada total", "debt"), ("Estados consolidados de flujo de efectivo", "cash_flow"),
    ("Impuestos y derechos", "taxes_duties"), ("Estado de resultados consolidado", "revenue"),
    ("Producción de gas natural por activo integral", "production"), ("Proceso de crudo", "refining_gasoline"),
    ("Volumen de exportaciones", "trade"), ("Reservas de Hidrocarburos, vigente a partir de 2003", "reserves"),
    ("Estructura de precios de gasolinas y diesel", "refining_gasoline"), ("Recursos humanos", "other"),
])
def test_topic_of_a_title(title, topic):
    assert topic_of(title) == topic and topic in TOPICS


# ---- controls: a series reproduced by another table ------------------------------------------------------------------

def series(source, table, points):
    return (source, table, {("annual", str(y)): [v] for y, v in points.items()})


def test_a_series_reproduced_in_three_periods_by_another_table_is_verified_and_a_coincidence_is_not():
    base = {2020: 100.0, 2021: 200.0, 2022: 300.0, 2023: 400.0}
    data = {
        "bdi|a": series("bdi", "bdi|T1", base),
        "bdi|b": series("bdi", "bdi|T2", base),                                   # the same figures, another table
        "bdi|c": series("bdi", "bdi|T1", {y: v + 1000 for y, v in base.items()}),
        "bdi|d": series("bdi", "bdi|T3", {2020: 100.0, 2021: 200.0, 2022: 999.0, 2023: 888.0}),  # two of four
        "bdi|e": series("bdi", "bdi|T1", base),                                   # the same table as "a": no control
        "annex|f": series("annex", "annex|F", {2020: 100.04, 2021: 199.97, 2022: 300.0, 2023: 400.05}),   # rounding
        "bdi|z": series("bdi", "bdi|T9", {2020: 0.0, 2021: 0.0, 2022: 0.0}),       # zeros are not evidence
    }
    status = dict(zip(verify(data)["row_id"], verify(data)["status"]))
    assert status["bdi|b"] == "verified" and status["bdi|a"] == "verified"
    assert status["bdi|c"] == "no_control" and status["bdi|d"] == "no_control" and status["bdi|z"] == "no_control"
    assert status["annex|f"] == "verified"            # across sources the rounding of the figures is accepted
    only_own_table = verify({k: v for k, v in data.items() if k in ("bdi|a", "bdi|e")})
    assert set(only_own_table["status"]) == {"no_control"}


def test_an_annex_that_reproduces_a_bdi_row_is_kept_even_when_a_bdi_twin_matches_in_more_periods():
    """A row reproduced by a BDI twin (weak) and also by an annex (another document) is reported with the annex."""
    base = {2018: 100.0, 2019: 200.0, 2020: 300.0, 2021: 400.0, 2022: 500.0}
    data = {"bdi|a": series("bdi", "bdi|T1", base),
            "bdi|twin": series("bdi", "bdi|T2", base),                                         # five periods
            "annex|b": series("annex", "annex|B", {y: v for y, v in base.items() if y != 2018})}   # four periods
    out = verify(data).set_index("row_id")
    assert out.loc["bdi|a", "counterpart"] == "annex|b"
    assert out.loc["bdi|twin", "counterpart"] == "annex|b"
    assert out.loc["annex|b", "status"] == "verified"      # the annex is reproduced by the BDI rows, as before


def test_two_matching_periods_across_sources_are_not_enough():
    data = {"bdi|a": series("bdi", "bdi|T1", {2020: 100.0, 2021: 200.0}),
            "annex|b": series("annex", "annex|B", {2020: 100.0, 2021: 200.0})}
    assert set(verify(data)["status"]) == {"no_control"}


# ---- BDI by printed path ----------------------------------------------------------------------------------------------

def raw_rows(rows):
    columns = ["table_code", "table_title", "section", "original_label", "column_label", "period", "value", "unit",
               "unit_source", "source", "document", "version", "partial_period", "read_status", "line", "indent",
               "attribution"]
    return pd.DataFrame([["RSVX", "Reservas", s, label, col, p, v, "MMb", "table", "pemex_bdi", "RSVX.csv", "", False,
                          "READ", line, 0, ""] for s, label, col, p, v, line in rows], columns=columns)


def test_a_bdi_table_is_mapped_by_its_printed_path_and_refused_when_the_path_repeats():
    ok = raw_rows([("Probadas", "Región Sur", "Crudo", "2023", 1.5, 10), ("Probadas", "Región Sur", "Crudo", "2024", 2.5, 10),
                   ("Probables", "Región Sur", "Crudo", "2024", 3.5, 20)])
    frame = normalize_raw_path(ok)
    assert sorted(set(frame["concept"])) == ["bdi|RSVX|probables|region_sur|crudo", "bdi|RSVX|probadas|region_sur|crudo"]
    assert (frame["unit"] == "MMb").all() and frame["page_or_table"].str.contains("line 10, column I/2023").any()
    repeated = raw_rows([("", "Región Sur", "Crudo", "2024", 1.0, 10), ("", "Región Sur", "Crudo", "2024", 2.0, 20)])
    with pytest.raises(ValueError, match="not unique"):
        normalize_raw_path(repeated)


# ---- coverage by topic ---------------------------------------------------------------------------------------------

def test_coverage_by_topic_splits_previous_verified_and_no_control_and_adds_up():
    cells = pd.DataFrame({"document": ["a.xls"] * 4, "sheet_number": [1, 1, 1, 1], "cell": ["C9", "C10", "C11", "C12"],
                          "title": ["Impuestos y derechos"] * 4})
    mapped = pd.DataFrame({
        "concept": ["income_tax", "taxes_and_duties|duties", "taxes_and_duties|other"], "currency": ["MXN"] * 3,
        "unit": ["millions"] * 3, "document": ["a.xls"] * 3,
        "page_or_table": ["sheet 1: Impuestos y derechos | C9", "sheet 1: Impuestos y derechos | C10",
                          "sheet 1: Impuestos y derechos | C11"]})
    controls = pd.DataFrame({"row_id": ["annex|taxes_and_duties|duties|MXN|millions"], "status": ["verified"]})
    raw = pd.DataFrame({"table_code": ["INDI01", "INDI01"], "table_title": ["Reservas x"] * 2, "line": [5, 6],
                        "period": ["2024", "2024"], "value": [1.0, 2.0]})
    bdi = pd.DataFrame({"table": ["INDI01"], "concept": ["bdi|INDI01|x"], "value": [1.0], "period": ["2024"],
                        "page_or_table": ["cuadro INDI01 (T), line 5, column I/2024"]})
    frame = topic_coverage(cells, mapped, raw, bdi, controls).set_index(["source", "topic"])
    row = frame.loc[("pemex_annexes", "taxes_duties")]
    assert (row["cells"], row["previous"], row["verified"], row["no_control"], row["open"]) == (4, 1, 1, 1, 1)
    assert row["homologated"] == 3 and row["percent"] == 75.0
    assert frame.loc[("pemex_annexes", "(all)"), "cells"] == 4
    assert frame.loc[("pemex_bdi", "reserves"), "previous"] == 1 and frame.loc[("pemex_bdi", "reserves"), "open"] == 1


# ---- real figures (PYPEMEX_RUN_NETWORK=1, repository cache) ------------------------------------------------------------

@pytest.fixture(scope="module")
def annex_rows():
    from pypemex.api import _annex_inputs

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        _, _, mapped = _annex_inputs(".cache", False)
    return mapped


def printed(frame, concept, period, document="Anexos 4T25D.xls", period_type="annual", currency="MXN"):
    money = frame["currency"].isna() if currency is None else frame["currency"] == currency
    rows = frame[(frame["concept"] == concept) & (frame["document"] == document) & (frame["period"] == period)
                 & (frame["period_type"] == period_type) & money]
    assert len(rows) == 1, (concept, period, len(rows))
    return float(rows["value"].iloc[0])


@pytest.mark.network
def test_published_cells_of_the_audited_annex_4t25d(annex_rows):
    """The figures are the cells the annex prints (annual column, MXN millions; Mbd for volumes). Each concept is new in F27."""
    assert printed(annex_rows, "income_statement|total_taxes_and_duties", "2024") == pytest.approx(290281.20, abs=0.01)
    assert printed(annex_rows, "income_statement|petroleum_welfare_duty", "2025") == pytest.approx(194573.04, abs=0.01)
    assert printed(annex_rows, "cash_flow_statement|investing|purchases_of_property_plant_and_equipment", "2024") ==         pytest.approx(-230138.54, abs=0.01)
    assert printed(annex_rows, "balance_sheet|total_assets", "2025", period_type="instant") == pytest.approx(2219467.01, abs=0.01)
    assert printed(annex_rows, "balance_sheet|total_liabilities", "2024", period_type="instant") == pytest.approx(4192528.32, abs=0.01)
    assert printed(annex_rows, "sales_revenue|export_sales", "2025") == pytest.approx(537845.53, abs=0.01)
    assert printed(annex_rows, "sales_revenue|domestic|petroleum_products", "2025") == pytest.approx(935502.12, abs=0.01)
    assert printed(annex_rows, "consolidated_debt|net_financial_debt", "2025", period_type="instant") == pytest.approx(1368646.80, abs=0.01)
    assert printed(annex_rows, "import_volume|motor_gasoline", "2025", currency=None) == pytest.approx(343.78, abs=0.01)
    assert printed(annex_rows, "production_statistics|explotacion|liquid_hydrocarbons", "2025", currency=None) ==         pytest.approx(1635.49, abs=0.01)


@pytest.mark.network
def test_a_published_total_is_the_sum_of_its_published_parts(annex_rows):
    """Domestic sales by product add up to the printed domestic total (the library delivers the cells, the test adds)."""
    def cell(concept, period):
        return printed(annex_rows, concept, period)

    parts = ["sales_revenue|domestic|dry_gas", "sales_revenue|domestic|petroleum_products",
             "sales_revenue|domestic|petrochemicals", "sales_revenue|domestic|automotive_fuel_incentive"]
    for period in ("2024", "2025"):
        assert sum(cell(p, period) for p in parts) == pytest.approx(cell("domestic_sales", period), abs=0.1)
        products = ["domestic_gasoline_sales_income", *[f"sales_revenue|domestic|{p}" for p in
                                                        ("fuel_oil", "diesel", "lpg", "jet_fuel", "other")]]
        assert sum(cell(p, period) for p in products) == pytest.approx(
            cell("sales_revenue|domestic|petroleum_products", period), abs=0.1)


@pytest.mark.network
def test_the_same_figure_printed_in_two_places_cash_and_debt(annex_rows):
    """The debt table prints the cash of the balance sheet: two tables of the same annex, one figure."""
    for period in ("2024", "2025"):
        assert printed(annex_rows, "consolidated_debt|cash_and_cash_equivalents", period, period_type="instant") == pytest.approx(
            printed(annex_rows, "cash_and_cash_equivalents", period, period_type="instant"), abs=0.01)


@pytest.mark.network
def test_the_same_figure_printed_in_two_places_taxes_and_finance_income(annex_rows):
    """Income-statement lines equal the figure another table of the same annex prints (cash flow, interest table)."""
    for period in ("2024", "2025"):
        assert printed(annex_rows, "income_statement|finance_income", period) == pytest.approx(
            printed(annex_rows, "interest_income", period), abs=0.01)
    assert printed(annex_rows, "income_statement|total_taxes_and_duties", "2024") == pytest.approx(
        printed(annex_rows, "cash_flow_statement|operating|taxes_and_duties_on_profit", "2024"), abs=0.01)
    assert printed(annex_rows, "income_statement|finance_income", "2025") == pytest.approx(11918.62, abs=0.01)  # control_figures.md


@pytest.mark.network
@pytest.mark.parametrize("concept,code,bdi_concept,year", [
    ("production_statistics|explotacion|liquid_hydrocarbons", "DAPROC", "bdi|DAPROC|hidrocarburos_liquidos", "2024"),
    ("production_statistics|explotacion|natural_gas", "DAPROGN", "bdi|DAPROGN|gas_natural", "2024"),
    ("production_statistics|transformacion_industrial|crude_oil_processed", "DAPRCCREF", "bdi|DAPRCCREF|total", "2024"),
    ("crude_export_volume", "INDI07", "bdi|INDI07|total", "2024"),
    ("domestic_sales_volume|motor_gasoline", "INDI05", "bdi|INDI05|gasolinas_automotrices", "2024"),
    ("petroleum_products_output|motor_gasoline", "INDI04", "bdi|INDI04|gasolinas_disponibles", "2024"),
])
def test_annex_annual_figures_match_the_bdi_to_its_rounding(annex_rows, concept, code, bdi_concept, year):
    """The same quantity printed by two sources: the annex (two decimals) and a BDI table (one decimal in the export)."""
    bdi = pm.pemex_bdi_table(code, cache_dir=".cache")
    published = float(bdi[(bdi["concept"] == bdi_concept) & (bdi["period"] == year)]["value"].iloc[0])
    assert printed(annex_rows, concept, year, currency=None) == pytest.approx(published, abs=0.06)


@pytest.mark.network
def test_the_controls_over_the_repository_cache():
    controls = pm.homologation_controls(cache_dir=".cache")
    assert set(controls["status"]) == {"verified", "no_control"}
    verified = controls[controls["status"] == "verified"]
    assert (verified["matched"] >= 3).all() and (verified["counterpart"] != "").all()
    assert (controls[controls["status"] == "no_control"]["counterpart"] == "").all()
    topics = pm.coverage_by_topic(cache_dir=".cache")
    total = topics[topics["topic"] == "(all)"].set_index("source")
    assert (total["previous"] + total["verified"] + total["no_control"] == total["homologated"]).all()
    assert (total["homologated"] + total["open"] == total["cells"]).all()
    plain = pm.coverage(sources=["pemex_annexes", "pemex_bdi"], cache_dir=".cache")
    plain = plain[plain["scope"] == "source"].set_index("source")
    assert total.loc["pemex_annexes", "homologated"] == plain.loc["pemex_annexes", "homologated"]
    assert total.loc["pemex_bdi", "homologated"] == plain.loc["pemex_bdi", "homologated"]
    # the concepts of before F27 keep their counts (annexes +49 in F30: the USD columns of the old workbooks keep their unit)
    assert total.loc["pemex_annexes", "previous"] == 7704 and total.loc["pemex_bdi", "previous"] == 2721
