"""SEC EDGAR adapter: download the XBRL "companyfacts" JSON of Pemex.

SEC rules this module follows (https://www.sec.gov/about/developer-resources):
declare a User-Agent with a name and a contact email, send no more than 10
requests per second (this module sends at most 1 per second) and accept gzip.
"""
from __future__ import annotations

import gzip
import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from pypemex.sources.manifest import ManifestEntry, append_manifest, sha256_file

PEMEX_CIK = 932782
COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
CACHE_DIR_ENV = "PYPEMEX_CACHE_DIR"
MIN_INTERVAL_SECONDS = 1.0
TIMEOUT_SECONDS = 60
MANIFEST_NAME = "manifest.jsonl"


class EdgarDownloadError(RuntimeError):
    """The SEC did not return the file."""


class RateLimiter:
    """Wait so that two calls to ``wait`` are at least ``min_interval`` seconds apart."""

    def __init__(
        self,
        min_interval: float = MIN_INTERVAL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.min_interval = min_interval
        self._clock = clock
        self._sleep = sleep
        self._last: float | None = None

    def wait(self) -> None:
        if self._last is not None:
            remaining = self.min_interval - (self._clock() - self._last)
            if remaining > 0:
                self._sleep(remaining)
        self._last = self._clock()


_DEFAULT_LIMITER = RateLimiter()


def default_cache_dir() -> Path:
    """Cache folder: ``PYPEMEX_CACHE_DIR`` or ``~/.cache/pypemex`` (outside any repo)."""
    env = os.environ.get(CACHE_DIR_ENV)
    return Path(env) if env else Path.home() / ".cache" / "pypemex"


def companyfacts_path(cache_dir: str | Path, cik: int = PEMEX_CIK) -> Path:
    return Path(cache_dir) / "sec_edgar" / f"companyfacts_CIK{cik:010d}.json"


def fetch_companyfacts(
    user_agent: str,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    cik: int = PEMEX_CIK,
    opener: Callable = urllib.request.urlopen,
    limiter: RateLimiter | None = None,
) -> Path:
    """Return the path of the raw companyfacts JSON, downloading it only if needed.

    A file already in the cache is never downloaded again unless ``refresh=True``.
    ``user_agent`` is the SEC header ``"<name> <email>"`` (see ``pypemex.identity``);
    it is only placed in the request header, never stored. Each download is registered in ``<cache_dir>/manifest.jsonl``.
    """
    agent = user_agent.strip()
    if not agent:
        raise ValueError("user_agent is required by the SEC: '<name> <email>'")
    cache = Path(cache_dir) if cache_dir is not None else default_cache_dir()
    target = companyfacts_path(cache, cik)
    if target.exists() and not refresh:
        return target

    url = COMPANYFACTS_URL.format(cik=cik)
    request = urllib.request.Request(
        url, headers={"User-Agent": agent, "Accept-Encoding": "gzip"}
    )
    (limiter or _DEFAULT_LIMITER).wait()
    try:
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read()
            encoding = response.headers.get("Content-Encoding", "") or ""
    except urllib.error.HTTPError as error:
        hint = " (the SEC rejected the User-Agent or the rate)" if error.code == 403 else ""
        raise EdgarDownloadError(f"SEC returned HTTP {error.code} for {url}{hint}") from error
    except urllib.error.URLError as error:
        raise EdgarDownloadError(f"could not reach the SEC at {url}: {error.reason}") from error
    if encoding.lower() == "gzip":
        body = gzip.decompress(body)
    json.loads(body)  # fail now, not later, if the body is not JSON

    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".part")
    temporary.write_bytes(body)
    temporary.replace(target)

    today = datetime.now(timezone.utc).date().isoformat()
    append_manifest(
        cache / MANIFEST_NAME,
        ManifestEntry(
            url=url,
            download_date=today,
            sha256=sha256_file(target),
            version=f"companyfacts-{today}",
        ),
    )
    return target


def load_companyfacts(path: str | Path) -> dict:
    """Read a companyfacts JSON file."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)
