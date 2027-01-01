"""The ``version`` of the statements rows with a COLD cache: the manifest is read after the PDF is downloaded. No network."""
import socket

import pytest

import pypemex as pm
from pypemex import api
from pypemex.sources.pemex_annexes import _register
from pypemex.sources.pemex_statements import StatementLink

VERSION = "statements-2024-test-version"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


def test_statement_tables_get_the_version_registered_by_the_download_on_a_cold_cache(tmp_path, monkeypatch):
    link = StatementLink("https://example.invalid/doc.pdf", "doc.pdf", 2024)
    downloads = []

    def fake_fetch(found, cache_dir=None, refresh=False, **kwargs):  # what the real one does: write the file, then register it
        target = tmp_path / "doc.pdf"
        target.write_bytes(b"%PDF-")
        _register(tmp_path, found.url, target, VERSION)
        downloads.append(found.url)
        return target

    seen = {}
    monkeypatch.setattr(api, "list_statements", lambda *a, **k: [link])
    monkeypatch.setattr(api, "fetch_statement", fake_fetch)
    monkeypatch.setattr(api, "extract_statement_tables", lambda *a, **k: ([], {}))
    monkeypatch.setattr(api, "normalize_cells", lambda cells, versions, downloads_: seen.update(versions=dict(versions), days=dict(downloads_)))

    assert not (tmp_path / "manifest.jsonl").exists()  # cold: nothing registered yet
    pm.pemex_statement_tables(years=[2024], cache_dir=tmp_path)
    assert downloads == [link.url]
    assert seen["versions"] == {"doc.pdf": VERSION}
    assert set(seen["days"]) == {"doc.pdf"}  # the download date comes from the same manifest line
