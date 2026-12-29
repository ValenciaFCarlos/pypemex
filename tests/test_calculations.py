"""pypemex.calculations: every formula against published figures (offline), the replacement of a formula by the
user's own function, and the rules (no eval / exec, a new version when a formula changes, partial year not
annualised). Offline frames come from the same fixtures as the adapters' tests; the seven-year control figures
(cumulative loss, equity 2019-2025, mean net reduction) need the real annexes: network test at the end."""
import ast
import hashlib
import json
import socket
import warnings
from pathlib import Path

import pandas as pd
import pytest

import pypemex as pm
import pypemex.calculations as calc
from pypemex.calculations import engine
from pypemex.extract.pemex_bdi import extract_bdi_table
from pypemex.extract.pemex_annexes import extract_annexes
from pypemex.extract.shcp import extract_shcp
from pypemex.normalize.pemex_bdi import normalize_bdi
from pypemex.normalize.pemex_annexes import normalize_annexes
from pypemex.normalize.shcp import normalize_shcp
from pypemex.schema import SchemaError, make_frame, validate_frame
from test_pemex_annexes import BOOK_3T26, BOOK_4T25, book_bytes

FIXTURES = Path(__file__).parent / "fixtures"
PACKAGE = Path(calc.__file__).parent


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture(scope="module")
def annex_frame(tmp_path_factory):
    folder = tmp_path_factory.mktemp("books")
    for name in (BOOK_4T25, BOOK_3T26):
        (folder / name).write_bytes(book_bytes(name))
    cells = extract_annexes([folder / BOOK_4T25, folder / BOOK_3T26])[0]
    return normalize_annexes(cells, "latest")


@pytest.fixture(scope="module")
def shcp_frame():
    cells = extract_shcp(FIXTURES / "shcp" / "ingreso_gasto_finan_extract.csv", ("XAB21", "XAB"), 2019, None)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return normalize_shcp(cells, {})


@pytest.fixture(scope="module")
def bdi_frame():
    parts = []
    for code in ("INDI01", "INDI07"):
        text = (FIXTURES / "bdi" / f"{code}_annual_2019_2026.csv").read_text(encoding="utf-8")
        parts.append(normalize_bdi(extract_bdi_table(text, code, f"{code}.csv"), {}, partial_year=2026))
    return pd.concat(parts, ignore_index=True)


def got(result, name, period):
    rows = result[(result["concept"] == f"calc_{name}") & (result["period"] == period)]
    assert len(rows) == 1, (name, period, len(rows), result.attrs.get("skipped", {}).get(name))
    return float(rows["value"].iloc[0])


def cell(frame, concept, period, period_type="annual", unit="millions"):
    rows = frame[(frame["concept"] == concept) & (frame["period"] == period) & (frame["period_type"] == period_type)
                 & (frame["currency"] == "MXN") & (frame["unit"] == unit)]
    assert len(rows) == 1, (concept, period, len(rows))
    return float(rows["value"].iloc[0])


# ---- rules -----------------------------------------------------------------------------------------------------

def test_no_eval_exec_or_pandas_eval_in_the_calculations_package():
    offenders = []
    for path in PACKAGE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call):
                target = node.func
                name = target.id if isinstance(target, ast.Name) else getattr(target, "attr", "")
                if name in {"eval", "exec", "compile", "__import__"}:
                    offenders.append(f"{path.name}:{node.lineno} {name}")
    assert offenders == []


def test_each_formula_has_the_documentation_the_mission_asks_for():
    for name in calc.list_formulas()["name"]:
        f = calc.formula(name)
        assert f.definition and f.unit and f.control, name
        if f.origin != "standard":     # the formulas added in F52 have no indicator of the dashboard and no verified reference (left empty)
            assert f.reference and f.indicators, name
        else:
            assert f.reference == "" and not f.indicators, name
        assert f.version and f.source.lstrip().startswith(("def ", "@")), name
        assert f.concept == f"calc_{name}"


def test_a_changed_formula_needs_a_new_version():
    """tests/fixtures/calculations_formula_hashes.json pins (version, source hash) of each formula. If a function
    changes, raise its version and refresh the file: `python tests/test_calculations.py` prints the new content."""
    pinned = json.loads((FIXTURES / "calculations_formula_hashes.json").read_text(encoding="utf-8"))
    current = {n: [calc.formula(n).version, calc.formula(n).source_hash] for n in calc.list_formulas()["name"]}
    assert set(current) == set(pinned), "a formula was added or removed: refresh the pinned file"
    changed = [n for n in current if current[n][1] != pinned[n][1] and current[n][0] == pinned[n][0]]
    assert changed == [], f"the function of {changed} changed but its version did not"
    assert current == pinned, "versions or hashes differ from the pinned file: refresh it"


def test_the_percent_change_helper_and_its_thresholds_are_part_of_the_hash(monkeypatch):
    """F20: the auxiliary of the percent change (and its constants) is hashed with the 12 yoy_* / ytd_variation_*
    formulas, so changing it without raising their version fails test_a_changed_formula_needs_a_new_version."""
    from pypemex.calculations import formulas

    names = [n for n in calc.list_formulas()["name"] if n.startswith(("yoy_", "ytd_variation_"))]
    assert len(names) == 12
    before = {n: calc.formula(n).source_hash for n in names}
    monkeypatch.setattr(formulas, "NEAR_ZERO_MILLIONS", 0.5)
    helpers = [(h[0], 0.5) if isinstance(h, tuple) and h[0] == "NEAR_ZERO_MILLIONS" else h
               for h in calc.formula(names[0]).helpers]
    from dataclasses import replace
    assert replace(calc.formula(names[0]), helpers=tuple(helpers)).source_hash != before[names[0]]
    assert replace(calc.formula(names[0]), helpers=()).source_hash != before[names[0]]
    assert all(len(calc.formula(n).helpers) == 4 for n in names)


def test_unknown_formula_is_an_error():
    with pytest.raises(KeyError):
        calc.formula("no_such_formula")


# ---- control figures (offline, published cells of 4T25D and 3T26) -----------------------------------------------

def test_control_figures_of_the_inventory(annex_frame):
    result = calc.calculate(annex_frame)
    assert round(got(result, "gross_debt_to_ebitda", "2025"), 2) == 5.39           # Deuda / EBITDA 2025
    assert round(got(result, "net_margin", "2024"), 1) == -46.7              # Margen neto 2024, percent
    assert round(got(result, "current_ratio", "2024"), 2) == 0.36            # Razon circulante
    assert round(got(result, "current_ratio", "2025"), 2) == 0.49
    assert got(result, "working_capital", "2025") == pytest.approx(502236.041 - 1032777.060, abs=0.001)
    assert round(got(result, "net_flow_government", "2025") / 1000, 1) == 215.6   # 395.3 - 179.7
    assert round(got(result, "debt_maturing_within_one_year", "2025") / 1000, 1) == 345.2   # V1


def test_margins_and_ratios_equal_the_published_cells(annex_frame):
    result = calc.calculate(annex_frame)
    rev, gross, op, ebitda, net = (cell(annex_frame, c, "2025") for c in (
        "total_sales_and_services_income", "gross_profit", "operating_income", "ebitda", "net_result"))
    assert got(result, "gross_margin", "2025") == pytest.approx(gross / rev * 100)
    assert got(result, "operating_margin", "2025") == pytest.approx(op / rev * 100)
    assert got(result, "ebitda_margin", "2025") == pytest.approx(ebitda / rev * 100)
    assert got(result, "net_margin", "2025") == pytest.approx(net / rev * 100)
    assert got(result, "revenue_minus_gross_profit", "2025") == pytest.approx(rev - gross)
    cf = cell(annex_frame, "operating_cash_flow", "2025")
    assert got(result, "ebitda_cash_conversion", "2025") == pytest.approx(cf / ebitda * 100)
    assert got(result, "ebitda_to_finance_cost", "2025") == pytest.approx(ebitda / 149980.62553500777)


def test_finance_cost_to_avg_debt_uses_the_average_of_both_closings_and_has_no_first_year(annex_frame):
    result = calc.calculate(annex_frame, ["finance_cost_to_avg_debt"])
    d24, d25 = (cell(annex_frame, "total_financial_debt", y, "instant") for y in ("2024", "2025"))
    cost = abs(cell(annex_frame, "finance_cost", "2025"))
    assert got(result, "finance_cost_to_avg_debt", "2025") == pytest.approx(cost / ((d24 + d25) / 2) * 100)
    assert "2024" not in set(result["period"])        # no 2023 closing in the frame: n/a, as on the dashboard


def test_the_cost_structure_adds_to_one_hundred_and_the_waterfalls_close_the_published_figures(annex_frame):
    result = calc.calculate(annex_frame)
    shares = sum(got(result, n, "2025") for n in
                 ("cost_share_cost_of_sales", "cost_share_distribution", "cost_share_administration"))
    assert shares == pytest.approx(100)
    c = lambda name: cell(annex_frame, name, "2025")  # noqa: E731
    other = got(result, "waterfall_other_operating", "2025")
    assert c("gross_profit") - c("distribution_costs") - c("administrative_expenses") + other == pytest.approx(c("operating_income"))
    duties = got(result, "waterfall_duties_and_other", "2025")
    assert c("operating_income") - abs(c("finance_cost")) + c("foreign_exchange_result") + duties == pytest.approx(c("net_result"))
    resid = got(result, "ebitda_waterfall_residual", "2025")
    assert c("net_result") + abs(c("finance_cost")) + c("depreciation_and_amortisation") + resid == pytest.approx(c("ebitda"))


def test_investment_and_flows(annex_frame):
    result = calc.calculate(annex_frame)
    icf, da, ocf, rev = (cell(annex_frame, n, "2025") for n in (
        "investing_cash_flow", "depreciation_and_amortisation", "operating_cash_flow", "total_sales_and_services_income"))
    assert got(result, "investing_cf_of_year", "2025") == pytest.approx(235277.39, abs=0.01)
    assert got(result, "investing_cf_reinvestment", "2025") == pytest.approx(abs(icf) / da * 100)
    assert got(result, "investing_cf_pct_revenue", "2025") == pytest.approx(abs(icf) / rev * 100)
    assert got(result, "operating_plus_investing_cf", "2025") == pytest.approx(ocf + icf)
    assert got(result, "contributions_to_principal_pct", "2025") == pytest.approx(
        cell(annex_frame, "federal_government_contributions", "2025") / abs(cell(annex_frame, "loan_principal_payments", "2025")) * 100)
    assert got(result, "net_principal_repaid", "2025") == pytest.approx(
        abs(cell(annex_frame, "loan_principal_payments", "2025")) - cell(annex_frame, "loans_obtained", "2025"))


def test_year_on_year_change(annex_frame):
    result = calc.calculate(annex_frame, ["yoy_net_result", "yoy_debt", "yoy_revenue"])
    n24, n25 = (cell(annex_frame, "net_result", y) for y in ("2024", "2025"))
    assert got(result, "yoy_net_result", "2025") == pytest.approx((n25 - n24) / abs(n24) * 100)
    d24, d25 = (cell(annex_frame, "total_financial_debt", y, "instant") for y in ("2024", "2025"))
    assert got(result, "yoy_debt", "2025") == pytest.approx((d25 - d24) / abs(d24) * 100)
    assert "2024" not in set(result[result["concept"] == "calc_yoy_revenue"]["period"])


def test_debt_maturities_v1_to_v4_are_the_sums_of_the_two_published_cells(annex_frame):
    result = calc.calculate(annex_frame, ["debt_maturing_within_one_year", "debt_maturity_v2", "debt_maturity_v3",
                                          "debt_maturity_v4", "debt_maturity_v5_onward"])
    assert got(result, "debt_maturing_within_one_year", "2025") == pytest.approx(345227.971, abs=0.002)
    assert got(result, "debt_maturity_v2", "2025") == pytest.approx(84555.621, abs=0.002)
    assert got(result, "debt_maturity_v3", "2025") == pytest.approx(158916.761, abs=0.002)
    assert got(result, "debt_maturity_v4", "2025") == pytest.approx(99401.877, abs=0.002)
    assert got(result, "debt_maturity_v5_onward", "2025") == pytest.approx(141672.702 + 701523.158, abs=0.003)


def test_year_to_date_variation_compares_the_same_cumulative_period(annex_frame):
    result = calc.calculate(annex_frame, ["ytd_variation_revenue", "ytd_variation_ebitda"])
    e25, e26 = (cell(annex_frame, "ebitda", p, "cumulative") for p in ("2025-9M", "2026-9M"))
    assert got(result, "ytd_variation_ebitda", "2026-9M") == pytest.approx((e26 - e25) / abs(e25) * 100)
    assert (result["period"] == "2026-9M").sum() >= 1 and (result["period_type"] == "annual").all()


# ---- sums over years: published control figures where they exist offline ---------------------------------------

def annual_frame(concept, values, unit="millions"):
    rows = [{"date": pd.Timestamp(year=y, month=12, day=31), "period": str(y), "period_type": "annual",
             "concept": concept, "original_label": concept, "unit": unit, "currency": "MXN", "value": float(v),
             "source": "test", "document": "", "page_or_table": "", "version": "", "derived": False,
             "attribution": ""} for y, v in values.items()]
    return make_frame(rows)


def test_contributions_2019_2025_add_to_1_39_billones():
    gf = {2019: 122.1e3, 2020: 46.3e3, 2021: 316.4e3, 2022: 188.3e3, 2023: 166.6e3, 2024: 156.5e3, 2025: 395.3e3}
    result = calc.calculate(annual_frame("federal_government_contributions", gf), ["contributions_cumulative", "contributions_mean"])
    assert round(got(result, "contributions_cumulative", "2019-2025") / 1e6, 2) == 1.39
    assert got(result, "contributions_mean", "2019-2025") == pytest.approx(sum(gf.values()) / 7)


def test_a_window_with_a_missing_year_gives_no_row_and_the_reason(annex_frame):
    result = calc.calculate(annex_frame, ["cumulative_net_result", "loss_years", "debt_to_mean_net_repayment_with_gf"])
    assert result.empty and set(result.attrs["skipped"]) == {"cumulative_net_result", "loss_years", "debt_to_mean_net_repayment_with_gf"}
    assert "no period has every input" in result.attrs["skipped"]["cumulative_net_result"]


def test_window_formulas_count_losses_and_sum_with_parameters():
    net = annual_frame("net_result", {2022: -5.0, 2023: 3.0, 2024: -1.0})
    result = calc.calculate(net, ["cumulative_net_result", "loss_years"], params={"first_year": 2022, "last_year": 2024})
    assert got(result, "cumulative_net_result", "2022-2024") == -3.0 and got(result, "loss_years", "2022-2024") == 2.0


def test_the_simulated_debt_takes_the_users_contribution(annex_frame):
    result = calc.calculate(annex_frame, ["simulated_debt"], params={"contribution": 100000.0})
    assert got(result, "simulated_debt", "2025") == pytest.approx(cell(annex_frame, "total_financial_debt", "2025", "instant") - 100000)


def test_extremes_carry_the_year_they_happened():
    equity = annual_frame("total_equity", {2019: -1.93e6, 2020: -2.40e6, 2021: -2.17e6, 2022: -1.77e6, 2023: -1.65e6,
                                           2024: -1.98e6, 2025: -1.91e6}).assign(period_type="instant")
    result = calc.calculate(equity, ["equity_max", "equity_min"])
    assert got(result, "equity_min", "2020") == -2.40e6 and got(result, "equity_max", "2023") == -1.65e6


def test_cagr_and_index():
    rev = annual_frame("total_sales_and_services_income", {2019: 100.0, 2025: 200.0})
    result = calc.calculate(rev, ["cagr_revenue", "index_revenue"])
    assert got(result, "cagr_revenue", "2019-2025") == pytest.approx((2 ** (1 / 6) - 1) * 100)
    assert got(result, "index_revenue", "2019") == 100.0 and got(result, "index_revenue", "2025") == 200.0


# ---- SHCP (I78, I79) and BDI (I93) --------------------------------------------------------------------------------

def test_i78_and_i79_yearly_sums_equal_the_cuenta_publica(shcp_frame):
    with pytest.warns(UserWarning, match="2026 has fewer than twelve months"):
        result = calc.calculate(shcp_frame, ["petroleum_revenue_public_sector", "public_sector_revenue"])
    for year, xab21, xab in ((2023, 1_078_964.2, 7_039_359.8), (2024, 958_914.7, 7_492_928.9), (2025, 1_221_937.8, 8_228_666.3)):
        assert round(got(result, "petroleum_revenue_public_sector", str(year)), 1) == xab21
        assert round(got(result, "public_sector_revenue", str(year)), 1) == xab
    assert "2026" not in set(result["period"])        # the partial year is never annualised
    assert "Libre Uso" in result["attribution"].iloc[0] or "SHCP" in result["attribution"].iloc[0]


def test_duties_to_public_revenue_percent(annex_frame, shcp_frame):
    both = pd.concat([annex_frame, shcp_frame], ignore_index=True)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = calc.calculate(both, ["duties_to_public_revenue_pct"])
    assert got(result, "duties_to_public_revenue_pct", "2025") == pytest.approx(179715.1 / 8_228_666.3 * 100, abs=0.001)


def test_i93_crude_export_share_2019_and_2025(bdi_frame):
    result = calc.calculate(bdi_frame, ["crude_export_share"])
    assert round(got(result, "crude_export_share", "2019"), 1) == 64.9         # inventory section 8
    assert round(got(result, "crude_export_share", "2025"), 1) == 35.5
    row = result[result["period"] == "2026"]
    assert row.empty or "partial" not in row["inputs"].iloc[0]                 # 2026 is a partial year of the BDI


# ---- result format --------------------------------------------------------------------------------------------------

def test_every_result_is_derived_prefixed_and_carries_formula_version_inputs_and_pypemex_version(annex_frame):
    result = calc.calculate(annex_frame)
    calc.validate_result(result)
    validate_frame(result[list(pm.COLUMNS)])
    assert result["derived"].all() and result["concept"].str.startswith("calc_").all()
    assert set(result["formula_origin"]) == {"pypemex"} and set(result["pypemex_version"]) == {pm.__version__}
    row = result[result["concept"] == "calc_net_margin"].iloc[0]
    assert row["formula"] == "net_result / revenue x 100" and row["formula_version"] == "1"
    inputs = json.loads(row["inputs"])
    assert inputs["concepts"] == {"net_result": ["net_result"], "revenue": ["total_sales_and_services_income"]}
    assert inputs["documents"] == ["Anexos 4T25D.xls"] and "PEMEX" in row["attribution"]
    assert not annex_frame["derived"].any()                                    # the input frame is untouched


def test_validate_result_refuses_a_core_frame_and_a_missing_formula_column(annex_frame):
    with pytest.raises(SchemaError):
        calc.validate_result(annex_frame)
    result = calc.calculate(annex_frame, ["net_margin"]).drop(columns=["formula_version"])
    with pytest.raises(SchemaError):
        calc.validate_result(result)


def test_two_presentations_of_a_period_are_an_error_not_a_guess(annex_frame):
    twin = annex_frame[(annex_frame["concept"] == "net_result") & (annex_frame["period"] == "2025")
                       & (annex_frame["currency"] == "MXN")].copy()
    twin["value"] = twin["value"] + 5.0
    with pytest.raises(ValueError, match="different values"):
        calc.calculate(pd.concat([annex_frame, twin], ignore_index=True), ["net_margin"])


def test_sec_money_in_whole_pesos_is_converted_to_millions_and_the_annex_wins_when_both_exist(annex_frame):
    sec = annual_frame("revenue", {2025: 1_528_516.0e6}, unit="units")
    only_sec = pd.concat([sec, annual_frame("net_profit_loss", {2025: -81_666.0e6}, unit="units")], ignore_index=True)
    assert got(calc.calculate(only_sec, ["net_margin"]), "net_margin", "2025") == pytest.approx(-81_666.0 / 1_528_516.0 * 100)
    both = pd.concat([annex_frame, annual_frame("gross_profit", {2025: 1.0}, unit="units")], ignore_index=True)
    result = calc.calculate(both, ["gross_margin"])
    assert got(result, "gross_margin", "2025") == pytest.approx(
        cell(annex_frame, "gross_profit", "2025") / cell(annex_frame, "total_sales_and_services_income", "2025") * 100)


def test_the_two_composition_tables_use_registered_formulas():
    names = set(calc.list_formulas()["name"])
    assert set(calc.KPI_TABLE_I37) <= names and set(calc.KPI_TABLE_I45) <= names


# ---- the user replaces a formula with their own function ----------------------------------------------------------------

def user_net_margin(net_result, revenue):
    """Net margin as a fraction, not a percent."""
    return net_result / revenue


def test_the_user_replaces_a_formula_and_the_result_is_marked_as_theirs(annex_frame):
    ours = calc.calculate(annex_frame, ["net_margin"])
    theirs = calc.calculate_with(user_net_margin, annex_frame, replaces="net_margin", version="user-1", unit="fraction")
    calc.validate_result(theirs)
    assert set(theirs["formula_origin"]) == {"user"} and set(ours["formula_origin"]) == {"pypemex"}
    assert set(theirs["concept"]) == {"calc_net_margin"} and theirs["derived"].all()
    assert set(theirs["formula_version"]) == {"user-1"} and set(theirs["unit"]) == {"fraction"}
    assert "Net margin as a fraction" in theirs["formula"].iloc[0]
    assert got(theirs, "net_margin", "2024") == pytest.approx(got(ours, "net_margin", "2024") / 100)
    assert "calc_net_margin" in calc.formula("net_margin").concept and calc.formula("net_margin").version == "1"  # registry untouched


def test_the_user_can_write_a_new_calculation_with_their_own_inputs(annex_frame):
    def debt_per_revenue(debt, revenue):
        return debt / revenue

    result = calc.calculate_with(debt_per_revenue, annex_frame, name="debt_per_revenue", version="user-1", inputs={
        "debt": calc.Input("debt", ("total_financial_debt",), "instant"), "revenue": "total_sales_and_services_income"})
    assert got(result, "debt_per_revenue", "2025") == pytest.approx(
        cell(annex_frame, "total_financial_debt", "2025", "instant") / cell(annex_frame, "total_sales_and_services_income", "2025"))
    assert set(result["formula_origin"]) == {"user"}


def test_a_user_function_must_fit_its_inputs_and_is_never_evaluated_from_text(annex_frame):
    with pytest.raises(ValueError, match="no parameter"):
        calc.calculate_with(lambda a: a, annex_frame, replaces="net_margin")
    with pytest.raises(ValueError, match="replaces"):
        calc.calculate_with(user_net_margin, annex_frame)
    with pytest.raises(TypeError):
        calc.calculate_with(lambda net_result, revenue: 3.0, annex_frame, replaces="net_margin")   # not a Series


def test_the_core_never_imports_calculations_and_calculate_is_not_in_the_core_namespace():
    assert not hasattr(pm, "calculate") and "calculations" not in "".join(pm.__all__)


# ---- the seven-year control figures need the real annexes ----------------------------------------------------------------

@pytest.fixture
def real_network(monkeypatch):
    monkeypatch.undo()


@pytest.mark.network
def test_real_annexes_reproduce_the_seven_year_control_figures(tmp_path, real_network):
    names = ["Anexos 4T25D.xls", "Anexos 4T24_D.xls", "Anexos 4T23_D.xlsx", "Anexos 4T22D.xls", "Anexos 4T21D.xls",
             "Anexos 4T20_D.xls"]
    frame = pm.financials(sources=["pemex_annexes"], cache_dir=tmp_path, annexes=names)
    result = calc.calculate(frame)
    assert round(got(result, "cumulative_net_result", "2019-2025") / 1e6, 2) == -1.84       # billones
    assert got(result, "loss_years", "2019-2025") == 5
    equity = {y: round(got(result, "equity_min" if y == 2020 else "equity_max", str(y)) / 1e6, 2) for y in (2020, 2023)}
    assert equity == {2020: -2.40, 2023: -1.65}
    series = {y: round(cell(frame, "total_equity", str(y), "instant") / 1e6, 2) for y in range(2019, 2026)}
    assert list(series.values()) == [-1.93, -2.40, -2.17, -1.77, -1.65, -1.98, -1.91]       # Patrimonio 2019-2025
    assert round(got(result, "net_principal_repaid_mean", "2019-2025") / 1000, 1) == 66.1
    assert round(got(result, "net_principal_repaid_mean_without_gf", "2019-2025") / 1000, 1) == -132.6
    assert round(got(result, "contributions_cumulative", "2019-2025") / 1e6, 2) == 1.39
    assert round(got(result, "gross_debt_to_ebitda", "2025"), 2) == 5.39
    assert round(got(result, "net_margin", "2024"), 1) == -46.7
    assert "debt_to_mean_net_repayment_without_gf" in result.attrs["skipped"]                          # the mean is negative
    assert got(result, "debt_to_mean_net_repayment_with_gf", "2025") == pytest.approx(
        cell(frame, "total_financial_debt", "2025", "instant") / (66.1e3), rel=0.01)
    assert got(result, "conversion_efficiency", "2019-2025") == pytest.approx(7 * 66.1e3 / 1.39e6, rel=0.01)


# ---- percent change: not meaningful when the base is zero, almost zero or on the other side of zero ---------------

def net_result_frame(**by_year):
    """Annual net_result rows (millions of pesos, MXN) for the given years."""
    rows = [{"date": pd.Timestamp(year=int(y), month=12, day=31), "period": y, "period_type": "annual",
             "concept": "net_result", "original_label": "Resultado neto", "unit": "millions", "currency": "MXN",
             "value": v, "source": "pemex_annexes", "document": "Anexos 4T25D.xls", "page_or_table": "test",
             "version": "v", "derived": False, "attribution": pm.ATTRIBUTION_PEMEX}
            for y, v in ((k[1:], v) for k, v in by_year.items())]
    return make_frame(rows)


def change_row(result, period):
    rows = result[(result["concept"] == "calc_yoy_net_result") & (result["period"] == period)]
    assert len(rows) == 1, period
    return rows.iloc[0]


def test_net_result_2023_to_2024_is_not_given_as_minus_9676_percent():
    """The published cells: 2023 = +8,151.66 and 2024 = -780,587.96 million (Anexos 4T25D). The old formula gave
    -9,675.8 %: a base of +8 thousand million against a loss of 780 thousand million, a swing across zero."""
    result = calc.calculate(net_result_frame(y2023=8151.6567752751, y2024=-780587.9607088021), ["yoy_net_result"])
    row = change_row(result, "2024")
    assert pd.isna(row["value"]) and row["note"].startswith("not meaningful") and "sign" in row["note"]
    assert row["formula_version"] == "2" and row["derived"]
    assert not (result["value"].round(1) == -9675.8).any()
    calc.validate_result(result)


def test_the_rule_in_each_case():
    frame = net_result_frame(y2019=0.0, y2020=5.0, y2021=0.004, y2022=-0.004, y2023=100.0, y2024=-100.0,
                             y2025=-50.0, y2026=0.0, y2027=-10.0)
    result = calc.calculate(frame, ["yoy_net_result"])
    value = lambda year: change_row(result, year)["value"]
    note = lambda year: change_row(result, year)["note"]
    assert pd.isna(value("2020")) and "zero" in note("2020")                    # base 0
    assert value("2021") == pytest.approx((0.004 - 5.0) / 5.0 * 100) and note("2021") == ""   # tiny current, normal base
    assert pd.isna(value("2022")) and "zero" in note("2022")                    # base 0.004 million: as good as 0
    assert pd.isna(value("2023")) and "zero" in note("2023")                    # base -0.004 million
    assert pd.isna(value("2024")) and "sign" in note("2024")                    # +100 -> -100 crosses zero
    assert value("2025") == pytest.approx(50.0) and note("2025") == ""         # -100 -> -50: same sign, the loss halved
    assert value("2026") == pytest.approx(100.0) and note("2026") == ""        # -50 -> 0: the loss disappears, a real change
    assert pd.isna(value("2027")) and "zero" in note("2027")                    # base 0
    # a change of the same sign keeps its value however large
    big = calc.calculate(net_result_frame(y2023=1.0, y2024=5000.0), ["yoy_net_result"])
    assert change_row(big, "2024")["value"] == pytest.approx(499900.0) and change_row(big, "2024")["note"] == ""


def test_unchanged_results_keep_an_empty_note_and_their_value(annex_frame):
    result = calc.calculate(annex_frame, ["yoy_net_result", "yoy_debt"])
    assert set(result["note"]) == {""} and "note" in calc.EXTRA_COLUMNS
    calc.validate_result(result)


def test_the_year_to_date_variation_uses_the_same_rule():
    rows = [{"date": pd.Timestamp(year=y, month=9, day=30), "period": f"{y}-9M", "period_type": "cumulative",
             "concept": "net_result", "original_label": "Resultado neto", "unit": "millions", "currency": "MXN",
             "value": v, "source": "pemex_annexes", "document": "d", "page_or_table": "t", "version": "v",
             "derived": False, "attribution": ""} for y, v in ((2025, 12.0), (2026, -30.0))]
    result = calc.calculate(make_frame(rows), ["ytd_variation_net_result"])
    row = result.iloc[0]
    assert pd.isna(row["value"]) and row["note"].startswith("not meaningful") and row["formula_version"] == "2"


def test_only_the_percent_change_formulas_moved_to_version_2():
    changed = {n for n in calc.list_formulas()["name"] if calc.formula(n).version == "2"}
    assert changed == {n for n in calc.list_formulas()["name"] if n.startswith(("yoy_", "ytd_variation_"))}
    assert len(changed) == 12 and {calc.formula(n).version for n in calc.list_formulas()["name"]} == {"1", "2"}


def test_a_user_function_returning_a_series_still_works_and_gets_an_empty_note(annex_frame):
    def own(net_result):
        return net_result * 2
    result = calc.calculate_with(own, annex_frame, inputs={"net_result": "net_result"}, name="double_net", version="user-1")
    assert set(result["note"]) == {""}


def pinned_content() -> str:
    current = {n: [calc.formula(n).version, calc.formula(n).source_hash] for n in sorted(calc.list_formulas()["name"])}
    return json.dumps(current, indent=1, sort_keys=True)


if __name__ == "__main__":
    (FIXTURES / "calculations_formula_hashes.json").write_text(pinned_content() + "\n", encoding="utf-8")
    print("pinned", len(calc.list_formulas()), "formulas")
