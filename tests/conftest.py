import os
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
# Identity given by the user for real-network runs, captured before tests clear the environment.
REAL_IDENTITY = {k: os.environ.get(k) for k in ("PYPEMEX_NAME", "PYPEMEX_EMAIL")}


@pytest.fixture
def real_identity(monkeypatch):
    """For network tests: restore the identity from the real environment, or skip."""
    if not all(REAL_IDENTITY.values()):
        pytest.skip("set PYPEMEX_NAME and PYPEMEX_EMAIL to run the SEC network test")
    for key, value in REAL_IDENTITY.items():
        monkeypatch.setenv(key, value)


def pytest_collection_modifyitems(config, items):
    """Skip tests marked ``network`` unless PYPEMEX_RUN_NETWORK=1."""
    if os.environ.get("PYPEMEX_RUN_NETWORK") == "1":
        return
    skip = pytest.mark.skip(reason="network test: set PYPEMEX_RUN_NETWORK=1 to run")
    for item in items:
        if "network" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def clean_identity(monkeypatch):
    """No test sees a real identity: clear the environment and the session memory."""
    from pypemex.identity import reset_session

    monkeypatch.delenv("PYPEMEX_NAME", raising=False)
    monkeypatch.delenv("PYPEMEX_EMAIL", raising=False)
    reset_session()
    yield
    reset_session()


@pytest.fixture
def companyfacts_path():
    return FIXTURES / "companyfacts_sample.json"


@pytest.fixture
def companyfacts(companyfacts_path):
    import json

    return json.loads(companyfacts_path.read_text(encoding="utf-8"))
