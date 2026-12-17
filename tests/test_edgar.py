import gzip
import io
import os
import re
import sys
import urllib.error
from pathlib import Path

import pandas as pd
import pytest

import pypemex as pm
from pypemex.extract.edgar import EDGAR_RAW_COLUMNS, extract_facts
from pypemex.normalize.edgar import classify_period, normalize_facts
from pypemex.schema import ATTRIBUTION_PEMEX, validate_frame
from pypemex.sources.edgar import (
    EdgarDownloadError,
    RateLimiter,
    companyfacts_path as cache_file,
    fetch_companyfacts,
)
from pypemex.sources.manifest import read_manifest, sha256_file
from pypemex.validate.coverage import edgar_coverage

AGENT = "pypemex-tests"
NAME = "Test Organization"
EMAIL = "someone-unique-7431" + "@" + "example.org"  # built so no file holds a literal address
EQUITY_2019_LATEST = -1_931_409_302_000
EQUITY_2019_FIRST_FILING = -1_997_208_362_000
EQUITY_2024 = -1_983_775_736_000
REVENUE_2019 = 1_401_971_185_000
REVENUE_2024 = 1_672_672_906_000


class FakeResponse:
    def __init__(self, body, encoding="gzip"):
        self._body = body
        self.headers = {"Content-Encoding": encoding}

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeOpener:
    """Stands in for urllib.request.urlopen: records requests, never touches the network."""

    def __init__(self, payload: bytes):
        self.payload = payload
        self.requests = []

    def __call__(self, request, timeout=None):
        self.requests.append(request)
        return FakeResponse(gzip.compress(self.payload))


@pytest.fixture
def opener(companyfacts_path):
    return FakeOpener(companyfacts_path.read_bytes())


@pytest.fixture
def no_wait():
    return RateLimiter(clock=lambda: 0.0, sleep=lambda s: None)


@pytest.fixture
def raw(companyfacts):
    return extract_facts(companyfacts)


def _value(frame, concept, period, period_type, currency="MXN"):
    rows = frame[
        (frame["concept"] == concept)
        & (frame["period"] == period)
        & (frame["period_type"] == period_type)
        & (frame["currency"] == currency)
    ]
    return rows


# ---- raw layer -------------------------------------------------------------

def test_raw_has_one_row_per_fact_in_every_taxonomy(raw, companyfacts):
    expected = sum(
        len(facts)
        for tags in companyfacts["facts"].values()
        for entry in tags.values()
        for facts in entry["units"].values()
    )
    assert len(raw) == expected > 0
    assert list(raw.columns) == list(EDGAR_RAW_COLUMNS)
    assert set(raw["taxonomy"]) == {"dei", "ifrs-full", "srt", "us-gaap"}


def test_raw_is_not_filtered_by_the_catalog(raw):
    assert "Assets" in set(raw["tag"])  # not a catalog concept, still extracted


def test_raw_keeps_balances_without_start_date(raw):
    equity = raw[raw["tag"] == "Equity"]
    assert equity["start"].isna().all()
    assert equity["end"].notna().all()


# ---- period classification ---------------------------------------------------

@pytest.mark.parametrize(
    "start, end, expected",
    [
        ("2019-01-01", "2019-12-31", ("annual", "2019")),
        ("2024-01-01", "2024-12-31", ("annual", "2024")),
        ("2025-04-01", "2025-06-30", ("quarter", "2025Q2")),
        ("2024-01-01", "2024-03-31", ("quarter", "2024Q1")),
        ("2025-01-01", "2025-06-30", ("cumulative", "2025-6M")),
        ("2025-01-01", "2025-09-30", ("cumulative", "2025-9M")),
        (None, "2024-12-31", ("instant", "2024")),
        (None, "2025-06-30", ("instant", "2025Q2")),
        ("2025-01-01", "2025-02-28", None),
    ],
)
def test_classify_period(start, end, expected):
    assert classify_period(start, end) == expected


# ---- normalization and version policies --------------------------------------

def test_normalized_frame_follows_the_unified_format(raw):
    frame = normalize_facts(raw, "all")
    validate_frame(frame)
    assert not frame["derived"].any()
    assert (frame["attribution"] == ATTRIBUTION_PEMEX).all()
    assert set(frame["period_type"]) >= {"annual", "quarter", "cumulative", "instant"}
    assert set(frame["concept"]) <= {
        "revenue", "equity", "operating_cash_flow", "short_term_borrowings",
    }  # "Assets" and other tags are not in the catalog


def test_document_is_the_accession_number(raw):
    frame = normalize_facts(raw, "all")
    assert frame["document"].str.fullmatch(r"\d{10}-\d{2}-\d{6}").all()


def test_policy_all_keeps_every_presentation(raw):
    frame = normalize_facts(raw, "all")
    equity_2019 = _value(frame, "equity", "2019", "instant")
    assert set(equity_2019["value"]) == {EQUITY_2019_FIRST_FILING, EQUITY_2019_LATEST}
    assert len(equity_2019) > 2  # also the 6-K and later 20-F presentations


def test_policy_latest_keeps_the_most_recent_filing(raw):
    frame = normalize_facts(raw, "latest")
    equity_2019 = _value(frame, "equity", "2019", "instant")
    assert list(equity_2019["value"]) == [EQUITY_2019_LATEST]
    assert equity_2019["version"].iloc[0] == "2023-04-28"  # filed with the FY2022 20-F
    assert len(frame) < len(normalize_facts(raw, "all"))


def test_latest_has_one_row_per_concept_period_and_currency(raw):
    frame = normalize_facts(raw, "latest")
    keys = ["concept", "period_type", "period", "date", "currency", "unit"]
    assert not frame.duplicated(subset=keys).any()


def test_control_figures_with_latest(raw):
    frame = normalize_facts(raw, "latest")
    assert list(_value(frame, "equity", "2024", "instant")["value"]) == [EQUITY_2024]
    assert list(_value(frame, "revenue", "2019", "annual")["value"]) == [REVENUE_2019]
    assert list(_value(frame, "revenue", "2024", "annual")["value"]) == [REVENUE_2024]


def test_unknown_policy_is_an_error(raw):
    with pytest.raises(ValueError, match="version_policy"):
        normalize_facts(raw, "newest")


def test_currencies_are_kept_apart(raw):
    frame = normalize_facts(raw, "latest")
    assert {"MXN", "USD"} <= set(frame["currency"].dropna())
    assert (frame["unit"] == "units").all()


# ---- coverage ------------------------------------------------------------------

def test_coverage_counts_and_declares_the_2025_gap(raw):
    report = edgar_coverage(raw)
    row = report.iloc[0]
    assert row["raw_facts"] == len(raw)
    mapped = raw[(raw["taxonomy"] == "ifrs-full") & raw["tag"].isin(
        ["Revenue", "Equity", "CashFlowsFromUsedInOperatingActivities", "ShorttermBorrowings"])]
    assert row["mapped_facts"] == len(mapped)
    assert row["catalog_concepts"] == 18
    assert row["concepts_without_data"] == 18 - 4
    assert "gross_profit" in row["concepts_without_data_names"]
    assert row["latest_annual_fiscal_year"] == 2024
    assert "annual 2025" in row["note"] and "NOT" in row["note"]


# ---- download, cache, manifest -----------------------------------------------

def test_download_sends_the_sec_headers_and_registers_the_manifest(tmp_path, opener, no_wait):
    path = fetch_companyfacts(AGENT, cache_dir=tmp_path, opener=opener, limiter=no_wait)
    assert path == cache_file(tmp_path)
    assert len(opener.requests) == 1
    request = opener.requests[0]
    assert request.full_url.endswith("/CIK0000932782.json")
    assert request.get_header("User-agent") == AGENT
    assert request.get_header("Accept-encoding") == "gzip"
    entries = read_manifest(tmp_path / "manifest.jsonl")
    assert len(entries) == 1
    assert entries[0].url == request.full_url
    assert entries[0].sha256 == sha256_file(path)
    assert entries[0].version and entries[0].download_date


def test_cache_prevents_a_second_download(tmp_path, opener, no_wait):
    fetch_companyfacts(AGENT, cache_dir=tmp_path, opener=opener, limiter=no_wait)
    fetch_companyfacts(AGENT, cache_dir=tmp_path, opener=opener, limiter=no_wait)
    assert len(opener.requests) == 1


def test_refresh_downloads_again(tmp_path, opener, no_wait):
    for _ in range(2):
        fetch_companyfacts(
            AGENT, cache_dir=tmp_path, refresh=True, opener=opener, limiter=no_wait
        )
    assert len(opener.requests) == 2
    assert len(read_manifest(tmp_path / "manifest.jsonl")) == 2


def test_public_functions_work_from_cache_without_network(tmp_path, opener, no_wait):
    fetch_companyfacts(AGENT, cache_dir=tmp_path, opener=opener, limiter=no_wait)
    frame = pm.financials(sources=["sec"], name=NAME, email=EMAIL, cache_dir=tmp_path)
    assert len(opener.requests) == 1
    validate_frame(frame)
    assert list(_value(frame, "equity", "2019", "instant")["value"]) == [EQUITY_2019_LATEST]


def test_year_filters(tmp_path, opener, no_wait):
    fetch_companyfacts(AGENT, cache_dir=tmp_path, opener=opener, limiter=no_wait)
    frame = pm.financials(["sec"], 2019, 2020, name=NAME, email=EMAIL, cache_dir=tmp_path)
    assert set(frame["date"].dt.year) <= {2019, 2020}
    assert {2019, 2020} <= set(frame["date"].dt.year)
    only_2024 = pm.financials(["sec"], from_year=2024, name=NAME, email=EMAIL, cache_dir=tmp_path)
    assert (only_2024["date"].dt.year >= 2024).all()
    all_versions = pm.financials(["sec"], version_policy="all", name=NAME, email=EMAIL, cache_dir=tmp_path)
    assert len(all_versions) > len(pm.financials(sources=["sec"], name=NAME, email=EMAIL, cache_dir=tmp_path))


def test_http_error_is_reported_clearly(tmp_path, no_wait):
    def refuse(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, None)

    with pytest.raises(EdgarDownloadError, match="403"):
        fetch_companyfacts(AGENT, cache_dir=tmp_path, opener=refuse, limiter=no_wait)
    assert not cache_file(tmp_path).exists()


# ---- rate limit -----------------------------------------------------------------

def test_rate_limiter_spaces_calls_at_least_one_second():
    now = [100.0]
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        now[0] += seconds

    limiter = RateLimiter(min_interval=1.0, clock=lambda: now[0], sleep=sleep)
    limiter.wait()          # first call: no wait
    now[0] += 0.25
    limiter.wait()          # 0.25 s elapsed: waits the remaining 0.75 s
    limiter.wait()          # immediately again: waits a full second
    assert slept == [pytest.approx(0.75), pytest.approx(1.0)]


def test_downloads_go_through_the_limiter(tmp_path, opener):
    waits = []

    class Spy:
        def wait(self):
            waits.append(1)

    fetch_companyfacts(AGENT, cache_dir=tmp_path, opener=opener, limiter=Spy())
    assert waits == [1]


# ---- real download (only with PYPEMEX_RUN_NETWORK=1) -----------------------------

@pytest.mark.network
def test_real_download_reproduces_control_figures(tmp_path, real_identity):
    frame = pm.financials(sources=["sec"], cache_dir=tmp_path)  # name and email from PYPEMEX_NAME and PYPEMEX_EMAIL
    assert list(_value(frame, "equity", "2019", "instant")["value"]) == [EQUITY_2019_LATEST]
    assert list(_value(frame, "equity", "2024", "instant")["value"]) == [EQUITY_2024]
    assert list(_value(frame, "revenue", "2019", "annual")["value"]) == [REVENUE_2019]
    assert list(_value(frame, "revenue", "2024", "annual")["value"]) == [REVENUE_2024]
