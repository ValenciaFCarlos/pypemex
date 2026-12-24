# pypemex

**Unofficial** open-source Python library that extracts public financial, operating and fiscal data of Pemex (Petróleos Mexicanos) from several sources into one unified, traceable table.

> **Status: 0.1.0, alpha.** The interface can still change. Not published to PyPI yet.

## What it is

pypemex downloads public Pemex data from the official sources, reads it, and returns it in one long table where every row says where it came from (source, document, page or table, version). It **extracts what the sources publish, with the original label**; it does not decide how to calculate metrics.

| Source | What | Needs setup |
|---|---|---|
| Pemex annexes (pemex.com) | quarterly and annual results annexes (Excel) | none |
| SEC EDGAR | XBRL `companyfacts` of Pemex (CIK 932782) | a name and an email, because the SEC asks every program to say who is asking |
| Pemex BDI (ebdi.pemex.com) | open-data tables | none |
| SHCP (Mexico's finance ministry) | monthly public finance series, "Libre Uso MX" | none |
| Audited financial statements (PDF, pemex.com) | tables read from the PDFs | none |

To the best of our verification as of December 2026, we found no other open Python library that unifies Pemex data from several sources with traceability.

## Installation

Requires Python 3.11 or newer.

```bash
pip install pypemex
```

(Until the first release is published, install from a clone: `pip install .`.)

`import pypemex` prints and asks nothing. Data is downloaded when you call a function, once, into a local cache (`PYPEMEX_CACHE_DIR` or `cache_dir=`; default `~/.cache/pypemex`), with the url, date, SHA256 and version recorded in `manifest.jsonl`. Downloads are polite: `User-Agent` `pypemex/<version>`, at most 1 request per second, a `HEAD` before every `GET`.

## Five short examples

```python
import pypemex as pm

# 1. What exists and what needs setup
pm.sources()

# 2. The Pemex annexes, no account, no setup (the SEC is skipped with a warning if no identity is given)
df = pm.financials()
print(df.head())

# 3. One concept as a series, ready to plot
line = pm.series(pm.financials(sources=["pemex_annexes"]), "net_result",
                 currency="MXN", period_type="annual", from_year=2019)

# 4. Include the SEC (your name and email go only in the User-Agent of the request to the SEC)
df = pm.financials(sources=["sec", "pemex_annexes"], name="Your Name", email="<your email>")
# or set the PYPEMEX_NAME and PYPEMEX_EMAIL environment variables

# 5. How much of each source is actually homologated
print(pm.coverage())
```

The unified table has one row per datum: `date`, `period`, `period_type` (`month`, `quarter`, `cumulative`, `annual` or `instant`), `concept`, `original_label`, `unit`, `currency`, `value`, `source`, `document`, `page_or_table`, `version`, `derived`, `attribution`.

More functions (raw layers, normalized cells, the audited-PDF pilots, the BDI and SHCP tables) are listed in [docs/phase3_guide.md](docs/phase3_guide.md) and the guides next to it.

## Coverage, honestly

"Cells" are the figures the library reads (raw layer). **Normalized** means a cell has an identifier made by a rule; it says nothing about what the cell means. **Homologated** means a curated concept takes the cell. Measured with `pm.coverage()` on 2026-12-24 ([docs/coverage_by_cells.md](docs/coverage_by_cells.md)):

| Source | Unit | Figures read | Normalized | Homologated |
|---|---|---:|---:|---:|
| Pemex annexes | cells | 93,848 | 93,848 (100 %) | 7,655 (8.2 %) |
| BDI | cells | 86,495 | 86,495 (100 %) | 2,721 (3.2 %) |
| Audited PDFs | cells | 37,869 | 37,869 (100 %) | 616 (1.6 %) |
| SEC | facts | 7,116 | not applicable | 1,146 (16.1 %) |
| SHCP | rows | 465,598 | not applicable | 1,140 (0.2 %) |

In short: everything is readable and traceable; only a small part is mapped to named concepts. The unmapped part stays in the raw layers (`pm.pemex_annexes_raw_cells()`, `pm.pemex_bdi_raw_cells()`, `pm.pemex_statements_raw_cells()`, `pm.edgar_raw_facts()`). Of the 478 tables in the 14 reference annexes, 472 are mapped to at least one row; that is table-level, not cell-level.

## Historical depth by source

What each source holds and what the library returns with its defaults (details and the reasons: [docs/historical_depth.md](docs/historical_depth.md)):

| Source | Exists | Returned by default |
|---|---|---|
| SEC | balance facts from 2014-12-31, annual from 2015; 6-K quarters to 2025-06-30 | 2014-12-31 to 2025-06-30. Annual 2025 is missing: the only annual facts ending 2025 are four unmapped reserves tags |
| Annexes | annual 2009-2025, quarterly 2008Q1 onward | from 2007-12-31 (annual, thin before 2013); quarterly annexes from 2025 |
| Audited PDFs | 2003-2025 | 2018-2025 (earlier ones are not read; 2006 and 2008 are images) |
| BDI | tables print from 1960 or 1990 | from 1960 |
| SHCP | monthly from 2011-01 | the whole file |

## Known differences

- The same figure is sometimes printed with different values in different annexes (restatements, audited vs unaudited). The library keeps what each annex says (`version_policy="all"`) or the latest one (`"latest"`, the default). It does not reconcile them. List with values: [docs/known_differences.md](docs/known_differences.md).
- Some annexes print years one off from their data; these rows carry a note and are not corrected (`pm.pemex_annexes_year_shifts()`).
- Annual annexes before 2019 are read with gaps (2018 completely, 2010-2017 only the recognised tables, 2009 none).
- The SEC does not hold the 2025 annual statements yet.
- Annex `Anexo_1T16.xls` is an `.xlsx` published with the wrong extension and is refused.

## Principle: extracts, does not decide

Optional calculations live in `pypemex.calculations`, which the core never imports. Formulas are plain Python functions the user can see and replace; `eval`, `exec` and `pandas.eval` are forbidden. Derived results use the `calc_` prefix and `derived=True` and record formula, version and inputs.

## Disclaimer

pypemex is **not official and not affiliated with, endorsed or approved by Petróleos Mexicanos**. It gives no investment advice. It does not bundle data: each user downloads it from the official source, and each source has its own terms, summarized in [docs/data_licenses.md](docs/data_licenses.md). Several terms are strict (the BDI licence is for internal use of your own company); read them before redistributing anything you download.

## Attribution

Data from Pemex: **Información proporcionada por PEMEX / Information provided by PEMEX**. Every row in the unified format carries this attribution in its `attribution` column. Keep it when you show the data.

## Development

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
```

Tests run offline by default. Real-download tests run only with `PYPEMEX_RUN_NETWORK=1` (and, for the SEC, `PYPEMEX_NAME` and `PYPEMEX_EMAIL`). See [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md) and [docs/maintenance.md](docs/maintenance.md).

## License

MIT. See `LICENSE`. The licence covers the code of pypemex, not the data of the sources.
