"""The formulas. Each one is a visible Python function over pandas Series (indexed by period).

Rules: inputs come only from the core (annexes, SEC, BDI, SHCP); money is millions of pesos; a sum over
years needs every year of the window; a partial year is never annualised. Changing a function means a new
``version`` (tests/test_calculations.py pins each function's hash).
"""
from __future__ import annotations

import pandas as pd

from pypemex.calculations.engine import Input, previous_year, register, set_provenance

INV7 = "inventory section 7"
INV8 = "inventory section 8"
GAP = "docs/replica_gap_analysis.md (dashboard reading; the definition is not in inventory section 7)"

# ---- inputs (the core concepts each one reads, annex first, SEC as a fallback) ---------------------------------
REVENUE = Input("revenue", ("total_sales_and_services_income", "revenue"))
GROSS_PROFIT = Input("gross_profit", ("gross_profit",))
OPERATING = Input("operating_result", ("operating_income", "operating_profit_loss"))
NET = Input("net_result", ("net_result", "net_profit_loss"))
EBITDA = Input("ebitda", ("ebitda",))
FINANCE_COST = Input("finance_cost", ("finance_cost", "finance_costs"), absolute=True)
DEPRECIATION = Input("depreciation", ("depreciation_and_amortisation", "depreciation_and_amortisation_expense"))
DEBT = Input("debt", ("total_financial_debt",), "instant")
CURRENT_ASSETS = Input("current_assets", ("current_assets",), "instant")
CURRENT_LIABILITIES = Input("current_liabilities", ("current_liabilities",), "instant")
EQUITY = Input("equity", ("total_equity", "equity"), "instant")
OPERATING_CF = Input("operating_cash_flow", ("operating_cash_flow",))
INVESTING_CF = Input("investing_cash_flow", ("investing_cash_flow",))
CONTRIBUTIONS = Input("contributions", ("federal_government_contributions",))
PRINCIPAL = Input("principal_payments", ("loan_principal_payments",), absolute=True)
LOANS = Input("loans_obtained", ("loans_obtained",))
DUTIES = Input("duties_paid", ("profit_duties_and_welfare_duty_paid", "shared_profit_duty_paid"), absolute=True)
DISTRIBUTION = Input("distribution_costs", ("distribution_costs",))
ADMIN = Input("administrative_expenses", ("administrative_expenses", "administrative_expense"))
FX = Input("fx_result", ("foreign_exchange_result",))


def _window(series: pd.Series, first_year: int, last_year: int) -> pd.Series | None:
    """The series over first_year..last_year, or None when any year is missing (a sum needs every year)."""
    years = [str(y) for y in range(first_year, last_year + 1)]
    if not all(y in series.index for y in years):
        return None
    return series.reindex(years)


def _one(value: float, first_year: int, last_year: int) -> pd.Series:
    return pd.Series({f"{first_year}-{last_year}": value})


def _ratio(a: pd.Series, b: pd.Series, scale: float = 1.0) -> pd.Series:
    return (a / b.where(b != 0)) * scale


# ---- margins and structure (income statement) --------------------------------------------------------------

@register(name="gross_margin", version="1", title="Gross margin", indicators=("I18",),
          definition="gross_profit / revenue x 100", reference=GAP, unit="percent",
          inputs=[GROSS_PROFIT, REVENUE],
          assumptions="Revenue is total sales and services income.",
          limitations="Gross profit is the source's line (after impairment), see I22.",
          control="Identity test on the published 4T25D cells (2024, 2025).")
def gross_margin(gross_profit, revenue):
    return _ratio(gross_profit, revenue, 100)


@register(name="operating_margin", version="1", title="Operating margin", indicators=("I19",),
          definition="operating_result / revenue x 100", reference=GAP, unit="percent",
          inputs=[OPERATING, REVENUE], control="Identity test on the published 4T25D cells (2024, 2025).")
def operating_margin(operating_result, revenue):
    return _ratio(operating_result, revenue, 100)


@register(name="ebitda_margin", version="1", title="EBITDA margin", indicators=("I20",),
          definition="ebitda / revenue x 100", reference=GAP, unit="percent",
          inputs=[EBITDA, REVENUE], assumptions="EBITDA is the one Pemex reports (inventory section 7), never recomputed.",
          control="Identity test on the published 4T25D cells (2024, 2025).")
def ebitda_margin(ebitda, revenue):
    return _ratio(ebitda, revenue, 100)


@register(name="net_margin", version="1", title="Net margin", indicators=("I21",),
          definition="net_result / revenue x 100", reference=INV7, unit="percent",
          inputs=[NET, REVENUE], control="2024 = -46.7 % (inventory section 8).")
def net_margin(net_result, revenue):
    return _ratio(net_result, revenue, 100)


@register(name="revenue_minus_gross_profit", version="1", title="Cost of sales (dashboard definition)", indicators=("I22",),
          definition="revenue - gross_profit", reference=GAP, unit="millions", currency="MXN",
          inputs=[REVENUE, GROSS_PROFIT],
          assumptions="Includes impairment; it is not the annex row 'direct_cost_of_sales' (I63).",
          control="2025 equals revenue minus the published gross profit (identity test).")
def revenue_minus_gross_profit(revenue, gross_profit):
    return revenue - gross_profit


def _cost_total(revenue, gross_profit, distribution_costs, administrative_expenses):
    return (revenue - gross_profit) + distribution_costs + administrative_expenses


@register(name="cost_share_cost_of_sales", version="1", title="Share of cost of sales in the cost structure",
          indicators=("I32",), definition="(revenue - gross_profit) / (cost of sales + distribution + administration) x 100",
          reference=GAP, unit="percent", inputs=[REVENUE, GROSS_PROFIT, DISTRIBUTION, ADMIN],
          control="The three shares of a year add to 100 (test).")
def cost_share_cost_of_sales(revenue, gross_profit, distribution_costs, administrative_expenses):
    total = _cost_total(revenue, gross_profit, distribution_costs, administrative_expenses)
    return _ratio(revenue - gross_profit, total, 100)


@register(name="cost_share_distribution", version="1", title="Share of distribution costs in the cost structure",
          indicators=("I32",), definition="distribution_costs / (cost of sales + distribution + administration) x 100",
          reference=GAP, unit="percent", inputs=[REVENUE, GROSS_PROFIT, DISTRIBUTION, ADMIN],
          control="The three shares of a year add to 100 (test).")
def cost_share_distribution(revenue, gross_profit, distribution_costs, administrative_expenses):
    total = _cost_total(revenue, gross_profit, distribution_costs, administrative_expenses)
    return _ratio(distribution_costs, total, 100)


@register(name="cost_share_administration", version="1", title="Share of administrative expenses in the cost structure",
          indicators=("I32",), definition="administrative_expenses / (cost of sales + distribution + administration) x 100",
          reference=GAP, unit="percent", inputs=[REVENUE, GROSS_PROFIT, DISTRIBUTION, ADMIN],
          control="The three shares of a year add to 100 (test).")
def cost_share_administration(revenue, gross_profit, distribution_costs, administrative_expenses):
    total = _cost_total(revenue, gross_profit, distribution_costs, administrative_expenses)
    return _ratio(administrative_expenses, total, 100)


def _index(series: pd.Series, base_year: int) -> pd.Series:
    base = series.get(str(base_year))
    if base is None or base == 0:
        return pd.Series(dtype="float64")
    return series / base * 100


@register(name="index_revenue", version="1", title="Revenue index (base year = 100)", indicators=("I33",),
          definition="revenue(year) / revenue(base_year) x 100; base_year defaults to 2019", reference=GAP,
          unit="index", inputs=[REVENUE], control="The base year is 100 by construction; 2025 checked against the cells.")
def index_revenue(revenue, base_year=2019):
    return _index(revenue, base_year)


@register(name="index_cost_of_sales", version="1", title="Cost of sales index (base year = 100)", indicators=("I33",),
          definition="(revenue - gross_profit)(year) / (revenue - gross_profit)(base_year) x 100", reference=GAP,
          unit="index", inputs=[REVENUE, GROSS_PROFIT], control="The base year is 100 by construction.")
def index_cost_of_sales(revenue, gross_profit, base_year=2019):
    return _index(revenue - gross_profit, base_year)


@register(name="index_ebitda", version="1", title="EBITDA index (base year = 100)", indicators=("I33",),
          definition="ebitda(year) / ebitda(base_year) x 100", reference=GAP, unit="index", inputs=[EBITDA],
          control="The base year is 100 by construction.")
def index_ebitda(ebitda, base_year=2019):
    return _index(ebitda, base_year)


@register(name="waterfall_other_operating", version="1", title="Income waterfall: other operating items (residual)",
          indicators=("I34",),
          definition="operating_result - (gross_profit - distribution_costs - administrative_expenses)",
          reference=GAP, unit="millions", currency="MXN",
          inputs=[OPERATING, GROSS_PROFIT, DISTRIBUTION, ADMIN],
          assumptions="A residual: other income, other expenses and whatever the three lines do not explain.",
          limitations="A difference by construction, not a source figure.",
          control="Adding the residual to gross profit minus the two expenses gives the published operating result (identity test, 2025).")
def waterfall_other_operating(operating_result, gross_profit, distribution_costs, administrative_expenses):
    return operating_result - (gross_profit - distribution_costs - administrative_expenses)


@register(name="waterfall_duties_and_other", version="1", title="Income waterfall: duties and other (residual)",
          indicators=("I34",),
          definition="net_result - (operating_result - finance_cost + fx_result); finance_cost in absolute value",
          reference=GAP, unit="millions", currency="MXN", inputs=[NET, OPERATING, FINANCE_COST, FX],
          assumptions="Finance cost is an expense (absolute value); the exchange result keeps its printed sign.",
          limitations="A difference by construction: duties, taxes, finance income, derivatives and the rest.",
          control="Adding the residual closes the published net result (identity test, 2025).")
def waterfall_duties_and_other(net_result, operating_result, finance_cost, fx_result):
    return net_result - (operating_result - finance_cost + fx_result)


@register(name="ebitda_waterfall_residual", version="1", title="EBITDA waterfall: duties and other (residual)",
          indicators=("I35",), definition="ebitda - (net_result + finance_cost + depreciation); finance_cost in absolute value",
          reference=GAP, unit="millions", currency="MXN", inputs=[EBITDA, NET, FINANCE_COST, DEPRECIATION],
          assumptions="D&A is the cash-flow row (equal to the 20-F), not the EBITDA reconciliation figures.",
          limitations="A difference by construction.",
          control="Adding it to net result + finance cost + D&A gives the published EBITDA (identity test, 2025).")
def ebitda_waterfall_residual(ebitda, net_result, finance_cost, depreciation):
    return ebitda - (net_result + finance_cost + depreciation)


# ---- liquidity, debt and risk ---------------------------------------------------------------------------------

@register(name="current_ratio", version="1", title="Current ratio", indicators=("I23",),
          definition="current_assets / current_liabilities", reference=INV7, unit="x",
          inputs=[CURRENT_ASSETS, CURRENT_LIABILITIES], control="2024 = 0.36 and 2025 = 0.49 (inventory section 8).")
def current_ratio(current_assets, current_liabilities):
    return _ratio(current_assets, current_liabilities)


@register(name="working_capital", version="1", title="Working capital", indicators=("I24",),
          definition="current_assets - current_liabilities", reference=INV7, unit="millions", currency="MXN",
          inputs=[CURRENT_ASSETS, CURRENT_LIABILITIES], control="2025 = 502,236.041 - 1,032,777.060 (published cells).")
def working_capital(current_assets, current_liabilities):
    return current_assets - current_liabilities


@register(name="gross_debt_to_ebitda", version="1", title="Debt / EBITDA", indicators=("I25",),
          definition="total_financial_debt / ebitda", reference=INV7, unit="x", inputs=[DEBT, EBITDA],
          assumptions="Debt includes accrued interest; EBITDA is the one Pemex reports.",
          control="2025 = 5.39x (inventory section 8).")
def gross_debt_to_ebitda(debt, ebitda):
    return _ratio(debt, ebitda)


@register(name="ebitda_to_finance_cost", version="1", title="Interest coverage", indicators=("I26",),
          definition="ebitda / finance_cost (absolute value)", reference=INV7, unit="x", inputs=[EBITDA, FINANCE_COST],
          limitations="The inventory says the finance cost is the 20-F FinanceCosts line; the annex line `finance_cost` "
                      "is used when present.",
          control="2025 = 284,103.964 / 149,980.6 (published cells; no inventory figure).")
def ebitda_to_finance_cost(ebitda, finance_cost):
    return _ratio(ebitda, finance_cost)


@register(name="finance_cost_to_avg_debt", version="1", title="Implied cost of debt", indicators=("I27",),
          definition="finance_cost / ((debt(t) + debt(t-1)) / 2) x 100", reference=INV7, unit="percent",
          inputs=[FINANCE_COST, DEBT], helpers=(previous_year,),
          limitations="Needs the previous closing: the first year of a series has no value.",
          control="2025 from the published debt of 2024 and 2025 and the finance cost (arithmetic test).")
def finance_cost_to_avg_debt(finance_cost, debt):
    return _ratio(finance_cost, (debt + previous_year(debt)) / 2, 100)


@register(name="ebitda_cash_conversion", version="1", title="EBITDA to cash conversion", indicators=("I28",),
          definition="operating_cash_flow / ebitda x 100", reference=INV7, unit="percent",
          inputs=[OPERATING_CF, EBITDA], control="2025 = 155,222.641 / 284,103.964 (published cells).")
def ebitda_cash_conversion(operating_cash_flow, ebitda):
    return _ratio(operating_cash_flow, ebitda, 100)


# ---- year-on-year change (I30) ----------------------------------------------------------------------------------

NOT_MEANINGFUL = "not meaningful"
# Money here is millions of pesos; the annexes are read at two decimals (0.01 million = 10 thousand pesos). A base below
# that is indistinguishable from zero in the sources, so a percent over it measures rounding, not change.
NEAR_ZERO_MILLIONS = 0.01


def _percent_change(current: pd.Series) -> pd.DataFrame:
    """(current - previous) / abs(previous) x 100, as a ``value`` and a ``note`` column.

    The percent is NaN with the note "not meaningful: ..." when the base is zero or within NEAR_ZERO_MILLIONS of
    zero, or when current and previous have opposite signs (a change that crosses zero is not a rate of growth: the
    percent only restates the size of the swing against a base on the other side of zero). Going to exactly zero
    (e.g. a loss that disappears) and any same-sign change, however large, keep their value.
    """
    previous = previous_year(current).reindex(current.index)
    both = current.notna() & previous.notna()
    near_zero = both & (previous.abs() < NEAR_ZERO_MILLIONS)
    crosses = both & ~near_zero & (current * previous < 0)
    value = (current - previous) / previous.abs().where(~near_zero) * 100
    value = value.where(both & ~near_zero & ~crosses)
    note = pd.Series("", index=current.index, dtype="object")
    note[near_zero] = f"{NOT_MEANINGFUL}: the base is zero or within {NEAR_ZERO_MILLIONS} million of zero"
    note[crosses] = f"{NOT_MEANINGFUL}: the sign changes between the base and the current value"
    return pd.DataFrame({"value": value[both], "note": note[both]})


# Everything the percent-change formulas call: pinned in their source hash, so changing the helper or its thresholds
# without raising the formulas' version fails tests/test_calculations.py.
_PERCENT_CHANGE_HELPERS = (_percent_change, previous_year, ("NEAR_ZERO_MILLIONS", NEAR_ZERO_MILLIONS),
                           ("NOT_MEANINGFUL", NOT_MEANINGFUL))


def _register_yoy(name: str, title: str, concepts: tuple, kind: str = "annual"):
    def change(current):
        return _percent_change(current)
    register(name=name, version="2", title=title, indicators=("I30",), helpers=_PERCENT_CHANGE_HELPERS,
             definition="(current - previous) / abs(previous) x 100; NaN with the note 'not meaningful' if the base "
                        "is zero or within 0.01 million of zero, or the sign changes",
             reference=GAP, unit="percent",
             inputs=[Input("current", concepts, kind)],
             assumptions="Rule of docs/known_differences.md section 4: a percent over a base that is zero, almost zero "
                         "or on the other side of zero is not a rate of change, so it is not given as a figure.",
             limitations="The up / down / n-a labels of the dashboard cards have no threshold in the sources: not implemented. "
                         "A same-sign change over a very small base is still returned: the library does not decide materiality.",
             control="Arithmetic on the published 2024 and 2025 cells (test).")(change)


for _name, _title, _concepts, _kind in (
    ("yoy_revenue", "Year-on-year change of revenue", REVENUE.concepts, "annual"),
    ("yoy_operating_result", "Year-on-year change of the operating result", OPERATING.concepts, "annual"),
    ("yoy_net_result", "Year-on-year change of the net result", NET.concepts, "annual"),
    ("yoy_ebitda", "Year-on-year change of EBITDA", EBITDA.concepts, "annual"),
    ("yoy_debt", "Year-on-year change of financial debt", DEBT.concepts, "instant"),
    ("yoy_operating_cash_flow", "Year-on-year change of operating cash flow", OPERATING_CF.concepts, "annual"),
    ("yoy_investing_cash_flow", "Year-on-year change of investing cash flow", INVESTING_CF.concepts, "annual"),
):
    _register_yoy(_name, _title, _concepts, _kind)


# ---- sums, means and extremes over a window of years -----------------------------------------------------------

@register(name="cumulative_net_result", version="1", title="Cumulative net result", indicators=("I29",),
          definition="sum of net_result over first_year..last_year (defaults 2019..2025)", reference=INV8,
          unit="millions", currency="MXN", inputs=[NET],
          limitations="Needs every year of the window; otherwise no row.",
          control="2019-2025 = -1.84 billones (inventory section 8; network test over the six audited annexes).")
def cumulative_net_result(net_result, first_year=2019, last_year=2025):
    window = _window(net_result, first_year, last_year)
    return pd.Series(dtype="float64") if window is None else _one(window.sum(), first_year, last_year)


@register(name="loss_years", version="1", title="Years with a net loss", indicators=("I29",),
          definition="count of years in first_year..last_year with net_result < 0", reference=INV8, unit="years",
          inputs=[NET], limitations="Needs every year of the window; otherwise no row.",
          control="2019-2025 = 5 of 7 (inventory section 8; network test).")
def loss_years(net_result, first_year=2019, last_year=2025):
    window = _window(net_result, first_year, last_year)
    return pd.Series(dtype="float64") if window is None else _one(float((window < 0).sum()), first_year, last_year)


@register(name="investing_cf_cumulative", version="1", title="Cumulative investment", indicators=("I42",),
          definition="sum over the window of -investing_cash_flow", reference=GAP, unit="millions", currency="MXN",
          inputs=[INVESTING_CF], limitations="Needs every year of the window.",
          control="Arithmetic on the published 2024 and 2025 cells (test).")
def investing_cf_cumulative(investing_cash_flow, first_year=2019, last_year=2025):
    window = _window(-investing_cash_flow, first_year, last_year)
    return pd.Series(dtype="float64") if window is None else _one(window.sum(), first_year, last_year)


@register(name="contributions_cumulative", version="1", title="Cumulative Federal Government contributions",
          indicators=("I51",), definition="sum of contributions over the window", reference=INV8, unit="millions",
          currency="MXN", inputs=[CONTRIBUTIONS], limitations="Needs every year of the window.",
          control="2019-2025 = 1.39 billones (inventory section 8; network test).")
def contributions_cumulative(contributions, first_year=2019, last_year=2025):
    window = _window(contributions, first_year, last_year)
    return pd.Series(dtype="float64") if window is None else _one(window.sum(), first_year, last_year)


@register(name="contributions_mean", version="1", title="Yearly mean of Federal Government contributions",
          indicators=("I51",), definition="sum of contributions over the window / number of years", reference=GAP,
          unit="millions", currency="MXN", inputs=[CONTRIBUTIONS], limitations="Needs every year of the window.",
          control="1.39 billones / 7 (arithmetic test).")
def contributions_mean(contributions, first_year=2019, last_year=2025):
    window = _window(contributions, first_year, last_year)
    return pd.Series(dtype="float64") if window is None else _one(window.mean(), first_year, last_year)


@register(name="net_principal_repaid", version="1", title="Net debt reduction (year)", indicators=("I55",),
          definition="abs(principal_payments) - loans_obtained", reference=INV7, unit="millions", currency="MXN",
          inputs=[PRINCIPAL, LOANS], assumptions="The annex prints principal payments negative: absolute value.",
          control="Its 2019-2025 mean is +66.1 mmdp (inventory section 8, network test).")
def net_principal_repaid(principal_payments, loans_obtained):
    return principal_payments - loans_obtained


@register(name="net_principal_repaid_mean", version="1", title="Mean net debt reduction, with Federal Government",
          indicators=("I55",), definition="mean over the window of (abs(principal_payments) - loans_obtained)",
          reference=INV7, unit="millions", currency="MXN", inputs=[PRINCIPAL, LOANS],
          limitations="Needs every year of the window.", control="2019-2025 = +66.1 mmdp (network test).")
def net_principal_repaid_mean(principal_payments, loans_obtained, first_year=2019, last_year=2025):
    window = _window(principal_payments - loans_obtained, first_year, last_year)
    return pd.Series(dtype="float64") if window is None else _one(window.mean(), first_year, last_year)


@register(name="net_principal_repaid_mean_without_gf", version="1", title="Mean net debt reduction, without Federal Government",
          indicators=("I55",),
          definition="mean over the window of (abs(principal_payments) - loans_obtained - contributions)",
          reference=INV7, unit="millions", currency="MXN", inputs=[PRINCIPAL, LOANS, CONTRIBUTIONS],
          limitations="Needs every year of the window.", control="2019-2025 = -132.6 mmdp (network test).")
def net_principal_repaid_mean_without_gf(principal_payments, loans_obtained, contributions, first_year=2019, last_year=2025):
    window = _window(principal_payments - loans_obtained - contributions, first_year, last_year)
    return pd.Series(dtype="float64") if window is None else _one(window.mean(), first_year, last_year)


@register(name="conversion_efficiency", version="1", title="Conversion efficiency", indicators=("I58",),
          definition="cumulative net debt reduction / cumulative contributions over the window", reference=INV7,
          unit="ratio", inputs=[PRINCIPAL, LOANS, CONTRIBUTIONS],
          assumptions="A proportion, not causality (inventory section 7).", limitations="Needs every year of the window.",
          control="Cumulative net reduction (7 x 66.1) / 1.39 billones (arithmetic test).")
def conversion_efficiency(principal_payments, loans_obtained, contributions, first_year=2019, last_year=2025):
    reduction = _window(principal_payments - loans_obtained, first_year, last_year)
    given = _window(contributions, first_year, last_year)
    if reduction is None or given is None or given.sum() == 0:
        return pd.Series(dtype="float64")
    return _one(reduction.sum() / given.sum(), first_year, last_year)


@register(name="debt_to_mean_net_repayment_with_gf", version="1", title="Years to repay the debt, with Federal Government",
          indicators=("I57",), definition="debt(last_year) / mean net debt reduction over the window; empty if the mean <= 0",
          reference=GAP, unit="years", inputs=[DEBT, PRINCIPAL, LOANS],
          limitations="Needs every year of the window; a mean that is not positive gives no row.",
          control="1,531.3 mmdp / 66.1 mmdp (arithmetic test).")
def debt_to_mean_net_repayment_with_gf(debt, principal_payments, loans_obtained, first_year=2019, last_year=2025):
    window = _window(principal_payments - loans_obtained, first_year, last_year)
    if window is None or str(last_year) not in debt.index or window.mean() <= 0:
        return pd.Series(dtype="float64")
    return pd.Series({str(last_year): debt[str(last_year)] / window.mean()})


@register(name="debt_to_mean_net_repayment_without_gf", version="1", title="Years to repay the debt, without Federal Government",
          indicators=("I57",), definition="debt(last_year) / mean (net debt reduction - contributions); empty if the mean <= 0",
          reference=GAP, unit="years", inputs=[DEBT, PRINCIPAL, LOANS, CONTRIBUTIONS],
          limitations="Without contributions the mean is negative (-132.6 mmdp): no repayment horizon, no row.",
          control="With these inputs and the 2019-2025 data the result is empty (network test).")
def debt_to_mean_net_repayment_without_gf(debt, principal_payments, loans_obtained, contributions, first_year=2019, last_year=2025):
    window = _window(principal_payments - loans_obtained - contributions, first_year, last_year)
    if window is None or str(last_year) not in debt.index or window.mean() <= 0:
        return pd.Series(dtype="float64")
    return pd.Series({str(last_year): debt[str(last_year)] / window.mean()})


def _extreme(values: pd.Series, kind: str, first_year: int, last_year: int) -> pd.Series:
    window = _window(values.dropna(), first_year, last_year)
    if window is None:
        return pd.Series(dtype="float64")
    year = window.idxmax() if kind == "max" else window.idxmin()
    return pd.Series({year: window[year]})


# I38: the best and worst year of a risk card are the maximum and the minimum of the value over the window.
# The period of the row is the year in which it happened.
_EXTREME_LIMITS = ("Max and min only: which one is 'best' depends on the indicator and is not defined in the sources. "
                   "Needs every year of the window.")


@register(name="current_ratio_max", version="1", title="Current ratio: maximum over the window", indicators=("I38",),
          definition="max of current_ratio over first_year..last_year; the period is the year it happened", reference=GAP,
          unit="x", inputs=[CURRENT_ASSETS, CURRENT_LIABILITIES], limitations=_EXTREME_LIMITS,
          control="Reproduces the extreme of the same series computed by the test.")
def current_ratio_max(current_assets, current_liabilities, first_year=2019, last_year=2025):
    return _extreme(_ratio(current_assets, current_liabilities), "max", first_year, last_year)


@register(name="current_ratio_min", version="1", title="Current ratio: minimum over the window", indicators=("I38",),
          definition="min of current_ratio over first_year..last_year; the period is the year it happened", reference=GAP,
          unit="x", inputs=[CURRENT_ASSETS, CURRENT_LIABILITIES], limitations=_EXTREME_LIMITS,
          control="Reproduces the extreme of the same series computed by the test.")
def current_ratio_min(current_assets, current_liabilities, first_year=2019, last_year=2025):
    return _extreme(_ratio(current_assets, current_liabilities), "min", first_year, last_year)


@register(name="gross_debt_to_ebitda_max", version="1", title="Debt / EBITDA: maximum over the window", indicators=("I38",),
          definition="max of gross_debt_to_ebitda over first_year..last_year; the period is the year it happened", reference=GAP,
          unit="x", inputs=[DEBT, EBITDA], limitations=_EXTREME_LIMITS,
          control="Reproduces the extreme of the same series computed by the test.")
def gross_debt_to_ebitda_max(debt, ebitda, first_year=2019, last_year=2025):
    return _extreme(_ratio(debt, ebitda), "max", first_year, last_year)


@register(name="gross_debt_to_ebitda_min", version="1", title="Debt / EBITDA: minimum over the window", indicators=("I38",),
          definition="min of gross_debt_to_ebitda over first_year..last_year; the period is the year it happened", reference=GAP,
          unit="x", inputs=[DEBT, EBITDA], limitations=_EXTREME_LIMITS,
          control="Reproduces the extreme of the same series computed by the test.")
def gross_debt_to_ebitda_min(debt, ebitda, first_year=2019, last_year=2025):
    return _extreme(_ratio(debt, ebitda), "min", first_year, last_year)


@register(name="ebitda_to_finance_cost_max", version="1", title="Interest coverage: maximum over the window", indicators=("I38",),
          definition="max of ebitda_to_finance_cost over first_year..last_year; the period is the year it happened", reference=GAP,
          unit="x", inputs=[EBITDA, FINANCE_COST], limitations=_EXTREME_LIMITS,
          control="Reproduces the extreme of the same series computed by the test.")
def ebitda_to_finance_cost_max(ebitda, finance_cost, first_year=2019, last_year=2025):
    return _extreme(_ratio(ebitda, finance_cost), "max", first_year, last_year)


@register(name="ebitda_to_finance_cost_min", version="1", title="Interest coverage: minimum over the window", indicators=("I38",),
          definition="min of ebitda_to_finance_cost over first_year..last_year; the period is the year it happened", reference=GAP,
          unit="x", inputs=[EBITDA, FINANCE_COST], limitations=_EXTREME_LIMITS,
          control="Reproduces the extreme of the same series computed by the test.")
def ebitda_to_finance_cost_min(ebitda, finance_cost, first_year=2019, last_year=2025):
    return _extreme(_ratio(ebitda, finance_cost), "min", first_year, last_year)


@register(name="equity_max", version="1", title="Equity: maximum over the window", indicators=("I38",),
          definition="max of equity over first_year..last_year; the period is the year it happened", reference=GAP,
          unit="millions", currency="MXN", inputs=[EQUITY], limitations=_EXTREME_LIMITS,
          control="Reproduces the extreme of the same series computed by the test.")
def equity_max(equity, first_year=2019, last_year=2025):
    return _extreme(equity, "max", first_year, last_year)


@register(name="equity_min", version="1", title="Equity: minimum over the window", indicators=("I38",),
          definition="min of equity over first_year..last_year; the period is the year it happened", reference=GAP,
          unit="millions", currency="MXN", inputs=[EQUITY], limitations=_EXTREME_LIMITS,
          control="Reproduces the extreme of the same series computed by the test.")
def equity_min(equity, first_year=2019, last_year=2025):
    return _extreme(equity, "min", first_year, last_year)


@register(name="cagr_revenue", version="1", title="Compound annual growth of revenue", indicators=("I36",),
          definition="(revenue(last_year) / revenue(first_year)) ^ (1 / (last_year - first_year)) - 1, in percent",
          reference=GAP, unit="percent", inputs=[REVENUE], limitations="Both ends must be positive.",
          control="2019-2025 from the published series (network test).")
def cagr_revenue(revenue, first_year=2019, last_year=2025):
    return _cagr(revenue, first_year, last_year)


@register(name="cagr_ebitda", version="1", title="Compound annual growth of EBITDA", indicators=("I36",),
          definition="(ebitda(last_year) / ebitda(first_year)) ^ (1 / (last_year - first_year)) - 1, in percent",
          reference=GAP, unit="percent", inputs=[EBITDA], limitations="Both ends must be positive.",
          control="2019-2025 from the published series (network test).")
def cagr_ebitda(ebitda, first_year=2019, last_year=2025):
    return _cagr(ebitda, first_year, last_year)


@register(name="cagr_debt", version="1", title="Compound annual growth of financial debt", indicators=("I36",),
          definition="(debt(last_year) / debt(first_year)) ^ (1 / (last_year - first_year)) - 1, in percent",
          reference=GAP, unit="percent", inputs=[DEBT], limitations="Both ends must be positive.",
          control="2019-2025 from the published series (network test).")
def cagr_debt(debt, first_year=2019, last_year=2025):
    return _cagr(debt, first_year, last_year)


def _cagr(series: pd.Series, first_year: int, last_year: int) -> pd.Series:
    first, last = series.get(str(first_year)), series.get(str(last_year))
    if first is None or last is None or first <= 0 or last <= 0 or last_year <= first_year:
        return pd.Series(dtype="float64")
    return _one(((last / first) ** (1 / (last_year - first_year)) - 1) * 100, first_year, last_year)


# ---- investment and flows ---------------------------------------------------------------------------------------

@register(name="investing_cf_of_year", version="1", title="Investment of the year", indicators=("I39",),
          definition="-investing_cash_flow", reference=GAP, unit="millions", currency="MXN", inputs=[INVESTING_CF],
          control="2025 = 235,277.39 (the published investing flow, sign changed).")
def investing_cf_of_year(investing_cash_flow):
    return -investing_cash_flow


@register(name="investing_cf_reinvestment", version="1", title="Reinvestment", indicators=("I40",),
          definition="abs(investing_cash_flow) / depreciation x 100", reference=GAP, unit="percent",
          inputs=[INVESTING_CF, DEPRECIATION], control="2025 = 235,277.39 / 153,518.66 (published cells).")
def investing_cf_reinvestment(investing_cash_flow, depreciation):
    return _ratio(investing_cash_flow.abs(), depreciation, 100)


@register(name="investing_cf_pct_revenue", version="1", title="Investment as percent of revenue", indicators=("I41",),
          definition="abs(investing_cash_flow) / revenue x 100", reference=GAP, unit="percent",
          inputs=[INVESTING_CF, REVENUE], control="2025 = 235,277.39 / 1,528,516 (published cells).")
def investing_cf_pct_revenue(investing_cash_flow, revenue):
    return _ratio(investing_cash_flow.abs(), revenue, 100)


@register(name="operating_plus_investing_cf", version="1", title="Flow after investment", indicators=("I43",),
          definition="operating_cash_flow + investing_cash_flow", reference=GAP, unit="millions", currency="MXN",
          inputs=[OPERATING_CF, INVESTING_CF],
          assumptions="The dashboard calls it its own calculation, not a Pemex figure.",
          control="2025 = 155,222.641 - 235,277.39 (published cells).")
def operating_plus_investing_cf(operating_cash_flow, investing_cash_flow):
    return operating_cash_flow + investing_cash_flow


@register(name="operating_plus_investing_cf_cumulative", version="1", title="Flow after investment, running sum",
          indicators=("I43",), definition="running sum of (operating_cash_flow + investing_cash_flow) from the first year with both",
          reference=GAP, unit="millions", currency="MXN", inputs=[OPERATING_CF, INVESTING_CF],
          limitations="Starts at the first year the frame holds; a gap in the years gives no running sum after the gap.",
          control="Last value equals the sum of the yearly flows (test).")
def operating_plus_investing_cf_cumulative(operating_cash_flow, investing_cash_flow):
    flow = (operating_cash_flow + investing_cash_flow).dropna().sort_index()
    years = [int(p) for p in flow.index]
    if years != list(range(years[0], years[-1] + 1)):
        return pd.Series(dtype="float64")
    return flow.cumsum()


@register(name="contributions_to_principal_pct", version="1", title="Contributions as percent of principal payments",
          indicators=("I56",), definition="contributions / abs(principal_payments) x 100", reference=GAP, unit="percent",
          inputs=[CONTRIBUTIONS, PRINCIPAL],
          limitations="Yearly only: the January-September 2026 figure is not computed here.",
          control="2025 = 395,313.2 / 1,169,026 (published cells).")
def contributions_to_principal_pct(contributions, principal_payments):
    return _ratio(contributions, principal_payments, 100)


@register(name="simulated_debt", version="1", title="Debt after a simulated contribution", indicators=("I59",),
          definition="debt - contribution, with `contribution` (millions of pesos) given by the user",
          reference=INV7, unit="millions", currency="MXN", inputs=[DEBT],
          assumptions="The 1:1 effect of a contribution on the debt is an analyst rule, not a source fact.",
          limitations="Without `params={'contribution': ...}` the contribution is 0 and the debt is unchanged.",
          control="debt 2025 minus 100,000 = 1,431,298 (arithmetic test).")
def simulated_debt(debt, contribution=0.0):
    return debt - contribution


@register(name="net_flow_government", version="1", title="Net flow Government to Pemex", indicators=("I60",),
          definition="contributions - abs(duties_paid)", reference=INV7, unit="millions", currency="MXN",
          inputs=[CONTRIBUTIONS, DUTIES],
          assumptions="Duties are the cash-flow line of duties and taxes paid (printed negative).",
          limitations="2025 has the line 'profit duties and welfare duty'; earlier annexes the shared-profit duty line.",
          control="2025 = +215.6 mmdp (395.3 - 179.7, inventory section 8).")
def net_flow_government(contributions, duties_paid):
    return contributions - duties_paid


# ---- year-to-date 2026 (I47) ---------------------------------------------------------------------------------

def _register_ytd(name: str, title: str, concepts: tuple):
    def variation(current):
        return _percent_change(current)
    register(name=name, version="2", title=title, indicators=("I47",), helpers=_PERCENT_CHANGE_HELPERS,
             definition="(cumulative(period) - cumulative(same period of the year before)) / abs(cumulative(year before)) x 100; "
                        "NaN with the note 'not meaningful' if the base is zero or within 0.01 million of zero, or the sign changes",
             reference=GAP, unit="percent", inputs=[Input("current", concepts, "cumulative")],
             assumptions="Cumulative figures are used as published; 2026 is preliminary and never annualised. "
                         "Same 'not meaningful' rule as the year-on-year change.",
             limitations="Needs the same cumulative period of the year before (for example 2025-9M for 2026-9M).",
             control="Nine months 2026 against 2025 from the 3T26 annex cells (test).")(variation)


for _name, _title, _concepts in (
    ("ytd_variation_revenue", "Year-to-date variation of revenue", REVENUE.concepts),
    ("ytd_variation_operating_result", "Year-to-date variation of the operating result", OPERATING.concepts),
    ("ytd_variation_ebitda", "Year-to-date variation of EBITDA", EBITDA.concepts),
    ("ytd_variation_net_result", "Year-to-date variation of the net result", NET.concepts),
    ("ytd_variation_operating_cash_flow", "Year-to-date variation of operating cash flow", OPERATING_CF.concepts),
):
    _register_ytd(_name, _title, _concepts)


# ---- debt maturities (I83, I84): the sums of the two published cells ---------------------------------------------

def _bucket(block: str, offset: int):
    def concept(period: str) -> str:
        year = int(period) + offset
        return f"debt_maturity|{block}|{year}-01_{year}-12"
    return concept


def _onward(block: str):
    return lambda period: f"debt_maturity|{block}|{int(period) + 5}-01_onward"


def _maturity_inputs(offset: int):
    return [Input("pesos", (_bucket("pesos", offset),), "instant"),
            Input("other_currencies", (_bucket("other_currencies", offset),), "instant")]


@register(name="debt_maturing_within_one_year", version="1", title="Debt maturing within one year (V1)", indicators=("I83",),
          definition="pesos bucket + other-currencies bucket of the first year after the closing", reference=GAP,
          unit="millions", currency="MXN", inputs=_maturity_inputs(1),
          limitations="A year that also prints an 'already due' row (2023) is not included in the sum.",
          control="2025 = 345.2 mmdp (inventory section 8).")
def debt_maturing_within_one_year(pesos, other_currencies):
    return pesos + other_currencies


@register(name="debt_maturity_v2", version="1", title="Debt maturing in the second year (V2)", indicators=("I84",),
          definition="pesos bucket + other-currencies bucket of the second year after the closing", reference=GAP,
          unit="millions", currency="MXN", inputs=_maturity_inputs(2),
          control="2025 = 84,555.621 (published cells, summed).")
def debt_maturity_v2(pesos, other_currencies):
    return pesos + other_currencies


@register(name="debt_maturity_v3", version="1", title="Debt maturing in the third year (V3)", indicators=("I84",),
          definition="pesos bucket + other-currencies bucket of the third year after the closing", reference=GAP,
          unit="millions", currency="MXN", inputs=_maturity_inputs(3),
          control="2025 = 158,916.761 (published cells, summed).")
def debt_maturity_v3(pesos, other_currencies):
    return pesos + other_currencies


@register(name="debt_maturity_v4", version="1", title="Debt maturing in the fourth year (V4)", indicators=("I84",),
          definition="pesos bucket + other-currencies bucket of the fourth year after the closing", reference=GAP,
          unit="millions", currency="MXN", inputs=_maturity_inputs(4),
          control="2025 = 99,401.877 (published cells, summed).")
def debt_maturity_v4(pesos, other_currencies):
    return pesos + other_currencies


@register(name="debt_maturity_v5_onward", version="1", title="Debt maturing from the fifth year on (V5 + V6)",
          indicators=("I84",), definition="pesos 'onward' bucket + other-currencies 'onward' bucket",
          reference=GAP, unit="millions", currency="MXN",
          inputs=[Input("pesos", (_onward("pesos"),), "instant"),
                  Input("other_currencies", (_onward("other_currencies"),), "instant")],
          limitations="The annex merges V5 and V6; the audited PDF prints them apart (pm.pemex_debt_maturity_horizon).",
          control="2025 = 141,672.702 + 701,523.158 (published cells, summed).")
def debt_maturity_v5_onward(pesos, other_currencies):
    return pesos + other_currencies


# ---- SHCP: sums of twelve months (I78, I79) -------------------------------------------------------------------------

@register(name="petroleum_revenue_public_sector", version="1", title="Petroleum revenue of the public sector (XAB21)",
          indicators=("I78",), definition="sum of the twelve monthly figures of the year (thousands of pesos) / 1000",
          reference=GAP, unit="millions", currency="MXN",
          inputs=[Input("monthly", ("shcp|XAB21",), "month_sum")],
          assumptions="Base 'Pagado', as the file prints it. The sum is made here, not in the core.",
          limitations="Sector-wide, not Pemex's own revenue. A year with fewer than twelve months is left out with a warning.",
          control="2023 = 1,078,964.2; 2024 = 958,914.7; 2025 = 1,221,937.8 (Cuenta Publica).")
def petroleum_revenue_public_sector(monthly):
    return monthly / 1000


@register(name="public_sector_revenue", version="1", title="Budgetary revenue of the public sector (XAB)",
          indicators=("I79",), definition="sum of the twelve monthly figures of the year (thousands of pesos) / 1000",
          reference=GAP, unit="millions", currency="MXN", inputs=[Input("monthly", ("shcp|XAB",), "month_sum")],
          assumptions="Base 'Pagado'. The sum is made here, not in the core.",
          limitations="Sector-wide, not Pemex. A year with fewer than twelve months is left out with a warning.",
          control="2023 = 7,039,359.8; 2024 = 7,492,928.9; 2025 = 8,228,666.3 (Cuenta Publica).")
def public_sector_revenue(monthly):
    return monthly / 1000


@register(name="duties_to_public_revenue_pct", version="1", title="Duties paid as percent of public-sector revenue",
          indicators=("I79",), definition="abs(duties_paid) / (sum of twelve months of XAB / 1000) x 100",
          reference=GAP, unit="percent", inputs=[DUTIES, Input("monthly", ("shcp|XAB",), "month_sum")],
          assumptions="Duties are the cash-flow line of duties and taxes paid.",
          limitations="Which duties the dashboard divides was not verified (SIN EVIDENCIA); the 2025 line has another "
                      "label and scope than earlier years.",
          control="2025 = 179,715.1 / 8,228,666.3 (published cells; arithmetic test).")
def duties_to_public_revenue_pct(duties_paid, monthly):
    return _ratio(duties_paid, monthly / 1000, 100)


# ---- BDI (I93) --------------------------------------------------------------------------------------------------

@register(name="crude_export_share", version="1", title="Share of PEP crude exported", indicators=("I93",),
          definition="crude export volume (total) / PEP liquid hydrocarbons with partners x 100", reference=INV7,
          unit="percent",
          inputs=[Input("export_volume", ("bdi|INDI07|total",), "annual", "", False),
                  Input("production", ("bdi|INDI01|total_hidrocarburos_liquidos_de_pep_con_socios",), "annual", "", False)],
          assumptions="Both series are in thousands of barrels per day; the current BDI year holds only published months.",
          limitations="The inventory says the measure's name is SIN EVIDENCIA; the formula is the one it describes.",
          control="2019 = 64.9 % and 2025 = 35.5 % (inventory section 8).")
def crude_export_share(export_volume, production):
    return _ratio(export_volume, production, 100)


# ---- Group 1 (F52): returns, net debt, leverage and reserves --------------------------------------------------------------
# New formulas: origin "standard", reference empty (no external citation has been verified). Interest, where a formula needs it,
# is the annex line ``finance_cost`` ("Costo financiero" of the income statement); none of the formulas below uses it.

TOTAL_ASSETS = Input("total_assets", ("balance_sheet|total_assets",), "instant")
CASH = Input("cash", ("cash_and_cash_equivalents",), "instant")
NEGATIVE_EQUITY = "negative or zero equity: ratio not interpretable"
# BDI, million barrels of oil equivalent (MMbpce). The year of a reserve figure is the date of the evaluation (1 January of that
# year: docs/control_figures.md, section "Reserves"); the production (d) of a year is the calendar year (it equals the daily
# production of the same table, Mbpced, times the days of the year).
RESERVES_P1 = Input("reserves", ("bdi|HCSRSV|probadas|total_mmbpce",), "annual", "", False)
PRODUCTION_MMBPCE = Input("production", ("bdi|RSVREG|produccion_de_hidrocarburos_d_mmbpce",), "annual", "", False)


def _average_with_previous(balance: pd.Series) -> pd.Series:
    """(closing(t) + closing(t-1)) / 2; the first year of a series has no value."""
    return (balance + previous_year(balance)) / 2


@register(name="roa", version="1", title="Return on assets", origin="standard", reference="", methodology="standard ratio",
          definition="net_result / ((total_assets(t) + total_assets(t-1)) / 2) x 100", unit="percent",
          inputs=[NET, TOTAL_ASSETS], helpers=(previous_year, _average_with_previous),
          assumptions="Net result is the consolidated result of the year (a flow, annual); total assets are the closing balance "
                      "of each year (instant), so both are aligned to the close of the year.",
          limitations="Needs the previous closing: the first year of a series has no value. The net result is the whole result of "
                      "the year, including the share of non-controlling interests, over the whole assets.",
          control="Arithmetic on its own inputs (test).")
def roa(net_result, total_assets):
    return _ratio(net_result, _average_with_previous(total_assets), 100)


@register(name="roe", version="1", title="Return on equity", origin="standard", reference="", methodology="standard ratio",
          definition="net_result / ((equity(t) + equity(t-1)) / 2) x 100; NaN with a note if either closing equity is negative or zero",
          unit="percent", inputs=[NET, EQUITY], helpers=(previous_year, _average_with_previous, ("NEGATIVE_EQUITY", NEGATIVE_EQUITY)),
          assumptions="Equity is total equity (`total_equity`), a closing balance.",
          limitations="With negative or zero equity the ratio is not interpretable (a loss over negative equity looks like a profit): "
                      "the value is NaN and the note says 'negative or zero equity: ratio not interpretable'. Needs the previous "
                      "closing: the first year has no value.",
          control="Arithmetic on its own inputs, and the NaN rule on a negative equity (test).")
def roe(net_result, equity):
    net = net_result.reindex(equity.index)
    previous = previous_year(equity).reindex(equity.index)
    both = equity.notna() & previous.notna() & net.notna()
    bad = both & ((equity <= 0) | (previous <= 0))
    value = _ratio(net, _average_with_previous(equity).reindex(equity.index), 100).where(~bad)
    note = pd.Series("", index=equity.index, dtype="object")
    note[bad] = NEGATIVE_EQUITY
    return pd.DataFrame({"value": value[both], "note": note[both]})


@register(name="net_debt", version="1", title="Net financial debt", origin="standard", reference="", methodology="sum-count",
          definition="total_financial_debt - cash_and_cash_equivalents", unit="millions", currency="MXN", inputs=[DEBT, CASH],
          assumptions="Closing balances. Cash is `cash_and_cash_equivalents`; restricted cash (`efectivo_restringido`) is a separate "
                      "concept and is not deducted.",
          limitations="Pemex publishes its own 'Deuda financiera neta total' (concept `consolidated_debt|net_financial_debt`); this "
                      "formula does not read it and the repository holds no written definition of it. Not the flow "
                      "`net_principal_repaid` (principal paid minus loans obtained).",
          control="Subtraction of two published balances (test).")
def net_debt(debt, cash):
    return debt - cash


@register(name="net_debt_to_ebitda", version="1", title="Net debt / EBITDA", origin="standard", reference="", methodology="standard ratio",
          definition="(total_financial_debt - cash_and_cash_equivalents) / ebitda", unit="x", inputs=[DEBT, CASH, EBITDA],
          assumptions="Closing net debt over the EBITDA of the year; EBITDA is the one Pemex reports, never recomputed.",
          limitations="The gross version is `gross_debt_to_ebitda`. With a negative EBITDA the ratio has no meaning and is not "
                      "treated specially; a zero EBITDA gives no value.",
          control="Arithmetic on its own inputs (test).")
def net_debt_to_ebitda(debt, cash, ebitda):
    return _ratio(debt - cash, ebitda)


@register(name="cfo_to_debt", version="1", title="Operating cash flow / debt", origin="standard", reference="", methodology="standard ratio",
          definition="operating_cash_flow / total_financial_debt x 100", unit="percent", inputs=[OPERATING_CF, DEBT],
          assumptions="The cash flow of the year over the closing financial debt of the same year.",
          limitations="Debt is the gross financial debt (it includes accrued interest), not the net debt.",
          control="Arithmetic on its own inputs (test).")
def cfo_to_debt(operating_cash_flow, debt):
    return _ratio(operating_cash_flow, debt, 100)


@register(name="debt_to_assets", version="1", title="Financial debt / total assets", origin="standard", reference="", methodology="standard ratio",
          definition="total_financial_debt / total_assets", unit="x", inputs=[DEBT, TOTAL_ASSETS],
          assumptions="Closing balances. Total assets equal total liabilities and equity, so the ratio is the one Pemex publishes "
                      "as 'Deuda financiera / Total del pasivo y patrimonio' (a ratio printed as a fraction or as a percent: "
                      "compare the scale first).",
          limitations="Gross financial debt, not the net debt.",
          control="Arithmetic on its own inputs (test).")
def debt_to_assets(debt, total_assets):
    return _ratio(debt, total_assets)


@register(name="financial_leverage", version="1", title="Financial leverage (equity multiplier)", origin="standard", reference="",
          methodology="standard ratio",
          definition="total_assets / total_equity; NaN with a note if equity is negative or zero", unit="x",
          inputs=[TOTAL_ASSETS, EQUITY], helpers=(("NEGATIVE_EQUITY", NEGATIVE_EQUITY),),
          assumptions="Closing balances of the same year.",
          limitations="With negative or zero equity the ratio is not interpretable: the value is NaN and the note says "
                      "'negative or zero equity: ratio not interpretable'.",
          control="Arithmetic on its own inputs, and the NaN rule on a negative equity (test).")
def financial_leverage(total_assets, equity):
    equity = equity.reindex(total_assets.index)
    both = total_assets.notna() & equity.notna()
    bad = both & (equity <= 0)
    value = _ratio(total_assets, equity).where(~bad)
    note = pd.Series("", index=total_assets.index, dtype="object")
    note[bad] = NEGATIVE_EQUITY
    return pd.DataFrame({"value": value[both], "note": note[both]})


@register(name="cash_ratio", version="1", title="Cash ratio", origin="standard", reference="", methodology="standard ratio",
          definition="cash_and_cash_equivalents / current_liabilities", unit="x", inputs=[CASH, CURRENT_LIABILITIES],
          assumptions="Closing balances; current liabilities are the line the annex prints as 'Pasivo a corto plazo'.",
          limitations="Restricted cash (`efectivo_restringido`) is a separate concept and is not included.",
          control="Arithmetic on its own inputs (test).")
def cash_ratio(cash, current_liabilities):
    return _ratio(cash, current_liabilities)


@register(name="reserves_to_production", version="1", title="Reserves to production (proved reserves)", origin="standard", reference="",
          methodology="standard ratio",
          definition="proved_reserves(1 Jan t) / production(calendar year t-1)", unit="years",
          inputs=[RESERVES_P1, PRODUCTION_MMBPCE], helpers=(previous_year,),
          assumptions="Reserves are the proved reserves (`probadas`, MMbpce) of the BDI table HCSRSV, at the evaluation date (1 January "
                      "of the year the BDI prints); production is the annual hydrocarbons production in MMbpce of the BDI table RSVREG. "
                      "Both are in MMbpce, so no conversion is applied. The period t of the result is the reserve date: the reserves "
                      "at 1 January t are divided by the production of the year that just ended (t-1).",
          limitations="Proved reserves only (1P); the value is a number of years at the production of that year, not a forecast. "
                      "The first year of a series has no value (it needs the previous year's production).",
          control="Arithmetic on its own inputs, and the alignment rule (test).")
def reserves_to_production(reserves, production):
    return _ratio(reserves, previous_year(production))


@register(name="implied_reserve_change_ratio", version="1", title="Implied reserve change ratio (proved reserves)", origin="standard", reference="",
          methodology="author definition",
          definition="(proved_reserves(1 Jan t) - proved_reserves(1 Jan t-1) + production(t-1)) / production(t-1) x 100",
          unit="percent", inputs=[RESERVES_P1, PRODUCTION_MMBPCE], helpers=(previous_year,),
          assumptions="Implied additions assume all reserve change comes from additions; revisions, price effects and sales of fields "
                      "are mixed in; it is not the standard reserve replacement ratio. Reserves are proved (`probadas`, MMbpce, "
                      "HCSRSV) at 1 January, production is the annual hydrocarbons production in MMbpce (RSVREG), both in the same "
                      "unit. The period t is the reserve date; the production is that of the year between the two dates (t-1).",
          limitations="Implied additions assume all reserve change comes from additions; revisions, price effects and sales of fields "
                      "are mixed in; it is not the standard reserve replacement ratio. The first year has no value.",
          control="Arithmetic on its own inputs, and the alignment rule (test).")
def implied_reserve_change_ratio(reserves, production):
    produced = previous_year(production)
    return _ratio(reserves - previous_year(reserves) + produced, produced, 100)


# The key-indicators table (I37) and the annual KPI table (I45) need no new formula: each is these formulas by
# year (the previous year is the previous row). Revenue, EBITDA and debt of I45 are core figures.
KPI_TABLE_I37 = ("operating_margin", "ebitda_margin", "current_ratio", "gross_debt_to_ebitda")
KPI_TABLE_I45 = ("ebitda_margin", "net_margin", "gross_debt_to_ebitda", "ebitda_to_finance_cost", "current_ratio",
                 "ebitda_cash_conversion", "investing_cf_reinvestment")


# ---- origin and methodology of the first 71 formulas ---------------------------------------------------------------
# Kept apart from the decorators: the source hash of a function includes its decorator, and a label is not a change of formula.
# origin: where the definition was taken from; methodology: the kind of method (standard ratio, author definition, published figure,
# sum-count). "standard ratio" is a common definition of financial analysis (stated with no attribution to any body); a formula that
# follows a rule of the analyst of the dashboard, or of the author, is "author definition".
PROVENANCE = {
    "gross_margin": ("dashboard", "standard ratio"),
    "operating_margin": ("dashboard", "standard ratio"),
    "ebitda_margin": ("dashboard", "standard ratio"),
    "net_margin": ("dashboard", "standard ratio"),
    "revenue_minus_gross_profit": ("dashboard", "author definition"),
    "cost_share_cost_of_sales": ("code-derived", "author definition"),
    "cost_share_distribution": ("code-derived", "author definition"),
    "cost_share_administration": ("code-derived", "author definition"),
    "index_revenue": ("dashboard", "author definition"),
    "index_cost_of_sales": ("dashboard", "author definition"),
    "index_ebitda": ("dashboard", "author definition"),
    "waterfall_other_operating": ("dashboard", "author definition"),
    "waterfall_duties_and_other": ("dashboard", "author definition"),
    "ebitda_waterfall_residual": ("dashboard", "author definition"),
    "current_ratio": ("dashboard", "standard ratio"),
    "working_capital": ("dashboard", "standard ratio"),
    "gross_debt_to_ebitda": ("dashboard", "standard ratio"),
    "ebitda_to_finance_cost": ("dashboard", "standard ratio"),
    "finance_cost_to_avg_debt": ("dashboard", "author definition"),
    "ebitda_cash_conversion": ("dashboard", "standard ratio"),
    "yoy_revenue": ("dashboard", "author definition"),
    "yoy_operating_result": ("dashboard", "author definition"),
    "yoy_net_result": ("dashboard", "author definition"),
    "yoy_ebitda": ("dashboard", "author definition"),
    "yoy_debt": ("dashboard", "author definition"),
    "yoy_operating_cash_flow": ("dashboard", "author definition"),
    "yoy_investing_cash_flow": ("dashboard", "author definition"),
    "cumulative_net_result": ("dashboard", "sum-count"),
    "loss_years": ("dashboard", "sum-count"),
    "investing_cf_cumulative": ("dashboard", "author definition"),
    "contributions_cumulative": ("dashboard", "sum-count"),
    "contributions_mean": ("dashboard", "author definition"),
    "net_principal_repaid": ("dashboard", "author definition"),
    "net_principal_repaid_mean": ("dashboard", "author definition"),
    "net_principal_repaid_mean_without_gf": ("dashboard", "author definition"),
    "conversion_efficiency": ("dashboard", "author definition"),
    "debt_to_mean_net_repayment_with_gf": ("dashboard", "author definition"),
    "debt_to_mean_net_repayment_without_gf": ("dashboard", "author definition"),
    "current_ratio_max": ("dashboard", "author definition"),
    "current_ratio_min": ("dashboard", "author definition"),
    "gross_debt_to_ebitda_max": ("dashboard", "author definition"),
    "gross_debt_to_ebitda_min": ("dashboard", "author definition"),
    "ebitda_to_finance_cost_max": ("dashboard", "author definition"),
    "ebitda_to_finance_cost_min": ("dashboard", "author definition"),
    "equity_max": ("dashboard", "author definition"),
    "equity_min": ("dashboard", "author definition"),
    "cagr_revenue": ("dashboard", "standard ratio"),
    "cagr_ebitda": ("dashboard", "standard ratio"),
    "cagr_debt": ("dashboard", "standard ratio"),
    "investing_cf_of_year": ("dashboard", "author definition"),
    "investing_cf_reinvestment": ("dashboard", "author definition"),
    "investing_cf_pct_revenue": ("dashboard", "author definition"),
    "operating_plus_investing_cf": ("dashboard", "author definition"),
    "operating_plus_investing_cf_cumulative": ("dashboard", "author definition"),
    "contributions_to_principal_pct": ("dashboard", "author definition"),
    "simulated_debt": ("dashboard", "author definition"),
    "net_flow_government": ("dashboard", "author definition"),
    "ytd_variation_revenue": ("dashboard", "author definition"),
    "ytd_variation_operating_result": ("dashboard", "author definition"),
    "ytd_variation_ebitda": ("dashboard", "author definition"),
    "ytd_variation_net_result": ("dashboard", "author definition"),
    "ytd_variation_operating_cash_flow": ("dashboard", "author definition"),
    "debt_maturing_within_one_year": ("dashboard", "sum-count"),
    "debt_maturity_v2": ("dashboard", "sum-count"),
    "debt_maturity_v3": ("dashboard", "sum-count"),
    "debt_maturity_v4": ("dashboard", "sum-count"),
    "debt_maturity_v5_onward": ("dashboard", "sum-count"),
    "petroleum_revenue_public_sector": ("dashboard", "sum-count"),
    "public_sector_revenue": ("dashboard", "sum-count"),
    "duties_to_public_revenue_pct": ("code-derived", "author definition"),
    "crude_export_share": ("dashboard", "author definition"),
}
set_provenance(PROVENANCE)
