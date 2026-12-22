# Annex tables not mapped to the catalog

Generated from the real annexes (14 default workbooks: audited annual from 2019, quarterly from 2025) with `pm.pemex_annexes_tables()` and the catalog. A table is *mapped* when at least one catalog concept took a row from it. Index sheets are not counted.

- **Before F5:** 479 tables detected, 77 mapped, **402 unmapped**.
- **After F5:** 479 detected, 98 mapped, **381 unmapped**.
- **After F6:** 479 detected, 132 mapped, **347 unmapped** (+34 tables: 7 of Impuestos y derechos, 14 of Intereses a cargo e intereses a favor, 13 of Instrumentos financieros derivados).
- **After F7:** 479 detected, 159 mapped, **320 unmapped** (+27 tables: see the F7 section at the end).
- **After F22:** 478 detected (one index sheet was read as a table), 472 mapped, **6 unmapped** (+313 tables: see "After F22" at the end).

Titles are grouped as printed (accents and case ignored). "Unmapped before" is the group of the 402; "after F5" and "after F6" are what is still unmapped once the concepts of each mission are in. "Sheets" are the sheet numbers where the unmapped tables sit across the annexes: the numbers move between years, which is why tables are found by title.

| Title | Unmapped before F5 | Unmapped after F5 | Unmapped after F6 | Annexes | Sheets | Relation to the inventory |
|---|---:|---:|---:|---:|---|---|
| Principales estadísticas de producción | 15 | 15 | 15 | 14 | 1, 2 | Operations data; the inventory takes it from the BDI (section 4). BDI is out of scope for this mission. |
| Costos y gastos de operación | 14 | 14 | 14 | 14 | 21, 22, 23, 24 | Not used by the inventory. |
| Equipos de perforación en operación promedio | 14 | 14 | 14 | 14 | 8, 9, 10 | Operations data; not in the inventory. |
| Exposición del principal de la deuda financiera | 14 | 14 | 14 | 14 | 29, 30, 31, 32 | Inventory: debt in USD, 84 % (section 8). The annex prints shares (0.8399), not amounts; a different table shape. |
| Impuestos y derechos | 14 | 7 | 0 | 14 | 23, 24, 25, 26 | Inventory: DUC / DEXTH / DEXPH / DPB (section 2, today from PDF). F5 mapped the DPB row; F6 mapped DUC, extraction duties and exploration duties (see the notes). |
| Indicadores financieros | 14 | 14 | 14 | 14 | 19, 20, 21, 22 | Not used by the inventory. |
| Indicadores financieros seleccionados | 14 | 14 | 14 | 14 | 26, 27, 28, 29 | Not used by the inventory. |
| Indicadores seleccionados | 14 | 14 | 14 | 14 | 24, 25, 26, 27 | Not used by the inventory. |
| Ingresos por ventas y servicios | 14 | 14 | 14 | 14 | 20, 21, 22, 23 | Not used by the inventory. |
| Instrumentos financieros derivados | 14 | 14 | 1 | 14 | 30, 31, 32, 33 | Inventory: DerivadosFinancieros (section 2) is the result line of the interest table. F6 mapped the mark to market and the notional amount of the first block (derivatives associated with debt and assets). One table stays unmapped: see the notes. |
| Intereses a cargo e intereses a favor | 14 | 14 | 0 | 14 | 22, 23, 24, 25 | Inventory: costo financiero / ingreso financiero / derivados (sections 2 and 7). F6 mapped the net, cost, income and derivatives lines. |
| Perfil de vencimientos de la deuda financiera | 14 | 14 | 14 | 14 | 28, 29, 30, 31 | Inventory: V1 = 345.2 (section 8) = short_term_debt. The annex splits it by currency group; reaching it needs a sum, which the library does not do. |
| Pozos terminados y en operación | 14 | 14 | 14 | 14 | 7, 8, 9 | Operations data; not in the inventory. |
| Proceso de crudo | 14 | 14 | 14 | 14 | 9, 10, 11 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Proceso de gas natural y producción | 14 | 14 | 14 | 14 | 11, 12, 13 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de gas natural y envío de gas a la atmósfera | 14 | 14 | 14 | 14 | 5 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de petrolíferos | 14 | 14 | 14 | 14 | 10, 11, 12 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Seguridad industrial y protección ambiental | 14 | 14 | 14 | 14 | 13, 14, 15, 16 | Operations data; not in the inventory. |
| Tipos de cambio y precios de referencias promedio | 14 | 14 | 14 | 14 | 17, 18, 19, 20 | Not used by the inventory (it has no exchange rate or Brent series). |
| Volumen de exportaciones | 14 | 14 | 14 | 14 | 15, 16, 17, 18 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Volumen de importaciones | 14 | 14 | 14 | 14 | 16, 17, 18, 19 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Volumen de ventas en el país | 14 | 14 | 14 | 14 | 14, 15, 16, 17 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de gas natural por activo integral | 13 | 13 | 13 | 13 | 6 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de petroquímicos | 13 | 13 | 13 | 13 | 12, 13, 14 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Información sísmica | 12 | 12 | 12 | 12 | 7 | Operations data; not in the inventory. |
| Principales estadísticas Deer Park | 11 | 11 | 11 | 11 | 13, 14, 15 | Operations data; not in the inventory. |
| Estado de Situación Financiera | 9 | 0 | 0 | 9 | 26, 27 | Not used by the inventory. |
| Producción de crudo por tipo | 9 | 9 | 9 | 9 | 3 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de crudo por bloques | 8 | 8 | 8 | 8 | 4 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Balance general consolidado | 5 | 0 | 0 | 5 | 25, 26, 27, 28 | Not used by the inventory. |
| Producción de hidrocarburos líquidos por bloques | 5 | 5 | 5 | 5 | 4 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de hidrocarburos líquidos por tipo | 5 | 5 | 5 | 5 | 3 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Operating Offshore Platforms | 1 | 1 | 1 | 1 | 8 | Not used by the inventory. |
| Producción de crudo por Subdirección y Activos | 1 | 1 | 1 | 1 | 4 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de gas por Subdirección y Activos | 1 | 1 | 1 | 1 | 6 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| **Total** | **402** | **381** | **347** | | | |

## Per annex

| Annex | Detected | Mapped before F5 | Unmapped before F5 | Mapped after F5 | Unmapped after F5 | Mapped after F6 | Unmapped after F6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Anexo 4T25.xls | 35 | 6 | 29 | 8 | 27 | 9 | 26 |
| Anexos 1T25.xls | 34 | 5 | 29 | 6 | 28 | 9 | 25 |
| Anexos 1T26.xls | 35 | 6 | 29 | 8 | 27 | 10 | 25 |
| Anexos 2T25.xls | 35 | 6 | 29 | 8 | 27 | 10 | 25 |
| Anexos 2T26.xls | 35 | 6 | 29 | 8 | 27 | 10 | 25 |
| Anexos 3T26.xls | 35 | 6 | 29 | 8 | 27 | 10 | 25 |
| Anexos 4T19D.xls | 33 | 5 | 28 | 6 | 27 | 9 | 24 |
| Anexos 4T20_D.xls | 32 | 5 | 27 | 6 | 26 | 9 | 23 |
| Anexos 4T21D.xls | 33 | 5 | 28 | 6 | 27 | 9 | 24 |
| Anexos 4T22D.xls | 34 | 5 | 29 | 6 | 28 | 9 | 25 |
| Anexos 4T23_D.xlsx | 35 | 5 | 30 | 6 | 29 | 9 | 26 |
| Anexos 4T24_D.xls | 34 | 5 | 29 | 6 | 28 | 9 | 25 |
| Anexos 4T25D.xls | 35 | 6 | 29 | 8 | 27 | 10 | 25 |
| Anexos_3T25.xls | 34 | 6 | 28 | 8 | 26 | 10 | 24 |
| **Total** | **479** | **77** | **402** | **98** | **381** | **132** | **347** |

Notes:

- Not every unmapped table is worth mapping: the production, processing and trade-volume tables belong to the BDI side of the inventory.
- The annexes before 2025 and 1T25 print no Derecho petrolero del bienestar row. F6 mapped their taxes table through the Derecho por la utilidad compartida row, so no Impuestos y derechos table is left unmapped.
- Extraction and exploration duties ("Derechos a la extracción", "Derechos a la exploración") are printed only by `Anexo 4T25.xls` and `Anexos 4T25D.xls` (with 2024 as comparative); the 2026 quarterly annexes print the exploration row but neither the extraction nor the shared-profit row. No older annex has them (4T19D prints English-labelled duty rows, all zero): the inventory's DEXTH / DEXPH 2019-2023 cannot be read from the annexes, and 2024 only as the 4T25D comparative.
- `Anexo 4T25.xls` (unaudited) sheet 32 prints `0` where the header "Al 31 de diciembre de" should be, so the periods of its derivatives table cannot be read without guessing. It stays unmapped (the audited `Anexos 4T25D.xls` maps).

## F7: maturities by currency, exposure in percent, income tax

Measured the same way as above (14 default annexes, `version_policy="all"`, cache of the repo). Design: [maturities_exposure_design.md](maturities_exposure_design.md).

| Title | Unmapped after F6 | Unmapped after F7 | Note |
|---|---:|---:|---|
| Exposición del principal de la deuda financiera | 14 | 0 | Shares delivered in percent (`debt_exposure\|...`). |
| Perfil de vencimientos de la deuda financiera | 14 | 1 | `debt_maturity\|...`. `Anexo 4T25.xls` (unaudited) prints `0` where the header "Al 31 de diciembre de" should be, so the year is not read from the table and it is not guessed: it stays unmapped (same case as its derivatives table). |
| Impuestos y derechos | 0 | 0 | Already mapped; F7 adds the `income_tax` row (no new table). |

| Annex | Mapped after F7 | Unmapped after F7 |
|---|---:|---:|
| Anexo 4T25.xls | 10 | 25 |
| Anexos 1T25.xls | 11 | 23 |
| Anexos 1T26.xls | 12 | 23 |
| Anexos 2T25.xls | 12 | 23 |
| Anexos 2T26.xls | 12 | 23 |
| Anexos 3T26.xls | 12 | 23 |
| Anexos 4T19D.xls | 11 | 22 |
| Anexos 4T20_D.xls | 11 | 21 |
| Anexos 4T21D.xls | 11 | 22 |
| Anexos 4T22D.xls | 11 | 23 |
| Anexos 4T23_D.xlsx | 11 | 24 |
| Anexos 4T24_D.xls | 11 | 23 |
| Anexos 4T25D.xls | 12 | 23 |
| Anexos_3T25.xls | 12 | 22 |
| **Total** | **159** | **320** |

## After F9

Still 479 detected, 159 mapped, **320 unmapped**. The three new concepts (D&A, investing flow, financing flow) take rows from the cash-flow statement, a table that `operating_cash_flow` already mapped, so no new table counts as mapped. The catalog goes from 42 to 45 concepts; the "Costos y gastos de operación" table (which also prints a D&A row) stays unmapped.

## After F10

Still 479 detected, 159 mapped, **320 unmapped** (recomputed with the 14 default workbooks). The new rows (`segment_external_sales`, `segment_fuel_incentive`) come from the segment table, which `segment_sales` already mapped, so no new table counts as mapped. The catalog stays at 45 concepts: the segment rows are listed apart in `SEGMENT_ROWS` (now four rows: total sales, external sales, fuel incentive, operating income).

## After F22

Measured the same way as above (the 14 default workbooks, `version_policy="all"`, repo cache): **472 of 478 tables mapped, 6 unmapped** (before: 159 of 479, 320 unmapped).

- **479 became 478.** In `Anexos 4T21D.xls` the index sheet (named *Índice*) has no "Contenido" title, so the first title it lists ("Principales estadísticas de producción") was read as a table of its own. `find_tables` now also takes a sheet named *Índice* as an index. That removes one false, unmapped table from the denominator; counted the old way the figure is 472 of 479.
- **"Mapped" means one row.** A table counts as mapped when at least one catalog concept took a row from it. F22 reads **one row per title** (two for *Costos y gastos de operación* and for *Seguridad industrial y protección ambiental*): the other rows of those tables are in the raw layer (`pm.pemex_annexes_raw_cells()`), not in the catalog. The coverage figure says which tables the catalog reads, not how much of each.
- **The brief said 41 titles.** The F5 inventory has 33 titles for 402 unmapped tables; after F10 there were 30 titles (320 tables) still unmapped. Those 30 are the ones worked on.
- The catalog goes from 45 to 70 concepts (25 new; the cap of the mission was 30). Nothing was left over for another batch: every title that could be read with a stable row was read.

### Order followed

By the number of annexes that print the title (14 first), then by the shape of the table, simplest first:

1. **Years over columns, a row label that is the same in every annex.** This is the reader of F5-F10 plus a unit given by the concept, because these tables print none: production statistics, crude by type, gas production, seismic, wells, rigs, crude processing, petroleum products, gas processing, petrochemicals, Deer Park, safety, domestic sales, exports, imports, prices, financial ratios, selected financial indicators, selected indicators, revenue, costs. 21 titles, 11 to 14 annexes each.
2. **A year, then `1T..4T` under it** (production by block and by asset): a new reader, `_quarter_rows`, with a check against the file's own quarter (below). 2 titles, 14 annexes each (two older titles of the same tables included).
3. **Left out:** titles that print in one annex only, or whose header cannot be read without guessing (last section).

### Per title

| Title | Annexes | Concept(s) | Mapped | Not mapped |
|---|---:|---|---:|---|
| Principales estadísticas de producción | 14 | `total_hydrocarbons_production` | 14 | |
| Producción de crudo / hidrocarburos líquidos por tipo (renamed in 2025) | 14 | `heavy_crude_production` | 14 | |
| Producción de gas natural y envío de gas a la atmósfera | 14 | `natural_gas_production_total` | 14 | |
| Información sísmica | 12 | `seismic_3d_surveyed` | 12 | |
| Pozos terminados y en operación | 14 | `wells_completed` | 14 | |
| Equipos de perforación en operación promedio | 14 | `drilling_rigs_in_operation` | 14 | |
| Proceso de crudo | 14 | `crude_oil_processed` | 14 | |
| Producción de petrolíferos | 14 | `petroleum_products_production` | 14 | |
| Proceso de gas natural y producción | 14 | `natural_gas_processed` | 14 | |
| Producción de petroquímicos | 13 | `petrochemicals_production_total` | 13 | |
| Principales estadísticas Deer Park | 11 | `deer_park_total_processed` | 10 | 1 (4T22D), see below |
| Seguridad industrial y protección ambiental | 14 | `greenhouse_gas_emissions`, `sulfur_oxides_emissions` | 14 | |
| Volumen de ventas en el país | 14 | `domestic_dry_gas_sales_volume` | 14 | |
| Volumen de exportaciones | 14 | `crude_export_volume` | 14 | |
| Volumen de importaciones | 14 | `dry_gas_import_volume` | 14 | |
| Tipos de cambio y precios de referencias promedio | 14 | `mexican_blend_price` | 14 | the second block ("MXN por USD - Cierre") has its own header and is not read |
| Indicadores financieros | 14 | `ebitda_to_sales_ratio` | 14 | |
| Indicadores financieros seleccionados | 14 | `working_capital` | 14 | |
| Indicadores seleccionados | 14 | `exploration_production_sales_per_boe` | 14 | |
| Ingresos por ventas y servicios | 14 | `domestic_gasoline_sales_income` | 14 | |
| Costos y gastos de operación | 14 | `operating_costs_and_expenses`, `products_for_resale_purchases` | 14 | |
| Producción de crudo / hidrocarburos líquidos por bloques (4T22D: "por Subdirección y Activos") | 14 | `crude_production_by_block_total` | 12 | 2 (1T26, 3T26), see below |
| Producción de gas natural por activo integral (4T22D: "Producción de gas por Subdirección y Activos") | 14 | `natural_gas_production_by_asset_total` | 14 | |
| Operating Offshore Platforms | 1 | | 0 | 1 (4T23_D) |
| Perfil de vencimientos de la deuda financiera | 1 left | | 0 | 1 (Anexo 4T25.xls), as in F7 |
| Instrumentos financieros derivados | 1 left | | 0 | 1 (Anexo 4T25.xls), as in F6 |

### The six tables still unmapped, and why

| Table | Reason |
|---|---|
| `Anexos 1T26.xls` and `Anexos 3T26.xls`, "Producción de hidrocarburos líquidos por bloques" | **The table prints every year one behind its data.** In 1T26 the last column is labelled 2025 1T and holds the 2026 1T figure (1,652.36; the same figure, labelled 2026 1T, is in 2T26); 3T26 has the same error. The reader compares the last quarter the table labels with the quarter of the file name and, when they differ, maps nothing and counts the table in `unclassified_columns`. The years are not corrected. See known_differences.md. |
| `Anexos 4T22D.xls`, "Principales estadísticas Deer Park" | The first Deer Park table has no "Total procesado" row (it starts with "Proceso de crudo (Mbd)"), and its "Proceso de crudo" (260.9) is not the later "Total Procesado" (in 4T25D, crude 267.4 + other feedstock 44.2 = 311.6). No other row is the same in all 11 annexes. Not forced. |
| `Anexos 4T23_D.xlsx`, "Operating Offshore Platforms" | One annex only, English title and header ("As of December 31,"), a count of platforms by type. Nothing in the inventory uses it. |
| `Anexo 4T25.xls`, "Perfil de vencimientos de la deuda financiera" and "Instrumentos financieros derivados" | Unchanged since F6 and F7: the header prints `0` where "Al 31 de diciembre de" should be, so the date cannot be read without guessing. The audited `Anexos 4T25D.xls` maps. |

### Per annex

| Annex | Detected | Mapped after F7 | Mapped after F22 | Unmapped after F22 |
|---|---:|---:|---:|---:|
| Anexo 4T25.xls | 35 | 10 | 33 | 2 |
| Anexos 1T25.xls | 34 | 11 | 34 | 0 |
| Anexos 1T26.xls | 35 | 12 | 34 | 1 |
| Anexos 2T25.xls | 35 | 12 | 35 | 0 |
| Anexos 2T26.xls | 35 | 12 | 35 | 0 |
| Anexos 3T26.xls | 35 | 12 | 34 | 1 |
| Anexos 4T19D.xls | 33 | 11 | 33 | 0 |
| Anexos 4T20_D.xls | 32 | 11 | 32 | 0 |
| Anexos 4T21D.xls | 32 (was 33) | 11 | 32 | 0 |
| Anexos 4T22D.xls | 34 | 11 | 33 | 1 |
| Anexos 4T23_D.xlsx | 35 | 11 | 34 | 1 |
| Anexos 4T24_D.xls | 34 | 11 | 34 | 0 |
| Anexos 4T25D.xls | 35 | 12 | 35 | 0 |
| Anexos_3T25.xls | 34 | 12 | 34 | 0 |
| **Total** | **478** (was 479) | **159** | **472** | **6** |

### How the new tables are read

- **Units.** The operations tables print no "(MXN millones)" row. The concept gives the unit (`Mbd`, `MMpcd`, `Mbpced`, `MMt`, `Mt`, `km2`, `wells`, `rigs`, `USD/b`, `MXN/boe`, `ratio`); a unit the header does print (`(MXN millones)`, `(USD/boe)`) wins. Nothing is converted. The percent rule of F7 stays only for the exposure shares: a ratio such as `EBITDA / Ventas totales` is the fraction the annex prints (0.1859), not 18.59 %.
- **Row inside a block.** `AnnexConcept.after` makes a row count only after a row with a given label ("Gasolinas" after "Ventas en México"), for tables whose labels repeat per block.
- **A period that starts on a day other than the 1st.** Deer Park's annual column says "Del 20 de enero al 31 de diciembre de" (the acquisition date). It is not a calendar year, so only its quarters are delivered, and the two annual columns per annex are counted in `unclassified_columns`.
- **Check of the quarter grid.** For tables with a year over `1T..4T`, the last quarter labelled must be the quarter of the file name; otherwise the table is not mapped (above).
- Every F22 concept was checked against a figure of the audited `Anexos 4T25D.xls` (`F22_FIGURES` in `tests/test_pemex_annexes.py`). The fixture sheets are cell-by-cell copies of the real ones, made by `tools/annex_fixture_sheets.py`.
