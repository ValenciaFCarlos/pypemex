# Coverage by cells

Read on 2026-12-22 with `pm.coverage()` over the repository cache (`.cache`), after F22. Nothing is published. Figures come from Pemex and the other sources named below; pypemex is not official.

```python
import pypemex as pm
pm.coverage()                              # every source; columns: source, scope, document, unit, cells, homologated, percent
pm.coverage(sources=["pemex_annexes"])     # one source
```

The table-level coverage of the annexes (`pm.pemex_annexes_coverage_report()`: 472 of 478 tables mapped) says a table has *a* row mapped; this document counts **cells**, which is why the same annexes show about 10 %: a mapped table gives one row of the table, and its other rows are only in the raw layer.

## What counts

- **Cell**: one cell with a figure in the raw layer of the source. A cell counts once.
- **Homologated (harmonized)**: a row of the unified long format built by the library's own mappers points at that cell and carries its figure. A cell the library reads but no concept takes (the raw layer only) is **not** homologated. A cell taken by two concepts counts once. Rows with a year-shift note (F23, see known_differences.md) count: they are delivered, with the note.
- Coverage is of what the library *can* homologate over everything its raw layer reads (all years), not of the default delivery: the BDI mapped tables are read from 1960 and the SHCP series from 2011, the annexes are the 14 default workbooks.

| Source | A cell is | Homologated when |
|---|---|---|
| `pemex_annexes` | a numeric cell of a sheet, outside the label columns (A, B) and not a printed year header (an integer 1990-2100 in the first 14 rows). The 72,360 cells with a value of the 14 workbooks are 57,024 numeric; 483 sit in the label columns and 142 are year headers, so 56,399 figures. | a row of `normalize_annexes(version_policy="all")` names the sheet and the cell |
| `pemex_bdi` | one figure of `pemex_bdi_raw_cells()` (table, line, column, period) | `pemex_bdi_table` returns it (the eight mapped tables), matched by table, line, year and value |
| `pemex_statements` | a formatted amount of a table detected in the eight audited PDFs (`figure`). The 77,607 cells of the raw layer include text; 37,869 are figures. | a row of `pemex_statement_tables` or `pemex_debt_maturity_horizon` has the same document, page and value; each distinct (document, page, value) covers one cell (the first on the page), so a figure printed twice on a page with the same value counts once |
| `sec` | a fact of `companyfacts` (all taxonomies); the unit is **facts**, not cells | a fact whose tag the catalog maps (`edgar_coverage`) |
| `shcp` | a row of the CSV with a figure; the unit is **rows** (the file has no sheets) | a row of one of the six series the library maps (`XAB21`, `XAB`, `XAB2120`, `XNA0101`, `XAC`, `XKC0104`), all years |

## Per source: one figure

| Source | Unit | Cells (raw layer) | Harmonized | % |
|---|---|---:|---:|---:|
| `pemex_annexes` | cells | 56,399 | 5,689 | 10.09 |
| `pemex_bdi` | cells | 86,495 | 2,721 | 3.15 |
| `pemex_statements` | cells | 37,869 | 616 | 1.63 |
| `sec` | facts | 7,116 | 1,146 | 16.10 |
| `shcp` | rows | 465,598 | 1,140 | 0.24 |

### pemex_annexes

| Document | Cells | Harmonized | % |
|---|---:|---:|---:|
| Anexo 4T25.xls | 4,555 | 410 | 9.00 |
| Anexos 1T25.xls | 2,844 | 299 | 10.51 |
| Anexos 1T26.xls | 3,181 | 299 | 9.40 |
| Anexos 2T25.xls | 4,414 | 430 | 9.74 |
| Anexos 2T26.xls | 4,391 | 430 | 9.79 |
| Anexos 3T26.xls | 4,455 | 421 | 9.45 |
| Anexos 4T19D.xls | 4,027 | 417 | 10.36 |
| Anexos 4T20_D.xls | 3,761 | 404 | 10.74 |
| Anexos 4T21D.xls | 3,684 | 396 | 10.75 |
| Anexos 4T22D.xls | 3,924 | 436 | 11.11 |
| Anexos 4T23_D.xlsx | 4,184 | 435 | 10.40 |
| Anexos 4T24_D.xls | 4,168 | 438 | 10.51 |
| Anexos 4T25D.xls | 4,564 | 446 | 9.77 |
| Anexos_3T25.xls | 4,247 | 428 | 10.08 |

### pemex_bdi

| Table code | Cells | Harmonized | % |
|---|---:|---:|---:|
| INDI01 | 287 | 287 | 100.00 |
| INDI04 | 344 | 344 | 100.00 |
| INDI05 | 525 | 525 | 100.00 |
| INDI06 | 435 | 435 | 100.00 |
| INDI07 | 263 | 263 | 100.00 |
| INDI08 | 261 | 261 | 100.00 |
| INDI09 | 257 | 257 | 100.00 |
| INDI12 | 349 | 349 | 100.00 |

### pemex_statements

| Document | Cells | Harmonized | % |
|---|---:|---:|---:|
| 2020_Pemex_EFCD.pdf | 4,773 | 88 | 1.84 |
| 2021_Pemex_EFCD.pdf | 4,626 | 90 | 1.95 |
| Dictamen Consolidado dic 2019.pdf | 4,826 | 88 | 1.82 |
| E.F. Consolidados 2025.pdf | 4,320 | 72 | 1.67 |
| PetroleosMexicanos_efc 2022.pdf | 4,907 | 92 | 1.87 |
| PetroleosMexicanos_efc2023.pdf | 4,900 | 55 | 1.12 |
| dictamen 2018.pdf | 4,794 | 53 | 1.11 |
| efd_2024.pdf | 4,723 | 78 | 1.65 |

The 128 BDI tables not listed above have 0 homologated cells (they are in the raw layer and the coverage report `docs/bdi_coverage.md`); the full frame is `pm.coverage()`.

## How to read the figures

- The percentage is low by design: the library maps *concepts*, not tables. Each annex concept takes one row of its table (for example the "Total" row), the PDF mappers take a few notes and tables of the audited statements, and the SHCP file is the whole public-finance database of which the library maps six series.
- A higher percentage is not a goal in itself: a concept is added when a published control figure can be compared with it, not to cover cells.
- `pemex_statements`: the PDF mappers deliver 700 distinct (document, page, value) figures; 616 of them are a figure of a table the raw layer detected (the covered cells). The other 84 have no figure cell with that value on that page: note sentences, or a table the raw layer did not detect. They are not counted as cells.
- The 4 annex rows with a year-shift note (known_differences.md) count as homologated: the value is delivered as printed. The block tables of 1T26 and 3T26, which print every year one behind, are not mapped, so their cells count as **not** homologated (the "Total" row alone would have delivered 11 and 13 values).
- The SEC row is in facts, the SHCP row in rows: they are the raw layers' own units, so they are not summed with the cells of the others.
