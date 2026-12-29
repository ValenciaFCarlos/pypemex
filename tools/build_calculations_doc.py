"""Build ``docs/calculations.md`` from the code: one row per registered formula of ``pypemex.calculations``.

Nothing in the document is typed by hand. Name, what it measures, inputs, unit, visible formula and version are read from the
registry; the test column is read from the ``control`` text each formula declares, and it never copies a figure (the figures stay
in the tests).

Modes (run from the repository root; needs the library, no data)::

    python tools/build_calculations_doc.py render    # write docs/calculations.md and the README AUTO block (default)
    python tools/build_calculations_doc.py check     # exit 1 if the file differs from what render would write
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

DOC = ROOT / "docs" / "calculations.md"
REGENERATE = "python tools/build_calculations_doc.py render"
NO_TEST = "no test against a published figure"
README = ROOT / "README.md"
START, END = "<!-- AUTO:calculations-start -->", "<!-- AUTO:calculations-end -->"
HIGHLIGHTED = ("net_margin", "gross_debt_to_ebitda", "net_flow_government", "duties_to_public_revenue_pct", "crude_export_share")
LINK = "docs/calculations.md"

FIXED_TEXT = '''**The core extracts; it never calculates or adds.** Every figure in the core tables is what the source printed. Calculations live apart, in `pypemex.calculations`, and the core never imports that package: you get derived numbers only if you ask for them.

**What the included formulas are.** They are the analytical definitions of the author of the project: a choice of method, not official Pemex metrics. Pemex does not publish them as such, and another analyst could define them differently. Each formula is a readable Python function over pandas Series (one Series per input, indexed by period). The rows it produces are marked so they can never be mistaken for published data: the `concept` starts with `calc_`, `derived` is `True`, and the row records the formula, its version and its inputs (`formula`, `formula_version`, `formula_origin`, `inputs`). All the formulas, with what each measures, its inputs, unit, visible formula, version and the test it has, are listed further down this page, by topic (generated from the code).

**Use an included formula.** Pass the unified table and the name of a formula:

```python
import pypemex as pm
from pypemex import calculations as calc

df = pm.financials(sources=["pemex_annexes"])
result = calc.calculate(df, names=["net_margin"])
print(result[["period", "concept", "value", "unit", "derived", "formula_version"]].tail(3))
print(calc.formula("net_margin").definition)    # net_result / revenue x 100
```

The result has the columns of the unified table plus `formula`, `formula_version`, `formula_origin`, `inputs`, `pypemex_version` and `note`; here the rows are `calc_net_margin`, in percent, `derived=True`, `formula_version` `1`. A formula whose inputs are missing gives no rows, and the reason is in `result.attrs["skipped"]`.

**Write your own.** A formula is a plain Python function that takes one Series per input and returns a Series indexed by period. Give each input the name of a concept of the table and run it with `calculate_with` over the same table. There is no `eval` and no `exec`: your function is the code that runs.

```python
import pypemex as pm
from pypemex import calculations as calc

df = pm.financials(sources=["pemex_annexes"])

def ebitda_to_sales_x100(ebitda, revenue):
    """ebitda / revenue x 100, my own wording"""
    return ebitda / revenue * 100

mine = calc.calculate_with(
    ebitda_to_sales_x100, df,
    inputs={"ebitda": "ebitda", "revenue": "total_sales_and_services_income"},
    name="my_ebitda_to_sales", unit="percent", version="user-1")
print(mine[["period", "concept", "value", "unit", "derived", "formula_origin", "formula_version"]].tail(3))
```

Its rows are `calc_my_ebitda_to_sales`, `derived=True` and `formula_origin="user"` (the included formulas say `pypemex`), with the version you gave (`user-1`); change the version whenever you change the function. To replace an included formula under its own name, pass `replaces="net_margin"` instead of `inputs` and `name`: its inputs and its `calc_` concept are reused and your rows still say `formula_origin="user"`.

**Changing an included formula is a new version of it.** A formula's version is part of its rows, and `tests/fixtures/calculations_formula_hashes.json` pins the hash of each function, so editing one without raising its `version` makes the tests fail. The versions of all formulas are in the table below.
'''


def cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def test_text(control: str) -> str:
    """The test column. Only a formula whose ``control`` cites the published Cuenta Pública counts as tested against a published
    figure. A control that cites the project's own inventory of reference figures (not in the repository) is said to be that,
    and every other control (identities, arithmetic, extremes of its own series) is said to be no test against a published figure.
    """
    if not control:
        return NO_TEST
    if "Cuenta Publica" in control:
        return "tested against the published figures of the Cuenta Pública (SHCP)"
    if "inventory section 8" in control:
        return f"{NO_TEST}; checked against a reference figure of the project's inventory"
    if "identity" in control.lower():
        kind = "identity test on its own inputs"
    elif "adds to 100" in control or "add to 100" in control or "equals the sum" in control:
        kind = "internal consistency test"
    elif "base year is 100" in control:
        kind = "index base 100 by construction"
    elif "extreme" in control:
        kind = "reproduces the extreme of its own series"
    elif "published" in control or "arithmetic" in control.lower():
        kind = "arithmetic test on published input cells"
    elif "network test" in control:
        kind = "network test of its own result"
    else:
        kind = "test of its own result"
    return f"{NO_TEST}; {kind}"


def inputs_text(formula) -> str:
    parts = []
    for item in formula.inputs:
        concepts = [c for c in item.concepts if isinstance(c, str)]
        shown = " / ".join(f"`{c}`" for c in concepts) if concepts and len(concepts) == len(item.concepts) else "by year"
        parts.append(f"`{item.name}` ({shown})")
    return ", ".join(parts)


GROUPS = {
    "Sales and results": [
        "gross_margin", "operating_margin", "ebitda_margin", "net_margin", "revenue_minus_gross_profit", "cost_share_cost_of_sales",
        "cost_share_distribution", "cost_share_administration", "index_revenue", "index_cost_of_sales", "index_ebitda",
        "waterfall_other_operating", "waterfall_duties_and_other", "ebitda_waterfall_residual", "yoy_revenue",
        "yoy_operating_result", "yoy_net_result", "yoy_ebitda", "cumulative_net_result", "loss_years", "cagr_revenue",
        "cagr_ebitda", "ytd_variation_revenue", "ytd_variation_operating_result", "ytd_variation_ebitda",
        "ytd_variation_net_result", "roa", "roe"],
    "Debt and liquidity": [
        "current_ratio", "working_capital", "gross_debt_to_ebitda", "ebitda_to_finance_cost", "finance_cost_to_avg_debt", "yoy_debt",
        "cagr_debt", "net_principal_repaid", "net_principal_repaid_mean", "net_principal_repaid_mean_without_gf",
        "conversion_efficiency", "debt_to_mean_net_repayment_with_gf", "debt_to_mean_net_repayment_without_gf", "simulated_debt",
        "current_ratio_max", "current_ratio_min", "gross_debt_to_ebitda_max", "gross_debt_to_ebitda_min", "ebitda_to_finance_cost_max",
        "ebitda_to_finance_cost_min", "debt_maturing_within_one_year", "debt_maturity_v2", "debt_maturity_v3",
        "debt_maturity_v4", "debt_maturity_v5_onward", "net_debt", "net_debt_to_ebitda", "cfo_to_debt", "debt_to_assets",
        "financial_leverage", "cash_ratio"],
    "Cash flow and investment": [
        "ebitda_cash_conversion", "yoy_operating_cash_flow", "yoy_investing_cash_flow", "ytd_variation_operating_cash_flow",
        "investing_cf_cumulative", "investing_cf_of_year", "investing_cf_reinvestment", "investing_cf_pct_revenue", "operating_plus_investing_cf",
        "operating_plus_investing_cf_cumulative"],
    "Federal Government and public finance": [
        "contributions_cumulative", "contributions_mean", "contributions_to_principal_pct", "net_flow_government",
        "petroleum_revenue_public_sector", "public_sector_revenue", "duties_to_public_revenue_pct"],
    "Production and exports": ["crude_export_share", "reserves_to_production", "implied_reserve_change_ratio"],
    "Other": ["equity_max", "equity_min"],
}


METHODOLOGY_TEXT = {
    "standard ratio": "Common definitions of financial analysis (a margin, a ratio of two balances, a compound growth rate), applied to "
                      "the figures Pemex publishes. They carry no attribution to any body.",
    "author definition": "Definitions specific to this project or to Pemex's analysis: the rule is the author's own choice, and another "
                         "analyst could define it differently.",
    "published figure": "A figure Pemex or an official source publishes, taken as printed.",
    "sum-count": "A simple sum or count of published figures (years added, cells added, years counted).",
}
TOPIC_OF = {name: topic for topic, group in GROUPS.items() for name in group}

# (names, what the name may suggest, what the formula is). Every statement restates the definition and limits written in the code.
NAME_WARNINGS = (
    ("net_debt", "the same as net_principal_repaid", "A balance: financial debt minus cash at the close of the year."),
    ("net_principal_repaid, net_principal_repaid_mean, net_principal_repaid_mean_without_gf",
     "a fall in the balance of the debt",
     "A cash flow: principal paid minus loans obtained. It is not the change in the balance of the debt, and not `net_debt`."),
    ("gross_debt_to_ebitda", "net debt over EBITDA", "Gross financial debt over EBITDA. The net version is `net_debt_to_ebitda`."),
    ("ebitda_to_finance_cost", "EBITDA over the interest paid",
     "EBITDA over the absolute value of `finance_cost` (the line 'Costo financiero' of the income statement). It is not the interest "
     "expense table and it is not EBIT coverage."),
    ("operating_plus_investing_cf, operating_plus_investing_cf_cumulative", "free cash flow",
     "Operating cash flow plus the investing cash flow. The investing cash flow is not CAPEX, so this is not free cash flow."),
    ("investing_cf_cumulative, investing_cf_of_year, investing_cf_reinvestment, investing_cf_pct_revenue", "capital expenditure",
     "Built on the investing cash flow (with its sign changed, or in absolute value); it is not CAPEX."),
    ("revenue_minus_gross_profit", "the annex line `direct_cost_of_sales`", "Revenue minus gross profit, which includes impairment."),
    ("finance_cost_to_avg_debt", "a published interest rate", "`finance_cost` over the average debt of two closings; no rate is published for it."),
    ("debt_to_mean_net_repayment_with_gf, debt_to_mean_net_repayment_without_gf", "a forecast", "Debt over the mean net principal repaid of the window; not a projection."),
    ("reserves_to_production", "a life of the reserves in force today",
     "Proved reserves at 1 January over the production of the year that just ended."),
    ("implied_reserve_change_ratio", "the reserve replacement ratio",
     "Implied additions assume all reserve change comes from additions; revisions, price effects and sales of fields are mixed in; it is "
     "not the standard reserve replacement ratio."),
)


def grouped(names: list[str]) -> list[tuple[str, list[str]]]:
    """The registered names split by methodology (the topic stays a column). Every formula must be in exactly one topic group, so a
    new formula cannot go unlisted; inside a methodology the order is the one of the topic groups."""
    from pypemex import calculations as calc

    listed = [n for group in GROUPS.values() for n in group]
    if sorted(listed) != sorted(names) or len(listed) != len(set(listed)):
        raise SystemExit("GROUPS in tools/build_calculations_doc.py does not match the registered formulas: "
                         f"missing {sorted(set(names) - set(listed))}, unknown or repeated {sorted(set(listed) - set(names))}")
    from pypemex.calculations.engine import METHODOLOGIES
    return [(m, [n for n in listed if calc.formula(n).methodology == m]) for m in METHODOLOGIES]


def tested_yes_no(control: str) -> str:
    return "yes" if test_text(control).startswith("tested against") else "no"


def readme_block() -> str:
    """The AUTO block of the README: five highlighted formulas with their visible formula, read from the code."""
    from pypemex import calculations as calc

    out = [START, "",
           "| Formula | What it measures | Formula text | Tested against a published figure |", "|---|---|---|---|"]
    for name in HIGHLIGHTED:
        f = calc.formula(name)
        out.append(f"| `{f.name}` | {cell(f.title)} | `{cell(f.definition)}` | {tested_yes_no(f.control)} |")
    total = len(calc.list_formulas())
    out += ["", f"All {total} formulas, by topic, with their inputs, units and versions, and how to write your own: "
            f"**[docs/calculations.md]({LINK})**.", "", END]
    return "\n".join(out)


def render() -> str:
    import pypemex
    from pypemex import calculations as calc

    version = pypemex.__version__
    names = list(calc.list_formulas()["name"])
    out = ["# Calculations", "",
           f"<!-- Generated by tools/build_calculations_doc.py from the code. Do not edit by hand; regenerate with: {REGENERATE} -->", "",
           FIXED_TEXT, "",
           "## Who defines the formulas", "",
           f"The {len(names)} formulas of `pypemex.calculations`, read from the code (pypemex {version}), are the analytical "
           "definitions of the author of the project: a choice of method, **not official Pemex metrics**. Neither Pemex nor any "
           "official source publishes them as such. Nobody has to accept them: anyone can replace an included formula with their own "
           "Python function (`replaces=`) or add a new one (`calculate_with`), as shown above, and the rows say who defined it "
           "(`formula_origin`).", "",
           "## The formulas, by methodology", "",
           "Each formula states the type of method it uses, one of four (`methodology`), and where its definition comes from "
           "(`origin`: `dashboard`, `code-derived` or `standard`). Both are fields of `calc.formula(name)` and columns of "
           "`calc.list_formulas()`. A formula carries a reference only when the repository holds one; none cites an external "
           "source.", "",
           "- **Formula**: written in plain words; the code is the function of the same name in `pypemex.calculations`.",
           "- **Inputs**: the name the function takes, with the concepts of the core table it reads (the first one found for each "
           "period is used).",
           "- **Version**: changing a formula is a new version of it; the tests pin the version and the hash of every function.",
           f"- **Test**: \"{NO_TEST}\" means that no figure published by an official source is compared with the result. Some "
           "formulas are checked against a reference figure of the project's own inventory (kept outside the repository, so it is "
           "not an official publication) or against their own inputs; the column says which. No figure is copied here."]
    for title, group in grouped(names):
        out += ["", f"### {title[0].upper() + title[1:]} ({len(group)})", "", METHODOLOGY_TEXT[title], ""]
        if not group:
            out.append("No formula of this type yet.")
            continue
        out += ["| Name | What it measures | Formula | Inputs | Unit | Version | Origin | Topic | Test against a published figure |",
                "|---|---|---|---|---|---|---|---|---|"]
        for name in group:
            f = calc.formula(name)
            out.append(f"| `{f.name}` | {cell(f.title)} | {cell(f.definition)} | {cell(inputs_text(f))} | {cell(f.unit)} | "
                       f"{cell(f.version)} | {cell(f.origin)} | {cell(TOPIC_OF[name])} | {cell(test_text(f.control))} |")
    out += ["", "## Names that are easy to confuse", "",
            "The names below are the ones to read twice; the table says what each one is and what it is not.", "",
            "| Name | The name may suggest | What it is |", "|---|---|---|"]
    for name, suggests, is_ in NAME_WARNINGS:
        for part in name.split(", "):
            calc.formula(part)        # a name that does not exist stops the build
        out.append(f"| {', '.join(f'`{n}`' for n in name.split(', '))} | {cell(suggests)} | {cell(is_)} |")
    out += ["", "## Assumptions and limits of the formulas added in version 0.1.0 (origin `standard`)", "",
            "Each formula states what it assumes and where it stops being informative. Equity of zero or below gives NaN and the note "
            "`negative or zero equity: ratio not interpretable` (`roe`, `financial_leverage`). Interest, where a formula needs it, is the "
            "annex line `finance_cost`; none of these formulas uses it.", "",
            "| Name | Assumptions | Limitations |", "|---|---|---|"]
    for name in names:
        f = calc.formula(name)
        if f.origin == "standard":
            out.append(f"| `{f.name}` | {cell(f.assumptions)} | {cell(f.limitations)} |")
    out += ["", "## Auxiliary function: `common_size`", "",
            "`calc.common_size(frame, concept, base=\"revenue\", period_type=\"annual\")` gives any line of the tables as a percent of "
            "revenue or of total assets, year by year. It is not a registered formula (a formula has its inputs fixed by name and this one "
            "takes the concept you choose), so it is not in `list_formulas()`. A closing balance over revenue, or an annual flow over total "
            "assets, mixes a stock with a flow: the rows are returned with the note `balance over annual flow` or `annual flow over "
            "balance`."]
    return "\n".join(out) + "\n"


def render_readme(readme: str) -> str:
    if START not in readme or END not in readme:
        raise SystemExit(f"README.md has no {START} ... {END} markers")
    head, rest = readme.split(START, 1)
    _, tail = rest.split(END, 1)
    return head + readme_block() + tail


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("mode", nargs="?", default="render", choices=("render", "check"))
    args = parser.parse_args(argv)
    text = render()
    readme = README.read_text(encoding="utf-8")
    new_readme = render_readme(readme)
    if args.mode == "check":
        if not DOC.exists() or DOC.read_text(encoding="utf-8") != text or new_readme != readme:
            print(f"docs/calculations.md or the AUTO block of README.md is out of date. Regenerate with: {REGENERATE}")
            return 1
        print("docs/calculations.md and the README formula table are up to date")
        return 0
    DOC.write_text(text, encoding="utf-8", newline="\n")
    README.write_text(new_readme, encoding="utf-8", newline="\n")
    rows = len(re.findall(r"^\| `", text.split("## Names that are easy to confuse")[0], flags=re.M))
    print(f"wrote docs/calculations.md ({rows} formulas) and the README formula table")
    return 0


if __name__ == "__main__":
    sys.exit(main())
