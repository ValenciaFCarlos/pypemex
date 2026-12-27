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

"Cells" are the figures the library reads (raw layer). **Normalized** means a cell has an identifier made by a rule; it says nothing about what the cell means. **Homologated** means a curated concept takes the cell. **Verified** always names the control used; a homologated cell with no control is not counted as verified. Measured on 2026-12-25 with `pm.coverage()` and `pm.coverage_by_topic()` over the repository cache, and measured again on 2026-12-26 (F37) with the same figures in every row; the literal output is [docs/coverage_f32.txt](docs/coverage_f32.txt).

### Cells with a concept, by source

| Source | Unit | Figures read | Normalized | With a concept |
|---|---|---:|---:|---:|
| Pemex annexes | cells | 93,848 | 93,848 (100 %) | 42,383 (45.2 %) |
| BDI | cells | 86,495 | 86,495 (100 %) | 67,264 (77.8 %) |
| Audited PDFs | cells | 37,869 | 37,869 (100 %) | 616 (1.6 %) |
| SEC | facts | 7,116 | not applicable | 1,146 (16.1 %) |
| SHCP | rows | 465,598 | not applicable | 7,790 (1.7 % of the file; 6,840 of 6,840 = 100 % of the Pemex rows) |

A fresh download of everything on 2026-12-25 (clean environment, empty cache) gave the same figures for the annexes, the PDFs and the SHCP, and **85,092 BDI cells** instead of 86,495. F33 explained the kind of loss, not that exact number: with the library as it was, two downloads into empty caches gave 86,196 and 85,404 cells, and every difference was a table (or a year of a table read year by year) that the site answered with a web page or a redirect instead of the CSV, which the library did not retry enough and did not report; every file that was downloaded was byte-identical to the one in the repository cache. Which tables were missing in the 85,092 download cannot be shown (that cache was not kept). Now the library retries up to 3 times with a new session and warns (`BdiIncompleteWarning`) when the result is incomplete; a third download into an empty cache gave the 86,495 cells again. Detail and per-table figures: [docs/bdi_discovery.md](docs/bdi_discovery.md) (F33), [before](docs/bdi_f33_before.txt), [after](docs/bdi_f33_after.txt). The BDI is a live site: if a call warns that the download is incomplete, call it again.

### Where the cache is, and interruptions

Everything downloaded goes to a cache folder: `~/.cache/pypemex` by default (inside your home folder), or the folder in the environment variable `PYPEMEX_CACHE_DIR`, or the one you pass as `cache_dir=` to any function (for example `pm.pemex_bdi_raw_cells(cache_dir="my_cache")`); the argument wins over the variable. `manifest.jsonl` in that folder records url, date, SHA256 and version of every file. Delete the folder to start again.

Files and manifest are written atomically (a temporary `.part` file, then a replacement), so a Ctrl+C or a power cut leaves the old file or the new one, never half of one. If a manifest is damaged anyway (an older version, a copy), reading it does not fail: a line that is cut or corrupt is ignored with a `ManifestWarning`, and only the files that depend on it are downloaded again (a file that is empty, whose SHA256 does not match the manifest, or whose line was lost). A file you place by hand in a manifest that reads cleanly is trusted. The SHCP file (about 140 MB) is written atomically too, but its hash is not checked on every read.

### Verified, and by which control

The controls differ in strength. In order, strongest first:

1. **Published figure** (an official publication or a control figure of the project, tested one by one: SHCP Cuenta Pública, the audited annex, the 20-F).
2. **Annex or 20-F** (another table of the annexes, or the 20-F, reproduces the series: the same figure printed in two documents of Pemex).
3. **Another table of the same source** (BDI against BDI): the weakest, because many BDI tables are views of the same data.

| Source | With a concept | Published figure | Annex or 20-F | Other table of the same source | No control |
|---|---:|---:|---:|---:|---:|
| Pemex annexes | 42,383 | 7,704 | 3,075 (3,070 annex, 5 20-F) | not applicable | 31,604 |
| BDI | 67,264 | 2,721 | 9 | 38,451 | 26,083 |
| SHCP | 7,790 rows | 1,140 | 0 | 0 | 6,650 |
| Audited PDFs | 616 | not split by kind; duties paid and the exchange result are compared with the annexes | | | |
| SEC | 1,146 | the facts are the 20-F printed by Pemex; not classified | | | |

"Published figure" counts the cells of the series that have a test against a published figure. The 12 reserve concepts that follow the Pemex total, probadas, probables and posibles (`HCSRSV`, `RSVANL`, `RSVREG`) are additionally verified for 2015-2020 against Pemex publications ([docs/control_figures.md](docs/control_figures.md)); they sit inside the BDI column above. The same thing by topic, annexes and BDI: `pm.coverage_by_topic()`.

In short: everything is readable and traceable; a large part is mapped to named concepts; a smaller part has a control, and the weak controls are labelled as such. The unmapped part stays in the raw layers (`pm.pemex_annexes_raw_cells()`, `pm.pemex_bdi_raw_cells()`, `pm.pemex_statements_raw_cells()`, `pm.edgar_raw_facts()`). Of the 478 tables in the 14 annexes from 2019 on (audited annual 2019-2025 and the quarterly ones of 2025-2026), 473 are mapped to at least one row; of the 829 tables in the 24 annexes read by default (older annexes are read with gaps), 678. That is table-level, not cell-level.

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
- The SEC and the annexes name the same items differently (`net_profit_loss` / `net_result`, `revenue` / `total_sales_and_services_income`, `borrowings` / `total_financial_debt`). Net result and sales coincide within 0.05 million (2016-2024); the SEC label `borrowings` differs from the annex financial debt by -12.1 % to +5.7 %, while the sum of the SEC short-term and long-term borrowings reproduces it. The cause of that gap is not verified. Figures: [docs/known_differences.md](docs/known_differences.md).
- Some annexes print years one off from their data; these rows carry a note and are not corrected (`pm.pemex_annexes_year_shifts()`).
- Annual annexes before 2019 are read with gaps (2018 completely, 2010-2017 only the recognised tables, 2009 none).
- The SEC does not hold the 2025 annual statements yet.
- Annex `Anexo_1T16.xls` is an `.xlsx` published with the wrong extension and is refused.

## Known limitations

- **Reserves have a weak control.** The Pemex total and its three categories are checked against official Pemex publications for 2015-2020 only: 2015 is weak (the column is read from magnitude and from equality with the BDI, not from a clear header), 2016-2020 strong. 2021-2026 have no strong control: the national figures of the CNH for 2021 and 2023 are not comparable with the BDI. The cut-off date of the 2016-2018 rows is not printed row by row (taken from the publication of 1 January 2019). The other reserve concepts (regions, crude, liquids, dry gas) keep only the control of other BDI tables.
- **SHCP has no control against the annexes or the 20-F.** The SHCP file records cash payments ("efectivo"), the annexes and the 20-F record accruals ("devengado"), so the series do not reproduce each other. Only six Pemex series have a test against a published figure; the other 30 mapped series are names from a rule with no control. What a series measures has no evidence beyond its printed name.
- **The BDI answers wrongly now and then** (a web page or a redirect instead of the CSV). The library retries up to 3 times and warns when a table is still missing; see the note under the coverage table.
- **440 cells say "unit to be confirmed".** Their rows sit under a heading whose unit could not be proved; they keep the unit of the table line and say so in `page_or_table`.
- **1,610 cells in 4 unmapped BDI tables** (`AEPSPEP11`, `AEPSTRI10`, `AEPSTRI2`, `RPETROL`) keep the unit of the table line in the raw and normalized layers, which can differ from what a row prints; the proofs are listed in [docs/unit_audit_f30.md](docs/unit_audit_f30.md), not applied.
- **Audited PDFs only 2018-2025**; earlier ones are not read.
- **20-F of 2025 has no financial statements** in the SEC `companyfacts` yet.
- **The BDI licence is for internal use of your own company**, according to the site; the terms of the annexes and the PDFs also restrict republishing. Read [docs/data_licenses.md](docs/data_licenses.md) before redistributing anything you download. The reserve publications of Pemex E&P print "Derechos Reservados"; pypemex neither downloads nor ships them and keeps only a few printed totals as control values, with citation.
- Several things have **no evidence** and are listed as such in the licence document (consent from Pemex, the reuse terms of the SEC data, reserve publications for 2022 and 2024-2026).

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

## Authorship and AI assistance

pypemex was designed and is maintained by Valencia F. Carlos, who makes its design decisions and is responsible for verifying its results. It was developed with the assistance of AI tools, mainly Claude, made by Anthropic. The AI assistance appears in the commit history as `Co-Authored-By` trailers. pypemex is unofficial and is not affiliated with Petróleos Mexicanos.

## License

MIT. See `LICENSE`. The licence covers the code of pypemex, not the data of the sources.
