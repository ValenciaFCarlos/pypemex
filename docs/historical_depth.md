# Historical depth (F25)

Checked on 2026-12-24 against the files in the repository cache (`.cache`) and the lists on pemex.com. Nothing is published. Figures come from Pemex and the other sources named; pypemex is not official. "Exists" is what the source holds, checked in the file or the page, not assumed; "delivers" is what the library returns today with its defaults.

The dashboard of the project this library comes from shows 2019-2025. That was a choice of the dashboard, not a limit of the sources: three of the five sources had a default floor that was only a parameter, and it was removed (last column).

## Summary

| Source | Exists (first - last) | Delivered before F25 | Delivered now | Reason of the difference |
|---|---|---|---|---|
| SEC (`financials`, `sec`) | balance-sheet facts of 2014-12-31; annual facts 2015-2025; 6-K quarters to 2025-06-30 | 2014-12-31 - 2025-06-30 | the same | No filter exists; the file (`companyfacts`) starts in 2014 and the mapped facts stop at the 6-K of June 2025. See 1. |
| Annexes (`financials`, `pemex_annexes`) | annual 2009-2025 (17 files), quarterly 2008Q1-2026Q3 (listed) | 2015-12-31 - 2026-09-30 (13 workbooks) | **2007-12-31** - 2026-09-30 (22 workbooks) | Default floor `DEFAULT_ANNUAL_FROM = 2019` removed; quarterly annexes stay from 2025. Layout before 2019 differs: read with notices. See 2. |
| Audited PDFs (`pemex_statement_*`) | 2003-2025 (23 PDFs) | 2018-2025 | 2018-2025 | Different format before 2018, not implemented (`MIN_YEAR`). See 3. |
| BDI (`pemex_bdi_table`) | tables print from 1960 (`INDI04`, `INDI05`, `INDI12`) or 1990 (`INDI01`, `INDI06`-`INDI09`) to 2026 (partial) | 2019-2026 | **1960**-2026 | Default `first_year=2019` was only a parameter. The raw layer (`pemex_bdi_raw_cells`) already read from 1960. See 4. |
| SHCP (`shcp_table`) | monthly 2011-01 - 2026-10 | 2019-01 - 2026-10 | **2011-01** - 2026-10 | Default `first_year=2019` was only a parameter. See 5. |

## 1. SEC

`companyfacts_CIK0000932782.json` (cached on 2026-12-17) holds 7,116 facts. Period ends run from 2014-12-31 to 2025-12-31.

- Instant facts (balance sheet): end years 2014 to 2025. Annual-duration facts (about 365 days): 2015 to 2025. Forms: 20-F and 20-F/A (2014-12-31 - 2025-12-31), 6-K and 6-K/A (2016-12-31 - 2025-06-30).
- `pm.financials(sources=["sec"], version_policy="all")` returns 1,146 rows, dates 2014-12-31 - 2025-06-30, every year 2014-2025 present (2014 has two balance-sheet rows; 2015 ten annual and nine instant). **No year filter exists in the SEC path** (`normalize/edgar.py` keeps no year rule; `from_year`/`to_year` are the caller's). Nothing was removed.
- The 2025 annual rows are missing because the only annual facts ending 2025-12-31 are four `srt` reserves tags (`StandardizedMeasureOfDiscountedFutureNetCashFlows...` and three more) that the catalog does not map; it is not a cut. The file has no fact before 2014; older filings were not looked for elsewhere.

### SEC: reconciliation with the F0B check (F26)

The F0B check named "FY2017-2024". That is the fiscal year of the **eight 20-F filings** in `companyfacts` (accession numbers 0001193125-18-143901 for FY2017 to 0000932782-25-000008 for FY2024). It is not the list of years the file has figures for: each 20-F carries three years of income and cash-flow statements and two balance sheets, so the period years run **2015 to 2024**. Read on the file of F0B (`companyfacts_CIK0000932782.json`, SHA256 `bc2a7ce2...0cfd21`, the same file read in F25), 20-F and 20-F/A facts only, by the year of the period end:

| Period year | Annual-duration facts (distinct tags) | Instant facts (distinct tags) | Income statement, balance sheet and cash flow core tags | Filings (fiscal year) that print it |
|---|---:|---:|---|---|
| 2014 | 0 | 3 | **no**: only `Equity` and `CashAndCashEquivalents` at 2014-12-31 (the opening balances of the FY2017 20-F) and one oil-and-gas reserves tag | FY2017 |
| 2015 | 80 | 18 | **yes**, all of them | FY2017, FY2018 |
| 2016 | 102 | 58 | yes | FY2017, FY2018, FY2019 |
| 2017 | 104 | 76 | yes | FY2017 to FY2020 |
| 2018 | 100 | 73 | yes | FY2017 to FY2021 |
| 2019 | 92 | 71 | yes | FY2019 to FY2022 |
| 2020 | 100 | 74 | yes | FY2019 to FY2023 |
| 2021 | 99 | 67 | yes | FY2020 to FY2024 |
| 2022 | 95 | 62 | yes | FY2021 to FY2025 (see below) |
| 2023 | 93 | 64 | yes | FY2023 to FY2025 (see below) |
| 2024 | 91 | 55 | yes | FY2024, FY2025 (see below) |
| 2025 | 3 | 1 | **no**: only `srt` oil-and-gas reserves tags | FY2025 |

"Core tags" means `Revenue`, `GrossProfit`, `ProfitLoss`, `FinanceCosts`, `ProfitLossFromOperatingActivities` (income statement); `Assets`, `Liabilities`, `Equity`, `CurrentAssets`, `CurrentLiabilities` (balance sheet); and the operating, investing and financing cash-flow tags.

- **2015 and 2016 are complete financial statements, not "other facts"**, but only as comparative columns inside the 20-Fs of FY2017 (and FY2018, FY2019). The file has no 20-F for FY2015 or FY2016 (the first with XBRL data in this file is the one filed 2018-04-30), so those years have no filing of their own here.
- **2014 is not a statement year**: three instant facts only.
- **FY2025**: the 20-F filed 2026-04-30 and its 20-F/A of 2026-07-23 carry 4 tags, all `srt` oil-and-gas reserve measures (periods 2022-2025). No statements for 2025 exist in `companyfacts` (the 2025 quarters are in 6-K facts, to 2025-06-30). The labels under "FY2025" for 2022-2024 in the table come from those reserve facts, which repeat earlier periods.
- Conclusion: F0B (FY2017-2024 filings) and F25 (annual facts 2015-2025, statements 2015-2024) agree. "2015-2025" counts 2025 for its reserve tags only.

## 2. Annexes

The results page of pemex.com lists **17 annual annexes (2009-2025)** and quarterly ones from 2008Q1. The ones before 2019: 54 workbooks (10 annual, 44 quarterly), HEAD total **27.2 MB** (annual 5.5 MB), far under the 300 MB the mission allowed. 53 were downloaded (HEAD before GET, 1 request per second, `pypemex/0.0.1`, SHA256 in `.cache\manifest.jsonl`). One was refused by the library's own signature check: `Anexo_1T16.xls` (quarterly) is a ZIP container (`PK`), an `.xlsx` published with the `.xls` extension; it was not forced. (Its 1 extra check was a 301-byte ranged GET.)

`DEFAULT_ANNUAL_FROM` is now `None` (no lower year). Quarterly annexes keep `DEFAULT_QUARTERLY_FROM = 2025`.

The current reader on each annual annex before 2019 (`pm.pemex_annexes_coverage_report()` logic; every workbook gives its raw cells without error):

| Annual annex | Tables detected | Mapped | Rows delivered | First period delivered | State |
|---|---:|---:|---:|---|---|
| 091231_tablas_e.xls (2009) | 38 | 0 | 0 | - | **does not map**: every sheet prints the company name in the title cell, so the tables cannot be identified by title; raw cells: 4,474 |
| 101231_tablas_e.xls (2010) | 39 | 5 | 56 | 2008-03-31 | with notices (34 tables not mapped) |
| 111231_tablas_e.xls (2011) | 35 | 5 | 46 | 2007-12-31 | with notices (30 not mapped) |
| 121231_Anexo 2012D.xls (2012) | 36 | 5 | 46 | 2008-12-31 | with notices (31 not mapped) |
| 131231_tablas_e.xls (2013) | 34 | 24 | 183 | 2009-12-31 | with notices (10 not mapped) |
| 141231_tablas_e.xls (2014) | 34 | 27 | 237 | 2011-12-31 | with notices (7 not mapped) |
| Anexos_4T15D.xls (2015) | 34 | 29 | 312 | 2011-12-31 | with notices (5 not mapped) |
| 161231_tablas_e.xls (2016) | 34 | 28 | 294 | 2012-12-31 | with notices (6 not mapped) |
| Anexos 4T17D.xls (2017) | 34 | 31 | 382 | 2013-12-31 | with notices (3 not mapped) |
| Anexos 4T18D.xls (2018) | 33 | 33 | 410 | 2014-12-31 | **reads completely** |

"Notices" here means the tables the mappers do not recognise, listed by `pm.pemex_annexes_coverage_report()` (`unmapped_titles`); nothing is a Python warning. The catalog of concepts was built on the 2019-2025 layouts: the 2010-2012 annexes print the statements under other row labels and headers, and the 2013-2017 ones differ in a few tables (production by asset, platforms, reference information, interest, taxes). The exact reason per table was not investigated one by one. The quarterly annexes before 2019 (not default) were read too: 2008-2010Q1 (9 workbooks) map 0 tables; 2010Q2-2013Q3 (14) map 4-5; 2013Q4-2018Q4 (20) map 24-33; the same pattern as the annual ones.

What the default delivers now (`pm.financials(sources=["pemex_annexes"])`, `latest`, measured 2026-12-26 in F38 after the homologation of F27-F31): 25,702 rows from 23 workbooks, 2007-12-31 - 2026-09-30, 1,322 concepts. When this section was written in F25 it was 5,109 rows from 22 workbooks, 296 concepts (before that: 3,774 rows, 13 workbooks, 250 concepts). The early years are thin (2007: 1 row; 2008: 6; 2009: 32; 2010: 47; 2011: 45; 2012: 115) and the number of concepts per year grows with the layout (2013: 188; 2018: 270). Annual figures start in 2007; a period is delivered only if one of its workbooks maps the table.

A figure printed in an older annex and again in a later one is kept per document (`version_policy="all"`) or resolved to the later annex (`"latest"`, default); the differences found are in [known_differences.md](known_differences.md), section 8.

Tests: `tests/test_historical_depth.py` (selection and defaults offline; 4T18D complete and 2009 with cells but no mapped table, from the repository cache).

### Quarterly annexes 2013T4-2024T4 (EXP-1)

The 25 quarterly workbooks that were not in the cache (2019T1-2024T4 and `Anexo_1T16.xls`, 13.1 MB in all) were downloaded with the library's own downloader. With them the cache holds every quarterly annex from 2013T4 to 2024T4 (57 workbooks with the annual ones of those years). `Anexo_1T16.xls` is an xlsx published under an `.xls` name; the downloader and the reader now go by the file signature. Counted over those 57 workbooks (tables found by title, one sheet each):

| | Tables | With rows, before EXP-1 | With rows, after | Title matched, no rows (before / after) | Title not matched (before / after) |
|---|---:|---:|---:|---:|---:|
| 2013T4-2018T4 (27 workbooks) | 910 | 828 | 906 | 10 / 4 | 72 / 0 |
| 2019T1-2024T4 (30 workbooks) | 996 | 974 | 993 | 18 / 3 | 4 / 0 |

What was added to the mapping: the production-by-asset table of 2013-2017 (`crude_production_by_asset`, its own key because its regions and assets are not the blocks of the later annexes), `offshore_platforms` (Spanish and English titles), `reference_information` (the 2013-2015 table of reference prices), `ebitda_annual_history` (4T17), the 2013 titles of the debt maturity, debt exposure and finance-result tables, the English headers of 4T19 and 2T19, and the quarter check: the annexes print `1T..4T` over every year and fill the quarters that have not happened with zeros, so a quarter column after the last one that holds a figure is no longer read (178 zero rows of the older workbooks, all after the quarter of their own workbook, are gone). What is still not mapped, by pattern, is in section 11 of [known_differences.md](known_differences.md): two production tables whose years are printed one behind, two with a wrong quarter label, two debt-maturity tables whose date is not the quarter of the workbook, one with a broken date cell, and the Deer Park table of 1T22 (its year starts on 20 January: not a calendar period).

`DEFAULT_QUARTERLY_FROM` stays 2025. Loading the quarterly annexes from 2013 is a parameter (`pypemex.api.DEFAULT_QUARTERLY_FROM = 2013`; `python tools/build_catalog.py snapshot --annex-quarterly-from 2013`): `pm.financials(sources=["pemex_annexes"])` with the cache warm and no network took about 13 s (24 workbooks, 26,883 rows) from 2025 and about 52 s (72 workbooks, 63,802 rows) from 2013, on the machine of this run.

## 3. Audited PDFs 2003-2017

Not new downloads: the 15 PDFs of 2003-2017 (53 MB with the later ones) are in the cache since the first network run of the PDF pilot, each with its SHA256 in the manifest. The sample read here: 2003, 2006, 2009, 2012, 2015 and 2017 (all opened with `pdfplumber`; no new request was made in F25).

| PDF | Pages | Text per page | What it holds (title search, not a full audit) |
|---|---:|---:|---|
| 2003 | 37 | 2,181 chars | income statement; no cash-flow statement or debt-maturity text found; unit "en miles de pesos" |
| 2006 | 57 | **0 (image only)** | scanned pages: nothing to read without OCR |
| 2008 | 78 | **0 (image only)** | same |
| 2009 | 88 | 2,032 | income statement and cash-flow statement; no debt-maturity row |
| 2012 | 132 | 2,442 | all statements; debt-maturity row present but split ("Vencim iento", "20 13 20 14", the years and the label on other lines) |
| 2015 | 137 | 2,999 | same layout family as 2012; row label present, unit text not on the same page |
| 2017 | 144 | 2,966 | row present; header printed with "en" before the years |
| 2018 (the first read) | 191 | 2,683 | the layout the library reads |

Counted over the 15 files of 2003-2017 with a text search for statement titles: debt-maturity text appears from 2011; the cash-flow statement from 2007; two files (2006, 2008) have no text layer.

What changes: (a) 2003-2010 are short statements (37-88 pages against 191 in 2018), without the debt note the F13 reader needs; (b) 2006 and 2008 are images; (c) 2011-2017 have the notes, but the PDF text breaks words and years apart (`Vencim iento`, `20 13`) and prints the header differently every few years (the three causes already named in `docs/statements_pdf_pilot.md`: label without unit text on its page, headers the parser does not recognise, "en" before the years); (d) labels change over the years (the duties-paid row had three names between 2018 and 2025, and earlier ones are not catalogued); (e) the entity name changes (2015: "Empresas Productivas Subsidiarias" replaces "Organismos Subsidiarios"; the library keeps the label as printed).

The raw reader (`read_raw_pdf`) opens 2003-2017 without error and finds cells: 2003, 1,059; 2009, 3,087; 2012, 5,444; 2015, 8,502; 2017, 8,726. They were **not** added to the raw layer: the second reading (`pdftotext`) and the broken-figure counts that back the 2018-2025 layer were never done for them, so they stay "SIN EVIDENCIA". Lifting `MIN_YEAR` for the raw layer is a one-line change plus that check.

Cost to read them (estimate, not implemented):

| Block | Work | Estimate |
|---|---|---|
| 2011-2017 (7 PDFs), the same tables as today (debt maturity, cash flow, duties, exchange result, debt by currency) | tolerant header/word-gap parsing, new row labels, second reading of each figure | about 3-5 working days |
| 2007, 2009, 2010 (cash-flow and results only, no debt note) | new table locations and labels; fewer mappable tables | about 2 days, for fewer concepts |
| 2003-2005 | different statement set (results), no cash-flow found | 1-2 days, little to map |
| 2006 and 2008 | OCR; needs a new dependency (not allowed in F25) | not estimated |

## 4. BDI

`pm.pemex_bdi_table(code, first_year=1960)` on the eight mapped tables, read from the cached 1960-2026 exports (the export accepts 1960 as the earliest year; the library validates `1960 <= first_year`):

| Table | First year with a figure | Last | Rows (1960-2026) | Rows with the old default (2019-2026) |
|---|---:|---:|---:|---:|
| INDI01 | 1990 | 2026 (partial) | 287 | 80 |
| INDI04 | 1960 | 2026 (partial) | 344 | 72 |
| INDI05 | 1960 | 2026 (partial) | 525 | 96 |
| INDI06 | 1990 | 2026 (partial) | 435 | 96 |
| INDI07 | 1990 | 2026 (partial) | 263 | 55 |
| INDI08 | 1990 | 2026 (partial) | 261 | 55 |
| INDI09 | 1990 | 2026 (partial) | 257 | 55 |
| INDI12 | 1960 | 2026 (partial) | 349 | 62 |

Across the whole menu (136 tables, 86,495 figures, raw layer) the periods run 1960-2026; 20 tables have their first figure in 1960 and 106 in 1990. That 1960 is the earliest the export accepts; whether the BDI holds anything older was not tested. The current year is partial (months published so far) and the call warns. `first_year` default is now 1960 in `pemex_bdi_table` and `fetch_bdi_table`; the cache file name is now `INDIxx_annual_1960_2026.csv`, so an old `..._2019_2026.csv` is read no more (it is downloaded again once). `pm.coverage()` and the raw layer already used 1960.

## 5. SHCP

The CSV "Ingreso, gasto, financiamiento y resultados" has `CICLO` 2011 (checked over the 465,598 rows: minimum 2011) to 2026; the six mapped series have 190 monthly rows each, 2011-01 - 2026-10 (`PERIODO_FINAL`, the cut-off; November and December 2026 are not published yet). `pm.shcp_table()` returned 564 rows from 2019-01 and now returns 1,140 rows from 2011-01 (the whole file for those series). The file starts in 2011 because the page itself says "2011-Actual"; earlier years are not in this data set.

## What stays open

- Nothing before 2007 is delivered for the annexes, and 2007-2012 are thin. The 2009 annex would need a mapper that identifies tables by sheet name and position, not by title.
- PDFs 2003-2017 need the work in section 3.
- The SEC has nothing before 2014 and nothing for FY2025 until the next 20-F is filed.
