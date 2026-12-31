"""SHCP adapter (Estadísticas Oportunas de Finanzas Públicas): the open-data CSV "Ingreso, gasto, financiamiento y resultados".

One file (about 140 MB, monthly, 2011 to the last published month) holds every series of the open-data
set; it is rewritten whole each month. Same rules as the other adapters: generic User-Agent
``pypemex/<version>`` (no name, no email), at most 1 request per second, a HEAD before the GET, a cache
and a manifest line with the SHA256. The file is written to disk in blocks, never held in memory.

Detecting a new release costs one HEAD: ``remote_status`` reads ``Last-Modified`` and ``Content-Length``
and ``update_status`` compares them with what the manifest recorded (docs/shcp_discovery.md).
"""
from __future__ import annotations

import hashlib
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from importlib import resources
from pathlib import Path

from pypemex.catalog.shcp import SHCP_PEMEX_SERIES
from pypemex.sources.edgar import RateLimiter
from pypemex.sources.manifest import ManifestEntry, append_manifest, read_manifest
from pypemex.sources.pemex_annexes import MANIFEST_NAME, AnnexDownloadError, resolve_cache, user_agent

CSV_URL = "https://www.secciones.hacienda.gob.mx/work/models/estadisticas_oportunas/datos_abiertos_eopf/ingreso_gasto_finan.csv"
SHCP_HOST = urllib.parse.urlsplit(CSV_URL).hostname
# The SHCP server sends the wrong intermediate certificate (R10 instead of the Let's Encrypt YR2 that signed its
# leaf), so a client cannot build the chain with the system certificates alone (docs: CHANGELOG, SHCP-CERT).
# YR2 is public; it ships as package data and is trusted, in addition to the usual certificates, for this host only.
INTERMEDIATE_PEM = "yr2.pem"
SOURCE_DIR = "shcp"
FILENAME = "ingreso_gasto_finan.csv"
TIMEOUT_SECONDS = 120
CHUNK_BYTES = 1024 * 1024
MAX_BYTES = 500 * 1024 * 1024
ALLOWED_CONTENT_TYPES = ("text/csv",)
FIRST_HEADER_BYTES = b"CICLO,MES,CLAVE_DE_CONCEPTO,"

# Series verified against the data and against published figures (docs/shcp_discovery.md). The first two
# are the SHCP concepts of the dashboard's tooltips (I78, I79). XAB, XAB21 and XAB2120 are sector-wide
# aggregates, not Pemex; Pemex's own sector is 'Petróleos Mexicanos (PEMEX)' (keys XKC...).
SHCP_KEYS = {
    "XAB21": "Ingresos Petroleros del Sector Público",
    "XAB": "Ingresos del Sector Público",
    "XAB2120": "Ingresos Petroleros del Gobierno Federal",
    "XNA0101": "Ingresos Presupuestarios del Gobierno Federal",
    "XAC": "Gasto Neto Pagado del Sector Público",
    "XKC0104": "Ingreso de Finanzas Públicas Ingreso Propio (Pemex)",
}
# F28: every series the library maps: the six above plus the 36 of the unit "Petróleos Mexicanos (PEMEX)" (XKC...).
# The first six keep their published-figure controls (docs/shcp_discovery.md); the 35 new ones are in
# ``pypemex.catalog.shcp`` with a name from a rule and a control only when another published table reproduces them.
SHCP_MAPPED_KEYS = tuple(dict.fromkeys([*SHCP_KEYS, *SHCP_PEMEX_SERIES]))
_VERSION = re.compile(r"^last-modified (\S+); (\d+) bytes$")

_LIMITER = RateLimiter()


class ShcpDownloadError(AnnexDownloadError):
    """The SHCP did not return the file as expected."""


def shcp_ssl_context() -> ssl.SSLContext:
    """The default TLS context (system certificates, verification on) plus the YR2 intermediate."""
    context = ssl.create_default_context()
    pem = resources.files("pypemex.sources").joinpath("certs", INTERMEDIATE_PEM).read_text(encoding="ascii")
    context.load_verify_locations(cadata=pem)
    return context


def ssl_context_for(host: str | None) -> ssl.SSLContext:
    """The SHCP context only for the SHCP host; every other host gets the plain default context."""
    return shcp_ssl_context() if host == SHCP_HOST else ssl.create_default_context()


def _open(request: urllib.request.Request, timeout: float):
    return urllib.request.urlopen(request, timeout=timeout, context=ssl_context_for(request.host.split(":")[0]))


def csv_path(cache_dir: str | Path) -> Path:
    return Path(cache_dir) / SOURCE_DIR / FILENAME


def _call(opener, method: str, limiter):
    limiter.wait()
    request = urllib.request.Request(CSV_URL, method=method, headers={"User-Agent": user_agent()})
    try:
        return opener(request, timeout=TIMEOUT_SECONDS)
    except urllib.error.HTTPError as error:
        raise ShcpDownloadError(f"the SHCP returned HTTP {error.code} for {method} {CSV_URL}") from error
    except urllib.error.URLError as error:
        if isinstance(error.reason, ssl.SSLCertVerificationError):
            raise ShcpDownloadError(
                f"TLS verification of the host {SHCP_HOST} failed ({error.reason}); the connection was NOT made "
                "and verification is never turned off. Update pypemex (pip install -U pypemex): the certificate "
                "it trusts for this host may be outdated."
            ) from error
        raise ShcpDownloadError(f"could not reach the SHCP for {method} {CSV_URL}: {error.reason}") from error


def _iso_utc(http_date: str) -> str:
    try:
        moment = parsedate_to_datetime(http_date)
    except (TypeError, ValueError) as error:
        raise ShcpDownloadError(f"the SHCP sent an unreadable Last-Modified {http_date!r}") from error
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def version_of(last_modified: str, size: int) -> str:
    """The manifest ``version`` of a release: when the SHCP says it changed the file, and its size."""
    return f"last-modified {last_modified}; {size} bytes"


def remote_status(opener: Callable | None = None, limiter: RateLimiter | None = None) -> dict:
    """One HEAD: ``last_modified`` (UTC, ISO), ``size`` (bytes), ``etag`` and ``content_type`` of the file now online."""
    with _call(opener or _open, "HEAD", limiter or _LIMITER) as head:
        kind = (head.headers.get("Content-Type", "") or "").split(";")[0].strip().lower()
        declared, modified = head.headers.get("Content-Length"), head.headers.get("Last-Modified")
        etag = head.headers.get("ETag", "") or ""
    if kind not in ALLOWED_CONTENT_TYPES:
        raise ShcpDownloadError(f"unexpected Content-Type {kind!r} for the SHCP file")
    if declared is None or not 0 < int(declared) <= MAX_BYTES:
        raise ShcpDownloadError(f"unexpected size {declared!r} bytes for the SHCP file")
    if not modified:
        raise ShcpDownloadError("the SHCP did not send Last-Modified")
    return {"last_modified": _iso_utc(modified), "size": int(declared), "etag": etag, "content_type": kind}


def cached_release(cache_dir: str | Path | None = None) -> dict | None:
    """The last release recorded in the manifest for the cached file: version fields, SHA256 and download date, or None."""
    cache = resolve_cache(cache_dir)
    if not csv_path(cache).exists():
        return None
    entries = [e for e in read_manifest(cache / MANIFEST_NAME) if e.url == CSV_URL]
    if not entries:
        return None
    last = entries[-1]
    found = _VERSION.match(last.version)
    return {"last_modified": found.group(1) if found else "", "size": int(found.group(2)) if found else None,
            "sha256": last.sha256, "download_date": last.download_date, "version": last.version}


def update_status(cache_dir: str | Path | None = None, opener: Callable | None = None,
                  limiter: RateLimiter | None = None) -> dict:
    """Compare the file online (one HEAD) with the cached one: ``status`` is 'not cached', 'unchanged' or 'changed'."""
    remote = remote_status(opener, limiter)
    cached = cached_release(cache_dir)
    if cached is None:
        status = "not cached"
    elif (cached["last_modified"], cached["size"]) == (remote["last_modified"], remote["size"]):
        status = "unchanged"
    else:
        status = "changed"
    return {"status": status, "remote": remote, "cached": cached}


def fetch_shcp_csv(
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    opener: Callable | None = None,
    limiter: RateLimiter | None = None,
) -> Path:
    """Return the path of the cached CSV, downloading it (about 140 MB, one HEAD and one GET) only if needed.

    The GET is written to disk in 1 MB blocks while the SHA256 is computed; the size received must equal
    the declared one. A manifest line (url, date, SHA256, version) records the release. The cached file is
    a snapshot: the SHCP rewrites the file every month, use ``refresh=True`` (see ``update_status``).
    """
    cache = resolve_cache(cache_dir)
    target = csv_path(cache)
    if target.exists() and not refresh:
        return target
    opener = opener or _open
    limiter = limiter or _LIMITER
    remote = remote_status(opener, limiter)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".part")
    digest, received = hashlib.sha256(), 0
    try:
        with _call(opener, "GET", limiter) as response, open(temporary, "wb") as handle:
            while chunk := response.read(CHUNK_BYTES):
                if received == 0 and not chunk.startswith(FIRST_HEADER_BYTES):
                    raise ShcpDownloadError("the SHCP file does not start with the expected CSV header")
                received += len(chunk)
                if received > MAX_BYTES:
                    raise ShcpDownloadError("the SHCP file is larger than expected; stopped")
                digest.update(chunk)
                handle.write(chunk)
        if received != remote["size"]:
            raise ShcpDownloadError(f"received {received} bytes, HEAD said {remote['size']}")
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    temporary.replace(target)
    append_manifest(
        cache / MANIFEST_NAME,
        ManifestEntry(url=CSV_URL, download_date=datetime.now(timezone.utc).date().isoformat(),
                      sha256=digest.hexdigest(), version=version_of(remote["last_modified"], remote["size"])),
    )
    return target
