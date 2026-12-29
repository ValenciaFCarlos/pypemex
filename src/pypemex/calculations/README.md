# pypemex.calculations

Optional calculations over the data the core delivers. The rules:

- Optional. The core never imports this package (an architecture test checks it); `pypemex.calculate` does not exist.
- Every formula is a plain Python function over pandas Series, visible with `calc.formula(name).source`. No `eval`, `exec` or `pandas.eval` (a test scans the package).
- Every result row is `derived=True`, its concept starts with `calc_`, and it carries the columns `formula` (the definition), `formula_version`, `formula_origin` (`pypemex` or `user`), `inputs` (the core concepts, documents and parameters used, as JSON) and `pypemex_version`. A result is never written into a core table.
- A percent change over a base that is zero, within 0.01 million of zero, or on the other side of zero (the sign changes) is not a rate of change: the value is NaN and the new column `note` says `not meaningful: ...` (formulas `yoy_*` and `ytd_variation_*`, version 2; the rule and its reasons are in docs/known_differences.md section 6). A same-sign change over a small base keeps its value. `note` is empty for every other row.
- Every formula states its `origin` (`dashboard`, `code-derived` or `standard`) and its `methodology` (`standard ratio`, `author definition`, `published figure` or `sum-count`): fields of `calc.formula(name)` and columns of `calc.list_formulas()`. The `reference` field is empty unless the repository holds a verified citation.
- Changing a formula means a new version: `tests/fixtures/calculations_formula_hashes.json` pins the version and the source hash of each formula, and a test fails if the function changes and the version does not.
- Inputs come only from the core: annexes, SEC (whole pesos, converted to millions), BDI and SHCP. Money is millions of pesos. When the annex and the SEC both print a period, the annex is used. Two different values for one concept and period are an error, not a guess.
- A sum over years needs every year of the window (default 2019-2025, parameters `first_year` and `last_year`): otherwise no row, and the reason is in `result.attrs["skipped"]`. The year of months (SHCP) is the sum of twelve months; a year with fewer months is left out with a warning, never annualised. Preliminary 2026 is never mixed with 2019-2025.

## Interface

```python
from pypemex import calculations as calc

calc.calculate(frame, names=None, params=None)   # run formulas over a unified long frame
calc.formula("net_margin")                       # Formula: definition, reference, unit, assumptions,
                                                 #   limitations, control, version, source, function
calc.list_formulas()                             # one row per formula
calc.calculate_with(function, frame, replaces="net_margin", version="user-1")   # your own function
calc.validate_result(result)                     # unified format + the formula columns
```

`frame` is what the core returns: `pm.financials()`, `pm.pemex_bdi_table()`, `pm.shcp_table()`, or their concatenation.

## Example

```python
import pandas as pd
import pypemex as pm
from pypemex import calculations as calc

frame = pm.financials(sources=["pemex_annexes"])
result = calc.calculate(frame, ["gross_debt_to_ebitda", "net_margin", "current_ratio"])
print(result[["period", "concept", "value", "unit", "formula_version"]])
# 2025  calc_gross_debt_to_ebitda  5.39  x
# 2024  calc_net_margin     -46.7  percent
```

## Replacing a formula with your own

A formula is a function whose parameters are named after its inputs. Write yours with the same parameter names and hand it over; the result keeps the `calc_` concept but is marked `formula_origin="user"`, with your version and your function's text:

```python
def net_margin_fraction(net_result, revenue):
    """Net margin as a fraction, not a percent."""
    return net_result / revenue

mine = calc.calculate_with(net_margin_fraction, frame, replaces="net_margin", version="user-1", unit="fraction")
mine[["period", "value", "formula_origin", "formula_version"]]
```

For a new calculation, give `name=` and `inputs={"debt": calc.Input("debt", ("total_financial_debt",), "instant"), "revenue": "total_sales_and_services_income"}` instead of `replaces=`. The registered formula is not changed.

## Formulas

`calc.list_formulas()` lists 81 formulas with their definition, unit, the indicators of docs/replica_gap_analysis.md they serve and their reference. Each one states its assumptions, limitations and the published figure that a test reproduces. Definitions that come from inventory section 7 or 8 say so; the others come from the dashboard reading in the gap analysis and say that too.

Not implemented, on purpose: I31 (the four text bullets: presentation, no definition in the sources), the up / down / n-a labels of I30 (no threshold), and I44 (best and worst year: which one is "best" for debt or coverage is not defined). I37 and I45 are tables of formulas by year: `calc.KPI_TABLE_I37` and `calc.KPI_TABLE_I45`.
