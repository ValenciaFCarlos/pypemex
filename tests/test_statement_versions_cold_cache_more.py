"""The ``version`` of the horizon and raw-layer rows with a COLD cache: the manifest is read after the PDF is downloaded. No network."""
import socket
from dataclasses import dataclass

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


@dataclass(frozen=True)
class Doc:
    document: str = ""


def _cold_download(tmp_path, monkeypatch):
    link = StatementLink("https://example.invalid/doc.pdf", "doc.pdf", 2024)

    def fake_fetch(found, cache_dir=None, refresh=False, **kwargs):  # write the file, then register it (as the real one does)
        target = tmp_path / "doc.pdf"
        target.write_bytes(b"%PDF-")
        _register(tmp_path, found.url, target, VERSION)
        return target

    monkeypatch.setattr(api, "list_statements", lambda *a, **k: [link])
    monkeypatch.setattr(api, "fetch_statement", fake_fetch)
    assert not (tmp_path / "manifest.jsonl").exists()  # cold: nothing registered yet


def test_horizon_gets_the_version_registered_by_the_download_on_a_cold_cache(tmp_path, monkeypatch):
    _cold_download(tmp_path, monkeypatch)
    seen = {}
    monkeypatch.setattr(api, "find_debt_maturity_horizon", lambda path: Doc())
    monkeypatch.setattr(api, "normalize_horizon", lambda tables, versions, downloads: seen.update(versions=dict(versions), days=dict(downloads)))
    pm.pemex_debt_maturity_horizon(years=[2024], cache_dir=tmp_path)
    assert seen["versions"] == {"doc.pdf": VERSION}
    assert set(seen["days"]) == {"doc.pdf"}


def test_raw_reads_get_the_version_registered_by_the_download_on_a_cold_cache(tmp_path, monkeypatch):
    _cold_download(tmp_path, monkeypatch)
    monkeypatch.setattr(api, "read_raw_pdf", lambda path, progress=None: Doc())
    reads, versions = api._statement_raw_reads([2024], tmp_path, False, False)
    assert len(reads) == 1
    assert versions == {"doc.pdf": VERSION}
