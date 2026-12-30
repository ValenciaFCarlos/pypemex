"""Pemex annexes adapter: download the Excel annexes listed on pemex.com.

The investor-relations page lists the annexes. Their names are not uniform
(``Anexos 4T25D.xls``, ``Anexos 4T23_D.xlsx``, ``Anexos 4T22D.xls``...), so the
links are READ from the page, never built from a pattern. No user identity is
needed. Rules followed: generic User-Agent ``pypemex/<version>`` (no name, no
email), at most 1 request per second, a HEAD before every GET to confirm type
and size, and a cache so a file is never downloaded twice.
"""
from __future__ import annotations

import html
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from pypemex.sources.edgar import RateLimiter, default_cache_dir
from pypemex.sources.manifest import ManifestEntry, append_manifest, is_intact, sha256_file, write_atomic

SITE_URL = "https://www.pemex.com"
PAGE_URL = f"{SITE_URL}/ri/finanzas/Paginas/resultados.aspx"
MANIFEST_NAME = "manifest.jsonl"
SOURCE_DIR = "pemex_annexes"
TIMEOUT_SECONDS = 120
MAX_BYTES = 50 * 1024 * 1024

ALLOWED_CONTENT_TYPES = (
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/octet-stream",
)
# First bytes of a real workbook: an OLE2 container or a bare BIFF8 stream (.xls), a ZIP container (.xlsx).
# Anexo_1T16.xls is published as a ZIP (xlsx) workbook under an .xls name, so .xls accepts both families.
_MAGIC = {".xls": (b"\xd0\xcf\x11\xe0", b"\x09\x08", b"PK"), ".xlsx": (b"PK",)}

_LIMITER = RateLimiter()


class AnnexDownloadError(RuntimeError):
    """pemex.com did not return the page or a file as expected."""


@dataclass(frozen=True)
class AnnexLink:
    """One annex workbook listed on the page."""

    url: str          # absolute, percent-encoded
    filename: str     # decoded, e.g. "Anexos 4T25D.xls"
    kind: str         # "annual" (audited, "Resultados anuales") or "quarterly"
    year: int | None  # None when the file name gives no year
    quarter: int | None

    @property
    def suffix(self) -> str:
        return Path(self.filename).suffix.lower()


def user_agent() -> str:
    """Generic User-Agent: the library and its version, nothing personal."""
    from pypemex import __version__

    return f"pypemex/{__version__}"


# ---- reading the links from the page ------------------------------------------

_PUSH = re.compile(
    r"RESULTS_ARRAY\.push\(\{\s*type:\s*'anexo_xls'\s*,\s*year:\s*(\d{4})\s*,"
    r"\s*quarter:\s*(\d)\s*,\s*url:\s*'([^']+)'",
)
_ANCHOR = re.compile(r"""<a\b[^>]*?href=["']([^"']+?\.xlsx?)["']""", re.I)
_QUARTER_YEAR = re.compile(r"([1-4])T[_ ]?(\d{2})", re.I)
_DATE_PREFIX = re.compile(r"^(\d{2})(\d{2})(\d{2})_")


def _absolute(href: str) -> str:
    href = html.unescape(href).strip()
    absolute = urllib.parse.urljoin(SITE_URL + "/", href)
    return urllib.parse.quote(urllib.parse.unquote(absolute), safe=":/?&=%")


def _period_from_name(filename: str) -> tuple[int | None, int | None]:
    """Year and quarter read from a file name such as ``Anexos 4T25D.xls``."""
    match = _QUARTER_YEAR.search(filename)
    if match:
        return 2000 + int(match.group(2)), int(match.group(1))
    match = _DATE_PREFIX.match(filename)  # e.g. 161231_tablas_e.xls
    if match:
        return 2000 + int(match.group(1)), (int(match.group(2)) - 1) // 3 + 1
    return None, None


def parse_annex_links(page_html: str) -> list[AnnexLink]:
    """Every annex workbook (.xls/.xlsx) linked from the results page.

    The page holds two lists: quarterly reports in a script array
    (``RESULTS_ARRAY``) and the audited annual annexes as plain links.
    """
    found: dict[str, AnnexLink] = {}
    for year, quarter, href in _PUSH.findall(page_html):
        url = _absolute(href)
        filename = urllib.parse.unquote(url.rsplit("/", 1)[-1])
        found.setdefault(
            url, AnnexLink(url, filename, "quarterly", int(year), int(quarter))
        )
    for href in _ANCHOR.findall(page_html):
        url = _absolute(href)
        if url in found:
            continue
        filename = urllib.parse.unquote(url.rsplit("/", 1)[-1])
        kind = "annual" if "/Resultados%20anuales/" in url else "quarterly"
        year, quarter = _period_from_name(filename)
        found[url] = AnnexLink(url, filename, kind, year, quarter)
    return list(found.values())


# ---- download -----------------------------------------------------------------

def _request(url: str, method: str) -> urllib.request.Request:
    return urllib.request.Request(url, method=method, headers={"User-Agent": user_agent()})


def _open(opener, url: str, method: str, limiter, what: str):
    limiter.wait()
    try:
        return opener(_request(url, method), timeout=TIMEOUT_SECONDS)
    except urllib.error.HTTPError as error:
        raise AnnexDownloadError(f"pemex.com returned HTTP {error.code} for {what} {url}") from error
    except urllib.error.URLError as error:
        raise AnnexDownloadError(f"could not reach pemex.com for {what} {url}: {error.reason}") from error


def resolve_cache(cache_dir: str | Path | None) -> Path:
    return Path(cache_dir) if cache_dir is not None else default_cache_dir()


def annex_path(cache_dir: str | Path, link: AnnexLink) -> Path:
    return Path(cache_dir) / SOURCE_DIR / link.filename


def _register(cache: Path, url: str, path: Path, version: str) -> None:
    append_manifest(
        cache / MANIFEST_NAME,
        ManifestEntry(
            url=url,
            download_date=datetime.now(timezone.utc).date().isoformat(),
            sha256=sha256_file(path),
            version=version,
        ),
    )


def _write(path: Path, body: bytes) -> None:
    write_atomic(path, body)


def fetch_page(
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    opener: Callable = urllib.request.urlopen,
    limiter: RateLimiter | None = None,
) -> Path:
    """Return the path of the cached results page, downloading it only if needed."""
    cache = resolve_cache(cache_dir)
    target = cache / SOURCE_DIR / "resultados_page.html"
    if not refresh and is_intact(cache / MANIFEST_NAME, PAGE_URL, target):
        return target
    with _open(opener, PAGE_URL, "GET", limiter or _LIMITER, "the page") as response:
        body = response.read()
    _write(target, body)
    _register(cache, PAGE_URL, target, f"page-{datetime.now(timezone.utc).date().isoformat()}")
    return target


def list_annexes(
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    opener: Callable = urllib.request.urlopen,
    limiter: RateLimiter | None = None,
) -> list[AnnexLink]:
    """The annex workbooks listed on pemex.com (links read from the page)."""
    path = fetch_page(cache_dir, refresh=refresh, opener=opener, limiter=limiter)
    return parse_annex_links(path.read_text(encoding="utf-8", errors="replace"))


def _check_head(link: AnnexLink, headers) -> str:
    """Validate type and size from the HEAD answer; return the Last-Modified date or ''."""
    content_type = (headers.get("Content-Type", "") or "").split(";")[0].strip().lower()
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise AnnexDownloadError(f"unexpected Content-Type {content_type!r} for {link.url}")
    length = headers.get("Content-Length")
    if length is not None and not 0 < int(length) <= MAX_BYTES:
        raise AnnexDownloadError(f"unexpected size {length} bytes for {link.url}")
    modified = headers.get("Last-Modified", "") or ""
    try:
        return parsedate_to_datetime(modified).date().isoformat() if modified else ""
    except (TypeError, ValueError):
        return ""


def fetch_annex(
    link: AnnexLink,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    opener: Callable = urllib.request.urlopen,
    limiter: RateLimiter | None = None,
) -> Path:
    """Return the path of a cached annex, downloading it only if it is not cached.

    A HEAD request confirms the type and the size first. The body is checked
    against the declared size and the file signature. Each download adds a line
    to ``<cache_dir>/manifest.jsonl`` (url, date, SHA256, version).
    """
    cache = resolve_cache(cache_dir)
    target = annex_path(cache, link)
    if not refresh and is_intact(cache / MANIFEST_NAME, link.url, target):
        return target
    limiter = limiter or _LIMITER
    with _open(opener, link.url, "HEAD", limiter, "HEAD of") as head:
        modified = _check_head(link, head.headers)
    with _open(opener, link.url, "GET", limiter, "GET of") as response:
        body = response.read()
    declared = head.headers.get("Content-Length")
    if declared is not None and len(body) != int(declared):
        raise AnnexDownloadError(f"{link.url}: received {len(body)} bytes, HEAD said {declared}")
    if not body.startswith(_MAGIC.get(link.suffix, (b"",))):
        raise AnnexDownloadError(f"{link.url} is not a {link.suffix} workbook (bad file signature)")
    _write(target, body)
    stem = Path(link.filename).stem
    _register(cache, link.url, target, f"{stem}-{modified or 'undated'}")
    return target
