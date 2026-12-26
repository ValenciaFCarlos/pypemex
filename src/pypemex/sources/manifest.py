"""Source manifest: every downloaded document is registered here.

Without a manifest there is no reproducibility.
"""
from __future__ import annotations

import hashlib
import json
import os
import warnings
from dataclasses import asdict, astuple, dataclass, fields
from pathlib import Path

_CHUNK_SIZE = 1024 * 1024


class ManifestWarning(UserWarning):
    """The cache or its manifest was found damaged; the affected file is downloaded again."""


@dataclass(frozen=True)
class ManifestEntry:
    """One downloaded document."""

    url: str
    download_date: str  # ISO date, e.g. "2026-12-17"
    sha256: str
    version: str

    def as_tuple(self) -> tuple[str, ...]:
        return astuple(self)


MANIFEST_FIELDS = tuple(f.name for f in fields(ManifestEntry))


def sha256_file(path: str | Path) -> str:
    """Return the SHA256 hex digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(_CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def write_atomic(path: str | Path, body: bytes) -> None:
    """Write ``body`` to ``path`` so that an interruption leaves the old file or the new one, never half of it.

    The bytes go to ``<name>.part`` (flushed to disk), which then replaces the target in one step.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".part")
    try:
        with open(temporary, "wb") as handle:
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def append_manifest(path: str | Path, entry: ManifestEntry) -> None:
    """Add one entry to the manifest file (JSON Lines, one entry per line), atomically.

    The whole manifest is rewritten through a temporary file and replaced in one step, so an interruption
    leaves the previous manifest, not a torn line. A line that cannot be read (cut by an older, non-atomic
    write) is dropped in that rewrite, with a ``ManifestWarning``: it holds nothing that can be recovered, and
    the file it described is downloaded again the next time it is asked for.
    """
    path = Path(path)
    kept = []
    for number, raw in enumerate(path.read_bytes().splitlines() if path.exists() else [], start=1):
        if not raw.strip():
            continue
        try:
            ManifestEntry(**json.loads(raw.decode("utf-8")))
        except (ValueError, TypeError):
            warnings.warn(f"{path.name} line {number} is incomplete or corrupt and was dropped", ManifestWarning, stacklevel=2)
            continue
        kept.append(raw)
    kept.append(json.dumps(asdict(entry), ensure_ascii=False).encode("utf-8"))
    write_atomic(path, b"\n".join(kept) + b"\n")


def _read_lines(path: Path) -> tuple[list[ManifestEntry], int]:
    """The readable entries of a manifest and the number of lines that could not be read (each one warned)."""
    if not path.exists():
        return [], 0
    entries, skipped = [], 0
    text = path.read_bytes().decode("utf-8", errors="replace")
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            entries.append(ManifestEntry(**json.loads(line)))
        except (ValueError, TypeError):
            skipped += 1
            warnings.warn(f"{path.name} line {number} is incomplete or corrupt and was ignored; "
                          "the file it described will be downloaded again", ManifestWarning, stacklevel=3)
    return entries, skipped


def read_manifest(path: str | Path) -> list[ManifestEntry]:
    """Read every entry of a manifest file; a missing file is an empty manifest.

    A line that is not a complete entry (cut by an interruption, corrupted, not UTF-8) is skipped with a
    ``ManifestWarning`` naming the line; the file it described is then not registered, and the fetchers
    download that file again (``is_intact``).
    """
    return _read_lines(Path(path))[0]


def is_intact(manifest_path: str | Path, url: str, target: str | Path) -> bool:
    """True when ``target`` is a cached file that can be trusted, False when its fetcher must download it again.

    Not intact: the file is missing or empty; its SHA256 is not the one of the last manifest line for ``url`` (it was
    cut or changed); or it has no line and the manifest has lines that could not be read (the lost line may have been
    its own). A file with no line in a manifest that reads cleanly (placed by hand) is trusted. Only that one file is
    affected; the reason goes out as a ``ManifestWarning``.
    """
    target = Path(target)
    if not target.exists():
        return False
    if target.stat().st_size == 0:
        warnings.warn(f"{target.name} in the cache is empty; it will be downloaded again", ManifestWarning, stacklevel=2)
        return False
    entries, skipped = _read_lines(Path(manifest_path))
    recorded = [e for e in entries if e.url == url]
    if not recorded:
        if skipped:
            warnings.warn(f"{target.name} has no readable manifest line; it will be downloaded again",
                          ManifestWarning, stacklevel=2)
        return not skipped
    if sha256_file(target) != recorded[-1].sha256:
        warnings.warn(f"{target.name} does not match its manifest SHA256 (cut or changed); it will be downloaded again",
                      ManifestWarning, stacklevel=2)
        return False
    return True
