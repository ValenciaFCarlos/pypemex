"""High-level public functions."""
from __future__ import annotations

import json
import warnings
from dataclasses import replace
from datetime import date
from pathlib import Path

import pandas as pd

from pypemex.extract.edgar import extract_facts
from pypemex.extract.pemex_annexes import extract_annexes
from pypemex.extract.pemex_bdi import catalog_entries, extract_bdi_table
from pypemex.extract.pemex_statement_tables import MIN_YEAR, TABLES, extract_statement_tables
from pypemex.extract.pemex_statements import StatementFormatError, find_debt_maturity_horizon
from pypemex.extract.shcp import data_through, extract_shcp
from pypemex.identity import (
    OTHER_SOURCES_MESSAGE,
    can_ask_user,
    has_sec_identity_input,
    sec_identity,
)
from pypemex.normalize.edgar import normalize_facts
from pypemex.normalize.pemex_annexes import normalize_annexes
from pypemex.normalize.pemex_bdi import normalize_bdi
from pypemex.normalize.pemex_statements import normalize_cells, normalize_horizon
from pypemex.normalize.shcp import normalize_shcp
from pypemex.schema import make_frame
from pypemex.sources.edgar import fetch_companyfacts, load_companyfacts
from pypemex.sources.manifest import read_manifest
from pypemex.sources.pemex_annexes import (
    MANIFEST_NAME,
    AnnexLink,
    fetch_annex,
    list_annexes,
    resolve_cache,
)
from pypemex.sources.pemex_bdi import BDI_TABLES, TREE_ROOTS, fetch_bdi_table, fetch_bdi_tree, table_url
from pypemex.sources.pemex_statements import fetch_statement, list_statements
from pypemex.sources.shcp import CSV_URL as SHCP_CSV_URL
from pypemex.sources.shcp import SHCP_KEYS, csv_path, fetch_shcp_csv
from pypemex.sources.shcp import update_status as shcp_status
from pypemex.sources.registry import AVAILABLE_KEYS, KNOWN_KEYS, list_sources
from pypemex.validate.coverage import annexes_coverage, edgar_coverage

# Default annex selection, the same coverage as the Power BI project this
# library comes from: audited annual annexes from 2019 and quarterly ones from 2025.
DEFAULT_ANNUAL_FROM = 2019
DEFAULT_QUARTERLY_FROM = 2025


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
        raise ValueError(f"source(s) {not_ready} are coming soon or a pilot and cannot be used in financials() yet")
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


def _select_annexes(links: list[AnnexLink], names: list[str] | None) -> list[AnnexLink]:
    if names is not None:
        by_name = {link.filename: link for link in links}
        missing = [n for n in names if n not in by_name]
        if missing:
            raise ValueError(f"annex(es) {missing} are not listed on pemex.com")
        return [by_name[n] for n in names]
    return [
        link for link in links
        if link.year is not None and link.suffix in (".xls", ".xlsx")
        and ((link.kind == "annual" and link.year >= DEFAULT_ANNUAL_FROM)
             or (link.kind == "quarterly" and link.year >= DEFAULT_QUARTERLY_FROM))
    ]


def _annex_files(annexes, cache_dir, refresh) -> tuple[list[Path], dict[str, str]]:
    """Download (or take from the cache) the chosen annexes: paths and manifest versions."""
    chosen = _select_annexes(list_annexes(cache_dir, refresh=refresh), annexes)
    paths = [fetch_annex(link, cache_dir, refresh=refresh) for link in chosen]
    cache = resolve_cache(cache_dir)
    by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}
    versions = {link.filename: by_url[link.url] for link in chosen if link.url in by_url}
    return paths, versions


def pemex_annexes_raw_cells(
    annexes: list[str] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Every cell with a value of the chosen Pemex annexes, every sheet, nothing filtered.

    ``annexes``: file names as listed on pemex.com (see ``pemex_annexes_tables``);
    default is the audited annual annexes from 2019 and the quarterly ones from 2025.
    No setup or identity is needed.
    """
    paths, _ = _annex_files(annexes, cache_dir, refresh)
    return extract_annexes(paths)[0]


def pemex_annexes_tables(
    annexes: list[str] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Per workbook, the tables found by their title: sheet, range and detected title."""
    paths, _ = _annex_files(annexes, cache_dir, refresh)
    return extract_annexes(paths)[2]


def pemex_annexes_coverage_report(
    annexes: list[str] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Per workbook: sheets read, tables detected, mapped to the catalog, not mapped."""
    paths, versions = _annex_files(annexes, cache_dir, refresh)
    cells, sheets, tables = extract_annexes(paths)
    return annexes_coverage(sheets, tables, normalize_annexes(cells, "all", versions))


def _annexes_financials(annexes, version_policy, cache_dir, refresh) -> pd.DataFrame:
    paths, versions = _annex_files(annexes, cache_dir, refresh)
    cells = extract_annexes(paths)[0]
    return normalize_annexes(cells, version_policy, versions)


def financials(
    sources: list[str] | None = None,
    from_year: int | None = None,
    to_year: int | None = None,
    version_policy: str = "latest",
    name: str | None = None,
    email: str | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    annexes: list[str] | None = None,
) -> pd.DataFrame:
    """Pemex financial data in the unified long format.

    ``sources``: which sources to use, e.g. ``["pemex_annexes"]`` or
    ``["sec", "pemex_annexes"]``; default is every available source. The Pemex
    annexes need no setup. The SEC is optional: in a terminal the first use asks
    "Include data from the SEC? [y/N]"; if the answer is no, the other chosen
    sources are still returned (if there are none, an empty table). With the
    default ``sources=None`` in a non-interactive process with no identity
    (no ``name``/``email`` and no environment variables), the SEC is skipped
    with a ``UserWarning`` and the other sources are returned; asking for
    ``"sec"`` explicitly without identity is still an error.

    ``from_year`` / ``to_year`` keep rows whose ``date`` falls in those years
    (both included). ``version_policy``: ``"latest"`` (default) keeps the
    presentation filed most recently per concept, period and currency;
    ``"all"`` keeps every presentation. For the SEC ``version`` is the filing
    date and ``document`` the accession number; for the annexes ``document`` is
    the workbook and ``version`` its manifest version. ``annexes`` limits the
    annex workbooks, by file name.
    """
    chosen = _check_sources(sources)
    if (sources is None and "sec" in chosen
            and not has_sec_identity_input(name, email) and not can_ask_user()):
        warnings.warn(
            "SEC skipped: no identity is available and this is not an interactive session. "
            "Pass name= and email=, or set PYPEMEX_NAME and PYPEMEX_EMAIL, to include it; "
            "or ask for sources=['sec'] explicitly to get an error instead.",
            UserWarning,
            stacklevel=2,
        )
        chosen.remove("sec")
    parts = []
    if "sec" in chosen:
        identity = sec_identity(name, email)
        if identity is not None:
            raw = edgar_raw_facts(
                name=identity.name, email=identity.email, cache_dir=cache_dir, refresh=refresh
            )
            parts.append(normalize_facts(raw, version_policy=version_policy))
    if "pemex_annexes" in chosen:
        parts.append(_annexes_financials(annexes, version_policy, cache_dir, refresh))
    if not parts:
        print(OTHER_SOURCES_MESSAGE)
        return make_frame()
    frame = parts[0] if len(parts) == 1 else pd.concat(parts, ignore_index=True)
    frame = frame.astype(make_frame().dtypes.to_dict())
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


def pemex_debt_maturity_horizon(
    years: list[int] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Pilot: the debt maturity horizon of the audited financial statements (PDF), as printed.

    One row per published cell (five years, the last "en adelante" column and the
    total), in thousands of pesos, unified long format. ``years`` are fiscal years
    (default: every year listed on pemex.com that can be read). The PDFs are read
    with ``pdfplumber``; the table is located by its row label. A year whose PDF
    does not follow the recognised format is skipped with a ``UserWarning`` and
    returns no rows (no value is guessed). No setup or identity is needed.
    """
    links = {link.year: link for link in list_statements(cache_dir, refresh=refresh)}
    wanted = sorted(links) if years is None else list(years)
    missing = [y for y in wanted if y not in links]
    if missing:
        raise ValueError(f"no audited statements listed on pemex.com for {missing}")
    cache = resolve_cache(cache_dir)
    by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}
    tables, versions = [], {}
    for year in wanted:
        link = links[year]
        path = fetch_statement(link, cache_dir, refresh=refresh)
        try:
            table = replace(find_debt_maturity_horizon(path), document=link.filename)  # the name as published
        except StatementFormatError as error:
            warnings.warn(f"{year}: {error}", UserWarning, stacklevel=2)
            continue
        tables.append(table)
        if link.url in by_url:
            versions[table.document] = by_url[link.url]
    return normalize_horizon(tables, versions)


def pemex_statement_tables(
    years: list[int] | None = None,
    tables: list[str] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Pilot: simple tables and note sentences of the audited financial statements (PDF), as printed.

    ``tables`` is any of ``cash_flow`` (duties paid, interest paid), ``debt_interest``,
    ``exchange_result`` (net and debt part), ``extraction_duty`` (DEXTH) and
    ``exploration_duty`` (DEXPH) and ``debt_by_instrument`` (the debt note by instrument and by currency:
    two cells per row, ``|mxn`` and ``|foreign``, plus the printed totals); default all. ``years`` are fiscal years of the PDF
    (default: every listed year from 2018); each PDF also prints comparative years, which
    come back as rows of that document. Each PDF is read once and its text is kept in the
    cache. Years before 2018 changed format: they give a ``UserWarning`` and no rows
    (SIN EVIDENCIA, not even downloaded). A table that does not follow the recognised
    format in a PDF is skipped with a ``UserWarning``; nothing is guessed.
    """
    for name in tables or ():
        if name not in TABLES:
            raise ValueError(f"unknown table {name!r}; choose from {sorted(TABLES)}")
    links = {link.year: link for link in list_statements(cache_dir, refresh=refresh)}
    wanted = sorted(y for y in links if y >= MIN_YEAR) if years is None else list(years)
    missing = [y for y in wanted if y not in links]
    if missing:
        raise ValueError(f"no audited statements listed on pemex.com for {missing}")
    cache = resolve_cache(cache_dir)
    by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}
    cells, versions = [], {}
    for year in wanted:
        if year < MIN_YEAR:
            warnings.warn(f"{year}: the audited statements before {MIN_YEAR} have another format and are not read "
                          "(SIN EVIDENCIA)", UserWarning, stacklevel=2)
            continue
        link = links[year]
        path = fetch_statement(link, cache_dir, refresh=refresh)
        found, errors = extract_statement_tables(path, tables, document=link.filename)
        for name, why in errors.items():
            warnings.warn(f"{year} {name}: {why}", UserWarning, stacklevel=2)
        cells += found
        if link.url in by_url:
            versions[link.filename] = by_url[link.url]
    return normalize_cells(cells, versions)


def pemex_bdi_table(
    cvecua: str,
    first_year: int = 2019,
    last_year: int | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Pilot: one annual table of the Pemex BDI (ebdi.pemex.com), as printed, in the unified long format.

    ``cvecua`` is the BDI table code: ``INDI01`` (liquid hydrocarbon production), ``INDI04``,
    ``INDI05``, ``INDI06``, ``INDI07`` (crude export volume), ``INDI08`` (export value),
    ``INDI09`` (export price) or ``INDI12`` (imports); other codes are tried but their layout is
    only checked, not verified. One row per figure and year, with the BDI's own row label; a
    year with ``N/D`` has no row. The library does not sum or convert anything. The current
    calendar year of the BDI holds only the months published so far (``UserWarning``): it is not
    a full year. The CSV is cached (a snapshot); use ``refresh=True`` to download it again.
    """
    last = date.today().year if last_year is None else last_year
    path = fetch_bdi_table(cvecua, first_year, last, cache_dir=cache_dir, refresh=refresh)
    cache = resolve_cache(cache_dir)
    by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}
    version = by_url.get(table_url(cvecua, first_year, last), "")
    frame = normalize_bdi(extract_bdi_table(path, cvecua), {path.name: version}, partial_year=date.today().year)
    if last >= date.today().year and (frame["period"] == str(date.today().year)).any():
        warnings.warn(f"{date.today().year} in the BDI holds only the months published so far, not a full year",
                      UserWarning, stacklevel=2)
    return frame


def pemex_bdi_catalog(
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Every table of the Pemex BDI menu (ebdi.pemex.com), without downloading any of them.

    Columns: ``code`` (the ``cvecua`` of the table), ``title`` and ``path`` as the menu prints them
    (folders joined with `` > ``), ``in_tree`` (False for a code this library reads that the menu does
    not list) and ``read`` (True when ``pemex_bdi_table`` is verified for it). The menu is read folder by
    folder (two requests each, at most 1 per second) and cached; ``refresh=True`` reads it again.
    No table is downloaded, no layout is checked: ``read`` is not a promise for the other codes.
    """
    path = fetch_bdi_tree(cache_dir, refresh=refresh)
    tree = json.loads(path.read_text(encoding="utf-8"))
    entries = catalog_entries(tree, TREE_ROOTS)
    listed = {e.code for e in entries}
    rows = [{"code": e.code, "title": e.title, "path": e.path, "in_tree": True, "read": e.code in BDI_TABLES}
            for e in entries]
    rows += [{"code": code, "title": title, "path": "", "in_tree": False, "read": True}
             for code, title in BDI_TABLES.items() if code not in listed]
    return pd.DataFrame(rows, columns=["code", "title", "path", "in_tree", "read"])


def shcp_table(
    keys: list[str] | tuple[str, ...] | None = None,
    first_year: int = 2019,
    last_year: int | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Pilot: monthly series of the SHCP open-data file "Ingreso, gasto, financiamiento y resultados", as printed, in the unified long format.

    ``keys`` are ``CLAVE_DE_CONCEPTO`` codes; the default is the verified set: ``XAB21`` (petroleum revenue of the
    public sector), ``XAB`` (revenue of the public sector), ``XAB2120``, ``XNA0101``, ``XAC`` and ``XKC0104`` (own
    income of Pemex). ``XAB`` and ``XAB21`` are sector-wide, not Pemex. One row per series and month
    (``period_type`` ``month``, unit 'Miles de Pesos'): the library does not add the twelve months of a year.
    The year the file still fills is marked in ``page_or_table`` and ``frame.attrs["partial_periods"]`` and
    raises a ``UserWarning``. The first call downloads the file (about 140 MB, one HEAD and one GET) and caches
    it; use ``shcp_update_status()`` to see whether a newer one is online and ``refresh=True`` to download it.
    """
    chosen = list(SHCP_KEYS) if keys is None else list(keys)
    path = fetch_shcp_csv(cache_dir, refresh=refresh)
    cache = resolve_cache(cache_dir)
    by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}
    cells = extract_shcp(path, chosen, first_year, last_year)
    frame = normalize_shcp(cells, {path.name: by_url.get(SHCP_CSV_URL, "")})
    if frame.attrs["partial_periods"]:
        warnings.warn(f"{', '.join(frame.attrs['partial_periods'])} in the SHCP file holds only the months published "
                      f"so far (up to {data_through(path)}), not a full year", UserWarning, stacklevel=2)
    return frame


def shcp_update_status(cache_dir: str | Path | None = None) -> pd.DataFrame:
    """One HEAD to the SHCP: is the file online newer than the cached one? One row.

    Columns: ``status`` ('not cached', 'unchanged' or 'changed'), ``remote_last_modified`` and ``remote_size``
    (the file online), ``cached_last_modified``, ``cached_size``, ``cached_sha256``, ``cached_download_date``
    (what the manifest recorded) and ``data_through`` (the last month the cached file holds).
    """
    result = shcp_status(cache_dir)
    cached = result["cached"] or {}
    path = csv_path(resolve_cache(cache_dir)) if cached else None
    row = {"status": result["status"], "remote_last_modified": result["remote"]["last_modified"],
           "remote_size": result["remote"]["size"], "cached_last_modified": cached.get("last_modified"),
           "cached_size": cached.get("size"), "cached_sha256": cached.get("sha256"),
           "cached_download_date": cached.get("download_date"),
           "data_through": data_through(path) if path else None}
    return pd.DataFrame([row])
