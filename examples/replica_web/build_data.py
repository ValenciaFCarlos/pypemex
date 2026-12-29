"""Build data.json (and data.js) for page 1 of the replica web page, using only pypemex.

Run from the repository root, with the repository's virtual environment:

    .venv\\Scripts\\python.exe examples\\replica_web\\build_data.py

Every number comes from ``pypemex.financials`` (Pemex annexes) and ``pypemex.calculations``.
No SEC identity is needed: the page uses the annexes only. Nothing is read from any
other project. An indicator that cannot be produced is written with ``status:
"unavailable"`` and the reason; nothing is invented or approximated.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from importlib import metadata
from pathlib import Path

import pandas as pd

import pypemex as pm
from pypemex import calculations as calc

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FIRST_YEAR, LAST_YEAR = 2019, 2025          # the dashboard shows audited 2019-2025; 2026 is preliminary
YEARS = [str(y) for y in range(FIRST_YEAR, LAST_YEAR + 1)]
YEAR_RE = re.compile(r"^\d{4}$")
SOURCE_NAME = "Information provided by PEMEX (Pemex annexes to the quarterly report)"

# Page 1 of the dashboard: "01 Resumen Ejecutivo" (executive summary). Ids from docs/replica_gap_analysis.md.
# kind "core": a figure an annex prints; "calc": a pypemex.calculations formula.
# gap: the status of the row in the gap analysis (PASS / PENDING / SIN EVIDENCIA).
CORE = {
    "I01": dict(name="Revenue (Ingresos)", concept="total_sales_and_services_income", period_type="annual"),
    "I05": dict(name="EBITDA reported by Pemex", concept="ebitda", period_type="annual"),
    "I04": dict(name="Net result (Resultado neto)", concept="net_result", period_type="annual"),
    "I10": dict(name="Operating cash flow (Flujo de operación)", concept="operating_cash_flow", period_type="annual",
                note="Audited and unaudited 2025 annexes differ (docs/known_differences.md); the audited one is shown."),
    "I17": dict(name="Total financial debt (Deuda financiera total)", concept="total_financial_debt",
                period_type="instant",
                note="The 2025 closing balance is re-printed by the 2026 annexes with the audited value "
                     "(docs/known_differences.md); the document column says which annex is shown."),
    "I06": dict(name="Distribution costs (Gastos de distribución)", concept="distribution_costs",
                period_type="annual",
                note="The same year differs between annexes (docs/known_differences.md); the newest annex is shown."),
    "I07": dict(name="Administrative expenses (Gastos de administración)", concept="administrative_expenses",
                period_type="annual"),
}
CALC = {
    "I20": dict(name="EBITDA margin", formula="ebitda_margin", unit="percent"),
    "I25": dict(name="Debt / EBITDA", formula="gross_debt_to_ebitda", unit="x"),
    "I19": dict(name="Operating margin", formula="operating_margin", unit="percent"),
    "I23": dict(name="Current ratio", formula="current_ratio", unit="x"),
    "I22": dict(name="Cost of sales (Costo de ventas)", formula="revenue_minus_gross_profit", unit="millions"),
    "I32a": dict(name="Cost of sales, share of the three costs", formula="cost_share_cost_of_sales", unit="percent"),
    "I32b": dict(name="Distribution costs, share of the three costs", formula="cost_share_distribution",
                 unit="percent"),
    "I32c": dict(name="Administrative expenses, share of the three costs", formula="cost_share_administration",
                 unit="percent"),
    "I30a": dict(name="Revenue, year-on-year change", formula="yoy_revenue", unit="percent"),
    "I30b": dict(name="Operating result, year-on-year change", formula="yoy_operating_result", unit="percent"),
    "I30c": dict(name="Net result, year-on-year change", formula="yoy_net_result", unit="percent"),
    "I30d": dict(name="EBITDA, year-on-year change", formula="yoy_ebitda", unit="percent"),
    "I30e": dict(name="Debt, year-on-year change", formula="yoy_debt", unit="percent"),
    "I30f": dict(name="Operating cash flow, year-on-year change", formula="yoy_operating_cash_flow", unit="percent"),
}
PERIOD_CALC = {   # one value for the whole window 2019-2025, not one per year
    "I29a": dict(name="Cumulative net result 2019-2025", formula="cumulative_net_result", unit="millions"),
    "I29b": dict(name="Years with a net loss, 2019-2025", formula="loss_years", unit="years"),
}
WINDOW = f"{FIRST_YEAR}-{LAST_YEAR}"


def _unavailable(ind_id, name, unit, gap, reason, layer):
    return {"id": ind_id, "name": name, "unit": unit, "layer": layer, "gap_status": gap,
            "status": "unavailable", "reason": reason, "series": {}, "sources": {}}


def _core_indicator(frame: pd.DataFrame, ind_id: str, spec: dict) -> dict:
    rows = frame[(frame["concept"] == spec["concept"]) & (frame["period_type"] == spec["period_type"])
                 & (frame["currency"] == "MXN") & frame["period"].isin(YEARS)]
    series, sources, labels = {}, {}, {}
    for year in YEARS:
        one = rows[rows["period"] == year]
        if len(one) == 1:
            row = one.iloc[0]
            series[year] = float(row["value"])
            sources[year] = {"document": str(row["document"]), "location": str(row["page_or_table"])}
            labels[year] = str(row["original_label"])
        elif len(one) > 1:      # never pick one silently
            series[year] = None
            sources[year] = {"reason": f"{len(one)} rows for the same year"}
        else:
            series[year] = None
            sources[year] = {"reason": "pypemex returned no row for this year"}
    shown = [y for y, v in series.items() if v is not None]
    if not shown:
        return _unavailable(ind_id, spec["name"], "millions", "PASS", "pypemex returned no row for any year", "core")
    out = {"id": ind_id, "name": spec["name"], "unit": "millions", "layer": "core", "gap_status": "PASS",
           "status": "available", "concept": spec["concept"], "pemex_label": labels[shown[-1]],
           "series": series, "sources": sources}
    if "note" in spec:
        out["note"] = spec["note"]
    if len(shown) < len(YEARS):
        out["reason"] = "years without a value: " + ", ".join(y for y in YEARS if series[y] is None)
    return out


def _calc_indicator(result: pd.DataFrame, skipped: dict, ind_id: str, spec: dict, window: bool) -> dict:
    name, formula, unit = spec["name"], spec["formula"], spec["unit"]
    rows = result[result["concept"] == f"calc_{formula}"]
    keys = [WINDOW] if window else YEARS
    rows = rows[rows["period"].isin(keys)]
    if rows.empty:
        return _unavailable(ind_id, name, unit, "PASS", skipped.get(formula, "pypemex.calculations returned no row"),
                            "calc")
    series, sources = {}, {}
    for key in keys:
        one = rows[rows["period"] == key]
        if len(one) == 1:
            value = float(one.iloc[0]["value"])
            series[key] = None if value != value else value          # NaN = "not meaningful": shown as n/a with its note
            sources[key] = {"formula": str(one.iloc[0]["formula"]), "formula_version": str(one.iloc[0]["formula_version"]),
                            "inputs": json.loads(one.iloc[0]["inputs"])}
            if one.iloc[0]["note"]:
                sources[key]["reason"] = str(one.iloc[0]["note"])
        else:
            series[key] = None
            sources[key] = {"reason": skipped.get(formula, "no row for this period")}
    return {"id": ind_id, "name": name, "unit": unit, "layer": "calc", "gap_status": "PASS", "status": "available",
            "formula": formula, "series": series, "sources": sources}


def build(frame: pd.DataFrame) -> dict:
    """The whole data set of page 1 from a pypemex unified frame (annexes)."""
    names = sorted({c["formula"] for c in CALC.values()} | {c["formula"] for c in PERIOD_CALC.values()})
    result = calc.calculate(frame, names)
    skipped = dict(result.attrs.get("skipped", {}))
    indicators = {}
    for ind_id, spec in CORE.items():
        indicators[ind_id] = _core_indicator(frame, ind_id, spec)
    for ind_id, spec in CALC.items():
        indicators[ind_id] = _calc_indicator(result, skipped, ind_id, spec, window=False)
    for ind_id, spec in PERIOD_CALC.items():
        indicators[ind_id] = _calc_indicator(result, skipped, ind_id, spec, window=True)
    # I31: no formula in pypemex.calculations (docs/replica_gap_analysis.md section 5)
    indicators["I31"] = _unavailable(
        "I31", "Executive findings (4 bullets)", "text", "SIN EVIDENCIA",
        "No definition in the sources: the four text bullets are dashboard presentation, and "
        "pypemex.calculations has no formula for them (docs/replica_gap_analysis.md, section 5).", "calc")
    indicators["I30_labels"] = _unavailable(
        "I30_labels", "Up / down / n-a labels of the year-on-year change", "text", "SIN EVIDENCIA",
        "The sources define no threshold for the labels; only the percent change is shown "
        "(docs/replica_gap_analysis.md, section 5).", "calc")
    versions = sorted({str(d) for d in frame.loc[frame["period"].isin(YEARS), "document"].unique() if d})
    return {
        "page": {"number": 1, "title": "Executive summary (Resumen Ejecutivo)", "years": YEARS,
                 "unit_note": "Millions of Mexican pesos unless the unit says otherwise; audited 2019-2025. "
                              "Preliminary 2026 belongs to another page and is not shown here."},
        "notice": {"unofficial": "Unofficial replica. Not an official Pemex product; not endorsed by PEMEX.",
                   "attribution": "Information provided by PEMEX / Información proporcionada por PEMEX",
                   "source": SOURCE_NAME},
        "pypemex_version": metadata.version("pypemex"),
        "annex_documents": versions,
        "indicators": indicators,
        "layout": {
            "cards": ["I01", "I05", "I20", "I04", "I10", "I17", "I25"],
            "yoy": {"I01": "I30a", "I05": "I30d", "I04": "I30c", "I10": "I30f", "I17": "I30e"},
            "cost_structure": {"costs": ["I22", "I06", "I07"], "shares": ["I32a", "I32b", "I32c"]},
            "kpi_table": ["I19", "I20", "I23", "I25"],
            "cumulative": ["I29a", "I29b"],
            "findings": "I31",
        },
    }


def apply_controls(data: dict, controls: dict) -> list[dict]:
    """Compare each shown value with its published control figure; one row per control entry."""
    rows = []
    for entry in controls["entries"]:
        ind = data["indicators"].get(entry["indicator"])
        row = {"indicator": entry["indicator"], "name": ind["name"] if ind else entry["indicator"],
               "period": entry.get("period", ""), "unit": entry.get("unit", ""),
               "control": entry.get("control"), "control_source": entry.get("control_source", "")}
        if entry.get("control") is None:
            row.update(status="no control", shown=None, comparison="", reason=entry.get("reason", ""))
        elif ind is None or ind["status"] != "available" or ind["series"].get(entry["period"]) is None:
            row.update(status="not available", shown=None, comparison="",
                       reason=(ind or {}).get("reason", "indicator not in the data"))
        else:
            value = ind["series"][entry["period"]]
            scale = entry.get("scale", 1.0)
            decimals = entry.get("decimals")
            shown = round(value / scale, decimals) if decimals is not None else value / scale
            tol = entry.get("tolerance", 0.0)
            ok = abs(shown - entry["control"]) <= tol
            row.update(status="match" if ok else "mismatch", shown=shown,
                       comparison=entry.get("comparison", ""), reason="")
        rows.append(row)
    return rows


def write_outputs(data: dict, out_dir: Path) -> None:
    text = json.dumps(data, indent=1, ensure_ascii=False, allow_nan=False)
    (out_dir / "data.json").write_text(text + "\n", encoding="utf-8")
    # file:// pages cannot fetch() a json file in most browsers, so the same content is also a script
    (out_dir / "data.js").write_text("window.PEMEX_DATA = " + text + ";\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache-dir", default=None, help="pypemex cache (default: PYPEMEX_CACHE_DIR or ~/.cache/pypemex)")
    parser.add_argument("--out-dir", default=str(HERE))
    args = parser.parse_args(argv)
    frame = pm.financials(sources=["pemex_annexes"], cache_dir=args.cache_dir)
    data = build(frame)
    controls = json.loads((HERE / "control_figures.json").read_text(encoding="utf-8"))
    data["control"] = apply_controls(data, controls)
    write_outputs(data, Path(args.out_dir))
    counts = pd.Series([r["status"] for r in data["control"]]).value_counts().to_dict()
    ok = [i for i in data["indicators"].values() if i["status"] == "available"]
    print(f"data.json written: {len(ok)} indicators available, "
          f"{len(data['indicators']) - len(ok)} not available; control: {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
