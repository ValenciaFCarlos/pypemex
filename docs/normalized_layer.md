# Normalized layer (F24)

Read on 2026-12-24 over the repository cache (`.cache`). Nothing is published. Figures come from Pemex; pypemex is not official.

```python
import pypemex as pm
cells = pm.normalized_cells()                              # annexes, BDI and audited PDFs: one row per cell with a figure
cells = pm.normalized_cells(sources=["pemex_bdi"])        # one source
pm.coverage(sources=["pemex_annexes"])                     # now with the columns `normalized` and `normalized_percent`
```

The raw layers say *what is printed*. The homologated layer (the curated concepts of the mappers) says *what it means*, for a small part of it. This layer is not a step between them: it is a branch from the raw layer, next to the mappers of the homologated layer. **Every cell with a figure gets an identifier made by a rule, without inventing a name and without interpreting a label.** The identifier says "this printed cell", never "this is the net result". The layer reads every cell with a figure of the raw layer (not only the homologated ones); the mapped rows are used only as a lookup by cell address, so a cell a mapper already homologates keeps its concept and is linked to the identifier, and the others have `concept` missing and `homologated=False`. The curated concepts do not change. The SEC and the SHCP are not in this layer.

## The rule

```
cell_id = "<source>:" + hex(SHA-256( RULE ␟ field1 ␟ field2 ␟ ... ))[:20]
```

`RULE` is the literal `pm-cell-v1` (a change of the rule changes every identifier, on purpose); `␟` is U+001F. Each field is the text as published with its whitespace collapsed to single spaces: case, accents and footnote marks `(1)` are **kept**. Nothing is lower-cased, translated, matched against a catalog or summed.

| Source | A cell is | Fields of the identifier, in order |
|---|---|---|
| `pemex_annexes` | a figure cell of a sheet (the same cells `pm.coverage` counts: numeric, outside the label columns A-B, not a printed year header) | document, table title, `table_slot`, heading, row label, column path, `column_slot`, period, unit, currency |
| `pemex_bdi` | a figure of `pemex_bdi_raw_cells()` | table code, heading (`section`), row label, column header, period, unit, currency |
| `pemex_statements` | a formatted amount of a detected table (`figure`) | document, `page N table M`, heading, row label, column header, column number, period, unit, currency |

How each field is read, per source:

- **Document or table.** Annexes: the workbook file name (each is a different publication) and the title found by content (`find_tables`), never the sheet number. If one workbook prints the same title on several sheets, `table_slot` is 1 for the first, 2 for the next. BDI: the table code (`cvecua`); the document name is *not* in the identifier because it carries the year range of the download (`INDI01_annual_1960_2026.csv`). PDF: the file name plus the page and the table number on the page (these are positions in a fixed file).
- **Heading.** Annexes: the nearest row above that has a label in column A-B and nothing in a data column, after the column headers (a row such as "Actividad de financiamiento"). BDI: `section` as the raw layer prints it. PDF: the nearest row above of the same table that has one single cell of text.
- **Row label.** As printed: annexes, the text of columns A-B of the row; BDI, `original_label`; PDF, the first text cell of the row left of the figure.
- **Column path.** Annexes: the header texts over the column, top to bottom, joined by ` | ` (a printed band such as "Del 1 de enero al 31 de diciembre de" covers its columns up to the next header of its row; a printed year header counts as header text). `column_slot` is the position of the column inside its innermost header: it tells apart the two columns under one merged "Variación" (a percent and an amount). BDI: `column_label`. PDF: `header`, plus the column number.
- **Period.** The years (1900-2099) the column path prints, joined by `/`; empty when it prints none (a "Variación" column has no period; it is not guessed). BDI: the printed period of the column. A period that a row prints in its *label* (a debt maturity "enero 2026 - diciembre 2026") is in the row label.
- **Unit and currency.** Unit: the one the row prints in its label (`(Mbd)`), else the one the column header prints (`(MXN millones)`), else the heading's, else the only one the sheet's header prints; the column `unit_source` says which (`label`, `column`, `section`, `sheet`, `none`). BDI and PDF: the unit the raw layer carries. Currency: MXN, USD, EUR, JPY or GBP only when the unit (or, for the annexes, the column path) names it; empty otherwise (a barrel is not a currency).

The original labels are kept apart in `table`, `table_title`, `section`, `row_label` and `column_path`; none is rewritten, so a user who disagrees with a reading can rebuild it from the columns.

### Properties

- **Deterministic and stable between runs.** Only SHA-256 of the fields; no counter, no random, no Python `hash`. Two runs, two machines, any order of the rows give the same identifier (tested: `tests/test_normalized_cells.py`, and on the real data below).
- **Independent of the layout where the layout is not content.** The sheet number, the CSV line and the row position are not in the identifier (the sheets are renumbered between years; the BDI line moves when a row is added).
- **Does not mix two distinct cells.** If two cells print the same of every field (a label repeated under the same heading, column and period), they are *tied*: the position in the source (sheet and cell; CSV line, column and period; page, table, row and column) is added to the fields of the tied cells only, and they are flagged `ambiguous=True`. So an identifier never points at two cells (tested: unique in every run), at the price that a tied cell's identifier depends on its position.
- **Does not depend on the curated link.** `concept` and `homologated` are added after the identifier is made.
- **What changes an identifier on purpose.** Another label (a footnote mark moved), another header, another unit: it is another printed cell. The identifier is stable for the same publication, not a bridge between publications; matching the same concept across years is what the curated concepts do.

## Columns of `pm.normalized_cells()`

`cell_id`, `source`, `document`, `table`, `table_title`, `section`, `row_label`, `column_path`, `period`, `unit`, `unit_source`, `currency`, `value`, `table_slot`, `column_slot`, `location` (where the cell is: `sheet 26 | M10`; `line 17 | column  | period 2000`; `page 84 | table 1 | row 13 | column 7`), `ambiguous`, `concept` (the curated concept(s), `; ` if two concepts take the cell, missing when none) and `homologated`.

## Ten real cells per source

Five homologated and five that are not, chosen with a fixed seed (`random_state=7`). `\|` is the separator inside a column path as the frame holds it. The first column is the identifier without its `<source>:` prefix.

### pemex_annexes

| `cell_id` | Document | Table | Heading | Row label | Column path | Period | Unit | Currency | Curated concept |
|---|---|---|---|---|---|---|---|---|---|
| `1277b53c448208b4ab85` | Anexos 4T23_D.xlsx | Impuestos y derechos |  | Derecho por la utilidad compartida | Del 1 de enero al 31 de diciembre de \| 2023 \| (USD millones) | 2023 | USD millones | USD | `shared_profit_duty` |
| `9a24aad129e32e2150df` | Anexos 2T26.xls | Estados consolidados de flujo de efectivo | Actividad de financiamiento | Incremento a las aportaciones del Gobierno Federal | Al 30 de junio de \| 2026 \| (MXN millones) | 2026 | MXN millones | MXN | `federal_government_contributions` |
| `23ab121b856040d0d516` | Anexos 4T24_D.xls | Perfil de vencimientos de la deuda financiera |  | enero 2026 - diciembre 2026 | Al 31 de diciembre de \| (MXN millones) |  | MXN millones | MXN | `debt_maturity\|pesos\|2026-01_2026-12` |
| `729f9e8357271790908a` | Anexos_3T25.xls | Estado de resultados consolidado |  | Otros gastos | Del 1 de enero al 30 de septiembre de \| 2025 \| (USD millones) | 2025 | USD millones | USD | `other_expenses` |
| `5d3f8e3ef3ffb9f85005` | Anexo 4T25.xls | Costos y gastos de operación |  | Costos y gastos de operación | Del 1 de octubre al 31 de diciembre de \| 2024 \| (MXN millones) | 2024 | MXN millones | MXN | `operating_costs_and_expenses` |
| `d6d100c07c69a640329b` | Anexos 4T22D.xls | Balance general consolidado |  | Documentos por cobrar a largo plazo |  \| Variación \| (MXN millones) |  | MXN millones | MXN |  |
| `f1d9248c5b33cfbcb792` | Anexos 4T19D.xls | Estados consolidados de flujo de efectivo | Actividades de operación | Pozos no exitosos | Al 31 de diciembre de \| Variación \| (MXN millones) |  | MXN millones | MXN |  |
| `6881241cf0dea17f2105` | Anexos 4T19D.xls | Producción de petroquímicos |  | Metanol | Del 1 de enero al 31 de diciembre de \| Variación |  |  |  |  |
| `6a78d32e1196f271d360` | Anexos 4T24_D.xls | Equipos de perforación en operación promedio |  | Desarrollo | Del 1 de enero al 31 de diciembre de \| Variación |  |  |  |  |
| `a4c77ccadbcefb2e6ae0` | Anexo 4T25.xls | Producción de hidrocarburos líquidos por bloques |  | Activo de Producción Cantarell | 2025 \| 2T \| (Mbd) | 2025 | Mbd |  |  |

### pemex_bdi

| `cell_id` | Document | Table | Heading | Row label | Column path | Period | Unit | Currency | Curated concept |
|---|---|---|---|---|---|---|---|---|---|
| `030721c0c1c5431c76ee` | INDI05_annual_1960_2026.csv | INDI05 | Total productos petrolíferos | Diesel desulfurado |  | 2000 | miles de barriles diarios |  | `bdi\|INDI05\|diesel_desulfurado` |
| `6c5d55a5defbf5bb5d49` | INDI05_annual_1960_2026.csv | INDI05 | Total productos petrolíferos | Asfaltos |  | 2004 | miles de barriles diarios |  | `bdi\|INDI05\|asfaltos` |
| `48841e8f6dbde249786f` | INDI12_annual_1960_2026.csv | INDI12 | Total | Gas licuado a |  | 1996 | miles de barriles diarios |  | `bdi\|INDI12\|gas_licuado` |
| `8ba6402651671ea97b4f` | INDI07_annual_1960_2026.csv | INDI07 | Por región | Lejano Oriente c |  | 2025 | miles de barriles diarios |  | `bdi\|INDI07\|por_region\|lejano_oriente` |
| `41be497443603fa12e35` | INDI05_annual_1960_2026.csv | INDI05 | Total productos petrolíferos | Combustóleo |  | 2004 | miles de barriles diarios |  | `bdi\|INDI05\|combustoleo` |
| `71ddbebdeacbe76121f0` | DAVAVIPPQ_annual_1960_2026.csv | DAVAVIPPQ | TOTAL > DERIVADOS DEL METANO | AMONIACO Y METANOL |  | 1997 | millones de pesos | MXN |  |
| `f702f71718a7534157c3` | QEPTROQ_annual_1960_2026.csv | QEPTROQ | Total > Derivados del etano | Polietileno baja densidad |  | 2026 | miles de toneladas |  |  |
| `29fc7290db7dcb035651` | RSVANL_annual_2015_2015.csv | RSVANL |  | Total Valores oficiales dictaminados por CNH | Gas seco MMbpce | 2015 | MMbpce |  |  |
| `f47dc6794fd6dcf3f25e` | AEPSTRI10_annual_1960_2026.csv | AEPSTRI10 | Petroquímicos (d,e) (Mt) | Otros (j) |  | 2009 | miles de barriles diarios |  |  |
| `954f1259bdd22162cb84` | DAVAVIPPQO_annual_1960_2026.csv | DAVAVIPPQO | Total | Otros |  | 1994 | millones de pesos | MXN |  |

### pemex_statements

| `cell_id` | Document | Table | Heading | Row label | Column path | Period | Unit | Currency | Curated concept |
|---|---|---|---|---|---|---|---|---|---|
| `580b84ea3fc99ab49157` | PetroleosMexicanos_efc 2022.pdf | page 84 table 1 | Financiamiento de activos de | infraestructura | extranjera |  | miles de pesos | MXN | `debt_by_instrument\|usd\|infrastructure_asset_financing\|foreign` |
| `ee1faeeb865b9b06331d` | 2021_Pemex_EFCD.pdf | page 91 table 1 | Libor más 2.0% a 3.75% y Fed effective más | Crédito revolvente | Moneda extranjera |  | miles de pesos | MXN | `debt_by_instrument\|usd\|revolving_credit\|foreign` |
| `9ff2714b3d818ff55951` | Dictamen Consolidado dic 2019.pdf | page 88 table 1 | Tasa fija de 1.875% a 5.5% | Emisión de bonos | Moneda nacional |  | miles de pesos | MXN | `debt_by_instrument\|eur\|bonds\|mxn` |
| `dffb68cc1fb764976b9b` | efd_2024.pdf | page 82 table 1 | Financiamiento de activos de | Total en dólares | Moneda nacional |  | miles de pesos | MXN | `debt_by_currency\|usd\|total\|mxn` |
| `ee5e9bc4bab7d51e854c` | efd_2024.pdf | page 83 table 1 | Otras monedas | Total del principal en moneda nacional (C) | Moneda nacional |  | miles de pesos | MXN | `debt_totals\|principal` |
| `ede38e4817f8fa354385` | PetroleosMexicanos_efc2023.pdf | page 72 table 1 | Pozos, ductos, propiedades, planta y | Patrimonio (déficit), neto | Oga rrio |  | miles de pesos | MXN |  |
| `41bf02155218a453d6e2` | Dictamen Consolidado dic 2019.pdf | page 159 table 1 | Actividades de financiamiento: | Pagos de arrendamiento | Consolidado |  | miles de pesos | MXN |  |
| `ac467f27d10fd82cba3f` | dictamen 2018.pdf | page 55 table 1 | Ingresos por ventas: | Ingresos por servicios | subsidiarias operativas |  | miles de pesos | MXN |  |
| `8a36881c0003e41f56c0` | 2021_Pemex_EFCD.pdf | page 48 table 1 | Principales productos o servicios | Servicios | Transformación |  | miles de pesos | MXN |  |
| `413d31411980ea4d591b` | efd_2024.pdf | page 9 table 1 | Ventas netas: | Costo de lo vendido | 2024 | 2024 | miles de pesos | MXN |  |

## Result on the real cache

| Source | Cells with a figure | With identifier | Unique identifiers | Tied (`ambiguous`) | Homologated, linked to their curated concept |
|---|---:|---:|---:|---:|---:|
| `pemex_annexes` | 93,848 | 93,848 (100.00 %) | 93,848 | 8,047 | 7,655 |
| `pemex_bdi` | 86,495 | 86,495 (100.00 %) | 86,495 | 5,906 | 2,721 |
| `pemex_statements` | 37,869 | 37,869 (100.00 %) | 37,869 | 3,162 | 616 |
| Total | 218,212 | 218,212 | 218,212 | 17,115 | 10,992 |

Two runs of `pm.normalized_cells()` over the same cache give the same 218,212 identifiers in the same order. Every (source, document, table, location) points at one identifier and the other way round. The homologated counts are 7,655 (annexes; 5,689 in F23, before the pre-2019 annexes), 2,721 and 616: the link uses the same matching as `pm.coverage` and the mappers were not touched (`git diff` of `normalize/pemex_*.py` and `extract/` is empty).

How complete the reading of each field is (a cell with an empty field is still identified; the empty field is what the source prints or what the raw layer could not place):

| Field | `pemex_annexes` | `pemex_bdi` | `pemex_statements` |
|---|---:|---:|---:|
| Unit empty | 13,101 (23.2 %) | 614 (0.7 %) | 1 |
| Period empty | 27,177 (48.2 %) | 0 | 27,123 (71.6 %) |
| Row label empty | 440 | 0 | 723 |
| Column path empty | 31 | 75,152 (86.9 %: no dimension in the columns) | 7,335 (19.4 %) |
| Currency named | 33,185 | 14,273 | 37,868 |

## Collisions and ambiguities found, and how they were resolved

1. **Hash collisions between different fields: none.** 218,212 cells, 218,212 distinct 20-digit identifiers (80 bits). The test of uniqueness runs over every real source (network test) and over the synthetic frames.
2. **Two columns under one printed header** (the merged "Variación" over a percent and an amount; 20,787 annex cells were tied on the first reading because of this and of the next point). Resolved by the *slot*: the position of the column inside its innermost header (`column_slot`). It is part of the identifier, so the two are told apart without a label that is not printed.
3. **The same title on several sheets of one workbook** ("Ingresos por ventas y servicios" appears on three sheets of a quarterly annex, with different layouts). Resolved by `table_slot` (1 for the first sheet with that title, 2 for the next, in sheet order). The sheet number itself is not used.
4. **Cells that print the same of every field: tied, 17,115 cells (7.8 %; 12,220, 6.8 %, in F24 before the ten pre-2019 annual annexes were added; the breakdown below is the F24 one, except the annex total, now 8,047).** Resolved by adding the position to the identifier of the tied cells only and flagging them `ambiguous=True`. Where they come from:
   - `pemex_annexes`, 3,152 cells in 1,451 groups (1,361 pairs; the rest 4, 5 or 7 cells). The largest tables: *Instrumentos financieros derivados* (1,096), *Ingresos por ventas y servicios* (560), *Indicadores financieros seleccionados* (406), *Perfil de vencimientos de la deuda financiera* (342), *Principales estadísticas de producción* (208): blocks of one sheet that repeat the same row label under the same heading (for example `Swaps de tasa de interés` is printed twice under the same heading in the derivatives table, in two blocks that no label-only row separates).
   - `pemex_bdi`, 5,906 cells in 2,017 groups (1,081 pairs, 936 groups of four). 3,744 are the two reserve tables, `RSVANL` and `HCSRSV` (1,872 each): the rows "Probadas", "Probables" and "Posibles" carry figures themselves and are also the heading of the four regional rows below them, so the region repeats under three headings the raw layer does not keep as `section` (a heading with figures is a data row). The rest are the drilling tables (`EQUIPOS`, `ETERMIN`, `EPERFO` and their `01` variants, checked on `EQUIPOS`): the same region is printed under two parent rows that carry figures ("Total exploración" and the development block), so the region repeats under a heading the raw layer does not keep. The parent row is not guessed: the BDI indentation is "not consistent" (see `normalize/pemex_bdi_raw.py`).
   - `pemex_statements`, 3,162 cells in 1,303 groups (up to 9 cells). Typeset labels that wrap onto several lines (the first line is the row label, the continuation is a row of its own) and the same row label in two sub-tables of one page.
   The position makes these identifiers depend on the layout of the file: if a row is inserted above, a tied cell changes identifier; an untied cell does not. That is the trade-off of never mixing two cells.
5. **The BDI document name carries the year range of the download** (`INDI01_annual_1960_2026.csv`), so it is not in the identifier; the table code is.
6. **A PDF page prints one unit for the page** (`miles de pesos`). The currency of a PDF cell is the page's unit as the raw layer carries it, even for a column titled "Moneda extranjera" (its header is in `column_path`). It is *not* corrected: reading the header as a currency is an interpretation this layer does not make.
7. **Footnote marks differ between years** (`Producción total (Mbd)(1)` vs `(2)`), so the same line in two annexes has two identifiers. This is the rule working as intended (the identifier is of a printed cell); the bridge between years is the curated concept.
8. **Cells in the label columns and printed year headers are not figures** and keep out of the layer, exactly as in `pm.coverage` (483 numbers in the label columns and 142 year headers of the annexes).

## The 84 PDF figures with no cell (F23)

`coverage_by_cells.md` says the PDF mappers deliver 700 distinct (document, page, value) figures and 616 are a figure cell of the raw layer; the other 84 have no cell. They are **not** cells, so they have no identifier here; the question is what they are. They were counted and listed only: no figure of them was read as data.

Method: each of the 84 keys was looked for among (a) the lines of its page that the raw layer left outside every table (`lost`: lines with a formatted amount that no table took) and (b) the cells of its page.

| What the 84 are | Figures |
|---|---:|
| Printed in a **line of prose** outside every detected table (a sentence of the notes with 6 or more words) | 69 |
| Printed in a **wrapped line** of such a sentence (a shorter continuation line, same paragraphs) | 11 |
| **Sentences of the notes, in total** | **80** |
| A cell of a detected table that is not a formatted amount (no thousands separator or decimal point, so not a `figure`): `dictamen 2018.pdf` page 102 (2) and `Dictamen Consolidado dic 2019.pdf` page 89 (2) | 4 |
| Not found on the page | 0 |

So **80 of the 84 (95.2 %) are figures of the sentences of the notes**, and the other 4 are table cells the raw layer holds as unformatted numbers. By document and page (count of figures):

| Document | Pages (figures) |
|---|---|
| `dictamen 2018.pdf` | 102 (2, table cell), 109 (6), 139 (2) |
| `Dictamen Consolidado dic 2019.pdf` | 89 (2, table cell), 97 (6), 125 (2) |
| `2020_Pemex_EFCD.pdf` | 103 (6), 131 (2) |
| `2021_Pemex_EFCD.pdf` | 100 (6), 129 (4) |
| `PetroleosMexicanos_efc 2022.pdf` | 91 (6), 117 (4) |
| `PetroleosMexicanos_efc2023.pdf` | 89 (6), 115 (4), 116 (2) |
| `efd_2024.pdf` | 90 (6), 122 (6), 123 (2) |
| `E.F. Consolidados 2025.pdf` | 89 (6), 120 (4) |

The recurring pages are the same two notes in every PDF (the note on the exchange-rate effect on the debt and on the net result, and the note on the duty on hydrocarbons). A decision for the owner, not taken here: the mappers deliver values from those sentences, which no cell of a table backs; they stay as the F23 left them.

## What this layer does not do

- It does not assign or change a concept, sum, convert units or currencies, or choose between two sources that differ (both stay, each with its own identifiers).
- It does not cover the SEC (facts) or the SHCP (rows); their units are not cells of a table.
- It does not bridge publications: the same line in two annexes has two identifiers (item 7).
- It does not read the 84 sentence figures.
