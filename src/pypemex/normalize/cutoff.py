"""``cutoff_date``: the date up to which the source of a row was published or downloaded ("data as of").

One rule per source, read only from what the row already carries (document name, manifest version, filing
date); nothing is fetched and no date is invented. A row whose source gives no date has ``NaT``.

=================  ===========================================================================================
source             ``cutoff_date``
=================  ===========================================================================================
sec                filing date of the accession (``filed``, the same date the ``version`` column holds)
pemex_annexes      closing date of the annex's period (``4T25D`` -> 2025-12-31; ``101231_...`` -> 2010-12-31)
pemex_statements   31 December of the fiscal year of the PDF
pemex_bdi          download date of the table (manifest version ``bdi-<code>-<date>``)
shcp               last month the file holds (its ``PERIODO_FINAL``), at month end
=================  ===========================================================================================
"""
from __future__ import annotations

import re

import pandas as pd

_ISO_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
_ANNEX_QUARTER = re.compile(r"(\d)T[_ ]?(\d{2})", re.I)
_ANNEX_DATE = re.compile(r"^(\d{2})(\d{2})(\d{2})_")
_FISCAL_YEAR = re.compile(r"(?<!\d)(20\d{2})(?!\d)")


def _valid(year: int, month: int, day: int) -> pd.Timestamp:
    try:
        return pd.Timestamp(year=year, month=month, day=day)
    except ValueError:
        return pd.NaT


def last_iso_date(text: str | None) -> pd.Timestamp:
    """The last ``YYYY-MM-DD`` in ``text`` (a manifest version or a filing date), or NaT."""
    found = _ISO_DATE.findall(text or "")
    return _valid(*(int(p) for p in found[-1])) if found else pd.NaT


def annex_cutoff(document: str) -> pd.Timestamp:
    """Closing date of the period an annex workbook reports, from its file name, or NaT if the name has none."""
    quarter = _ANNEX_QUARTER.search(document)
    if quarter:
        return pd.Timestamp(year=2000 + int(quarter.group(2)), month=int(quarter.group(1)) * 3, day=1) + pd.offsets.MonthEnd(0)
    dated = _ANNEX_DATE.match(document)
    return _valid(2000 + int(dated.group(1)), int(dated.group(2)), int(dated.group(3))) if dated else pd.NaT


def statement_cutoff(document: str, version: str = "") -> pd.Timestamp:
    """31 December of the fiscal year of an audited-statements PDF (from its name, else from ``statements-<year>-...``)."""
    year = _FISCAL_YEAR.search(document) or re.match(r"statements-(\d{4})-", version or "")
    return pd.Timestamp(year=int(year.group(1)), month=12, day=31) if year else pd.NaT


def month_end(period: str) -> pd.Timestamp:
    """Last day of a ``YYYY-MM`` month, or NaT."""
    found = re.fullmatch(r"(\d{4})-(\d{2})", period or "")
    if not found:
        return pd.NaT
    start = _valid(int(found.group(1)), int(found.group(2)), 1)
    return start + pd.offsets.MonthEnd(0) if start is not pd.NaT else pd.NaT
