# pypemex

Open-source Python library that extracts the public financial, operating and fiscal data of Pemex into one unified, traceable format.

> **Status: alpha (0.1 in preparation).** Two adapters work end to end (download, raw layer, unified format, validation): SEC EDGAR (XBRL `companyfacts` of Pemex, CIK 932782) and the Pemex quarterly and annual annexes (Excel, pemex.com). Other sources are not built yet. The interface will change.

## Quick start

Requires Python 3.11 or newer.

```bash
pip install pypemex
```

```python
import pypemex as pm

pm.sources()                 # every source, its status, and whether it needs setup
df = pm.financials()         # Pemex annexes from pemex.com: no account, no setup, no questions
print(df.head())
```

`pm.financials()` downloads the Pemex quarterly and annual annexes once (kept in a local cache) and returns them in one long, traceable table.

The SEC (EDGAR) source is **optional** and needs a name and an email, because the SEC asks every program to say who is asking. Without them, `pm.financials()` skips the SEC with a warning and returns the annexes:

```python
df = pm.financials(sources=["sec", "pemex_annexes"], name="Your Name", email="<your email>")
# or set the PYPEMEX_NAME and PYPEMEX_EMAIL environment variables
```

Pemex data: **Información proporcionada por PEMEX / Information provided by PEMEX**. pypemex is **not official** and not affiliated with Petróleos Mexicanos; it redistributes no data. Licensed under MIT.

## Disclaimer

pypemex is **not official and not affiliated with Petróleos Mexicanos**. It gives no investment advice and does not redistribute data: each user downloads it from the official source.

## Attribution

Data from Pemex: **Información proporcionada por PEMEX / Information provided by PEMEX**. Every row in the unified format carries this attribution in its `attribution` column.

## Principle: extracts, does not decide how to calculate

pypemex **extracts** what the sources publish, with the original label. It does not decide how to calculate metrics.

- One package. Optional calculations live in `pypemex.calculations`, which the core never imports.
- Formulas are plain Python functions that the user can see and replace. `eval`, `exec` and `pandas.eval` are forbidden.
- Derived results use the `calc_` prefix and `derived=True`, and record the formula, its version, the inputs and the pypemex version. A derived result is never written into a core table.

## Intended usage (illustrative; defined in a later phase)

```python
import pypemex as pm

# pm.calculate(...), pm.formula(name), pm.calculate_with(function, ...)
```

## Unified format (long)

One row per datum, with these columns:

`date`, `period`, `period_type` (`month`, `quarter`, `cumulative`, `annual` or `instant` for a balance at a closing date), `concept`, `original_label`, `unit`, `currency`, `value`, `source`, `document`, `page_or_table`, `version`, `derived`, `attribution`.

## SEC EDGAR (first adapter)

```python
import pypemex as pm

pm.sources()                                   # every source, its status, and whether it needs setup
df = pm.financials(sources=["sec"], from_year=2019, to_year=2024)
raw = pm.edgar_raw_facts()                     # every fact, every taxonomy, nothing filtered
print(pm.edgar_coverage_report())              # raw facts, mapped facts, concepts without data
```

Importing pypemex prints and asks nothing. The SEC is optional, per call:

- **In a terminal**, the first time you ask for the SEC, pypemex explains what the SEC is and why it asks who you are, then asks `Include data from the SEC? [y/N]`. On `y` it asks for `<your name or organization>` and `<an email where the SEC could reach you>`, separately. On `N` (and with no other source available yet) you get an empty table and the message "Other sources are coming in later versions".
- **In automated processes** nothing is asked. With the default `pm.financials()` and no identity, the SEC is skipped with a warning and the annexes are still returned; with `sources=["sec"]` and no identity you get an error. To include the SEC: pass `name=` and `email=`, or set the `PYPEMEX_NAME` and `PYPEMEX_EMAIL` environment variables. Only the basic format of the email is checked.
- **Privacy:** no account or password is needed. pypemex does not save, log or send the name or the email anywhere except the `User-Agent` header (`<name> <email>`) of its request to the SEC. They live in memory for the session. No telemetry, no server, no client id.

How it works:

- Downloads once, keeps the raw JSON in a cache folder (`PYPEMEX_CACHE_DIR` or the `cache_dir=` argument; default `~/.cache/pypemex`) and registers url, date, SHA256 and version in `manifest.jsonl`. It never downloads again unless `refresh=True`.
- Follows the SEC rules: declared User-Agent, gzip, at most 1 request per second (the SEC allows 10).
- `version_policy="latest"` (default) keeps, per concept, period and currency, the presentation filed most recently; `"all"` keeps every presentation. `document` is the SEC accession number and `version` the filing date. The policy is always your choice, never silent.
- `period_type` comes from the duration: about a year is `annual`, about three months `quarter`, six or nine months `cumulative`, no start date `instant` (a balance at the closing date).
- Values are in whole units of the original currency (MXN or USD), as the SEC publishes them.
- Borrowings are published as separate concepts (`short_term_borrowings`, `long_term_borrowings`, `current_portion_of_long_term_borrowings`, `borrowings`). pypemex defines no debt total.

**Known gap:** the annual 2025 closing is **not** in `companyfacts`. The latest annual report (20-F) with financial statements in the API is for fiscal year 2024. A 20-F filed in 2026 for 2025 exists there but carries only a few supplementary oil-and-gas facts; 2025 statements appear only as quarterly 6-K data. The coverage report states this.

## Pemex annexes (second adapter)

```python
import pypemex as pm

df = pm.financials(sources=["pemex_annexes"])   # no setup, no question, no identity
df = pm.financials()                            # every available source: the SEC (asked once) + the annexes
raw = pm.pemex_annexes_raw_cells()              # every cell of every sheet, nothing dropped
print(pm.pemex_annexes_tables())                # tables found by title: sheet, range, title
print(pm.pemex_annexes_coverage_report())       # sheets read, tables mapped / not mapped
print(pm.pemex_annexes_year_shifts())           # tables whose printed years are one off from their data (not corrected)
print(pm.coverage())                            # cells with a figure vs cells normalized and homologated, per source (docs/coverage_by_cells.md)
cells = pm.normalized_cells()                    # every cell with a figure of the annexes, BDI and PDFs, with an identifier made by a rule (docs/normalized_layer.md)
df = pm.pemex_debt_maturity_horizon(years=[2024, 2025])   # pilot: one table of the audited PDF statements (docs/statements_pdf_pilot.md)
df = pm.pemex_statement_tables(years=[2024, 2025])        # pilot: duties and interest paid, exchange result of the debt, DEXTH, DEXPH (PDF read once)
raw = pm.pemex_statements_raw_cells()                  # pilot: every table of the eight audited PDFs, one row per cell, not mapped (docs/statements_coverage.md)
print(pm.pemex_statements_raw_coverage())               # tables, cells and the figures that are not in a table, per PDF
line = pm.series(pm.financials(sources=["pemex_annexes"]), "net_result", currency="MXN", period_type="annual", from_year=2019)   # one concept, one row per period, ready to plot
```

- `pm.series(frame, concept, currency=, period_type=, source=, from_year=, to_year=, on_conflict=)` selects one concept of any unified frame as a series: sorted by date, with value, unit, currency, source, document and version. It never sums, interpolates or converts. If the filters leave two rows for one period (two annexes, the annex and the SEC, two currencies) it raises an error that lists them with their source; `on_conflict="all"` returns all of them instead. It does not choose.
- The annexes are the Excel files of the quarterly and annual reports on [pemex.com](https://www.pemex.com/ri/finanzas/Paginas/resultados.aspx). Their names are not uniform, so pypemex **reads the links from the page**. Default: every audited annual annex listed (2009-2025) and the quarterly ones from 2025; the annual ones before 2019 are read with notices (10 workbooks, only the tables the catalog recognises; the 2018 one completely, the 2009 one none), see [docs/historical_depth.md](docs/historical_depth.md) for the depth of each source. Choose with `annexes=["Anexos 4T25D.xls", ...]`.
- The long functions (`pemex_bdi_raw_cells`, `pemex_bdi_coverage`, `pemex_statements_raw_cells`, `pemex_statements_raw_coverage`) print their progress to stderr (`BDI 12/136 INDI07`, `statements 3/8 2020 reading page 100/176`); pass `progress=False` to silence it.
- Polite download: `User-Agent` `pypemex/<version>` (no name, no email), at most 1 request per second, a `HEAD` before every `GET`, cache and `manifest.jsonl` (url, date, SHA256, version) as with the SEC.
- Tables are found **by title, never by sheet number**. Values stay as published (MXN or USD millions); `period_type` is as the annex prints it (`quarter`, `cumulative`, `annual`, `instant`). Concepts: EBITDA as reported, sales, costs, impairment, other income and expenses, government contributions, loans and principal payments, financial debt (total, short and long term), segment sales and operating income, income-statement lines (revenue, gross profit, operating income, administrative expenses, finance cost, exchange result, net result), balance-sheet closings (cash, current assets, current liabilities, total equity), operating, investing and financing cash flows, depreciation and amortisation (cash-flow row), duties (shared-profit, extraction, exploration, welfare), the interest table (net, cost, income, derivatives result, cost and income), the debt-derivatives mark to market and notional amount, and (F22) one row per operations, ratio and cost table: production, processing, trade volumes, prices, safety, seismic, wells and rigs, financial ratios, revenue and costs, in the unit each table prints (`Mbd`, `MMpcd`, ...). 472 of the 478 tables of the 14 default annexes are mapped (one row per table in most of them: the catalog does not read every row, the raw layer holds every cell); the other 6 stay in the raw layer: [docs/unmapped_annex_tables.md](docs/unmapped_annex_tables.md).
- `.xls` files are read with xlrd and `.xlsx` files (`Anexos 4T23_D.xlsx`) with openpyxl. Comparison of 4T23_D with its neighbours: [docs/annex_4T23_comparison.md](docs/annex_4T23_comparison.md).
- Annexes do not always agree with each other (restatements between years, unaudited vs audited). Differences found, with the values as published and no verified cause: [docs/known_differences.md](docs/known_differences.md).
- Which annex is the control reference and what the library returns by default: [docs/control_figures.md](docs/control_figures.md).
- Debt maturities by currency, exposure in percent and income tax: [docs/maturities_exposure_design.md](docs/maturities_exposure_design.md).
- Guide: [docs/phase3_guide.md](docs/phase3_guide.md).

## Install (development)

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
```

Tests run without network. The real-download test runs only with `PYPEMEX_RUN_NETWORK=1` (and `PYPEMEX_NAME` and `PYPEMEX_EMAIL` set).

## License

MIT. See `LICENSE`.
