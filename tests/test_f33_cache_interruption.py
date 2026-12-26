"""F33: the cache and its manifest survive an interruption in the middle of a write.

No real process is killed and no network is used: the interruption is simulated by making the last step of a write
(the replacement of the temporary file) raise, or by writing by hand what an old, non-atomic write left behind (a line
cut in half, a half-written file), always in the temporary folder of the test.
"""
import json
import os
import socket
import warnings

import pytest

from pypemex.sources.edgar import RateLimiter
from pypemex.sources.manifest import (
    ManifestEntry,
    ManifestWarning,
    append_manifest,
    is_intact,
    read_manifest,
    sha256_file,
    write_atomic,
)
from pypemex.sources.pemex_bdi import fetch_bdi_table, table_url

from test_pemex_bdi import FakeBdi, csv_bytes


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture
def no_wait():
    return RateLimiter(clock=lambda: 0.0, sleep=lambda s: None)


def entry(n):
    return ManifestEntry(f"https://example.org/{n}", "2026-12-26", "0" * 63 + str(n), f"v{n}")


def interrupt(monkeypatch):
    """The process 'dies' when the temporary file is about to replace the real one."""
    def die(src, dst):
        raise KeyboardInterrupt("interrupted in the middle of the write")

    monkeypatch.setattr(os, "replace", die)


# ---- atomic writes ---------------------------------------------------------------------------------------

def test_an_interrupted_file_write_leaves_the_old_file_and_no_temporary(tmp_path, monkeypatch):
    target = tmp_path / "pemex_bdi" / "T.csv"
    write_atomic(target, b"old")
    interrupt(monkeypatch)
    with pytest.raises(KeyboardInterrupt):
        write_atomic(target, b"new content that never arrived")
    monkeypatch.undo()
    assert target.read_bytes() == b"old"
    assert not list(target.parent.glob("*.part"))


def test_an_interrupted_first_write_leaves_no_file_at_all(tmp_path, monkeypatch):
    target = tmp_path / "T.csv"
    interrupt(monkeypatch)
    with pytest.raises(KeyboardInterrupt):
        write_atomic(target, b"new")
    monkeypatch.undo()
    assert not target.exists() and not list(tmp_path.glob("*.part"))


def test_an_interrupted_manifest_append_leaves_the_previous_manifest_unchanged(tmp_path, monkeypatch):
    manifest = tmp_path / "manifest.jsonl"
    append_manifest(manifest, entry(1))
    append_manifest(manifest, entry(2))
    before = manifest.read_bytes()
    interrupt(monkeypatch)
    with pytest.raises(KeyboardInterrupt):
        append_manifest(manifest, entry(3))
    monkeypatch.undo()
    assert manifest.read_bytes() == before
    assert [e.version for e in read_manifest(manifest)] == ["v1", "v2"]
    assert not list(tmp_path.glob("*.part"))


def test_a_leftover_half_written_temporary_does_not_get_in_the_way(tmp_path):
    target = tmp_path / "T.csv"
    (tmp_path / "T.csv.part").write_bytes(b"half of a file that a dead process was writing")
    write_atomic(target, b"complete")
    assert target.read_bytes() == b"complete" and not (tmp_path / "T.csv.part").exists()


# ---- reading a manifest that an interruption damaged -----------------------------------------------------

def test_a_manifest_line_cut_in_half_is_ignored_with_a_warning_and_the_rest_is_read(tmp_path):
    manifest = tmp_path / "manifest.jsonl"
    good = json.dumps(entry(1).__dict__)
    manifest.write_text(good + "\n" + good.replace("1", "2", 1)[:40], encoding="utf-8")   # second line cut by the interruption
    with pytest.warns(ManifestWarning, match="line 2"):
        entries = read_manifest(manifest)
    assert [e.version for e in entries] == ["v1"]


def test_garbage_bytes_and_wrong_fields_in_a_manifest_do_not_raise(tmp_path):
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_bytes(json.dumps(entry(1).__dict__).encode() + b"\n\xff\xfe\x00 not json\n"
                         + b'{"url": "x"}\n' + b"[1, 2]\n" + json.dumps(entry(2).__dict__).encode() + b"\n")
    with pytest.warns(ManifestWarning) as caught:
        entries = read_manifest(manifest)
    assert [e.version for e in entries] == ["v1", "v2"] and len(caught) == 3


def test_an_append_after_a_cut_line_drops_it_with_a_warning_and_does_not_glue_the_new_line_to_it(tmp_path):
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(json.dumps(entry(1).__dict__) + "\n" + '{"url": "https://exa', encoding="utf-8")
    with pytest.warns(ManifestWarning, match="line 2"):
        append_manifest(manifest, entry(2))
    with warnings.catch_warnings():
        warnings.simplefilter("error")   # the manifest reads clean afterwards
        assert [e.version for e in read_manifest(manifest)] == ["v1", "v2"]


def test_a_missing_manifest_is_empty_and_silent(tmp_path):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert read_manifest(tmp_path / "nothing.jsonl") == []


# ---- the fetcher downloads again only what is affected ---------------------------------------------------

def fetch(tmp_path, no_wait, site, code="INDI08", **kwargs):
    return fetch_bdi_table(code, 2019, 2026, cache_dir=tmp_path, opener=site, limiter=no_wait, **kwargs)


def test_a_cut_cache_file_is_downloaded_again(tmp_path, no_wait):
    site = FakeBdi(csv_bytes())
    path = fetch(tmp_path, no_wait, site)
    path.write_bytes(path.read_bytes()[:500])   # what a non-atomic write cut by an interruption leaves
    calls = len(site.calls)
    with pytest.warns(ManifestWarning, match="does not match"):
        again = fetch(tmp_path, no_wait, site)
    assert again.read_bytes() == csv_bytes() and len(site.calls) == calls + 5


def test_an_empty_cache_file_is_downloaded_again(tmp_path, no_wait):
    site = FakeBdi(csv_bytes())
    path = fetch(tmp_path, no_wait, site)
    path.write_bytes(b"")
    with pytest.warns(ManifestWarning, match="empty"):
        fetch(tmp_path, no_wait, site)
    assert path.read_bytes() == csv_bytes()


def test_a_lost_manifest_line_downloads_only_the_file_it_described(tmp_path, no_wait):
    site_a, site_b = FakeBdi(csv_bytes("INDI08")), FakeBdi(csv_bytes("INDI07"))
    fetch(tmp_path, no_wait, site_a, "INDI08")
    fetch(tmp_path, no_wait, site_b, "INDI07")
    manifest = tmp_path / "manifest.jsonl"
    first, second = manifest.read_text(encoding="utf-8").splitlines()
    manifest.write_text(first + "\n" + second[:30], encoding="utf-8")        # the last line is cut: INDI07 lost its line
    a_calls, b_calls = len(site_a.calls), len(site_b.calls)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fetch(tmp_path, no_wait, site_a, "INDI08")                           # registered: read from the cache
        fetch(tmp_path, no_wait, site_b, "INDI07")                           # not registered: downloaded again
    assert len(site_a.calls) == a_calls and len(site_b.calls) == b_calls + 5
    assert any(issubclass(w.category, ManifestWarning) and "line 2" in str(w.message) for w in caught)
    assert any("INDI07" in str(w.message) and "downloaded again" in str(w.message) for w in caught)


def test_the_manifest_is_whole_again_after_the_redownload(tmp_path, no_wait):
    site = FakeBdi(csv_bytes())
    path = fetch(tmp_path, no_wait, site)
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(manifest.read_text(encoding="utf-8")[:30], encoding="utf-8")   # the only line is cut
    with pytest.warns(ManifestWarning):
        fetch(tmp_path, no_wait, site)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        entries = read_manifest(manifest)
    assert [e.url for e in entries] == [table_url("INDI08", 2019, 2026)] and entries[0].sha256 == sha256_file(path)


def test_a_file_placed_by_hand_in_a_clean_manifest_is_trusted(tmp_path, no_wait):
    (tmp_path / "pemex_bdi").mkdir()
    (tmp_path / "pemex_bdi" / "INDI08_annual_2019_2026.csv").write_bytes(csv_bytes())
    site = FakeBdi(csv_bytes())
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        fetch(tmp_path, no_wait, site)
    assert site.calls == []


def test_is_intact_is_false_for_a_missing_file(tmp_path):
    assert is_intact(tmp_path / "manifest.jsonl", "https://example.org/a", tmp_path / "a") is False


# ---- a web page instead of the CSV: validated, retried with a new session, warned ------------------------

class HtmlFirst(FakeBdi):
    """The live site, as seen in F33: the first export requests answer a web page instead of the CSV."""

    def __init__(self, csv, bad_exports):
        super().__init__(csv)
        self.bad_exports, self.heads = bad_exports, 0

    def __call__(self, request, timeout=None):
        if "subAction=exportar" in request.full_url and request.get_method() == "HEAD":
            self.heads += 1
            if self.heads <= self.bad_exports:
                return FakeResponse(b"", {"Content-Type": "text/html;charset=UTF-8", "Content-Length": "900"})
        return super().__call__(request, timeout)


from test_pemex_bdi import FakeResponse  # noqa: E402
from pypemex.sources.pemex_bdi import BdiDownloadError, BdiIncompleteWarning  # noqa: E402


def test_a_web_page_instead_of_the_csv_is_retried_with_a_new_session_and_warned(tmp_path, no_wait):
    site = HtmlFirst(csv_bytes(), bad_exports=2)
    with pytest.warns(BdiIncompleteWarning, match="web page") as caught:
        path = fetch(tmp_path, no_wait, site)
    assert path.read_bytes() == csv_bytes() and len(caught) == 2


def test_a_web_page_every_time_is_refused_after_three_attempts_and_nothing_is_cached(tmp_path, no_wait):
    site = HtmlFirst(csv_bytes(), bad_exports=99)
    with pytest.warns(BdiIncompleteWarning), pytest.raises(BdiDownloadError, match="after 3 attempts"):
        fetch(tmp_path, no_wait, site)
    assert not (tmp_path / "pemex_bdi" / "INDI08_annual_2019_2026.csv").exists() and site.heads == 3


def test_a_table_that_cannot_be_downloaded_makes_the_result_say_it_is_incomplete(tmp_path, no_wait, monkeypatch):
    import pypemex as pm
    import pypemex.api as api

    def broken(code, *a, **k):
        raise BdiDownloadError("the BDI answered a web page")

    monkeypatch.setattr(api, "fetch_bdi_table", broken)
    with pytest.warns(BdiIncompleteWarning, match=r"INCOMPLETE.*INDI08"):
        tables = api._bdi_read_tables(["INDI08"], 1960, 2026, tmp_path, False)
    assert tables["INDI08"].status == "NOT READ" and "not downloaded" in tables["INDI08"].reason
    assert pm is not None
