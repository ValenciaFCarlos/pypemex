# Changelog

All notable changes. Format: [Keep a Changelog](https://keepachangelog.com/). Versions follow [Semantic Versioning](https://semver.org/); while the major version is 0 the interface can change between minor versions.

## [0.1.0] - not published yet

First release candidate. Unofficial; not affiliated with Petróleos Mexicanos.

### Added

- **F30, units audit** (docs/unit_audit_f30.md): `pm.unit_audit()` compares the unit of every homologated cell with what the source prints (BDI, annexes, audited statements, SEC, SHCP: 0 contradictions, the undecidable ones listed). Rows under a heading that prints another unit than the table line take the printed unit only with a proof (children add up to the heading, or the same series is printed with its unit elsewhere): 2,424 cells; 440 stay as "unit to be confirmed" and say so in `page_or_table`. Annex cells with unit `unknown` read the unit the sheet prints over the column or in the label; the USD columns of the 2010-2013 workbooks are no longer dropped as duplicates of their MXN columns (annex mapped cells 41,843 to 42,385) and those workbooks are ranked by their closing date for `version_policy="latest"`. No `cell_id` changed.

- **F29, units and denominators** (docs/homologation_f29.md): the mapped layer takes the unit a row prints in its label or heading (`MMMpc` in `RSVREG`; `MM$`, `MMUS$`, `US$/b` in `MESTADOP`, `AEPSPMX1`, `DAESOPS`; 2,471 cells); the raw and normalized layers and every `cell_id` are unchanged. `pm.coverage()` adds `pemex_cells`, `pemex_homologated` and `pemex_percent` (SHCP row only: the share of the Pemex rows) beside `percent`.

- **F28, reserves and SHCP** (docs/homologation_f28.md): the BDI reserve tables `HCSRSV` and `RSVANL` are mapped (the category block is part of the concept; no `cell_id` changes): reserves 13.66 % to 100 % of cells; the 36 SHCP series of Pemex (`XKC...`) are mapped with names from a rule, SHCP 0.24 % to 1.67 % of rows (no control against the annexes: known_differences.md, section 10). `pm.coverage_by_topic()` adds `verified_bdi`, `verified_annex`, `verified_sec`, `verified_shcp` and the source `shcp`.

- **F27, homologation of more concepts** (docs/homologation_f27.md): every row of 32 annex tables (income statement, balance sheet, cash flow, revenue, costs, taxes and duties, debt, derivatives, production, processing, trade, ratios) is a concept; 64 more BDI tables by the strict reader (units from the raw layer) and 34 by the printed path of the raw layer. Coverage by cells: annexes 8.16 % to 44.58 %, BDI 3.15 % to 72.30 %. `pm.coverage_by_topic()` and `pm.homologation_controls()` split the new cells into *verified* (reproduced by another published figure) and *no control*. Nothing is summed or derived.

- **Unified long format** (`date`, `period`, `period_type`, `concept`, `original_label`, `unit`, `currency`, `value`, `source`, `document`, `page_or_table`, `version`, `derived`, `attribution`) with schema validation.
- **SEC EDGAR adapter** (`companyfacts`, CIK 932782): declared identity from arguments or `PYPEMEX_NAME` / `PYPEMEX_EMAIL` (never stored), at most 1 request per second, cache with SHA256 manifest, `version_policy` `latest` or `all`.
- **Pemex annexes adapter** (pemex.com Excel, `.xls` and `.xlsx`): links read from the page, every cell in a raw layer, tables found by title, 472 of 478 tables of the 14 reference annexes mapped, year-shift detection with a note.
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

- Only a small part of the figures read is mapped to named concepts (annexes 8.2 %, BDI 3.2 %, PDFs 1.6 %, SEC 16.1 %, SHCP 0.2 %): see `docs/coverage_by_cells.md`.
- Annual annexes before 2019 are read with gaps; the 2009 one maps no table.
- Audited PDFs before 2018 are not read.
- SEC annual statements for 2025 are not in `companyfacts`.
- Differences between annexes are listed, not reconciled (`docs/known_differences.md`).
