# Changelog

All notable changes. Format: [Keep a Changelog](https://keepachangelog.com/). Versions follow [Semantic Versioning](https://semver.org/); while the major version is 0 the interface can change between minor versions.

## [0.1.0] - not published yet

First release candidate. Unofficial; not affiliated with Petróleos Mexicanos.

### Added

- **SHCP-CERT, SHCP downloads on any system**: the SHCP server sends the wrong intermediate certificate (R10, not the Let's Encrypt YR2 that signed its certificate), so strict clients could not build the chain (`CERTIFICATE_VERIFY_FAILED`). pypemex now ships the public YR2 intermediate (`src/pypemex/sources/certs/yr2.pem`, sha256 `238B85A0...863C47`, expires 2028-09-02) and trusts it, in addition to the usual system certificates, for the SHCP host only; every other host uses the default context. TLS verification is never turned off. If verification still fails, the error names the host and the cause and says to update pypemex. New offline tests in `tests/test_shcp_tls.py` (including one that fails when the bundled certificate expires and warns 180 days before).
- **WH-2c, SEC same-day tie-break**: with `version_policy="latest"`, when two SEC documents of the same concept and period were filed the same day, the one with the highest accession number (the last one sent) is kept, whatever its form type; before, both stayed (661 -> 636 rows in the cached file). Counts in `docs/known_differences.md` section 12. `tools/export_warehouse.py` gains `--annex-quarterly-from` (full annex history, as in `build_catalog.py snapshot`), exports every mapped SHCP series, converts text columns to `string[python]` with an explicit function instead of a global pandas option, and writes byte-identical files on repeated runs (timings go to `timings.json`, `--generated-at` fixes the manifest date).
- **WH-2b, `cutoff_date` is the download date**: for every source the column is now the date pypemex downloaded the document of the row (`download_date` of its line in `manifest.jsonl`; for the SEC, that of the companyfacts JSON, else the date of the cached file; `NaT` when none is recorded). The publication date stays in `version`, the period in `date` and `period`. A derived row still takes the newest `cutoff_date` of its inputs. `normalize_annexes`, `normalize_cells`, `normalize_horizon` and `normalize_shcp` take an optional `downloads` map (document -> ISO date) and `normalize_facts` a `downloaded` date; `annex_cutoff`, `statement_cutoff` and `month_end` are removed. `tools/export_warehouse.py --out DIR [--verify]` writes every version of every source to Parquet (zstd) plus a `manifest.json` outside the repository (needs `pyarrow`) and, with `--verify`, checks that the exported files give back what the library returns.
- **WH-2a, `day` period type and `cutoff_date` column**: `PERIOD_TYPES` gains `day` and the unified long format goes from 14 to 15 columns; `cutoff_date` (same type as `date`, after `attribution`) was first defined as the date up to which the source of the row was published (replaced by WH-2b below). A derived row takes the newest `cutoff_date` of its inputs. `docs/terminal_capture.json` (and so `assets/terminal.svg`) still show the 14 columns of the earlier run until the capture is repeated.
- **EXP-1, quarterly annexes 2013T4-2024T4**: the tables of those annexes that no mapping read are now read (production by asset of 2013-2017, offshore platforms, reference information, EBITDA annual history, the 2013 titles of the debt maturity, exposure and finance-result tables, English headers); the quarters that have not happened (printed as zero columns) are no longer read as data; `Anexo_1T16.xls`, an xlsx published under an `.xls` name, is downloaded and read by its file signature; a file name listed twice on pemex.com is read once. `DEFAULT_QUARTERLY_FROM` stays 2025; `python tools/build_catalog.py snapshot --annex-quarterly-from 2013 --output PATH` builds a snapshot of the wider range without touching `docs/catalog_snapshot.json`. Details: [docs/historical_depth.md](docs/historical_depth.md), [docs/known_differences.md](docs/known_differences.md) section 11
- **F52, "Compared against another published figure"**: the visible check column of the catalog is renamed (it replaces "No check" and the "Cross-checked" headline) and has four values per series: Yes, Single source, Pending, Sources differ (`comparison` in `docs/catalog_snapshot.json`; the identifiers of `pm.coverage()` do not change). The 12 reserve series compared with the official publications (F31) are now Yes; `verify()` in `homologation_control.py` keeps the strongest counterpart that reproduces a row (another document before another table of the BDI) instead of only the one with most periods, which moves 5 trade series from same-source to another-annex. Every catalog page opens with the legend of the four values. The comparison verifies our extraction, not the quality of the figures of Pemex.
- **F54, clearer formula names** (renames before the first publication, so no aliases; definitions and logic unchanged, derived rows keep the `calc_` prefix). Old -> new:

  | Old | New |
  |---|---|
  | `net_debt_reduction` | `net_principal_repaid` |
  | `net_debt_reduction_mean` | `net_principal_repaid_mean` |
  | `net_debt_reduction_mean_without_gf` | `net_principal_repaid_mean_without_gf` |
  | `interest_coverage` | `ebitda_to_finance_cost` |
  | `interest_coverage_max / _min` | `ebitda_to_finance_cost_max / _min` |
  | `flow_after_investment` | `operating_plus_investing_cf` |
  | `flow_after_investment_cumulative` | `operating_plus_investing_cf_cumulative` |
  | `cumulative_investment` | `investing_cf_cumulative` |
  | `investment_of_year` | `investing_cf_of_year` |
  | `reinvestment` | `investing_cf_reinvestment` |
  | `investment_pct_revenue` | `investing_cf_pct_revenue` |
  | `implied_cost_of_debt` | `finance_cost_to_avg_debt` |
  | `years_to_repay_with_gf / _without_gf` | `debt_to_mean_net_repayment_with_gf / _without_gf` |

  F55 renames the two that were waiting for the replica web (also without alias; the replica web and its output are unchanged apart from the names):

  | Old | New |
  |---|---|
  | `debt_to_ebitda` | `gross_debt_to_ebitda` |
  | `debt_to_ebitda_max / _min` | `gross_debt_to_ebitda_max / _min` |
  | `cost_of_sales` | `revenue_minus_gross_profit` |

  The series concepts `direct_cost_of_sales`, `operating_costs|cost_of_sales` and `taxes_and_duties_in_cost_of_sales` are names of catalog series, not formulas, and do not change; neither do the formulas `cost_share_cost_of_sales` and `index_cost_of_sales`.

- **F52-D, names that are easy to confuse**: `docs/calculations.md` has a table that says what formulas with a name that suggests something else are and are not (`net_debt` and `net_principal_repaid`, `debt_to_ebitda` and `net_debt_to_ebitda`, `ebitda_to_finance_cost`, `operating_plus_investing_cf`, `implied_reserve_change_ratio`, and others).
- **F52-C, ten new formulas and `common_size`**: `roa`, `roe`, `net_debt`, `net_debt_to_ebitda`, `cfo_to_debt`, `debt_to_assets`, `financial_leverage`, `cash_ratio`, `reserves_to_production` and `implied_reserve_change_ratio` (version 1, origin `standard`, no reference), 81 formulas in all, plus the auxiliary `calc.common_size` (not a registered formula). `roe` and `financial_leverage` give NaN and the note `negative or zero equity: ratio not interpretable` when equity is negative or zero. The reserve formulas pair the proved reserves at 1 January of year t (the BDI date) with the production of the year t-1 that just ended (both in MMbpce; the annual production of the reserve table equals the daily production of the same year times its days). `implied_reserve_change_ratio` carries the warning that it is not the standard reserve replacement ratio. `docs/calculations.md` lists the assumptions and limits of each.
- **F52-B, origin and methodology of every formula**: `calc.formula(name)` and `calc.list_formulas()` carry `origin` (dashboard, code-derived, standard) and `methodology` (standard ratio, author definition, published figure, sum-count); the 71 formulas keep their definition, name, version and source hash (the labels are applied from a table, not written in the decorators), and `docs/calculations.md` groups them by methodology. The former `Formula.origin` (`pypemex` or `user`, the `formula_origin` column) is now `Formula.author`; the column keeps its name and values.
- **F39, internal mentions removed and authorship note**: tests that compared with an earlier hand-downloaded project read its location from `PYPEMEX_REFERENCE_DIR` and skip with a message without it (`docs/reference_data.md`); maintainer steps written without names; README section "Authorship and AI assistance".
- **F38, last loose ends of 0.1.0**: the CI matrix now tests Python 3.11, 3.12, 3.13 and 3.14 (the versions the package declares); documentation figures re-measured (the 24-workbook table count, the rows and concepts of the annex default, sheet names of the cash-flow statement); current output of `pm.coverage()` and `pm.coverage_by_topic()` kept in docs/coverage_f38.txt.
- **F33, BDI cell difference and interruption-proof cache** (docs/bdi_discovery.md, F33): fresh downloads of the BDI gave 86,196 and 85,404 cells with the library as it was, against 86,495 in the repository cache, because a table answered with a web page or a redirect was not retried enough and not reported; now up to 3 attempts with a new session, a `BdiIncompleteWarning` per retry and when a result is incomplete (a third download: 86,495). Manifest and cache files are written atomically; a damaged manifest line is ignored with a `ManifestWarning` and only the affected file is downloaded again.
- **F31, official reserve publications as a fixed control** (docs/control_figures.md, section "Reserves"): the Pemex total, probadas, probables and posibles in MMbpce of 2015-2020 are fixed in `pypemex.validate.reserves_published` with publication and page, and the twelve matching concepts of `HCSRSV`, `RSVANL` and `RSVREG` are *verified by the official publication* (6 of 6 years each; 2015 is read from a table whose column header is not clear, so that year is the weaker one). The 2016-2018 rows come from the publication of 1 January 2019, whose cut-off date is printed for the publication and not row by row. The national CNH figures of 2021 and 2023 are **not comparable** with the BDI (they are the whole country) and are not used. 2022 and 2024-2026: no evidence. The other reserve concepts keep the weak control of the BDI.
- **F32, documentation brought up to date**: README coverage table regenerated from `pm.coverage()` and `pm.coverage_by_topic()`, "Known limitations" section, release checklist ordered by who does each step, `docs/data_licenses.md` extended with the reserve publications.

- **F30, units audit** (docs/unit_audit_f30.md): `pm.unit_audit()` compares the unit of every homologated cell with what the source prints (BDI, annexes, audited statements, SEC, SHCP: 0 contradictions, the undecidable ones listed). Rows under a heading that prints another unit than the table line take the printed unit only with a proof (children add up to the heading, or the same series is printed with its unit elsewhere): 2,424 cells; 440 stay as "unit to be confirmed" and say so in `page_or_table`. Annex cells with unit `unknown` read the unit the sheet prints over the column or in the label; the USD columns of the 2010-2013 workbooks are no longer dropped as duplicates of their MXN columns (annex mapped cells 41,843 to 42,385) and those workbooks are ranked by their closing date for `version_policy="latest"`. No `cell_id` changed.

- **F29, units and denominators** (docs/homologation_f29.md): the mapped layer takes the unit a row prints in its label or heading (`MMMpc` in `RSVREG`; `MM$`, `MMUS$`, `US$/b` in `MESTADOP`, `AEPSPMX1`, `DAESOPS`; 2,471 cells); the raw and normalized layers and every `cell_id` are unchanged. `pm.coverage()` adds `pemex_cells`, `pemex_homologated` and `pemex_percent` (SHCP row only: the share of the Pemex rows) beside `percent`.

- **F28, reserves and SHCP** (docs/homologation_f28.md): the BDI reserve tables `HCSRSV` and `RSVANL` are mapped (the category block is part of the concept; no `cell_id` changes): reserves 13.66 % to 100 % of cells; the 36 SHCP series of Pemex (`XKC...`) are mapped with names from a rule, SHCP 0.24 % to 1.67 % of rows (no control against the annexes: known_differences.md, section 10). `pm.coverage_by_topic()` adds `verified_bdi`, `verified_annex`, `verified_sec`, `verified_shcp` and the source `shcp`.

- **F27, homologation of more concepts** (docs/homologation_f27.md): every row of 32 annex tables (income statement, balance sheet, cash flow, revenue, costs, taxes and duties, debt, derivatives, production, processing, trade, ratios) is a concept; 64 more BDI tables by the strict reader (units from the raw layer) and 34 by the printed path of the raw layer. Coverage by cells: annexes 8.16 % to 44.58 %, BDI 3.15 % to 72.30 %. `pm.coverage_by_topic()` and `pm.homologation_controls()` split the new cells into *verified* (reproduced by another published figure) and *no control*. Nothing is summed or derived.

- **Unified long format** (`date`, `period`, `period_type`, `concept`, `original_label`, `unit`, `currency`, `value`, `source`, `document`, `page_or_table`, `version`, `derived`, `attribution`) with schema validation.
- **SEC EDGAR adapter** (`companyfacts`, CIK 932782): declared identity from arguments or `PYPEMEX_NAME` / `PYPEMEX_EMAIL` (never stored), at most 1 request per second, cache with SHA256 manifest, `version_policy` `latest` or `all`.
- **Pemex annexes adapter** (pemex.com Excel, `.xls` and `.xlsx`): links read from the page, every cell in a raw layer, tables found by title, 473 of 478 tables of the 14 reference annexes mapped, year-shift detection with a note.
- **BDI adapter** (ebdi.pemex.com): catalog of 136 tables, raw layer, eight mapped tables.
- **SHCP adapter** (monthly public-finance series, "Libre Uso MX").
- **Audited PDF pilots** (2018-2025): debt maturity horizon, duties and interest paid, exchange result, raw table cells.
- **Coverage by cells** (`pm.coverage()`) and **normalized layer** (`pm.normalized_cells()`), plus `pm.series()` for one concept as a time series.
- **Optional calculations** (`pypemex.calculations`), never imported by the core.
- Historical depth by source (see `docs/historical_depth.md`): annexes from 2007-12-31, BDI from 1960, SHCP from 2011-01, SEC from 2014-12-31.
- Command line `pypemex`.
- Documentation: README, `docs/`, `CONTRIBUTING.md`, `docs/data_licenses.md`, `docs/maintenance.md`, `docs/release_checklist.md`.
- Scheduled monitoring workflow (`.github/workflows/watch.yml`).

### Known limits

- Coverage figures are in the README (measured with `pm.coverage()` and `pm.coverage_by_topic()`); a large part of what is mapped has no control beyond another table of the same source.
- Reserves: only the Pemex total and its three categories for 2015-2020 are verified by an official publication; 2015 is weak (column read from magnitude and equality), 2016-2020 strong, 2021-2026 without a strong control. The cut-off date of the 2016-2018 rows is not printed row by row.
- SHCP: mapped by a rule from names; the file records cash payments, the annexes and the 20-F record accruals, so no control against them is possible. Only six series have a test against a published figure.
- 440 cells keep the unit of the table line and say "unit to be confirmed"; 1,610 cells in four BDI tables that are not mapped keep the unit of the table in the raw and normalized layers.
- Audited PDFs: only 2018-2025 are read. The 20-F of 2025 has no financial statements in `companyfacts` yet.
- Annual annexes before 2019 are read with gaps; the 2009 one maps no table.
- Differences between annexes are listed, not reconciled (`docs/known_differences.md`).
- The licence of the BDI is for internal use of your own company, according to the site (`docs/data_licenses.md`). The reserve publications of Pemex E&P 2019 and 2020 print "Derechos Reservados"; the library does not download or ship them.
- **No evidence** for: written consent from Pemex; the reuse terms of the SEC data and of the gob.mx pages of the CNH; the SHCP licence text on the SHCP host; reserve publications for 2022 and 2024-2026.
