"""From the raw EDGAR facts to the unified long format, for the catalog concepts."""
from __future__ import annotations

from datetime import date

import pandas as pd

from pypemex.catalog.concepts import CONCEPTS, SOURCE_TAXONOMY
from pypemex.normalize.cutoff import iso_date
from pypemex.schema import ATTRIBUTION_PEMEX, COLUMNS, make_frame

VERSION_POLICIES = ("latest", "all")

# Duration limits in days, counting both the first and the last day.
_ANNUAL_DAYS = (350, 380)
_QUARTER_DAYS = (80, 100)
_CUMULATIVE_DAYS = (150, 290)  # six and nine months

_TAG_TO_CONCEPT = {c.source_label: c for c in CONCEPTS}
_GROUP_KEYS = ["concept", "period_type", "period", "date", "currency", "unit"]


def classify_period(start: str | None, end: str) -> tuple[str, str] | None:
    """Return ``(period_type, period)`` for a fact, or None if the duration is odd.

    No start date: a balance at the closing date (``instant``). Otherwise the
    duration decides: about one year is ``annual``, about three months is
    ``quarter``, six or nine months is ``cumulative``.
    """
    end_date = date.fromisoformat(end)
    quarter = f"{end_date.year}Q{(end_date.month - 1) // 3 + 1}"
    if not start:
        year_end = (end_date.month, end_date.day) == (12, 31)
        return "instant", str(end_date.year) if year_end else quarter
    days = (end_date - date.fromisoformat(start)).days + 1
    if _ANNUAL_DAYS[0] <= days <= _ANNUAL_DAYS[1]:
        return "annual", str(end_date.year)
    if _QUARTER_DAYS[0] <= days <= _QUARTER_DAYS[1]:
        return "quarter", quarter
    if _CUMULATIVE_DAYS[0] <= days <= _CUMULATIVE_DAYS[1]:
        return "cumulative", f"{end_date.year}-{round(days / 30.4)}M"
    return None


def _currency_and_unit(edgar_unit: str) -> tuple[str | None, str]:
    """A three-letter EDGAR unit is a currency, in whole units (not thousands)."""
    if len(edgar_unit) == 3 and edgar_unit.isalpha() and edgar_unit.isupper():
        return edgar_unit, "units"
    return None, edgar_unit


def accession_order(accession: str) -> int:
    """Order of an accession number (``0001193125-18-350003``): year, then sequence; 0 if it does not have that shape.

    Within one filing day a higher number is the filing sent later."""
    parts = str(accession).split("-")
    if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
        return int(parts[1]) * 10**10 + int(parts[2])
    return 0


def select_versions(frame: pd.DataFrame, version_policy: str = "latest") -> pd.DataFrame:
    """Apply ``version_policy`` to rows holding every presentation: ``"latest"`` keeps, per concept, period and currency,
    the presentation filed most recently (when two documents were filed that day, the one with the highest accession
    number, the last one sent; the form type does not matter); ``"all"`` keeps them all. The result is sorted and its
    index reset."""
    if version_policy not in VERSION_POLICIES:
        raise ValueError(f"version_policy must be one of {VERSION_POLICIES}, got {version_policy!r}")
    if version_policy == "latest" and not frame.empty:
        newest = frame.groupby(_GROUP_KEYS, dropna=False)["version"].transform("max")
        frame = frame[frame["version"] == newest]
        order = frame["document"].map(accession_order)
        last = order.groupby([frame[k] for k in _GROUP_KEYS], dropna=False).transform("max")
        frame = frame[order == last]
        frame = frame.drop_duplicates(subset=_GROUP_KEYS + ["document", "value"])
    frame = frame.sort_values(_GROUP_KEYS + ["version", "document"]).reset_index(drop=True)
    return frame[list(COLUMNS)]


def normalize_facts(raw: pd.DataFrame, version_policy: str = "latest", downloaded: str | None = None) -> pd.DataFrame:
    """Map raw EDGAR facts of the catalog concepts to the unified long format.

    ``version_policy``: ``"all"`` keeps every presentation of every fact;
    ``"latest"`` keeps, per concept, period and currency, the presentation
    filed most recently. Facts whose duration fits no period type are left
    out and counted in ``frame.attrs["unclassified_facts"]``. ``downloaded`` is the ISO date the companyfacts file was
    downloaded: the ``cutoff_date`` of every row (NaT without it).
    """
    if version_policy not in VERSION_POLICIES:
        raise ValueError(f"version_policy must be one of {VERSION_POLICIES}, got {version_policy!r}")
    rows = []
    cutoff = iso_date(downloaded)
    unclassified = 0
    mapped = raw[(raw["taxonomy"] == SOURCE_TAXONOMY) & raw["tag"].isin(_TAG_TO_CONCEPT)]
    for fact in mapped.itertuples(index=False):
        classified = classify_period(None if pd.isna(fact.start) else fact.start, fact.end)
        if classified is None:
            unclassified += 1
            continue
        period_type, period = classified
        concept = _TAG_TO_CONCEPT[fact.tag]
        currency, unit = _currency_and_unit(fact.unit)
        rows.append(
            {
                "date": fact.end,
                "period": period,
                "period_type": period_type,
                "concept": concept.canonical_name,
                "original_label": concept.source_label,
                "unit": unit,
                "currency": currency,
                "value": float(fact.val),
                "source": concept.source,
                "document": fact.accn,
                "page_or_table": f"{fact.form} FY{fact.fy} {fact.fp} {fact.taxonomy}:{fact.tag}",
                "version": fact.filed,
                "derived": False,
                "attribution": ATTRIBUTION_PEMEX,
                "cutoff_date": cutoff,
            }
        )
    frame = select_versions(make_frame(rows), version_policy)
    frame.attrs["unclassified_facts"] = unclassified
    return frame
