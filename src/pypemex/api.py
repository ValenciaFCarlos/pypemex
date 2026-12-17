"""High-level public functions."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from pypemex.extract.edgar import extract_facts
from pypemex.identity import OTHER_SOURCES_MESSAGE, sec_identity
from pypemex.normalize.edgar import normalize_facts
from pypemex.schema import make_frame
from pypemex.sources.edgar import fetch_companyfacts, load_companyfacts
from pypemex.sources.registry import AVAILABLE_KEYS, KNOWN_KEYS, list_sources
from pypemex.validate.coverage import edgar_coverage


def sources() -> pd.DataFrame:
    """List the sources with their status and whether they need setup."""
    return list_sources()


def _check_sources(requested: list[str] | None) -> list[str]:
    chosen = list(AVAILABLE_KEYS) if requested is None else list(requested)
    unknown = [key for key in chosen if key not in KNOWN_KEYS]
    if unknown:
        raise ValueError(f"unknown source(s) {unknown}; see pypemex.sources() for the list")
    not_ready = [key for key in chosen if key not in AVAILABLE_KEYS]
    if not_ready:
        raise ValueError(f"source(s) {not_ready} are coming soon and cannot be used yet")
    return chosen


def edgar_raw_facts(
    name: str | None = None,
    email: str | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Every fact of Pemex in SEC EDGAR companyfacts, all taxonomies, unfiltered.

    Downloads the file only if it is not in the cache (or ``refresh=True``).
    ``name`` and ``email`` (or the PYPEMEX_NAME and PYPEMEX_EMAIL environment
    variables) are required by the SEC; in a terminal they are asked for.
    Returns an empty table if the user declines the SEC.
    """
    identity = sec_identity(name, email)
    if identity is None:
        return extract_facts({})
    path = fetch_companyfacts(
        user_agent=identity.user_agent, cache_dir=cache_dir, refresh=refresh
    )
    return extract_facts(load_companyfacts(path))


def financials(
    sources: list[str] | None = None,
    from_year: int | None = None,
    to_year: int | None = None,
    version_policy: str = "latest",
    name: str | None = None,
    email: str | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Pemex financial data in the unified long format.

    ``sources``: which sources to use, e.g. ``["sec"]``; default is every
    available source. The SEC is optional: in a terminal the first use asks
    "Include data from the SEC? [y/N]". If the answer is no and no other source
    is available yet, an empty table is returned.

    ``from_year`` / ``to_year`` keep rows whose ``date`` falls in those years
    (both included). ``version_policy``: ``"latest"`` (default) keeps the
    presentation filed most recently per concept, period and currency;
    ``"all"`` keeps every presentation. ``version`` is the filing date and
    ``document`` the SEC accession number.
    """
    chosen = _check_sources(sources)
    if "sec" not in chosen:
        print(OTHER_SOURCES_MESSAGE)
        return make_frame()
    identity = sec_identity(name, email)
    if identity is None:
        print(OTHER_SOURCES_MESSAGE)
        return make_frame()
    raw = edgar_raw_facts(
        name=identity.name, email=identity.email, cache_dir=cache_dir, refresh=refresh
    )
    frame = normalize_facts(raw, version_policy=version_policy)
    years = frame["date"].dt.year
    if from_year is not None:
        frame = frame[years >= from_year]
        years = years[frame.index]
    if to_year is not None:
        frame = frame[years <= to_year]
    return frame.reset_index(drop=True)


def edgar_coverage_report(
    name: str | None = None,
    email: str | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Coverage of the SEC EDGAR source: raw facts, mapped facts, concepts without data."""
    return edgar_coverage(
        edgar_raw_facts(name=name, email=email, cache_dir=cache_dir, refresh=refresh)
    )
