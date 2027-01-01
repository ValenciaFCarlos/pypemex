"""High-level public functions."""
from __future__ import annotations

import json
import re
import warnings
from dataclasses import replace
from datetime import date
from pathlib import Path

import pandas as pd

from pypemex.extract.edgar import extract_facts
from pypemex.extract.pdf_text import read_pages
from pypemex.extract.pemex_annexes import extract_annexes
from pypemex.extract.pemex_bdi import catalog_entries, extract_bdi_table
from pypemex.validate.homologation_control import annex_series, bdi_series, sec_series, shcp_series
from pypemex.validate.homologation_control import verify as verify_series
from pypemex.validate.topic_coverage import topic_coverage
from pypemex.validate.unit_audit import (
    AUDIT_COLUMNS,
    audit_annexes,
    audit_bdi,
    audit_bdi_raw,
    audit_sec,
    audit_shcp,
    audit_statements,
    shcp_printed_units,
)
from pypemex.extract.pemex_bdi_raw import NOT_READ, RawTable, classify, merge_years, parse_raw_table, read_raw_table
from pypemex.extract.pemex_statement_raw import read_raw_pdf
from pypemex.extract.pemex_statement_tables import MIN_YEAR, TABLES, extract_statement_tables
from pypemex.extract.pemex_statements import StatementFormatError, find_debt_maturity_horizon
from pypemex.extract.shcp import count_figures, count_figures_pemex, data_through, extract_shcp, figure_rows_by_series
from pypemex.identity import (
    OTHER_SOURCES_MESSAGE,
    can_ask_user,
    has_sec_identity_input,
    sec_identity,
)
from pypemex.normalize.edgar import normalize_facts
from pypemex.normalize.normalized_cells import NORMALIZED_COLUMNS, annexes_normalized, bdi_normalized, statements_normalized
from pypemex.normalize.pemex_annexes import normalize_annexes, year_shift_report
from pypemex.normalize.pemex_bdi import normalize_raw_path, normalize_bdi
from pypemex.normalize.pemex_bdi_raw import raw_frame
from pypemex.normalize.pemex_statement_raw import coverage_frame, raw_cells_frame
from pypemex.normalize.pemex_statements import normalize_cells, normalize_horizon
from pypemex.normalize.printed_units import UNIT_TO_CONFIRM_NOTE, printed_unit, unit_to_confirm
from pypemex.progress import reporter
from pypemex.normalize.shcp import normalize_shcp
from pypemex.schema import make_frame
from pypemex.sources.edgar import COMPANYFACTS_URL, PEMEX_CIK, companyfacts_path, fetch_companyfacts, load_companyfacts
from pypemex.sources.manifest import read_manifest
from pypemex.sources.pemex_annexes import (
    MANIFEST_NAME,
    AnnexLink,
    fetch_annex,
    list_annexes,
    resolve_cache,
)
from pypemex.sources.pemex_bdi import (
    ALL_MAPPED_BDI_TABLES,
    BDI_TABLES,
    BDI_BLOCK_HEADS,
    BDI_RAW_PATH_TABLES,
    BDI_TABLES_F27,
    DOC_ROOTS,
    DOC_TREE_FILE,
    TREE_ROOTS,
    BdiAccessBlocked,
    BdiDownloadError,
    BdiIncompleteWarning,
    fetch_bdi_table,
    fetch_bdi_tree,
    table_url,
)
from pypemex.sources.pemex_statements import fetch_statement, list_statements
from pypemex.sources.shcp import CSV_URL as SHCP_CSV_URL
from pypemex.sources.shcp import SHCP_KEYS, SHCP_MAPPED_KEYS, csv_path, fetch_shcp_csv
from pypemex.sources.shcp import update_status as shcp_status
from pypemex.sources.registry import AVAILABLE_KEYS, KNOWN_KEYS, list_sources
from pypemex.validate.cell_coverage import (
    annex_figure_cells,
    add_normalized,
    annexes_cell_coverage,
    bdi_cell_coverage,
    cell_coverage_frame,
    edgar_cell_coverage,
    shcp_cell_coverage,
    statements_cell_coverage,
)
from pypemex.validate.coverage import annexes_coverage, edgar_coverage

# Default annex selection: every audited annual annex listed on pemex.com (the earliest is 2009;
# F25 removed the 2019 floor of the Power BI project this library comes from) and the quarterly
# ones from 2025. ``None`` means no lower limit.
DEFAULT_ANNUAL_FROM: int | None = None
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


def _sec_download_date(cache_dir: str | Path | None) -> str | None:
    """ISO date the companyfacts JSON was downloaded: its manifest line, else the date of the cached file, else None."""
    cache = resolve_cache(cache_dir)
    day = _download_dates(cache).get(COMPANYFACTS_URL.format(cik=PEMEX_CIK))
    if day:
        return day
    path = companyfacts_path(cache)
    return date.fromtimestamp(path.stat().st_mtime).isoformat() if path.exists() else None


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
    chosen = [
        link for link in links
        if link.year is not None and link.suffix in (".xls", ".xlsx")
        and ((link.kind == "annual" and (DEFAULT_ANNUAL_FROM is None or link.year >= DEFAULT_ANNUAL_FROM))
             or (link.kind == "quarterly" and link.year >= DEFAULT_QUARTERLY_FROM))
    ]
    # pemex.com lists "Anexos 4T24_D.xls" twice (annual and quarterly, two URLs, one file name): the cache holds one file
    # per name, so it is read once. Only matters when DEFAULT_QUARTERLY_FROM reaches 2024.
    by_name: dict[str, AnnexLink] = {}
    for link in chosen:
        if link.filename not in by_name or link.kind == "annual":   # the audited listing wins
            by_name[link.filename] = link
    return list(by_name.values())


def _download_dates(cache: Path) -> dict[str, str]:
    """``{url: download_date}`` of the last manifest line of every url."""
    return {e.url: e.download_date for e in read_manifest(cache / MANIFEST_NAME)}


def _annex_files(annexes, cache_dir, refresh) -> tuple[list[Path], dict[str, str], dict[str, str]]:
    """Download (or take from the cache) the chosen annexes: paths, manifest versions and download dates (by file name)."""
    chosen = _select_annexes(list_annexes(cache_dir, refresh=refresh), annexes)
    paths = [fetch_annex(link, cache_dir, refresh=refresh) for link in chosen]
    cache = resolve_cache(cache_dir)
    by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}
    versions = {link.filename: by_url[link.url] for link in chosen if link.url in by_url}
    days = _download_dates(cache)
    return paths, versions, {link.filename: days[link.url] for link in chosen if link.url in days}


def pemex_annexes_raw_cells(
    annexes: list[str] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Every cell with a value of the chosen Pemex annexes, every sheet, nothing filtered.

    ``annexes``: file names as listed on pemex.com (see ``pemex_annexes_tables``);
    default is every audited annual annex listed (2009 onwards; the layouts before 2019 are read with notices, see
    docs/historical_depth.md) and the quarterly ones from 2025.
    No setup or identity is needed.
    """
    paths = _annex_files(annexes, cache_dir, refresh)[0]
    return extract_annexes(paths)[0]


def pemex_annexes_tables(
    annexes: list[str] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Per workbook, the tables found by their title: sheet, range and detected title."""
    paths = _annex_files(annexes, cache_dir, refresh)[0]
    return extract_annexes(paths)[2]


def pemex_annexes_coverage_report(
    annexes: list[str] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Per workbook: sheets read, tables detected, mapped to the catalog, not mapped."""
    paths, versions, downloads = _annex_files(annexes, cache_dir, refresh)
    cells, sheets, tables = extract_annexes(paths)
    return annexes_coverage(sheets, tables, normalize_annexes(cells, "all", versions, downloads))


def _annexes_financials(annexes, version_policy, cache_dir, refresh) -> pd.DataFrame:
    paths, versions, downloads = _annex_files(annexes, cache_dir, refresh)
    cells = extract_annexes(paths)[0]
    return normalize_annexes(cells, version_policy, versions, downloads)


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
            parts.append(normalize_facts(raw, version_policy=version_policy, downloaded=_sec_download_date(cache_dir)))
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
    tables, versions, downloads = [], {}, {}
    for year in wanted:
        link = links[year]
        path = fetch_statement(link, cache_dir, refresh=refresh)
        by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}  # after the download: a cold cache has no line before it
        days = _download_dates(cache)
        try:
            table = replace(find_debt_maturity_horizon(path), document=link.filename)  # the name as published
        except StatementFormatError as error:
            warnings.warn(f"{year}: {error}", UserWarning, stacklevel=2)
            continue
        tables.append(table)
        if link.url in by_url:
            versions[table.document] = by_url[link.url]
        if link.url in days:
            downloads[table.document] = days[link.url]
    return normalize_horizon(tables, versions, downloads)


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
    cells, versions, downloads = [], {}, {}
    for year in wanted:
        if year < MIN_YEAR:
            warnings.warn(f"{year}: the audited statements before {MIN_YEAR} have another format and are not read "
                          "(SIN EVIDENCIA)", UserWarning, stacklevel=2)
            continue
        link = links[year]
        path = fetch_statement(link, cache_dir, refresh=refresh)
        by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}  # after the download: a cold cache has no line before it
        days = _download_dates(cache)
        found, errors = extract_statement_tables(path, tables, document=link.filename)
        for name, why in errors.items():
            warnings.warn(f"{year} {name}: {why}", UserWarning, stacklevel=2)
        cells += found
        if link.url in by_url:
            versions[link.filename] = by_url[link.url]
        if link.url in days:
            downloads[link.filename] = days[link.url]
    return normalize_cells(cells, versions, downloads)


def _statement_raw_reads(years, cache_dir, refresh, progress):
    """(fiscal year, RawPdf) of every requested PDF, and the manifest version of each document."""
    links = {link.year: link for link in list_statements(cache_dir, refresh=refresh)}
    wanted = sorted(y for y in links if y >= MIN_YEAR) if years is None else list(years)
    missing = [y for y in wanted if y not in links]
    if missing:
        raise ValueError(f"no audited statements listed on pemex.com for {missing}")
    cache = resolve_cache(cache_dir)
    reads, versions = [], {}
    readable = [y for y in wanted if y >= MIN_YEAR]
    for year in sorted(set(wanted) - set(readable)):
        warnings.warn(f"{year}: the audited statements before {MIN_YEAR} have another format and are not read "
                      "(SIN EVIDENCIA)", UserWarning, stacklevel=3)
    step = reporter("statements", len(readable), progress)
    for done, year in enumerate(readable, start=1):
        link = links[year]
        step(done, f"{year} {link.filename}: download or cache")
        path = fetch_statement(link, cache_dir, refresh=refresh)
        by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}  # after the download: a cold cache has no line before it

        def page_step(page, total, done=done, year=year):
            if page % 25 == 0 or page == total:
                step(done, f"{year} reading page {page}/{total}")

        reads.append((year, replace(read_raw_pdf(path, progress=page_step), document=link.filename)))
        if link.url in by_url:
            versions[link.filename] = by_url[link.url]
    return reads, versions


def pemex_statements_raw_cells(
    years: list[int] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    progress: bool = True,
) -> pd.DataFrame:
    """The raw layer of the audited financial statements (PDF): every table of every page, one row per cell, not mapped.

    Tables are found by the alignment of the words (the statements have no ruling lines): a table is a run of lines
    with figures in several cells. Columns: ``document``, ``year`` (fiscal year of the PDF), ``page``, ``table`` (number
    on the page), ``row``, ``column`` (within the table), ``header`` (the column header over the cell, if the table has
    one), ``original_text`` (as printed), ``value`` (the number if the text is one; parentheses are negative; a
    parenthesised one- or two-digit integer is a note reference and has no value), ``figure`` (the text is a formatted
    amount), ``unit`` (as printed on the page, e.g. "miles de pesos") and ``unit_source``, ``source``, ``version``,
    ``attribution``. Years before 2018 give a ``UserWarning`` and no rows. Each PDF is read once (about 35 s) and its
    tables are kept in the cache. ``progress=False`` silences the "statements 3/8" lines. What is NOT in a table is
    measured by ``pemex_statements_raw_coverage``.
    """
    reads, versions = _statement_raw_reads(years, cache_dir, refresh, progress)
    return raw_cells_frame(reads, versions)


def pemex_statements_raw_coverage(
    years: list[int] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    by_page: bool = False,
    progress: bool = True,
) -> pd.DataFrame:
    """What the raw layer of the audited statements finds and leaves out, per PDF (``by_page=True``: per page).

    Counts pages, pages with a table, tables, cells, and the *figures* (formatted amounts such as ``1,234``, ``(1,234)``
    or ``12.5`` printed anywhere in the page) split into those inside a detected table and those not
    (``figures_not_in_tables``: prose sentences with amounts, for example).
    """
    reads, _ = _statement_raw_reads(years, cache_dir, refresh, progress)
    return coverage_frame(reads, by_page=by_page)


def _raw_units(path: Path, cvecua: str) -> tuple[dict[tuple[int, int], str], set[tuple[int, int]]]:
    """``({(line, year): unit}, {(line, year) whose unit is to be confirmed})`` as the raw layer reads each figure of an exported
    table, with the F29/F30 printed units (the F27 tables take their units from it)."""
    table = parse_raw_table(path.read_text(encoding="utf-8"), cvecua, path.name)
    units = {(c.line, int(c.period)): printed_unit(c.section, c.label, c.unit, c.unit_source, cvecua) for c in table.cells}
    confirm = {(c.line, int(c.period)) for c in table.cells if unit_to_confirm(c.section, c.label, c.unit_source, cvecua)}
    return units, confirm


def pemex_bdi_table(
    cvecua: str,
    first_year: int = 1960,
    last_year: int | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Pilot: one annual table of the Pemex BDI (ebdi.pemex.com), as printed, in the unified long format.

    ``cvecua`` is the BDI table code: ``INDI01`` (liquid hydrocarbon production), ``INDI04``,
    ``INDI05``, ``INDI06``, ``INDI07`` (crude export volume), ``INDI08`` (export value),
    ``INDI09`` (export price) or ``INDI12`` (imports); since F27 also the 64 tables of
    ``BDI_TABLES_F27`` (their unit is the one the raw layer reads for each row) and the 34 of ``BDI_RAW_PATH_TABLES``
    (concept = the printed path of the row, read from the raw layer); other codes are tried but their layout is
    only checked, not verified. One row per figure and year, with the BDI's own row label; a
    year with ``N/D`` has no row. The library does not sum or convert anything. The current
    calendar year of the BDI holds only the months published so far (``UserWarning``): it is not
    a full year. The CSV is cached (a snapshot); use ``refresh=True`` to download it again.
    """
    last = date.today().year if last_year is None else last_year
    if cvecua in BDI_RAW_PATH_TABLES:
        raw = pemex_bdi_raw_cells([cvecua], first_year, last, cache_dir, refresh, progress=False)
        frame = normalize_raw_path(raw, partial_year=date.today().year, block_heads=BDI_BLOCK_HEADS.get(cvecua))
        if last >= date.today().year and (frame["period"] == str(date.today().year)).any():
            warnings.warn(f"{date.today().year} in the BDI holds only the months published so far, not a full year",
                          UserWarning, stacklevel=2)
        return frame
    path = fetch_bdi_table(cvecua, first_year, last, cache_dir=cache_dir, refresh=refresh)
    cache = resolve_cache(cache_dir)
    by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}
    version = by_url.get(table_url(cvecua, first_year, last), "")
    units, confirm = _raw_units(path, cvecua) if cvecua in BDI_TABLES_F27 else (None, set())
    frame = normalize_bdi(extract_bdi_table(path, cvecua, units=units), {path.name: version}, partial_year=date.today().year)
    if confirm:
        lines = frame["page_or_table"].str.extract(r"line (\d+), column I/(\d{4})").astype(int)
        flagged = [(int(a), int(b)) in confirm for a, b in zip(lines[0], lines[1])]
        frame.loc[flagged, "page_or_table"] += f" [{UNIT_TO_CONFIRM_NOTE}]"
    if last >= date.today().year and (frame["period"] == str(date.today().year)).any():
        warnings.warn(f"{date.today().year} in the BDI holds only the months published so far, not a full year",
                      UserWarning, stacklevel=2)
    return frame


def pemex_bdi_catalog(
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    include_docinst: bool = False,
) -> pd.DataFrame:
    """Every table of the Pemex BDI menu (ebdi.pemex.com), without downloading any of them.

    Columns: ``code`` (the ``cvecua`` of the table), ``title`` and ``path`` as the menu prints them
    (folders joined with `` > ``), ``in_tree`` (False for a code this library reads that the menu does
    not list) and ``read`` (True when ``pemex_bdi_table`` is verified for it). The menu is read folder by
    folder (two requests each, at most 1 per second) and cached; ``refresh=True`` reads it again.
    No table is downloaded, no layout is checked: ``read`` is not a promise for the other codes.

    ``include_docinst=True`` adds the leaves of the third branch of the menu, ``DOCINST`` ("Documentos e
    Información Institucional"): the site opens each of them as a table page (``cvecua=<id>``), the same as the
    other branches (``tree.js``). Five of the codes the library reads are listed there and nowhere else.
    """
    path = fetch_bdi_tree(cache_dir, refresh=refresh)
    tree = json.loads(path.read_text(encoding="utf-8"))
    entries = catalog_entries(tree, TREE_ROOTS)
    if include_docinst:
        docs = fetch_bdi_tree(cache_dir, refresh=refresh, roots=DOC_ROOTS, filename=DOC_TREE_FILE)
        entries += catalog_entries(json.loads(docs.read_text(encoding="utf-8")), DOC_ROOTS)
    listed = {e.code for e in entries}
    rows = [{"code": e.code, "title": e.title, "path": e.path, "in_tree": True, "read": e.code in BDI_TABLES}
            for e in entries]
    rows += [{"code": code, "title": title, "path": "", "in_tree": False, "read": True}
             for code, title in BDI_TABLES.items() if code not in listed]
    return pd.DataFrame(rows, columns=["code", "title", "path", "in_tree", "read"])


BDI_RAW_FIRST_YEAR = 1960   # the earliest year the BDI offers; a table's own N/D years are not rows
_EMPTY_YEARS_BEFORE_DATA = 10   # tables with one period per export: years tried from the latest before giving up
_EMPTY_YEARS_AFTER_DATA = 3     # ... and consecutive all-N/D years that end the walk back once data was seen


def _failed(code: str, error: Exception) -> RawTable:
    table = RawTable(code, "", "", [], "", [])
    table.status = NOT_READ
    table.reason = f"{'BLOCKED' if isinstance(error, BdiAccessBlocked) else 'not downloaded'}: {error}"
    return table


def _bdi_read_by_year(code, first_year, last_year, cache_dir, refresh, menu_title) -> RawTable:
    """A table whose export holds one period (a dimension, such as refineries, in the columns): one export per
    year, from the latest back, until ``_EMPTY_YEARS_AFTER_DATA`` consecutive years have no figure."""
    parts, empty, seen_data, failed = [], 0, False, []
    for year in range(last_year, first_year - 1, -1):
        try:
            path = fetch_bdi_table(code, year, year, cache_dir=cache_dir, refresh=refresh)
        except BdiAccessBlocked:
            raise
        except BdiDownloadError as error:   # the site answers wrongly now and then: the year is reported, the walk goes on
            failed.append(f"{year}: {error}")
            if len(failed) >= 3 and not parts:
                break
            continue
        part = parse_raw_table(path.read_text(encoding="utf-8"), code, path.name)
        parts.append(part)
        seen_data, empty = (True, 0) if part.cells else (seen_data, empty + 1)
        if empty >= (_EMPTY_YEARS_AFTER_DATA if seen_data else _EMPTY_YEARS_BEFORE_DATA):
            break
    if not parts:
        raise BdiDownloadError("; ".join(failed) or f"{code}: no year could be read")
    merged = merge_years(code, parts)
    merged.document = parts[0].document
    merged.issues += [f"year not downloaded after retrying ({why})" for why in failed]
    classify(merged, menu_title)
    walked = f"{parts[-1].years[0]}-{parts[0].years[0]}" if parts else ""
    note = (f"one period per export: read year by year ({walked}, stopped after {empty} consecutive years without "
            "a figure)" if merged.cells else "")
    if merged.cells:
        merged.reason = "; ".join(x for x in (note, merged.reason) if x)
    return merged


def _bdi_read_tables(codes, first_year, last_year, cache_dir, refresh, titles=None, progress=False) -> dict[str, RawTable]:
    """Download (or read from the cache) and parse each code; a table that cannot be read is a NOT READ table with
    the literal reason, never an exception. ``progress`` prints "BDI 12/136 <code>" to stderr for each table."""
    tables: dict[str, RawTable] = {}
    codes = list(codes)
    step = reporter("BDI", len(codes), progress)
    for done, code in enumerate(codes, start=1):
        step(done, code)
        title = (titles or {}).get(code, "")
        try:
            path = fetch_bdi_table(code, first_year, last_year, cache_dir=cache_dir, refresh=refresh)
            table = read_raw_table(path, code, path.name, title)
            if table.layout == "columns":
                table = _bdi_read_by_year(code, first_year, last_year, cache_dir, refresh, title)
        except (BdiDownloadError, ValueError) as error:
            table = _failed(code, error)
        tables[code] = table
    lost = [c for c, t in tables.items() if t.status == NOT_READ and t.reason.startswith(("not downloaded", "BLOCKED"))]
    gaps = [c for c, t in tables.items() if any(i.startswith("year not downloaded") for i in t.issues)]
    if lost or gaps:   # F33: a fresh download that silently read fewer tables was the cause of 1,403 missing cells
        warnings.warn(
            "the BDI download is INCOMPLETE: "
            + (f"{len(lost)} table(s) could not be downloaded after retrying ({', '.join(lost)}); " if lost else "")
            + (f"{len(gaps)} table(s) are missing years ({', '.join(gaps)}); " if gaps else "")
            + "their figures are not in the result. Call again (with refresh=True for the failed tables) to complete it; "
            "the reason of each is in pemex_bdi_coverage().", BdiIncompleteWarning, stacklevel=2)
    return tables


def _document_versions(tables, by_url) -> dict[str, str]:
    """Manifest version of every file a table was read from (``<code>_annual_<first>_<last>.csv``)."""
    versions = {}
    for code, table in tables.items():
        for document in {c.document for c in table.cells}:
            found = re.fullmatch(rf"{re.escape(code)}_annual_(\d{{4}})_(\d{{4}})\.csv", document)
            if found:
                versions[document] = by_url.get(table_url(code, int(found.group(1)), int(found.group(2))), "")
    return versions


def pemex_bdi_raw_cells(
    codes: list[str] | tuple[str, ...] | None = None,
    first_year: int = BDI_RAW_FIRST_YEAR,
    last_year: int | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    include_docinst: bool = True,
    progress: bool = True,
) -> pd.DataFrame:
    """The raw layer of the Pemex BDI: every figure of every table that could be read, one row per cell, not mapped.

    ``codes=None`` reads the whole menu (``include_docinst`` adds the tables of its third branch): about 5
    requests per table, at most 1 per second, cached. Columns: ``table_code``, ``table_title``, ``section`` (headings
    above the row, as printed), ``original_label``, ``column_label`` (column header, for tables with a dimension in
    the columns such as refineries; empty otherwise), ``period``, ``value``, ``unit`` (as printed: the table's unit
    line, or the unit the row prints in its label), ``unit_source``, ``source``, ``document``, ``version``,
    ``partial_period`` (the calendar year the BDI is still filling: months published so far, never annualised),
    ``read_status`` (READ or PARTIAL; see ``pemex_bdi_coverage`` for the limitation), ``line`` and ``attribution``.
    Tables that are NOT READ have no rows; their reason is in ``pemex_bdi_coverage``. Nothing is summed, converted
    or mapped to a concept. ``progress`` (default True) prints "BDI 12/136 <code>" to stderr for each table;
    ``progress=False`` silences it.
    """
    last = date.today().year if last_year is None else last_year
    menu = pemex_bdi_catalog(cache_dir, include_docinst=include_docinst)
    if codes is None:
        codes = list(dict.fromkeys(menu["code"]))
    titles = dict(zip(menu["code"], menu["title"], strict=True))
    tables = _bdi_read_tables(codes, first_year, last, cache_dir, refresh, titles, progress)
    cache = resolve_cache(cache_dir)
    by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}
    versions = _document_versions(tables, by_url)
    return raw_frame(tables.values(), versions, partial_year=date.today().year, titles=titles)


def pemex_bdi_coverage(
    first_year: int = BDI_RAW_FIRST_YEAR,
    last_year: int | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    include_docinst: bool = True,
    progress: bool = True,
) -> pd.DataFrame:
    """Every entry of the BDI menu with its state: READ, PARTIAL (read, with a limitation) or NOT READ (with the reason).

    One row per menu entry (a code listed in two folders or branches appears twice, with the same state) plus the
    codes the library reads that the menu does not list. Columns: ``branch`` (the root of the menu the entry sits
    under, or "(not in the menu)"), ``code``, ``title``, ``path``, ``in_tree``, ``status``,
    ``reason``, ``cells`` (figures read), ``rows`` (rows with at least one figure), ``first_period``,
    ``last_period``, ``unit`` (the table's printed unit), ``mapped`` (True for the eight tables that
    ``pemex_bdi_table`` maps), ``document`` and ``version``. It downloads every table not yet cached;
    ``progress=False`` silences the "BDI 12/136" lines.
    """
    last = date.today().year if last_year is None else last_year
    menu = pemex_bdi_catalog(cache_dir, include_docinst=include_docinst)
    titles = dict(zip(menu["code"], menu["title"], strict=True))
    tables = _bdi_read_tables(list(dict.fromkeys(menu["code"])), first_year, last, cache_dir, refresh, titles, progress)
    cache = resolve_cache(cache_dir)
    by_url = {e.url: e.version for e in read_manifest(cache / MANIFEST_NAME)}
    rows = []
    for entry in menu.itertuples():
        t = tables[entry.code]
        periods = sorted({c.period for c in t.cells})
        rows.append({
            "branch": entry.path.split(" > ")[0] if entry.path else "(not in the menu)",
            "code": entry.code, "title": entry.title, "path": entry.path, "in_tree": entry.in_tree,
            "status": t.status, "reason": t.reason, "cells": len(t.cells), "rows": t.data_rows,
            "first_period": periods[0] if periods else "", "last_period": periods[-1] if periods else "",
            "unit": t.unit, "mapped": entry.code in ALL_MAPPED_BDI_TABLES, "document": t.document,
            "version": ", ".join(sorted(set(v for v in _document_versions({entry.code: t}, by_url).values() if v)))[:200],
        })
    return pd.DataFrame(rows)


def pemex_bdi_documents(
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """What the ``DOCINST`` branch of the BDI menu ("Documentos e Información Institucional") contains, listed only.

    The menu is read folder by folder (two requests each, at most 1 per second) and cached; **no document is
    downloaded**. Columns: ``id``, ``title``, ``path`` (folders joined with `` > ``) and ``kind`` (the ``rel`` the
    menu gives the node: ``folder`` or the type of leaf).
    """
    path = fetch_bdi_tree(cache_dir, refresh=refresh, roots=DOC_ROOTS, filename=DOC_TREE_FILE)
    tree = json.loads(path.read_text(encoding="utf-8"))
    rows = []

    def walk(node: str, trail: list[str]) -> None:
        for child in tree.get(node, []):
            attr, title = child["attr"], " ".join(str(child["data"]).split())
            rows.append({"id": attr["id"], "title": title, "path": " > ".join(trail), "kind": attr.get("rel", "")})
            if attr.get("rel") == "folder" and attr["id"] in tree:
                walk(attr["id"], [*trail, title])

    for root, name in DOC_ROOTS.items():
        walk(root, [name])
    return pd.DataFrame(rows, columns=["id", "title", "path", "kind"])


def shcp_table(
    keys: list[str] | tuple[str, ...] | None = None,
    first_year: int | None = None,
    last_year: int | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Pilot: monthly series of the SHCP open-data file "Ingreso, gasto, financiamiento y resultados", as printed, in the unified long format.

    ``first_year`` / ``last_year`` default to the whole file (2011 to the last published month). ``keys`` are ``CLAVE_DE_CONCEPTO`` codes; the default is the verified set: ``XAB21`` (petroleum revenue of the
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
    downloads = {path.name: day} if (day := _download_dates(cache).get(SHCP_CSV_URL)) else {}
    frame = normalize_shcp(cells, {path.name: by_url.get(SHCP_CSV_URL, "")}, downloads)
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


def pemex_annexes_year_shifts(
    annexes: list[str] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """The annex tables whose printed years do not match their data, one line per table and rule. Nothing is corrected.

    ``table_period``: the last quarter the table labels is not the quarter of the file name (the table is not mapped;
    ``rows_affected`` is what it would have delivered). ``adjacent_year_value``: rows delivered whose figure equals
    what the other annexes print for the adjacent year and not for the printed one; they carry the note
    ``YEAR_SHIFT_NOTE`` in ``page_or_table``. The second rule compares against the other annexes chosen, so it needs
    the audited ones among them.
    """
    paths = _annex_files(annexes, cache_dir, refresh)[0]
    return year_shift_report(extract_annexes(paths)[0])


def _edgar_cached_or_downloaded(name, email, cache_dir, refresh) -> pd.DataFrame | None:
    cached = companyfacts_path(resolve_cache(cache_dir))
    if cached.exists() and not refresh:
        return extract_facts(load_companyfacts(cached))
    if not has_sec_identity_input(name, email) and not can_ask_user():
        return None
    raw = edgar_raw_facts(name=name, email=email, cache_dir=cache_dir, refresh=refresh)
    return raw if len(raw) else None


def _annex_inputs(cache_dir, refresh):
    """The raw cells of the default annexes, their tables and the rows the annex mappers deliver (all versions)."""
    paths, versions, downloads = _annex_files(None, cache_dir, refresh)
    cells, _, tables = extract_annexes(paths)
    return cells, tables, normalize_annexes(cells, "all", versions, downloads)


def _bdi_mapped(codes, raw, cache_dir, refresh) -> pd.DataFrame:
    """The rows of every mapped BDI table (a ``table`` column says which): the strict reader for its codes, and the raw
    layer's printed paths for ``BDI_RAW_PATH_TABLES``. A table whose paths turn out not to be unique is left out."""
    frames = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # the partial-year warning of each table
        for code in codes:
            if code in BDI_RAW_PATH_TABLES:
                try:
                    frame = normalize_raw_path(raw[raw["table_code"] == code], partial_year=date.today().year,
                                               block_heads=BDI_BLOCK_HEADS.get(code))
                except ValueError as error:
                    warnings.warn(f"BDI {code} not mapped: {error}", UserWarning, stacklevel=3)
                    continue
            else:
                frame = pemex_bdi_table(code, first_year=BDI_RAW_FIRST_YEAR, cache_dir=cache_dir, refresh=refresh)
            frames.append(frame.assign(table=code))
    return pd.concat(frames, ignore_index=True)


def _bdi_inputs(cache_dir, refresh, progress):
    """The raw layer of the whole BDI menu and the rows ``pemex_bdi_table`` delivers for its mapped tables."""
    raw = pemex_bdi_raw_cells(cache_dir=cache_dir, refresh=refresh, progress=progress)
    return raw, _bdi_mapped(list(ALL_MAPPED_BDI_TABLES), raw, cache_dir, refresh)


def _statement_inputs(cache_dir, refresh, progress):
    """The raw layer of the audited PDFs and the rows the PDF mappers deliver (tables and debt horizon)."""
    raw = pemex_statements_raw_cells(cache_dir=cache_dir, refresh=refresh, progress=progress)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # a PDF that does not follow a recognised table format
        mapped = pd.concat([pemex_statement_tables(cache_dir=cache_dir, refresh=refresh),
                            pemex_debt_maturity_horizon(cache_dir=cache_dir, refresh=refresh)], ignore_index=True)
    return raw, mapped


def _control_inputs(cache_dir, refresh, progress):
    """Everything the F27 reports read: the annex figure cells (with their table title), the mapped annex rows, the BDI raw
    layer, the mapped BDI rows (with their table code) and the controls of every mapped row. The 20-F facts are used only
    when their file is already cached (nothing is downloaded for it)."""
    cells, tables, annex_mapped = _annex_inputs(cache_dir, refresh)
    titles = {(d, int(n)): t for d, n, t in zip(tables["document"], tables["sheet_number"], tables["title"])}
    figures = annex_figure_cells(cells)
    figures = figures.assign(title=[titles.get((d, int(n)), "") for d, n in zip(figures["document"], figures["sheet_number"])])
    raw, bdi_mapped = _bdi_inputs(cache_dir, refresh, progress)
    series = {**bdi_series(bdi_mapped), **annex_series(annex_mapped)}
    cached = companyfacts_path(resolve_cache(cache_dir))
    if cached.exists():
        series.update(sec_series(extract_facts(load_companyfacts(cached))))
    if csv_path(resolve_cache(cache_dir)).exists():   # the SHCP file is read only when it is already cached
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            series.update(shcp_series(shcp_table(keys=list(SHCP_MAPPED_KEYS), cache_dir=cache_dir)))
    return figures, annex_mapped, raw, bdi_mapped, verify_series(series)


def homologation_controls(
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    progress: bool = False,
) -> pd.DataFrame:
    """F27: for every homologated row of the BDI and the annexes, whether another published figure reproduces it.

    One line per row (a BDI line of a mapped table, or an annex concept with its currency and unit followed through the
    workbooks): ``points`` (periods with a figure other than a small one), ``matched`` (periods a single other row of
    another table, or a fact of the 20-F, reproduces), ``counterpart`` and ``status`` (``verified`` or ``no_control``).
    The rule is in ``pypemex.validate.homologation_control``; nothing is summed or derived. The 20-F facts count only
    when their file is cached.
    """
    return _control_inputs(cache_dir, refresh, progress)[4]


def coverage_by_topic(
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    progress: bool = False,
) -> pd.DataFrame:
    """F27: coverage by cells of the annexes and the BDI, per topic, with the concepts added in F27 split by control.

    F28: ``verified_bdi``, ``verified_annex``, ``verified_sec`` and ``verified_shcp`` split ``verified`` by the kind of figure that
    reproduces the concept (another table of the BDI, an annex, the 20-F, the SHCP file); the SHCP appears as a source
    (``shcp``, unit rows, one topic per SUBTEMA of the file: revenue, expenditure, financing, balance) when its file is cached.
    Columns: ``source``, ``topic``, ``cells``, ``previous`` (homologated before F27), ``verified`` (added in F27 and
    reproduced by another published figure), ``no_control`` (added in F27, homologated, with no figure to compare with:
    not counted as verified), ``open`` (no concept), ``homologated`` (= previous + verified + no_control) and ``percent``.
    A last line per source has the topic ``(all)``. Topics: ``pypemex.catalog.topics.TOPICS``.
    """
    figures, annex_mapped, raw, bdi_mapped, controls = _control_inputs(cache_dir, refresh, progress)
    path = csv_path(resolve_cache(cache_dir))
    shcp = figure_rows_by_series(path) if path.exists() else None
    return topic_coverage(figures, annex_mapped, raw, bdi_mapped, controls, shcp)


def normalized_cells(
    sources: list[str] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    progress: bool = False,
) -> pd.DataFrame:
    """The normalized layer: every cell with a figure of the raw layers of the annexes, the BDI and the audited PDFs,
    with an identifier made by a rule (``cell_id``), not by a name. Nothing is published, summed or renamed.

    ``sources``: any of ``pemex_annexes``, ``pemex_bdi``, ``pemex_statements`` (default all). One row per cell, the same
    cells ``coverage`` counts. The identifier is ``<source>:<20 hex digits>`` of a SHA-256 over the source, the document
    or table, the table, the heading, the original row label, the original column header path, the period, the unit and
    the currency, so it repeats on every run; two cells that print the same of everything (``ambiguous``) get the position
    in the source added. The labels as published are in ``section``, ``row_label`` and ``column_path``; ``table_slot`` and
    ``column_slot`` count the sheets with the same title and the columns under one header. ``concept`` and ``homologated``
    link the cell to the curated concept a mapper already assigns (never changed here). The rule is in
    docs/normalized_layer.md. Reads the raw layers like ``coverage``: large, downloaded once, then cached.
    """
    known = ("pemex_annexes", "pemex_bdi", "pemex_statements")
    chosen = list(known) if sources is None else list(sources)
    unknown = [s for s in chosen if s not in known]
    if unknown:
        raise ValueError(f"unknown source(s) {unknown}; choose from {list(known)}")
    parts = []
    if "pemex_annexes" in chosen:
        cells, tables, mapped = _annex_inputs(cache_dir, refresh)
        parts.append(annexes_normalized(cells, tables, mapped))
    if "pemex_bdi" in chosen:
        parts.append(bdi_normalized(*_bdi_inputs(cache_dir, refresh, progress)))
    if "pemex_statements" in chosen:
        parts.append(statements_normalized(*_statement_inputs(cache_dir, refresh, progress)))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=list(NORMALIZED_COLUMNS))


def unit_audit(
    sources: list[str] | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    progress: bool = False,
    include_unmapped: bool = False,
) -> pd.DataFrame:
    """F30: for every homologated cell, the unit the mapped layer gives it against the unit the source prints for it.

    ``sources``: any of ``pemex_annexes``, ``pemex_bdi``, ``pemex_statements``, ``sec`` and ``shcp`` (default all; the SEC and the
    SHCP only when their files are already cached). One row per cell: ``assigned``, ``printed``, ``where`` (the nearest place that
    prints a unit: column, row, heading, unit line, page...), ``verdict`` (``match``, ``mismatch``, ``undecidable``) and
    ``reason``. ``include_unmapped=True`` adds the raw cells of the BDI tables that are not homologated (``pemex_bdi_unmapped``).
    The rule is in ``pypemex.validate.unit_audit``; ``pypemex.validate.unit_audit.summary`` counts it per source.
    """
    known = ("pemex_annexes", "pemex_bdi", "pemex_statements", "sec", "shcp")
    chosen = list(known) if sources is None else list(sources)
    unknown = [s for s in chosen if s not in known]
    if unknown:
        raise ValueError(f"unknown source(s) {unknown}; choose from {list(known)}")
    cache = resolve_cache(cache_dir)
    parts = []
    if "pemex_annexes" in chosen:
        cells, _, mapped = _annex_inputs(cache_dir, refresh)
        parts.append(audit_annexes(cells, mapped))
    if "pemex_bdi" in chosen:
        raw, mapped = _bdi_inputs(cache_dir, refresh, progress)
        parts.append(audit_bdi(raw, mapped))
        if include_unmapped:
            parts.append(audit_bdi_raw(raw, set(ALL_MAPPED_BDI_TABLES)))
    if "pemex_statements" in chosen:
        raw, mapped = _statement_inputs(cache_dir, refresh, progress)
        pages: dict[str, list[str]] = {}

        def page_text(document: str, page: int) -> str:
            if document not in pages:
                files = sorted((cache / "pemex_statements").glob(f"*_{document}")) or sorted((cache / "pemex_statements").glob(f"*{document}"))
                pages[document] = read_pages(files[0]) if files else []
            return pages[document][page - 1] if 0 < page <= len(pages[document]) else ""

        parts.append(audit_statements(raw, mapped, page_text))
    if "sec" in chosen:
        facts_path = companyfacts_path(cache)
        if facts_path.exists():
            facts = extract_facts(load_companyfacts(facts_path))
            parts.append(audit_sec(facts, normalize_facts(facts)))
    if "shcp" in chosen and csv_path(cache).exists():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            mapped = shcp_table(keys=list(SHCP_MAPPED_KEYS), cache_dir=cache_dir)
        parts.append(audit_shcp(mapped, shcp_printed_units(csv_path(cache), mapped)))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=list(AUDIT_COLUMNS))


def coverage(
    sources: list[str] | None = None,
    name: str | None = None,
    email: str | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    progress: bool = False,
) -> pd.DataFrame:
    """Coverage by cells: of the cells with a figure in the raw layer, how many a harmonized concept covers.

    ``sources``: any of ``pemex_annexes``, ``pemex_bdi``, ``pemex_statements``, ``sec`` and ``shcp`` (default all).
    Columns: ``source``, ``scope`` (``source`` = the one figure of the source, ``document`` = its documents; the
    BDI by table code), ``document``, ``unit`` (``cells``; ``facts`` for the SEC and ``rows`` for the SHCP, which
    have no sheets), ``cells`` (in the raw layer), ``normalized`` (cells with an identifier, F24: the annexes, the BDI
    and the audited PDFs; missing for the SEC and the SHCP), ``homologated`` (covered by a concept), ``percent`` (of
    the homologated) and ``normalized_percent``. F29: ``pemex_cells``, ``pemex_homologated`` and ``pemex_percent`` (the SHCP
    row only) give the same share with the rows of Pemex (series ``XKC...``) as the only denominator; ``percent`` keeps the
    whole file as the denominator. A cell counts once however many concepts take it. What counts as a cell and as covered is in
    ``pypemex.validate.cell_coverage``. Everything is read from the raw layers (downloaded once, then cached):
    the whole BDI menu, the audited PDFs and the SHCP file (about 140 MB) are large. The SEC needs ``name`` and
    ``email`` only when its file is not cached; without them it is skipped with a ``UserWarning``.
    """
    known = ("pemex_annexes", "pemex_bdi", "pemex_statements", "sec", "shcp")
    chosen = list(known) if sources is None else list(sources)
    unknown = [s for s in chosen if s not in known]
    if unknown:
        raise ValueError(f"unknown source(s) {unknown}; choose from {list(known)}")
    parts = []
    if "pemex_annexes" in chosen:
        cells, tables, mapped = _annex_inputs(cache_dir, refresh)
        parts.append(add_normalized(annexes_cell_coverage(cells, mapped), annexes_normalized(cells, tables, mapped), "document"))
    if "pemex_bdi" in chosen:
        raw, mapped = _bdi_inputs(cache_dir, refresh, progress)
        parts.append(add_normalized(bdi_cell_coverage(raw, mapped), bdi_normalized(raw, mapped), "table"))
    if "pemex_statements" in chosen:
        raw, mapped = _statement_inputs(cache_dir, refresh, progress)
        parts.append(add_normalized(statements_cell_coverage(raw, mapped), statements_normalized(raw, mapped), "document"))
    if "sec" in chosen:
        facts = _edgar_cached_or_downloaded(name, email, cache_dir, refresh)
        if facts is None:
            warnings.warn("SEC skipped: its file is not cached and no identity is available (name= and email=)",
                          UserWarning, stacklevel=2)
        else:
            parts.append(edgar_cell_coverage(edgar_coverage(facts)))
    if "shcp" in chosen:
        path = fetch_shcp_csv(cache_dir, refresh=refresh)
        total, mapped_rows = count_figures(path, list(SHCP_MAPPED_KEYS))
        pemex_total, pemex_mapped = count_figures_pemex(path, list(SHCP_MAPPED_KEYS))
        parts.append(shcp_cell_coverage(total, mapped_rows, path.name, pemex_total, pemex_mapped))
    return cell_coverage_frame(*parts)
