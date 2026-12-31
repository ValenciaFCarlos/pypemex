"""The calculation engine: formulas, inputs, results.

A formula is a plain Python function over pandas Series (one Series per input, indexed by period).
Nothing here evaluates text: no eval, no exec, no pandas.eval.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import re
import warnings
from collections.abc import Callable
from dataclasses import dataclass, field, replace

import pandas as pd

import pypemex
from pypemex.schema import COLUMNS, DERIVED_PREFIX, SchemaError, make_frame, validate_frame

SOURCE = "pypemex.calculations"
EXTRA_COLUMNS = ("formula", "formula_version", "formula_origin", "inputs", "pypemex_version", "note")
RESULT_COLUMNS = COLUMNS + EXTRA_COLUMNS

# Money in the core is millions of pesos (annexes) or whole pesos (SEC); everything here is millions.
_TO_MILLIONS = {"millions": 1.0, "units": 1e-6, "thousands": 1e-3}
_UNIT_PREFERENCE = ("millions", "thousands", "units")  # the annex is read before a converted SEC figure


@dataclass(frozen=True)
class Input:
    """One input of a formula.

    ``concepts``: core concept names tried in order for each period (a string, or a function of the period
    that returns one). ``period_type``: ``annual``, ``instant``, ``cumulative`` or ``month_sum`` (the twelve
    months of a calendar year added; a year with fewer than twelve months is left out with a warning).
    ``money``: values are converted to millions of pesos; ``False`` leaves the unit as the source prints it.
    ``absolute``: take the absolute value (an expense that some sources print negative).
    """

    name: str
    concepts: tuple
    period_type: str = "annual"
    currency: str = "MXN"
    money: bool = True
    absolute: bool = False


@dataclass(frozen=True)
class Formula:
    name: str
    version: str
    title: str
    definition: str
    reference: str
    unit: str
    function: Callable
    inputs: tuple
    assumptions: str = ""
    limitations: str = ""
    control: str = ""
    indicators: tuple = ()
    currency: str = ""
    author: str = "pypemex"   # who wrote the function: "pypemex" for the included ones, "user" for calculate_with; column ``formula_origin``
    origin: str = ""          # where the definition comes from (ORIGINS); empty for a formula of the user
    methodology: str = ""     # what kind of method it is (METHODOLOGIES); empty for a formula of the user
    helpers: tuple = ()  # functions (or (name, value) constants) the formula calls; part of its source hash

    @property
    def source(self) -> str:
        return function_source(self.function)

    @property
    def concept(self) -> str:
        return DERIVED_PREFIX + self.name

    @property
    def source_hash(self) -> str:
        """SHA256 of the function's source plus the source of its ``helpers`` (a helper changes the result too)."""
        parts = [self.source] + [function_source(h) if callable(h) else f"{h[0]} = {h[1]!r}" for h in self.helpers]
        return hashlib.sha256("\n".join(parts).replace("\r\n", "\n").encode("utf-8")).hexdigest()


_REGISTRY: dict[str, Formula] = {}

# ``origin``: "dashboard" (the definition was read from the dashboard the project replicates), "code-derived" (written in the
# code of that replica) or "standard" (a common definition of financial analysis). ``methodology`` says what kind of method it is.
ORIGINS = ("dashboard", "code-derived", "standard")
METHODOLOGIES = ("standard ratio", "author definition", "published figure", "sum-count")


def function_source(function: Callable) -> str:
    try:
        return inspect.getsource(function)
    except (OSError, TypeError):
        return f"<source unavailable: {getattr(function, '__qualname__', repr(function))}>"


def register(**meta):
    """Decorator: register a formula under ``name``. Changing the function means a new ``version``."""
    def wrap(function):
        formula = Formula(function=function, inputs=tuple(meta.pop("inputs")), **meta)
        if formula.origin and formula.origin not in ORIGINS or formula.methodology and formula.methodology not in METHODOLOGIES:
            raise ValueError(f"formula '{formula.name}': origin {formula.origin!r} or methodology {formula.methodology!r} is not one of "
                             f"{ORIGINS} / {METHODOLOGIES}")
        if formula.name in _REGISTRY:
            raise ValueError(f"formula '{formula.name}' is registered twice")
        names = [i.name for i in formula.inputs]
        accepted = list(inspect.signature(function).parameters)
        if not set(names) <= set(accepted):
            raise ValueError(f"formula '{formula.name}': inputs {names} are not parameters of the function")
        _REGISTRY[formula.name] = formula
        return function
    return wrap


def set_provenance(table: dict[str, tuple[str, str]]) -> None:
    """Give registered formulas their ``origin`` and ``methodology`` (``{name: (origin, methodology)}``) without touching their code:
    the source hash of a function includes its decorator, so a label written there would change the hash and the version."""
    for name, (origin, methodology) in table.items():
        if origin not in ORIGINS or methodology not in METHODOLOGIES:
            raise ValueError(f"formula '{name}': origin {origin!r} / methodology {methodology!r} not allowed")
        _REGISTRY[name] = replace(formula(name), origin=origin, methodology=methodology)


LIST_COLUMNS = ["name", "version", "unit", "indicators", "definition", "reference", "origin", "methodology"]


def list_formulas() -> pd.DataFrame:
    """One row per formula: name, version, unit, indicators, definition, reference, origin and methodology."""
    rows = [{"name": f.name, "version": f.version, "unit": f.unit, "indicators": ", ".join(f.indicators),
             "definition": f.definition, "reference": f.reference, "origin": f.origin, "methodology": f.methodology}
            for f in _REGISTRY.values()]
    return pd.DataFrame(rows, columns=LIST_COLUMNS)


def formula(name: str) -> Formula:
    """The registered formula called ``name`` (its definition, version, source and function are visible)."""
    try:
        return _REGISTRY[name]
    except KeyError:
        raise KeyError(f"unknown formula '{name}'; see list_formulas()") from None


# ---- assembling the inputs from a unified long frame ------------------------------------------------------

@dataclass
class _Series:
    values: pd.Series
    dates: dict = field(default_factory=dict)
    concepts: set = field(default_factory=set)
    documents: set = field(default_factory=set)
    attributions: list = field(default_factory=list)
    cutoffs: list = field(default_factory=list)


def _concept_for(spec, period: str) -> str | None:
    if not callable(spec):
        return spec
    return spec(period) if re.fullmatch(r"\d{4}", period) else None  # a year-dependent name needs a year


def _select(frame: pd.DataFrame, item: Input) -> pd.DataFrame:
    rows = frame[(frame["period_type"] == ("month" if item.period_type == "month_sum" else item.period_type))
                 & (frame["currency"] == item.currency) & (~frame["derived"])]
    return rows


def _cutoffs_of(rows: pd.DataFrame) -> list:
    """The ``cutoff_date`` of the input rows (a frame built before the column existed has none)."""
    return list(rows["cutoff_date"].dropna()) if "cutoff_date" in rows.columns else []


def _assemble(frame: pd.DataFrame, item: Input) -> _Series:
    rows = _select(frame, item)
    if item.period_type == "month_sum":
        return _assemble_month_sum(rows, item)
    out, dates, used, docs, attrs, cutoffs = {}, {}, set(), set(), [], []
    by_concept = {c: g for c, g in rows.groupby("concept")}
    periods = sorted(set(rows["period"]))
    for period in periods:
        for spec in item.concepts:
            concept = _concept_for(spec, period)
            group = by_concept.get(concept)
            if group is None:
                continue
            found = group[group["period"] == period]
            if item.money:
                found = found[found["unit"].isin(_TO_MILLIONS)]
            if found.empty:
                continue
            if item.money:
                best = min(_UNIT_PREFERENCE.index(u) for u in set(found["unit"]))
                found = found[found["unit"] == _UNIT_PREFERENCE[best]]
            values = found["value"] * (_TO_MILLIONS[found["unit"].iloc[0]] if item.money else 1.0)
            if values.round(9).nunique() > 1:
                raise ValueError(
                    f"input '{item.name}': {len(found)} different values for {concept} in {period}; "
                    "pass a frame with one presentation per period (financials(version_policy='latest'))")
            value = float(values.iloc[0])
            out[period] = abs(value) if item.absolute else value
            dates[period] = found["date"].iloc[0]
            used.add(concept)
            docs.update(d for d in found["document"] if d)
            attrs.extend(a for a in found["attribution"] if a)
            cutoffs.extend(_cutoffs_of(found))
            break
    return _Series(pd.Series(out, dtype="float64"), dates, used, docs, attrs, cutoffs)


def _assemble_month_sum(rows: pd.DataFrame, item: Input) -> _Series:
    concept_rows = rows[rows["concept"].isin(item.concepts)]
    if item.money:
        concept_rows = concept_rows[concept_rows["unit"].str.lower().str.contains("miles de pesos")]
    out, dates, partial = {}, {}, []
    for year, group in concept_rows.groupby(concept_rows["period"].str[:4]):
        months = group["period"].tolist()
        if len(months) != len(set(months)):
            raise ValueError(f"input '{item.name}': a month appears twice in {year}")
        if len(months) != 12:
            partial.append(year)
            continue
        out[year] = float(group["value"].sum())
        dates[year] = pd.Timestamp(year=int(year), month=12, day=31)
    if partial:
        warnings.warn(f"input '{item.name}': {', '.join(partial)} has fewer than twelve months and is left out "
                      "(a partial year is never annualised)", UserWarning, stacklevel=4)
    docs = set(concept_rows["document"]) - {""}
    attrs = [a for a in concept_rows["attribution"] if a]
    return _Series(pd.Series(out, dtype="float64"), dates, set(concept_rows["concept"]), docs, attrs,
                   _cutoffs_of(concept_rows))


def _date_of(period: str, known: dict) -> pd.Timestamp:
    if period in known:
        return known[period]
    last = re.findall(r"\d{4}", period)
    return pd.Timestamp(year=int(last[-1]), month=12, day=31)


# ---- running formulas -------------------------------------------------------------------------------------

def _call(function: Callable, series: dict, params: dict):
    accepted = inspect.signature(function).parameters
    extra = {k: v for k, v in (params or {}).items() if k in accepted}
    return function(**series, **extra)


def _rows(formula_: Formula, frame: pd.DataFrame, params: dict | None) -> tuple[pd.DataFrame, str]:
    assembled = {i.name: _assemble(frame, i) for i in formula_.inputs}
    empty = [n for n, s in assembled.items() if s.values.empty]
    if empty:
        return make_frame(), f"no values for input(s) {', '.join(empty)}"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        result = _call(formula_.function, {n: s.values for n, s in assembled.items()}, params)
    notes = pd.Series(dtype="object")
    if isinstance(result, pd.DataFrame):          # value + note: a NaN with a note is kept (see "not meaningful")
        if "value" not in result.columns:
            raise TypeError(f"formula '{formula_.name}' returned a DataFrame without a 'value' column")
        notes = result["note"] if "note" in result.columns else notes
        result = result["value"]
    if not isinstance(result, pd.Series):
        raise TypeError(f"formula '{formula_.name}' must return a pandas Series indexed by period")
    result = pd.to_numeric(result, errors="raise").replace([float("inf"), float("-inf")], float("nan"))
    notes = notes.reindex(result.index).fillna("").astype(str)
    result = result[result.notna() | (notes != "")]          # no value and no explanation: the period has no row
    if result.empty:
        return make_frame(), "no period has every input"
    dates = {}
    for s in assembled.values():
        for k, v in s.dates.items():
            dates.setdefault(k, v)
    used = {n: sorted(s.concepts) for n, s in assembled.items()}
    documents = sorted({d for s in assembled.values() for d in s.documents})
    attributions = " | ".join(dict.fromkeys(a for s in assembled.values() for a in s.attributions))
    cutoffs = [c for s in assembled.values() for c in s.cutoffs]
    cutoff = max(cutoffs) if cutoffs else pd.NaT      # a derived row is as recent as the newest input it used
    inputs_text = json.dumps({"concepts": used, "documents": documents,
                              "params": {k: v for k, v in (params or {}).items()
                                         if k in inspect.signature(formula_.function).parameters}},
                             ensure_ascii=False, sort_keys=True)
    rows = []
    for period, value in result.items():
        rows.append({
            "date": _date_of(str(period), dates), "period": str(period),
            "period_type": "annual", "concept": formula_.concept, "original_label": formula_.title,
            "unit": formula_.unit, "currency": formula_.currency, "value": float(value),
            "source": SOURCE, "document": "", "page_or_table": f"{formula_.name} v{formula_.version}",
            "version": formula_.version, "derived": True, "attribution": attributions, "cutoff_date": cutoff,
            "formula": formula_.definition, "formula_version": formula_.version,
            "formula_origin": formula_.author, "inputs": inputs_text, "pypemex_version": pypemex.__version__,
            "note": notes.get(period, ""),
        })
    return _frame(rows), ""


def _frame(rows: list[dict]) -> pd.DataFrame:
    base = make_frame([{k: r[k] for k in COLUMNS} for r in rows])
    for column in EXTRA_COLUMNS:
        base[column] = pd.array([r[column] for r in rows], dtype="string")
    return base


def calculate(frame: pd.DataFrame, names: list[str] | None = None, params: dict | None = None) -> pd.DataFrame:
    """Run registered formulas over a unified long frame (``financials()``, ``pemex_bdi_table()``,
    ``shcp_table()`` or their concatenation). ``names`` limits the formulas (default: all).

    Returns the unified format plus ``formula``, ``formula_version``, ``formula_origin``, ``inputs``,
    ``pypemex_version`` and ``note`` (empty, or why a value is NaN: "not meaningful ..."); every row is ``derived=True`` with a ``calc_`` concept. A formula whose inputs are
    missing gives no rows; the reason is in ``result.attrs["skipped"]``. ``params`` are named arguments for
    the formulas that accept them (for example ``first_year``).
    """
    chosen = list(_REGISTRY) if names is None else list(names)
    parts, skipped = [], {}
    for name in chosen:
        rows, reason = _rows(formula(name), frame, params)
        if reason:
            skipped[name] = reason
        else:
            parts.append(rows)
    return _combine(parts, skipped)


def _combine(parts: list[pd.DataFrame], skipped: dict) -> pd.DataFrame:
    if parts:
        result = pd.concat(parts, ignore_index=True)
    else:
        result = _frame([])
    result.attrs["skipped"] = skipped
    return result


def calculate_with(
    function: Callable,
    frame: pd.DataFrame,
    inputs: dict | None = None,
    replaces: str | None = None,
    name: str | None = None,
    version: str = "user-1",
    unit: str | None = None,
    currency: str | None = None,
    definition: str = "",
    params: dict | None = None,
) -> pd.DataFrame:
    """Run the user's own function. The result is marked ``formula_origin="user"``.

    ``function`` takes one pandas Series per input (indexed by period) and returns a Series. Either name the
    formula it ``replaces`` (its inputs and its ``calc_`` concept are reused; the function's parameters must
    carry the input names of that formula) or give ``inputs``: a dict of parameter name to a concept name, a
    tuple of concept names, or an ``Input``. ``version`` is required to change whenever the function does.
    """
    if replaces is not None:
        base = formula(replaces)
        items = base.inputs
        name = name or base.name
        unit = base.unit if unit is None else unit
        currency = base.currency if currency is None else currency
        title = f"{base.title} (user formula)"
    else:
        if not inputs or not name:
            raise ValueError("give `replaces=<formula name>`, or both `inputs` and `name`")
        items = tuple(_as_input(k, v) for k, v in inputs.items())
        unit, currency, title = unit or "", currency or "", f"{name} (user formula)"
    accepted = set(inspect.signature(function).parameters)
    missing = [i.name for i in items if i.name not in accepted]
    if missing:
        raise ValueError(f"the function has no parameter for input(s) {missing}")
    own = Formula(name=name, version=version, title=title,
                  definition=definition or (function.__doc__ or function_source(function)).strip(),
                  reference="user function", unit=unit, function=function, inputs=tuple(items),
                  currency=currency, author="user")
    rows, reason = _rows(own, frame, params)
    return _combine([] if reason else [rows], {name: reason} if reason else {})


def _as_input(name: str, spec) -> Input:
    if isinstance(spec, Input):
        return spec if spec.name == name else Input(name, spec.concepts, spec.period_type, spec.currency,
                                                    spec.money, spec.absolute)
    concepts = (spec,) if isinstance(spec, str) else tuple(spec)
    return Input(name, concepts)


def validate_result(result: pd.DataFrame) -> None:
    """Raise SchemaError unless ``result`` is a calculation result: the unified format plus the formula columns."""
    missing = [c for c in EXTRA_COLUMNS if c not in result.columns]
    if missing:
        raise SchemaError(f"missing formula columns {missing}")
    validate_frame(result[list(COLUMNS)])
    if not result["derived"].all():
        raise SchemaError("every calculation row must be derived=True")
    if (result["formula_origin"].isna() | result["formula_version"].isna()).any():
        raise SchemaError("every calculation row needs a formula origin and version")


def previous_year(series: pd.Series) -> pd.Series:
    """The value one year earlier, aligned to the current period (same suffix: '2025-9M' looks at '2024-9M')."""
    shifted = series.copy()
    shifted.index = [f"{int(str(p)[:4]) + 1}{str(p)[4:]}" for p in series.index]
    return shifted
