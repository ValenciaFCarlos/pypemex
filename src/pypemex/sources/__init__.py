"""Source adapters: one per source (download and register in the manifest)."""
from pypemex.sources.manifest import (
    MANIFEST_FIELDS,
    ManifestEntry,
    append_manifest,
    read_manifest,
    sha256_file,
)

__all__ = [
    "MANIFEST_FIELDS",
    "ManifestEntry",
    "append_manifest",
    "read_manifest",
    "sha256_file",
]
