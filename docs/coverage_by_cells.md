# Coverage by cells

Read on 2026-12-24 with `pm.coverage()` over the repository cache (`.cache`), after F24 and F25 (the annex rows are re-read with the ten pre-2019 annual annexes; the BDI and PDF rows are those of F24) (the *normalized* columns are new; the *homologated* figures are those of F23, unchanged). Nothing is published. Figures come from Pemex and the other sources named below; pypemex is not official.

> **F27 update (2026-12-24).** The tables below are the reading before F27. After F27 the homologated cells are 41,841 of 93,848 in the annexes (44.58 %) and 62,538 of 86,495 in the BDI (72.30 %); the PDF, SEC and SHCP rows are unchanged. The new cells are split into *verified* and *no control* in [homologation_f27.md](homologation_f27.md); the literal outputs are `homologation_coverage_before.txt` and `homologation_coverage_after.txt`.

```python
import pypemex as pm
pm.coverage()                              # every source; columns: source, scope, document, unit, cells, normalized, homologated, percent, normalized_percent
pm.coverage(sources=["pemex_annexes"])     # one source
```

The table-level coverage of the annexes (`pm.pemex_annexes_coverage_report()`: 473 of 478 tables mapped over the 14 workbooks of F23 (472 when F23 measured it); the ten annual annexes of 2009-2018 added in F25 map 205 of 351 detected (187 when F25 measured it); measured again in F38, see historical_depth.md) says a table has *a* row mapped; this document counts **cells**, which is why the same annexes show about 10 %: a mapped table gives one row of the table, and its other rows are only in the raw layer.

## What counts

- **Cell**: one cell with a figure in the raw layer of the source. A cell counts once.
- **Homologated (harmonized)**: a row of the unified long format built by the library's own mappers points at that cell and carries its figure. A cell the library reads but no concept takes (the raw layer only) is **not** homologated. A cell taken by two concepts counts once. Rows with a year-shift note (F23, see known_differences.md) count: they are delivered, with the note.
- Coverage is of what the library *can* homologate over everything its raw layer reads (all years), not of the default delivery: the BDI mapped tables are read from 1960 and the SHCP series from 2011, the annexes are the 24 default workbooks (F25: the ten annual annexes before 2019 added; they were 14).

| Source | A cell is | Homologated when |
|---|---|---|
| `pemex_annexes` | a numeric cell of a sheet, outside the label columns (A, B) and not a printed year header (an integer 1990-2100 in the first 14 rows). The figures of the 24 default workbooks are 93,848 (56,399 in the 14 workbooks of F24). | a row of `normalize_annexes(version_policy="all")` names the sheet and the cell |
| `pemex_bdi` | one figure of `pemex_bdi_raw_cells()` (table, line, column, period) | `pemex_bdi_table` returns it (the eight mapped tables), matched by table, line, year and value |
| `pemex_statements` | a formatted amount of a table detected in the eight audited PDFs (`figure`). The 77,607 cells of the raw layer include text; 37,869 are figures. | a row of `pemex_statement_tables` or `pemex_debt_maturity_horizon` has the same document, page and value; each distinct (document, page, value) covers one cell (the first on the page), so a figure printed twice on a page with the same value counts once |
| `sec` | a fact of `companyfacts` (all taxonomies); the unit is **facts**, not cells | a fact whose tag the catalog maps (`edgar_coverage`) |
| `shcp` | a row of the CSV with a figure; the unit is **rows** (the file has no sheets) | a row of one of the six series the library maps (`XAB21`, `XAB`, `XAB2120`, `XNA0101`, `XAC`, `XKC0104`), all years |

## Per source: one figure

| Source | Unit | Cells (raw layer) | Normalized | % | Harmonized | % |
|---|---|---:|---:|---:|---:|---:|
| `pemex_annexes` | cells | 93,848 | 93,848 | 100.00 | 7,655 | 8.16 |
| `pemex_bdi` | cells | 86,495 | 86,495 | 100.00 | 2,721 | 3.15 |
| `pemex_statements` | cells | 37,869 | 37,869 | 100.00 | 616 | 1.63 |
| `sec` | facts | 7,116 | n/a | n/a | 1,146 | 16.10 |
| `shcp` | rows | 465,598 | n/a | n/a | 1,140 | 0.24 |

**Normalized** = the cell has an identifier made by a rule (`pm.normalized_cells()`, `docs/normalized_layer.md`); it says nothing about what the cell means. **Harmonized** = a curated concept takes the cell (unchanged since F23). The SEC and the SHCP are not part of the normalized layer (their units are facts and rows, not cells of a table).

### pemex_annexes

Since F25 the default annexes include the ten audited annual annexes 2009-2018 (24 workbooks); the first rows below are those. The 2009 annex has cells but no mapped table.

| Document | Cells | Normalized | % | Harmonized | % |
|---|---:|---:|---:|---:|---:|
| 091231_tablas_e.xls | 2,986 | 2,986 | 100.00 | 0 | 0.00 |
| 101231_tablas_e.xls | 3,232 | 3,232 | 100.00 | 56 | 1.73 |
| 111231_tablas_e.xls | 3,460 | 3,460 | 100.00 | 46 | 1.33 |
| 121231_Anexo 2012D.xls | 3,406 | 3,406 | 100.00 | 46 | 1.35 |
| 131231_tablas_e.xls | 3,739 | 3,739 | 100.00 | 183 | 4.89 |
| 141231_tablas_e.xls | 3,610 | 3,610 | 100.00 | 237 | 6.57 |
| 161231_tablas_e.xls | 4,207 | 4,207 | 100.00 | 294 | 6.99 |
| Anexo 4T25.xls | 4,555 | 4,555 | 100.00 | 410 | 9.00 |
| Anexos 1T25.xls | 2,844 | 2,844 | 100.00 | 299 | 10.51 |
| Anexos 1T26.xls | 3,181 | 3,181 | 100.00 | 299 | 9.40 |
| Anexos 2T25.xls | 4,414 | 4,414 | 100.00 | 430 | 9.74 |
| Anexos 2T26.xls | 4,391 | 4,391 | 100.00 | 430 | 9.79 |
| Anexos 3T26.xls | 4,455 | 4,455 | 100.00 | 421 | 9.45 |
| Anexos 4T17D.xls | 4,355 | 4,355 | 100.00 | 382 | 8.77 |
| Anexos 4T18D.xls | 4,293 | 4,293 | 100.00 | 410 | 9.55 |
| Anexos 4T19D.xls | 4,027 | 4,027 | 100.00 | 417 | 10.36 |
| Anexos 4T20_D.xls | 3,761 | 3,761 | 100.00 | 404 | 10.74 |
| Anexos 4T21D.xls | 3,684 | 3,684 | 100.00 | 396 | 10.75 |
| Anexos 4T22D.xls | 3,924 | 3,924 | 100.00 | 436 | 11.11 |
| Anexos 4T23_D.xlsx | 4,184 | 4,184 | 100.00 | 435 | 10.40 |
| Anexos 4T24_D.xls | 4,168 | 4,168 | 100.00 | 438 | 10.51 |
| Anexos 4T25D.xls | 4,564 | 4,564 | 100.00 | 446 | 9.77 |
| Anexos_3T25.xls | 4,247 | 4,247 | 100.00 | 428 | 10.08 |
| Anexos_4T15D.xls | 4,161 | 4,161 | 100.00 | 312 | 7.50 |

### pemex_bdi

| Table code | Cells | Normalized | % | Harmonized | % |
|---|---:|---:|---:|---:|---:|
| INDI01 | 287 | 287 | 100.00 | 287 | 100.00 |
| INDI04 | 344 | 344 | 100.00 | 344 | 100.00 |
| INDI05 | 525 | 525 | 100.00 | 525 | 100.00 |
| INDI06 | 435 | 435 | 100.00 | 435 | 100.00 |
| INDI07 | 263 | 263 | 100.00 | 263 | 100.00 |
| INDI08 | 261 | 261 | 100.00 | 261 | 100.00 |
| INDI09 | 257 | 257 | 100.00 | 257 | 100.00 |
| INDI12 | 349 | 349 | 100.00 | 349 | 100.00 |

### pemex_statements

| Document | Cells | Normalized | % | Harmonized | % |
|---|---:|---:|---:|---:|---:|
| 2020_Pemex_EFCD.pdf | 4,773 | 4,773 | 100.00 | 88 | 1.84 |
| 2021_Pemex_EFCD.pdf | 4,626 | 4,626 | 100.00 | 90 | 1.95 |
| Dictamen Consolidado dic 2019.pdf | 4,826 | 4,826 | 100.00 | 88 | 1.82 |
| E.F. Consolidados 2025.pdf | 4,320 | 4,320 | 100.00 | 72 | 1.67 |
| PetroleosMexicanos_efc 2022.pdf | 4,907 | 4,907 | 100.00 | 92 | 1.87 |
| PetroleosMexicanos_efc2023.pdf | 4,900 | 4,900 | 100.00 | 55 | 1.12 |
| dictamen 2018.pdf | 4,794 | 4,794 | 100.00 | 53 | 1.11 |
| efd_2024.pdf | 4,723 | 4,723 | 100.00 | 78 | 1.65 |

The 128 BDI tables not listed above have 0 homologated cells and every one of their cells is normalized (136 of 136 tables at 100.00 %) (they are in the raw layer and the coverage report `docs/bdi_coverage.md`); the full frame is `pm.coverage()`.

## How to read the figures

- The percentage is low by design: the library maps *concepts*, not tables. Each annex concept takes one row of its table (for example the "Total" row), the PDF mappers take a few notes and tables of the audited statements, and the SHCP file is the whole public-finance database of which the library maps six series.
- A higher percentage is not a goal in itself: a concept is added when a published control figure can be compared with it, not to cover cells.
- `pemex_statements`: the PDF mappers deliver 700 distinct (document, page, value) figures; 616 of them are a figure of a table the raw layer detected (the covered cells). The other 84 have no figure cell with that value on that page: note sentences, or a table the raw layer did not detect. They are not counted as cells.
- The 4 annex rows with a year-shift note (known_differences.md) count as homologated: the value is delivered as printed. The block tables of 1T26 and 3T26, which print every year one behind, are not mapped, so their cells count as **not** homologated (the "Total" row alone would have delivered 11 and 13 values).
- The SEC row is in facts, the SHCP row in rows: they are the raw layers' own units, so they are not summed with the cells of the others.
- Normalized and homologated are separate questions. `normalized_percent` is 100.00 for the three table sources because the rule gives every cell with a figure an identifier, including the cells whose meaning no concept captures; the 3,152 + 5,906 + 3,162 cells whose identifier needed the position of the cell (`ambiguous`) are listed by table in `docs/normalized_layer.md`.
