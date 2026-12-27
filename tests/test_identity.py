"""Who asks the SEC: sources list, the question, automatic mode and privacy."""
import gzip
import io
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import pypemex as pm
from pypemex.identity import Identity, IdentityError, sec_identity
from pypemex.schema import validate_frame
from pypemex.sources.edgar import RateLimiter, fetch_companyfacts

NAME = "Test Organization"
EMAIL = "someone-unique-7431" + "@" + "example.org"  # built so no file holds a literal address
REPO = Path(__file__).resolve().parents[1]
# local working folders (ignored by git) are not part of the repository
SKIP_DIRS = {".venv", ".venv_clean", ".venv_f36", ".git", "fase0", "insumos", "__pycache__", ".pytest_cache"}


class FakeTerminal(io.StringIO):
    """Stands in for sys.stdin: a terminal (or not) that answers with the given lines."""

    def __init__(self, answers, interactive=True):
        super().__init__("".join(line + "\n" for line in answers))
        self._interactive = interactive

    def isatty(self):
        return self._interactive


class FakeResponse:
    headers = {"Content-Encoding": "gzip"}

    def __init__(self, body):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_importing_pypemex_prints_nothing_and_asks_nothing():
    result = subprocess.run(
        [sys.executable, "-c", "import pypemex"], input="", capture_output=True, text=True
    )
    assert result.returncode == 0
    assert result.stdout == "" and result.stderr == ""


def test_sources_lists_sec_and_annexes_available_and_the_rest_coming_soon():
    table = pm.sources()
    status = dict(zip(table["key"], table["status"]))
    assert status["sec"] == "available" and status["pemex_annexes"] == "available"
    assert status["bdi"] == "pilot" and status["shcp"] == "pilot"
    assert {status[k] for k in ("banxico", "inegi", "eia")} == {"coming soon"}
    by_key = table.set_index("key")
    assert bool(by_key.loc["sec", "requires_setup"]) is True
    assert bool(by_key.loc["pemex_annexes", "requires_setup"]) is False
    assert by_key.loc["pemex_annexes", "setup"] == "no setup needed"


def test_automatic_mode_without_name_or_email_is_a_clear_error(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "stdin", FakeTerminal([], interactive=False))
    with pytest.raises(IdentityError, match="PYPEMEX_NAME"):
        pm.financials(sources=["sec"], cache_dir=tmp_path)
    with pytest.raises(IdentityError, match="email"):
        pm.financials(sources=["sec"], name=NAME, cache_dir=tmp_path)
    with pytest.raises(IdentityError, match="name"):
        pm.financials(sources=["sec"], email=EMAIL, cache_dir=tmp_path)


def test_email_format_is_validated(monkeypatch):
    monkeypatch.setattr(sys, "stdin", FakeTerminal([], interactive=False))
    with pytest.raises(IdentityError, match="email address"):
        sec_identity(NAME, "not-an-email")


def test_identity_from_environment_builds_the_header(monkeypatch):
    monkeypatch.setenv("PYPEMEX_NAME", NAME)
    monkeypatch.setenv("PYPEMEX_EMAIL", EMAIL)
    monkeypatch.setattr(sys, "stdin", FakeTerminal([], interactive=False))
    assert sec_identity().user_agent == f"{NAME} {EMAIL}"


def test_interactive_question_answered_no_returns_empty_table(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(sys, "stdin", FakeTerminal(["N"]))
    frame = pm.financials(sources=["sec"], cache_dir=tmp_path)
    out = capsys.readouterr().out
    assert "Include data from the SEC? [y/N]" in out
    assert "<your name or organization>" in out
    assert "<an email where the SEC could reach you>" in out
    assert "does not save" in out and "username" not in out.lower()
    assert "Other sources are coming in later versions" in out
    assert frame.empty
    validate_frame(frame)
    assert not any(tmp_path.iterdir())  # nothing was downloaded


def test_default_answer_is_no(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "stdin", FakeTerminal([""]))
    assert pm.financials(sources=["sec"], cache_dir=tmp_path).empty


def test_answer_yes_asks_name_and_email_separately(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", FakeTerminal(["y", NAME, EMAIL]))
    identity = sec_identity()
    out = capsys.readouterr().out
    assert identity == Identity(NAME, EMAIL)
    assert "Enter <your name or organization>" in out
    assert "Enter <an email where the SEC could reach you>" in out


def test_invalid_email_is_asked_again(monkeypatch):
    monkeypatch.setattr(sys, "stdin", FakeTerminal(["y", NAME, "oops", EMAIL]))
    assert sec_identity().email == EMAIL


def test_identity_is_remembered_in_memory_for_the_session(monkeypatch):
    monkeypatch.setattr(sys, "stdin", FakeTerminal(["y", NAME, EMAIL]))
    first = sec_identity()
    monkeypatch.setattr(sys, "stdin", FakeTerminal([]))  # a second question would fail
    assert sec_identity() == first


def test_unknown_or_unready_sources_are_errors(tmp_path):
    with pytest.raises(ValueError, match="unknown"):
        pm.financials(sources=["nope"], cache_dir=tmp_path)
    with pytest.raises(ValueError, match="coming soon"):
        pm.financials(sources=["bdi"], cache_dir=tmp_path)


def _files_containing(root, needle):
    hits = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = Path(folder) / name
            try:
                if needle.encode() in path.read_bytes():
                    hits.append(path)
            except OSError:
                pass
    return hits


def test_email_is_only_in_the_request_header_never_in_cache_or_repo(
    tmp_path, companyfacts_path
):
    requests = []

    def opener(request, timeout=None):
        requests.append(request)
        return FakeResponse(gzip.compress(companyfacts_path.read_bytes()))

    limiter = RateLimiter(clock=lambda: 0.0, sleep=lambda s: None)
    agent = Identity(NAME, EMAIL).user_agent
    fetch_companyfacts(agent, cache_dir=tmp_path, opener=opener, limiter=limiter)
    assert EMAIL in requests[0].get_header("User-agent")  # sent to the SEC, as required...
    assert _files_containing(tmp_path, EMAIL) == []        # ...and written nowhere
    assert _files_containing(tmp_path, NAME) == []
    assert [p for p in _files_containing(REPO, EMAIL) if p != Path(__file__)] == []


def test_no_email_address_in_any_repository_file():
    pattern = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")
    noreply = re.compile(r"[0-9]+\+[A-Za-z0-9-]+@users\.noreply\.github\.com")
    skip = SKIP_DIRS | {".cache", "build", "dist", ".reference_data"}
    hits = []
    for folder, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in skip and not d.startswith(".venv") and not d.endswith(".egg-info")]
        for name in files:
            path = Path(folder) / name
            if path == Path(__file__):
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if path == REPO / ".mailmap":
                text = noreply.sub("", text)  # the .mailmap needs the GitHub noreply address as its key, and only that one
            if pattern.search(text):
                hits.append(str(path.relative_to(REPO)))
    assert hits == []


# ---- default financials(): the SEC is optional when nobody can be asked ------------------

def _stub_annexes(monkeypatch):
    """Replace the annex download so these tests need no cache and no network."""
    import pypemex.api as api
    from pypemex.schema import make_frame

    monkeypatch.setattr(api, "_annexes_financials", lambda *a, **k: make_frame())
    return api


def test_default_without_identity_non_interactive_skips_the_sec_with_a_warning(monkeypatch, tmp_path):
    api = _stub_annexes(monkeypatch)
    monkeypatch.setattr(sys, "stdin", FakeTerminal([], interactive=False))
    monkeypatch.setattr(api, "edgar_raw_facts", lambda *a, **k: pytest.fail("the SEC was contacted"))
    with pytest.warns(UserWarning, match="SEC skipped"):
        frame = pm.financials(cache_dir=tmp_path)
    validate_frame(frame)


def test_explicit_sec_without_identity_non_interactive_is_still_an_error(monkeypatch, tmp_path):
    _stub_annexes(monkeypatch)
    monkeypatch.setattr(sys, "stdin", FakeTerminal([], interactive=False))
    with pytest.raises(IdentityError, match="PYPEMEX_NAME"):
        pm.financials(sources=["sec", "pemex_annexes"], cache_dir=tmp_path)


def test_default_interactive_still_asks_the_question(monkeypatch, tmp_path, capsys, recwarn):
    _stub_annexes(monkeypatch)
    monkeypatch.setattr(sys, "stdin", FakeTerminal(["N"]))
    pm.financials(cache_dir=tmp_path)
    assert "Include data from the SEC? [y/N]" in capsys.readouterr().out
    assert not [w for w in recwarn if "SEC skipped" in str(w.message)]
