"""F52, Group 1: roa, roe, net_debt, net_debt_to_ebitda, cfo_to_debt, debt_to_assets, financial_leverage, cash_ratio,
reserves_to_production, implied_reserve_change_ratio and the auxiliary common_size.

Offline tests use invented numbers (no figure of Pemex is written in the repository). The tests that compare with a published
series read it at run time from the repository cache (PYPEMEX_RUN_NETWORK=1) and write no number."""
import math
import os
import warnings

import pandas as pd
import pytest

import pypemex.calculations as calc
from pypemex.schema import make_frame

NETWORK = os.environ.get("PYPEMEX_RUN_NETWORK") == "1"
NEW = ("roa", "roe", "net_debt", "net_debt_to_ebitda", "cfo_to_debt", "debt_to_assets", "financial_leverage", "cash_ratio",
       "reserves_to_production", "implied_reserve_change_ratio")


def rows_of(concept, values, period_type="annual", unit="millions", currency="MXN"):
    return [{"date": pd.Timestamp(year=int(y), month=12, day=31), "period": str(y), "period_type": period_type, "concept": concept,
             "original_label": concept, "unit": unit, "currency": currency, "value": float(v), "source": "test", "document": "",
             "page_or_table": "", "version": "", "derived": False, "attribution": ""} for y, v in values.items()]


def frame_of(*parts):
    return make_frame([row for part in parts for row in part])


def value(result, name, period):
    rows = result[(result["concept"] == f"calc_{name}") & (result["period"] == period)]
    assert len(rows) == 1, (name, period, list(result["period"]))
    return rows.iloc[0]


def test_every_new_formula_states_its_documentation_version_origin_and_methodology():
    for name in NEW:
        f = calc.formula(name)
        assert f.version == "1" and f.definition and f.assumptions and f.limitations and f.control, name
        assert f.origin == "standard" and f.reference == "", name
        assert f.methodology in ("standard ratio", "sum-count", "author definition"), name
    assert calc.formula("net_debt").methodology == "sum-count"
    assert calc.formula("implied_reserve_change_ratio").methodology == "author definition"
    assert len(calc.list_formulas()) == 81


def test_roa_uses_the_average_of_the_two_closings_and_the_first_year_has_no_value():
    frame = frame_of(rows_of("net_result", {2023: 10, 2024: 30}), rows_of("balance_sheet|total_assets", {2022: 100, 2023: 200, 2024: 400}, "instant"))
    result = calc.calculate(frame, ["roa"])
    assert math.isclose(value(result, "roa", "2024")["value"], 30 / ((200 + 400) / 2) * 100)
    assert math.isclose(value(result, "roa", "2023")["value"], 10 / ((100 + 200) / 2) * 100)
    assert "2022" not in set(result["period"])


def test_roe_and_leverage_are_nan_with_the_note_when_equity_is_negative_or_zero():
    frame = frame_of(rows_of("net_result", {2022: 5, 2023: -20, 2024: 8, 2025: 9}),
                     rows_of("total_equity", {2021: 50, 2022: 40, 2023: -10, 2024: 0, 2025: 60}, "instant"),
                     rows_of("balance_sheet|total_assets", {2022: 100, 2023: 100, 2024: 100, 2025: 120}, "instant"))
    result = calc.calculate(frame, ["roe", "financial_leverage"])
    assert math.isclose(value(result, "roe", "2022")["value"], 5 / ((40 + 50) / 2) * 100)
    for year in ("2023", "2024", "2025"):        # one closing of the pair is negative or zero in each of these years
        row = value(result, "roe", year)
        assert math.isnan(row["value"]) and row["note"] == "negative or zero equity: ratio not interpretable", year
    assert math.isclose(value(result, "financial_leverage", "2022")["value"], 100 / 40)
    for year in ("2023", "2024"):
        row = value(result, "financial_leverage", year)
        assert math.isnan(row["value"]) and row["note"] == "negative or zero equity: ratio not interpretable"
    assert math.isclose(value(result, "financial_leverage", "2025")["value"], 2.0) and value(result, "financial_leverage", "2025")["note"] == ""


def test_net_debt_and_its_ratios_are_plain_arithmetic_on_closing_balances():
    frame = frame_of(rows_of("total_financial_debt", {2024: 500, 2025: 520}, "instant"),
                     rows_of("cash_and_cash_equivalents", {2024: 50, 2025: 40}, "instant"),
                     rows_of("ebitda", {2024: 100, 2025: 120}), rows_of("operating_cash_flow", {2025: 60}),
                     rows_of("balance_sheet|total_assets", {2025: 1000}, "instant"),
                     rows_of("current_liabilities", {2025: 80}, "instant"))
    result = calc.calculate(frame, ["net_debt", "net_debt_to_ebitda", "cfo_to_debt", "debt_to_assets", "cash_ratio"])
    assert value(result, "net_debt", "2025")["value"] == 480
    assert math.isclose(value(result, "net_debt_to_ebitda", "2025")["value"], 480 / 120)
    assert math.isclose(value(result, "cfo_to_debt", "2025")["value"], 60 / 520 * 100)
    assert math.isclose(value(result, "debt_to_assets", "2025")["value"], 0.52)
    assert math.isclose(value(result, "cash_ratio", "2025")["value"], 0.5)


def bdi_frame(reserves, production):
    return frame_of(rows_of("bdi|HCSRSV|probadas|total_mmbpce", reserves, unit="MMbpce", currency=""),
                    rows_of("bdi|RSVREG|produccion_de_hidrocarburos_d_mmbpce", production, unit="millones de barriles", currency=""))


def test_reserves_at_a_date_are_divided_by_the_production_of_the_year_that_just_ended():
    frame = bdi_frame({2022: 1000, 2023: 900, 2024: 850}, {2021: 100, 2022: 110, 2023: 120, 2024: 130})
    result = calc.calculate(frame, ["reserves_to_production", "implied_reserve_change_ratio"])
    assert math.isclose(value(result, "reserves_to_production", "2023")["value"], 900 / 110)
    assert math.isclose(value(result, "reserves_to_production", "2024")["value"], 850 / 120)
    # (R(t) - R(t-1) + P(t-1)) / P(t-1) x 100
    assert math.isclose(value(result, "implied_reserve_change_ratio", "2023")["value"], (900 - 1000 + 110) / 110 * 100)
    assert math.isclose(value(result, "implied_reserve_change_ratio", "2024")["value"], (850 - 900 + 120) / 120 * 100)
    assert math.isclose(value(result, "reserves_to_production", "2022")["value"], 1000 / 100)
    assert "calc_implied_reserve_change_ratio" not in set(result[result["period"] == "2022"]["concept"]), "no previous reserves"


def test_the_implied_reserve_change_ratio_carries_its_warning():
    warning = ("implied additions assume all reserve change comes from additions; revisions, price effects and sales of fields "
               "are mixed in; it is not the standard reserve replacement ratio")
    f = calc.formula("implied_reserve_change_ratio")
    assert warning in f.assumptions.lower() and warning in f.limitations.lower()
    from pathlib import Path
    doc = (Path(__file__).resolve().parents[1] / "docs" / "calculations.md").read_text(encoding="utf-8")
    assert "implied additions assume all reserve change comes from additions" in doc.lower()


def test_common_size_divides_a_line_by_revenue_or_total_assets_and_flags_a_stock_over_a_flow():
    frame = frame_of(rows_of("total_sales_and_services_income", {2024: 1000, 2025: 2000}), rows_of("ebitda", {2024: 100, 2025: 300}),
                     rows_of("balance_sheet|total_assets", {2024: 4000, 2025: 5000}, "instant"),
                     rows_of("cash_and_cash_equivalents", {2024: 400, 2025: 250}, "instant"))
    by_revenue = calc.common_size(frame, "ebitda")
    assert list(by_revenue["period"]) == ["2024", "2025"] and list(by_revenue["value"]) == [10.0, 15.0] and set(by_revenue["note"]) == {""}
    by_assets = calc.common_size(frame, "cash_and_cash_equivalents", base="total_assets", period_type="instant")
    assert list(by_assets["value"]) == [10.0, 5.0] and set(by_assets["note"]) == {""}
    mixed = calc.common_size(frame, "cash_and_cash_equivalents", base="revenue", period_type="instant")
    assert set(mixed["note"]) == {"balance over annual flow"}
    assert calc.common_size(frame, "ebitda", base="total_assets")["note"].iloc[0] == "annual flow over balance"
    assert "common_size" not in set(calc.list_formulas()["name"])
    with pytest.raises(ValueError):
        calc.common_size(frame, "ebitda", base="equity")


# ---- against series that Pemex publishes, read from the repository cache at run time (no number is written here) ---------------

@pytest.fixture(scope="module")
def cache_frame():
    import pypemex as pm
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return pm.financials(sources=["pemex_annexes"], version_policy="latest", cache_dir=".cache")


def _series(frame, concept, period_type):
    rows = frame[(frame["concept"] == concept) & (frame["period_type"] == period_type) & (frame["currency"] == "MXN")]
    return {r["period"]: float(r["value"]) for _, r in rows.iterrows()}


@pytest.mark.skipif(not NETWORK, reason="reads the repository cache (PYPEMEX_RUN_NETWORK=1)")
def test_debt_to_assets_equals_the_ratio_that_pemex_publishes(cache_frame):
    result = calc.calculate(cache_frame, ["debt_to_assets"])
    ours = {r["period"]: float(r["value"]) for _, r in result.iterrows()}
    published = _series(cache_frame.assign(currency="MXN"), "financial_indicators|deuda_financiera_total_del_pasivo_y_patrimonio", "instant")
    common = sorted(set(ours) & set(published))
    assert len(common) >= 5
    scale = published[common[0]] / ours[common[0]]
    assert round(scale, 6) in (1.0, 100.0), "the published ratio is a fraction or a percent of the same quotient"
    assert all(math.isclose(published[p], ours[p] * scale, rel_tol=1e-3) for p in common)


@pytest.mark.skipif(not NETWORK, reason="reads the repository cache (PYPEMEX_RUN_NETWORK=1)")
def test_net_debt_is_compared_with_the_net_debt_that_pemex_publishes(cache_frame):
    """Reports whether debt minus cash reproduces the published 'Deuda financiera neta total' to the printed rounding."""
    result = calc.calculate(cache_frame, ["net_debt"])
    ours = {r["period"]: float(r["value"]) for _, r in result.iterrows()}
    published = _series(cache_frame, "consolidated_debt|net_financial_debt", "instant")
    common = sorted(set(ours) & set(published))
    assert len(common) >= 5
    differ = sorted(p for p in common if not math.isclose(ours[p], published[p], abs_tol=1.0))
    # debt minus cash reproduces the published series in every common year but one (2017, measured 2026-12-29); a new difference fails
    assert differ in ([], ["2017"]), f"net debt differs from the published series in {differ}"


@pytest.mark.skipif(not NETWORK, reason="reads the repository cache (PYPEMEX_RUN_NETWORK=1)")
def test_the_annual_production_of_the_reserve_table_is_the_daily_production_of_the_same_year():
    """The alignment of reserves_to_production rests on this: production (d) of year Y is calendar year Y (MMbpce)."""
    from pypemex.api import _control_inputs
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mapped = _control_inputs(".cache", False, False)[3]

    def by_year(concept):
        f = mapped[mapped["concept"] == concept]
        return {int(str(p)[:4]): float(v) for p, v in zip(f["period"], f["value"])}
    annual = by_year("bdi|RSVREG|produccion_de_hidrocarburos_d_mmbpce")
    daily = by_year("bdi|AEPSPMX1|produccion_y_proceso|hidrocarburos_totales_mbpced")
    years = [y for y in range(2015, 2025) if y in annual and y in daily]
    assert len(years) >= 8
    for y in years:
        days = 366 if y % 4 == 0 else 365
        assert math.isclose(annual[y], daily[y] * days / 1000, rel_tol=2e-3), y
