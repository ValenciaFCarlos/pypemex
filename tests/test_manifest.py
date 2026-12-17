import hashlib

from pypemex.sources import MANIFEST_FIELDS, ManifestEntry, sha256_file


def test_sha256_of_small_file(tmp_path):
    content = b"pypemex test file\n"
    path = tmp_path / "small.txt"
    path.write_bytes(content)
    assert sha256_file(path) == hashlib.sha256(content).hexdigest()


def test_sha256_of_empty_file(tmp_path):
    path = tmp_path / "empty.bin"
    path.write_bytes(b"")
    assert sha256_file(path) == (
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )


def test_manifest_schema():
    assert MANIFEST_FIELDS == ("url", "download_date", "sha256", "version")
    entry = ManifestEntry("https://example.org/a.pdf", "2026-12-17", "00", "1")
    assert entry.as_tuple() == ("https://example.org/a.pdf", "2026-12-17", "00", "1")
