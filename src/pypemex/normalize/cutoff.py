"""``cutoff_date``: the date on which pypemex downloaded the source document of a row.

One rule for every source, read only from what the cache already records (``download_date`` of the document's line
in ``manifest.jsonl``); nothing is fetched and no date is invented. A row whose document has no recorded download
date has ``NaT``. A derived row takes the newest ``cutoff_date`` of the rows it was calculated from.

=================  ===========================================================================================
source             ``cutoff_date``
=================  ===========================================================================================
sec                ``download_date`` of the companyfacts JSON (its file date if the manifest has no line)
pemex_annexes      ``download_date`` of the annex workbook
pemex_statements   ``download_date`` of the PDF
pemex_bdi          ``download_date`` of the table (also the date in its manifest version ``bdi-<code>-<date>``)
shcp               ``download_date`` of the CSV
=================  ===========================================================================================

The date a source was published or closed is not this column: the period is in ``date`` and ``period``, the
publication in ``version``.
"""
from __future__ import annotations

import re

import pandas as pd

_ISO_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def iso_date(text: str | None) -> pd.Timestamp:
    """``text`` as a date (``YYYY-MM-DD``), or NaT if it is empty or not a valid date."""
    try:
        return pd.Timestamp(text) if text else pd.NaT
    except (ValueError, TypeError):
        return pd.NaT


def last_iso_date(text: str | None) -> pd.Timestamp:
    """The last valid ``YYYY-MM-DD`` in ``text`` (a manifest version), or NaT."""
    found = _ISO_DATE.findall(text or "")
    return iso_date("-".join(found[-1])) if found else pd.NaT


def downloaded_on(documents: pd.Series, downloads: dict[str, str] | None) -> pd.Series:
    """``cutoff_date`` of every row: the download date of its document (``downloads``: document -> ISO date), NaT if unknown."""
    dates = {document: iso_date(day) for document, day in (downloads or {}).items()}
    return pd.to_datetime(documents.map(dates), errors="coerce").astype("datetime64[ns]")
