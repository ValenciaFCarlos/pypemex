"""One pass over an audited-statements PDF: the text of every page, kept in the cache.

Reading a PDF with ``pdfplumber`` is slow (tens of seconds). Every table of the
statements is located by its content, so every table needs the text of the pages.
The text is therefore read once, saved next to the cache keyed by the SHA256 of
the PDF (a changed PDF has another key and is read again), and every table reads
from there.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

TEXT_DIR = "pemex_statements_text"
_FORMAT = 1


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_with_pdfplumber(path: Path) -> list[str]:
    import pdfplumber  # imported here: the rest of the library never needs it

    with pdfplumber.open(path) as pdf:
        return [page.extract_text() or "" for page in pdf.pages]


def text_cache_path(pdf_path: str | Path) -> Path:
    path = Path(pdf_path)
    return path.parent / TEXT_DIR / f"{path.stem}.json"


def read_pages(pdf_path: str | Path) -> list[str]:
    """The text of every page (page 1 is index 0), read once per PDF.

    The cache file holds the SHA256 of the PDF it came from; if the PDF changed
    (or the file is damaged) the text is read again and the file rewritten.
    """
    path = Path(pdf_path)
    digest = _sha256(path)
    cache = text_cache_path(path)
    if cache.exists():
        try:
            saved = json.loads(cache.read_text(encoding="utf-8"))
            if saved.get("format") == _FORMAT and saved.get("sha256") == digest:
                return list(saved["pages"])
        except (ValueError, KeyError, OSError):
            pass
    pages = _read_with_pdfplumber(path)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(
        json.dumps({"format": _FORMAT, "document": path.name, "sha256": digest, "pages": pages}, ensure_ascii=False),
        encoding="utf-8",
    )
    return pages
