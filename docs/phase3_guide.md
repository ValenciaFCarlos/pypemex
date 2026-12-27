# Phase 3 guide: the Pemex annexes adapter

One page, plain language. Goal: you can explain every step from the pemex.com page to a clean table.

## What you type

```python
import pypemex as pm
pm.sources()                                          # "pemex_annexes": available, no setup needed
df = pm.financials(sources=["pemex_annexes"])         # no question is asked
df = pm.financials()                                  # every available source (SEC + annexes)
raw = pm.pemex_annexes_raw_cells(annexes=["Anexos 4T25D.xls"])   # every cell, every sheet
pm.pemex_annexes_tables(annexes=["Anexos 4T25D.xls"])            # tables found: sheet, range, title
pm.pemex_annexes_coverage_report()                               # sheets read, tables mapped / not mapped
```

## The journey of a number

1. **Links are read, not built** (`sources/pemex_annexes.py`). File names are not uniform (`Anexos 4T25D.xls`, `Anexos 4T23_D.xlsx`, `Anexos 4T22D.xls`, `161231_tablas_e.xls`), so the library reads them from the results page: the quarterly ones from the page's script array, the audited annual ones from its links.
2. **Download.** No identity is needed. The `User-Agent` is `pypemex/<version>` (no name, no email). At most 1 request per second. A `HEAD` request comes before every `GET` to confirm the type and size; the body is checked against the declared size and the file signature. A cached file is never downloaded again unless `refresh=True`.
3. **Manifest.** Each download adds url, date, SHA256 and version (`<file>-<Last-Modified date>`) to `manifest.jsonl`.
4. **Raw layer** (`extract/pemex_annexes.py`). EVERY sheet is read. One row per cell with a value: workbook, sheet number and name, row, column, cell, type, raw value. What cannot be read is recorded with the reason. The reader is chosen by extension: `.xls` with xlrd, `.xlsx` with openpyxl.
5. **Tables by content.** A table is located by its title, never by sheet number, because numbers change between years (the cash-flow statement is the sheet named "30" in 4T20_D and the one named "32" in 4T25D, positions 31 and 33). `pemex_annexes_tables()` returns, per table, the sheet, the cell range and the detected title.
6. **Unified format** (`normalize/pemex_annexes.py`). Concepts of `catalog/annexes.py` are found by table title + row label. Names are English (`ebitda`, `federal_government_contributions`, `total_financial_debt`, `segment_sales|exploration_and_production`...); `original_label` is the label as the annex prints it; `unit` is `millions` and `currency` MXN or USD, exactly as published (nothing converted, nothing calculated; EBITDA is the one Pemex reports).
7. **Periods as published.** The column header decides: "Del 1 de octubre al 31 de diciembre" is a `quarter`; "Del 1 de enero al 30 de septiembre" is `cumulative`; a full year is `annual`; a balance "Al 31 de diciembre" is `instant`. A cash-flow header "Al 30 de septiembre" is the year to date, so `cumulative`. The first quarter is a `quarter`.
8. **Versions.** `"all"` keeps what every annex says; `"latest"` (default) keeps the most recently published annex per concept, period and currency (later period first, audited above unaudited). `document` is the workbook, `page_or_table` is `sheet N: <title> | <cell>`.
9. **Coverage.** Per workbook: sheets read, tables detected, tables mapped to the catalog, tables not mapped (with titles).

## Which annexes by default

Since F25: every audited annual annex listed (2009-2025) and the quarterly annexes from 2025 (see historical_depth.md). Use `annexes=[...]` with file names to choose.

## Known limits

- **`.xlsx` is read** (`Anexos 4T23_D.xlsx`) with openpyxl, cached values of formulas. Its figures were compared with 4T22D and 4T24_D: see [annex_4T23_comparison.md](annex_4T23_comparison.md).
- Only the concepts of the catalog are mapped (70 concepts; of the 14 reference annexes 473 of 478 tables, of the 24 workbooks of the default menu 678 of 829 tables, measured 2026-12-26 with `pm.pemex_annexes_coverage_report()`); every other table stays in the raw layer: see [unmapped_annex_tables.md](unmapped_annex_tables.md). Values that differ between annexes: [known_differences.md](known_differences.md).
- Pemex terms ask for attribution; every row carries it in `attribution`. The data is not redistributed by the library.

## Tests

```bash
.venv\Scripts\python -m pytest
```

No network. The workbooks are generated from small JSON specs whose labels and numbers were copied from the real annexes (a real `.xls` cannot be trimmed without a writer library); a generated file has no real formatting or merged cells. One test marked `network` downloads for real and runs only with `PYPEMEX_RUN_NETWORK=1`.
