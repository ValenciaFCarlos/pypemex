"""Pemex audited financial statements adapter: download the PDFs listed on pemex.com.

The same results page that lists the annexes lists, per year, the link
"Estados Financieros Consolidados Dictaminados" (audited consolidated financial
statements, PDF). File names are not uniform (``E.F. Consolidados 2025.pdf``,
``efd_2024.pdf``, ``PetroleosMexicanos_efc2023.pdf``...), so the links are READ
from the page, never built from a pattern; the year is the tab the link sits in.
Same rules as the annexes: generic User-Agent ``pypemex/<version>``, at most 1
request per second, a HEAD before every GET, a cache, and a manifest line with
the SHA256 of every download. No user identity is needed.
"""
from __future__ import annotations

import html
import re
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from pypemex.sources.edgar import RateLimiter
from pypemex.sources.manifest import is_intact
from pypemex.sources.pemex_annexes import (
    MANIFEST_NAME,
    AnnexDownloadError,
    _absolute,
    _open,
    _register,
    _write,
    fetch_page,
    resolve_cache,
)

STATEMENTS_DIR = "pemex_statements"
STATEMENTS_TEXT = "estados financieros consolidados dictaminados"
ALLOWED_CONTENT_TYPES = ("application/pdf",)
MAX_BYTES = 80 * 1024 * 1024
_MAGIC = b"%PDF-"

_LIMITER = RateLimiter()

_TAB = re.compile(r'<div id="tab-(\d{4})-a"')
_ANCHOR = re.compile(r"""<a\b[^>]*?href=["']([^"']+?\.pdf)["'][^>]*>(.*?)</a>""", re.I | re.S)


class StatementDownloadError(AnnexDownloadError):
    """pemex.com did not return a financial-statements PDF as expected."""


@dataclass(frozen=True)
class StatementLink:
    """The audited financial statements of one year, as listed on the page."""

    url: str       # absolute, percent-encoded
    filename: str  # decoded, e.g. "E.F. Consolidados 2025.pdf"
    year: int      # the year of the tab the link sits in (the fiscal year)


def parse_statement_links(page_html: str) -> list[StatementLink]:
    """Every audited-financial-statements PDF linked from the results page, with its year.

    The year comes from the annual tab (``tab-YYYY-a``) that contains the link.
    """
    tabs = [(m.start(), int(m.group(1))) for m in _TAB.finditer(page_html)]
    found: dict[str, StatementLink] = {}
    for match in _ANCHOR.finditer(page_html):
        text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", match.group(2)))).strip().lower()
        if not text.startswith(STATEMENTS_TEXT):
            continue
        year = next((y for start, y in reversed(tabs) if start < match.start()), None)
        if year is None:
            continue
        url = _absolute(match.group(1))
        found.setdefault(url, StatementLink(url, _filename(url), year))
    return sorted(found.values(), key=lambda link: link.year, reverse=True)


def _filename(url: str) -> str:
    import urllib.parse

    return urllib.parse.unquote(url.rsplit("/", 1)[-1])


def list_statements(
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    opener: Callable = urllib.request.urlopen,
    limiter: RateLimiter | None = None,
) -> list[StatementLink]:
    """The audited statements listed on pemex.com (links read from the cached results page)."""
    path = fetch_page(cache_dir, refresh=refresh, opener=opener, limiter=limiter or _LIMITER)
    return parse_statement_links(path.read_text(encoding="utf-8", errors="replace"))


def _open_pdf(opener, url, method, limiter, what):
    """The annex helper, with its errors as the statements' own error type."""
    try:
        return _open(opener, url, method, limiter, what)
    except StatementDownloadError:
        raise
    except AnnexDownloadError as error:
        raise StatementDownloadError(str(error)) from error


def statement_path(cache_dir: str | Path, link: StatementLink) -> Path:
    return Path(cache_dir) / STATEMENTS_DIR / f"{link.year}_{link.filename}"


def _check_head(link: StatementLink, headers) -> str:
    content_type = (headers.get("Content-Type", "") or "").split(";")[0].strip().lower()
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise StatementDownloadError(f"unexpected Content-Type {content_type!r} for {link.url}")
    length = headers.get("Content-Length")
    if length is not None and not 0 < int(length) <= MAX_BYTES:
        raise StatementDownloadError(f"unexpected size {length} bytes for {link.url}")
    from email.utils import parsedate_to_datetime

    modified = headers.get("Last-Modified", "") or ""
    try:
        return parsedate_to_datetime(modified).date().isoformat() if modified else ""
    except (TypeError, ValueError):
        return ""


def fetch_statement(
    link: StatementLink,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    opener: Callable = urllib.request.urlopen,
    limiter: RateLimiter | None = None,
) -> Path:
    """Return the path of a cached statements PDF, downloading it only if it is not cached.

    A HEAD request confirms type and size first; the body is checked against
    the declared size and the ``%PDF-`` signature; the download adds a line to
    ``<cache_dir>/manifest.jsonl`` (url, date, SHA256, version).
    """
    cache = resolve_cache(cache_dir)
    target = statement_path(cache, link)
    if not refresh and is_intact(cache / MANIFEST_NAME, link.url, target):
        return target
    limiter = limiter or _LIMITER
    with _open_pdf(opener, link.url, "HEAD", limiter, "HEAD of") as head:
        modified = _check_head(link, head.headers)
    with _open_pdf(opener, link.url, "GET", limiter, "GET of") as response:
        body = response.read()
    declared = head.headers.get("Content-Length")
    if declared is not None and len(body) != int(declared):
        raise StatementDownloadError(f"{link.url}: received {len(body)} bytes, HEAD said {declared}")
    if not body.startswith(_MAGIC):
        raise StatementDownloadError(f"{link.url} is not a PDF (bad file signature)")
    _write(target, body)
    _register(cache, link.url, target, f"statements-{link.year}-{modified or 'undated'}")
    return target


__all__ = [
    "StatementDownloadError",
    "StatementLink",
    "fetch_statement",
    "list_statements",
    "parse_statement_links",
    "statement_path",
]
