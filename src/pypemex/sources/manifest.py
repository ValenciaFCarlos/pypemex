"""Source manifest: every downloaded document is registered here.

Without a manifest there is no reproducibility.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, astuple, dataclass, fields
from pathlib import Path

_CHUNK_SIZE = 1024 * 1024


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


def append_manifest(path: str | Path, entry: ManifestEntry) -> None:
    """Append one entry to the manifest file (JSON Lines, one entry per line)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")


def read_manifest(path: str | Path) -> list[ManifestEntry]:
    """Read every entry of a manifest file; a missing file is an empty manifest."""
    path = Path(path)
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as handle:
        return [ManifestEntry(**json.loads(line)) for line in handle if line.strip()]
