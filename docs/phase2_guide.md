# Phase 2 guide: the SEC EDGAR adapter

One page, plain language. Goal: you can explain every step from the SEC website to a clean table.

## What you type

```python
import pypemex as pm
pm.sources()                              # what exists and what is "coming soon"
df = pm.financials(sources=["sec"])       # Pemex data from the SEC
```

## The journey of a number

1. **Who is asking** (`identity.py`). The SEC wants to know who downloads from it. In a terminal pypemex explains this and asks `Include data from the SEC? [y/N]`; on `y` it asks for a name (or organization) and an email. In automated runs use `name=`/`email=` or `PYPEMEX_NAME`/`PYPEMEX_EMAIL`; if missing, you get an error. The two items live in memory only and go only into the request header `<name> <email>`. Nothing is saved or sent anywhere else.
2. **Download** (`sources/edgar.py`). One file: every XBRL fact Pemex filed. Rules followed: declared User-Agent, gzip, at most 1 request per second.
3. **Cache and manifest.** The raw JSON is kept in a cache folder and is not downloaded again unless `refresh=True`. Each download adds a line to `manifest.jsonl`: url, date, SHA256 fingerprint, version.
4. **Raw layer** (`extract/edgar.py`). One row per fact, in all four taxonomies (`dei`, `ifrs-full`, `srt`, `us-gaap`). Nothing is filtered.
5. **Unified format** (`normalize/edgar.py`). Only catalog concepts are kept. Every filing is a *presentation*; the same year shows up again in later filings, sometimes restated.
6. **Version policy.** `"all"` keeps every presentation. `"latest"` (default) keeps the most recently filed one per concept, period and currency. Example: Equity at 2019-12-31 is -1,997,208,362,000 in the first filing and -1,931,409,302,000 after restatement; `"latest"` gives the second.
7. **Coverage** (`validate/coverage.py`). Counts raw facts, facts mapped to the catalog, and catalog concepts without data. It states that the annual 2025 closing is **not** in `companyfacts` (the latest 20-F with statements is fiscal year 2024; a 2025 20-F exists in the API with only 13 supplementary oil-and-gas facts).

## How a period is classified

| Source fact | `period_type` | `period` example |
|---|---|---|
| no start date (a balance) | `instant` | `2024`, `2025Q2` |
| about 1 year | `annual` | `2024` |
| about 3 months | `quarter` | `2025Q2` |
| 6 or 9 months | `cumulative` | `2025-9M` |

Odd durations are not guessed: they are left out and counted in `frame.attrs["unclassified_facts"]`.

## Catalog changes

The three cash-flow labels are now the real tags (`CashFlowsFromUsedIn...Activities`). `ShorttermBorrowings`, `LongtermBorrowings` and `CurrentPortionOfLongtermBorrowings` are separate concepts. No debt total is defined: that choice belongs to the user.

## Tests

```bash
.venv\Scripts\python -m pytest
```

They use a small slice of the real SEC file (`tests/fixtures/`, public data) and a fake downloader, so no network. They cover parsing, period types, both policies, the question and the "N" answer, the automatic-mode error, cache, rate limit, and that the email is in no repo or cache file. One test marked `network` downloads for real and runs only with `PYPEMEX_RUN_NETWORK=1`.
