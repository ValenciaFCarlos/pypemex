# BDI coverage (F20): every table of the menu, its state and the reason

Read on 2026-12-21 with `pm.pemex_bdi_coverage()`; the figures are in the raw layer `pm.pemex_bdi_raw_cells()` (one row per printed figure, nothing mapped to a concept). Nothing is published. Figures come from Pemex ("Información proporcionada por PEMEX / Information provided by PEMEX"); pypemex is not official.

```python
import pypemex as pm
cov = pm.pemex_bdi_coverage()              # one row per menu entry: branch, code, status, reason, cells, rows, periods, unit, version
raw = pm.pemex_bdi_raw_cells()             # one row per figure: table_code, section, original_label, period, value, unit, source, version, partial_period...
pm.pemex_bdi_documents()                   # what the DOCINST branch of the menu holds (listed, nothing downloaded)
```

## Counts

- **The catalog of the mission (86 menu entries under `EXTWEB` and `DATABR` plus the 5 codes the library reads that those branches do not list = 91 rows, 90 distinct codes)**: 63 READ, 28 PARTIAL, 0 NOT READ (rows); by distinct code 63 / 27 / 0; 50,442 figures.
- **Plus the third branch `DOCINST`** (58 leaves; the site opens each as a table page, the same as the others, so they were read like the rest): 12 of its codes were already in the first count (7 sit in `EXTWEB`/`DATABR` too, and 5 are the codes the library reads that those branches do not list: `INDI01`, `INDI07`, `INDI08`, `INDI09`, `INDI12`) and 46 are new distinct codes. With it: 144 menu entries, 136 distinct codes, **91 READ, 45 PARTIAL, 0 NOT READ** (by distinct code; 98 / 46 / 0 by entry), **86,495 figures**.

## What the three states mean

- **READ**: the annual export was read completely. Every printed figure became one cell (checked: the number of figure tokens in the file equals the number of cells; also checked outside the library over the 261 files of this run, 0 differences) and nothing about the layout is ambiguous.
- **PARTIAL**: read, every figure is in the raw layer, with one limitation written in `reason`. The limitations met: (a) *mixed units*: some rows print their own unit in the label (`(MMpcd)`, `(Mt)`) and the others carry the table's unit line, which may not apply to them; (b) *a label repeats under the same headings*: the printed indentation does not tell the blocks apart (for example `Región Marina Noreste` under each reserve class), so a row is identified by its `line`, not by its label path; (c) *no unit*: the table prints none, or prints it without parentheses (read as the unit and said so); (d) *only the Total row came* although the menu title announces a breakdown ("por país de destino").
- **NOT READ**: nothing usable came, with the literal reason (HTTP error, login or access control = `BLOCKED`, not a table, every figure `N/D`, layout not recognised). **In this run no table ended NOT READ.** Nineteen tables failed on a first pass and were read after a fix or a retry: six because the first version of the library refused table codes with an underscore (`GPROD_G`...); six because the site answered with something that was not the table (`RVALORI`, `IVALXCO`, `DAVACEPPGN`, `DAELPRPPR`, `AEPSPMX1`, `RSVREG`; the library retries once, these were retried in a later pass and came); seven because their layout was not known (one period per export: `HCSRSV`, `REPETRE`, `AEPSTRI5A`; band `OBSERVADO` without `I/`: `AEPSPMX2A`, `AEPSTRI1`, `AEPSTRI5`, `AEPSTRI8`). No table asked for a login and none was insisted on.

`N/D` is not a cell (the BDI has no figure). The printed dash `--` (1,143 tokens in the run) is not a cell either: it is not a figure and the BDI does not say what it means; it is not turned into a zero.

## How each layout is read

| Layout | Tables | How |
|---|---|---|
| Years in the columns (`I/2019`, `I/2020`...), band `OBSERVADO-ANUAL` | most | one export for 1960-2026 |
| Years in the columns as plain `2019`, band `OBSERVADO` | the Anuario capacity tables (`AEPSTRI1`, `AEPSTRI5`, `AEPSTRI8`...) | same, header without `I/` |
| **One period, a dimension in the columns** (refineries, reserve classes): the export of a range holds the first year only | `REPETRE`, `HCSRSV`, `RSVANL`, `AEPSTRI5A` | one export per year from the latest year back, until three consecutive years have no figure; the column header is in `column_label` |
| A row that is only `(unit)` | `AEPSPEP10` | gives the unit of the rows below it (`unit_source = section`) |

A figure is identified by (`document`, `line`, `column_label`, `period`); over the 86,495 figures of this run that key has 0 duplicates. The hierarchy in `section` comes from the printed indentation, which the BDI does not keep consistent (a `Total` row printed deeper than the rows it adds up, a crude type printed at the same level as its destinations): treat it as a best effort and use `line` when the order matters. The row printed at the end of most tables with a blank label (it repeats the first total) is not a cell.

The titles in `table_title` are the ones of the menu. The titles printed inside the CSV vary (some tables print an institution, a department, a structure note and then the title), so the reader does not guess which line is the title.

## Totals

| State | Menu entries | Distinct codes | Figures (cells) |
|---|---|---|---|
| READ | 98 | 91 | 52,581 |
| PARTIAL | 46 | 45 | 33,914 |
| NOT READ | 0 | 0 | 0 |
| **All** | **144** | **136** | **86,495** |

## Información estadística por proceso

53 entries: 34 READ, 19 PARTIAL, 0 NOT READ.

| Code | Title | State | Figures | Rows | Periods | Unit | Reason |
|---|---|---|---|---|---|---|---|
| `MESTADOP` | Estadísticas operativas seleccionadas | PARTIAL | 2,508 | 65 | 1960-2026 | miles de barriles diarios | mixed units: MMpcd, Mbpced, Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `INDI04` | Elaboración de productos petrolíferos | READ | 344 | 9 | 1960-2026 | miles de barriles diarios |  |
| `INDI13` | Elaboración de productos petroquímicos | READ | 385 | 11 | 1990-2026 | miles de toneladas |  |
| `INDI05` | Volumen de las ventas internas de productos petrolíferos y gas natural | READ | 525 | 12 | 1960-2026 | miles de barriles diarios |  |
| `INDI06` | Valor de las ventas internas de productos petrolíferos y gas natural | READ | 435 | 12 | 1990-2026 | millones de pesos |  |
| `INDI14` | Volumen de las ventas internas de productos petroquímicos | READ | 327 | 9 | 1990-2026 | miles de toneladas |  |
| `INDI15` | Valor de las ventas internas de productos petroquímicos | READ | 327 | 9 | 1990-2026 | millones de pesos |  |
| `IPET22` | Estructura de precios de gasolinas y diesel | READ | 507 | 45 | 1994-2026 | pesos por litro |  |
| `IPET31` | Estructura de precios de turbosina y combustóleo | READ | 494 | 42 | 1994-2026 | pesos por litro |  |
| `EQUIPOS01` | Equipos de perforación en operación por región y activo | PARTIAL | 670 | 39 | 1990-2026 | equipos | 4 rows repeat a label under the same headings (the first: 'Región Marina Noreste', lines 15 and 35): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `EPERFO01` | Número de pozos perforados por región y activo | PARTIAL | 647 | 39 | 1990-2026 | pozos | 4 rows repeat a label under the same headings (the first: 'Región Marina Noreste', lines 15 and 35): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `ETERMIN01` | Número de pozos terminados por región y activo | PARTIAL | 656 | 39 | 1990-2026 | pozos | 4 rows repeat a label under the same headings (the first: 'Región Marina Noreste', lines 15 and 35): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `HCSRSV` | Reservas de Hidrocarburos, vigente a partir de 2003 | PARTIAL | 2,358 | 20 | 1998-2025 | millones de barriles de petróleo crudo equivalente | one period per export: read year by year (1995-2026, stopped after 3 consecutive years without a figure); mixed units: MMMpc, MMb, MMbpce (a row without its own unit carries the table's unit line); 12 rows repeat a label under the same headings (the first: 'Región Marina Noreste', lines 13 and 19): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `EQUIPOS` | Equipos de perforación en operación por región y activo | PARTIAL | 929 | 42 | 1990-2026 | número de equipos promedio | 16 rows repeat a label under the same headings (the first: 'Región Marina Noreste', lines 14 and 41): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `EPERFO` | Número de pozos perforados por región y activo | PARTIAL | 795 | 38 | 1990-2026 | pozos | 16 rows repeat a label under the same headings (the first: 'Región Marina Noreste', lines 14 and 41): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `ETERMIN` | Número de pozos terminados por región y activo | PARTIAL | 798 | 39 | 1990-2026 | pozos | 16 rows repeat a label under the same headings (the first: 'Región Marina Noreste', lines 14 and 41): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `HCSRSV` | Reservas de Hidrocarburos, vigente a partir de 2003 | PARTIAL | 2,358 | 20 | 1998-2025 | millones de barriles de petróleo crudo equivalente | one period per export: read year by year (1995-2026, stopped after 3 consecutive years without a figure); mixed units: MMMpc, MMb, MMbpce (a row without its own unit carries the table's unit line); 12 rows repeat a label under the same headings (the first: 'Región Marina Noreste', lines 13 and 19): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `EQPE20` | Equipos de perforación en operación | READ | 603 | 22 | 1990-2026 | equipos |  |
| `PERF20` | Número de pozos perforados | READ | 588 | 22 | 1990-2026 | pozos |  |
| `TERM20` | Número de pozos terminados | READ | 587 | 22 | 1990-2026 | pozos |  |
| `PROCRU18` | Producción de hidrocarburos líquidos por region y activo | READ | 493 | 16 | 1990-2026 | miles de barriles diarios |  |
| `EGASRAI` | Producción de gas natural por región y activo | READ | 1,177 | 39 | 1990-2026 | millones de pies cúbicos diarios |  |
| `EGASCAM` | Producción de gas natural en campos seleccionados | READ | 1,792 | 77 | 1990-2026 | millones de pies cúbicos diarios |  |
| `EDISGN` | Producción y distribución de gas natural, vigente a partir de 2009 | READ | 659 | 20 | 1990-2026 | millones de pies cúbicos diarios |  |
| `PRODGASB18` | Producción de gas natural por regiones y activos | PARTIAL | 623 | 27 | 1990-2026 | millones de pies cúbicos diarios | 7 rows repeat a label under the same headings (the first: 'Subdirección de Producción Región Marina Noreste', lines 23 and 37): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `DISTGAS18` | Producción y distribución de gas natural, vigente de 2018 a 2019 | READ | 677 | 24 | 1990-2026 | millones de pies cúbicos diarios |  |
| `RPROREF` | Proceso de petróleo crudo por refinería | READ | 987 | 36 | 1990-2026 | miles de barriles diarios |  |
| `RPETROL` | Elaboración de productos petrolíferos | PARTIAL | 1,347 | 51 | 1990-2026 | miles de barriles diarios | mixed units: Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `GASOTERDI` | Gasolinas terminadas disponibles | READ | 24 | 3 | 2019-2026 | miles de barriles diarios |  |
| `REPETRE` | Elaboración de productos petrolíferos por refinería | READ | 4,918 | 25 | 1990-2026 | miles de barriles diarios | one period per export: read year by year (1987-2026, stopped after 3 consecutive years without a figure) |
| `RVOLVIN` | Volumen de las ventas internas | PARTIAL | 1,080 | 32 | 1960-2026 | metros cúbicos | mixed units: Mt, metros cúbicos (a row without its own unit carries the table's unit line) |
| `RVALORI` | Valor de las ventas internas | READ | 902 | 33 | 1990-2026 | millones de pesos |  |
| `GPROD_G` | Elaboración de productos en complejos procesadores de gas | PARTIAL | 146 | 4 | 1990-2026 | miles de barriles diarios | mixed units: MMpcd, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `GPROGAC_G` | Proceso de gas y condensados | PARTIAL | 253 | 7 | 1990-2026 | millones de pies cúbicos diarios | mixed units: MMpcd, Mbd, millones de pies cúbicos diarios (a row without its own unit carries the table's unit line) |
| `GBALGSE_G` | Balance de gas seco | READ | 550 | 17 | 1990-2026 | millones de pies cúbicos diarios |  |
| `GBALGLP_G` | Balance de gas licuado | PARTIAL | 633 | 13 | 1960-2026 | Miles de barriles diarios | mixed units: Mb, Miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `GVOLVIN_G` | Volumen de ventas internas | PARTIAL | 215 | 5 | 1960-2026 | millones de pies cúbicos diarios | mixed units: MMpcd, Mbd, Mt, millones de pies cúbicos diarios (a row without its own unit carries the table's unit line) |
| `GVALVIN_G` | Valor de ventas internas | READ | 222 | 6 | 1990-2026 | millones de pesos |  |
| `QEPTROQ` | Elaboración de productos petroquímicos | READ | 1,755 | 70 | 1990-2026 | miles de toneladas |  |
| `QEPTQC` | Elaboración de productos petroquímicos por complejo | PARTIAL | 2,100 | 87 | 1990-2026 | miles de toneladas | 1 rows repeat a label under the same headings (the first: 'Hidrogeno De Btx', lines 56 and 58): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `QVOLVIN` | Volumen de las ventas internas | READ | 461 | 14 | 1990-2026 | miles de toneladas |  |
| `QVALORI` | Valor de las ventas internas | READ | 505 | 16 | 1990-2026 | millones de pesos |  |
| `IVOLXCO` | Volumen de las exportaciones de petróleo crudo por destino geográfico | PARTIAL | 541 | 23 | 1990-2026 | miles de barriles diarios | 2 rows repeat a label under the same headings (the first: 'América', lines 29 and 35): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `IVALXCO` | Valor de las exportaciones de petróleo crudo por destino geográfico | READ | 541 | 23 | 1990-2026 | millones de dólares |  |
| `IPREXCO` | Precio de las exportaciones de petróleo crudo por destino geográfico | READ | 623 | 29 | 1990-2026 | dólares por barril |  |
| `IVOLXPA` | Volumen de las exportaciones de petróleo crudo por país de destino | PARTIAL | 37 | 1 | 1990-2026 | miles de barriles diarios | only one row came with the export, but the title announces a breakdown ('Volumen de las exportaciones de petróleo crudo por país de destino'): the detail rows are not in the annual export |
| `IVOLXPP` | Volumen del comercio exterior de productos petrolíferos y gas natural | READ | 788 | 23 | 1960-2026 | miles de barriles diarios |  |
| `IVALXPT` | Valor del comercio exterior de productos petrolíferos y gas natural | READ | 742 | 25 | 1990-2026 | millones de dólares |  |
| `IVOLXPQ` | Volumen del comercio exterior de productos petroquímicos | READ | 495 | 20 | 1990-2026 | miles de toneladas |  |
| `IVALXPQ` | Valor del comercio exterior de productos petroquímicos | READ | 494 | 20 | 1990-2026 | millones de dólares |  |
| `IVOLUX` | Volumen del comercio exterior de hidrocarburos y sus derivados | READ | 413 | 12 | 1960-2026 | miles de barriles diarios |  |
| `IVALORX` | Valor del comercio exterior de hidrocarburos y sus derivados | READ | 494 | 15 | 1990-2026 | millones de dólares |  |
| `NVISWEB` | Número de visitas a las páginas de eBDI | READ | 7 | 1 | 2020-2026 | número |  |

## Datos Abiertos

33 entries: 25 READ, 8 PARTIAL, 0 NOT READ.

| Code | Title | State | Figures | Rows | Periods | Unit | Reason |
|---|---|---|---|---|---|---|---|
| `DAESOPS` | Estadísticas operativas seleccionadas | PARTIAL | 1,120 | 29 | 1960-2026 | miles de barriles diarios | mixed units: MMpcd, Mbpced, Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `DAELPROPGL` | Elaboración de productos petrolíferos y gas licuado | READ | 349 | 7 | 1960-2026 | miles de barriles diarios |  |
| `DAELPROPQS` | Elaboración de productos petroquímicos | READ | 385 | 11 | 1990-2026 | miles de toneladas |  |
| `DAVOVIPPGL` | Volumen de las ventas internas de productos petrolíferos y gas licuado | READ | 349 | 7 | 1960-2026 | miles de barriles diarios |  |
| `DAVAVIPPGL` | Valor de las ventas internas de productos petrolíferos y gas licuado | READ | 259 | 7 | 1990-2026 | millones de pesos |  |
| `DAVOVIPPQ` | Volumen de las ventas internas de productos petroquímicos | READ | 327 | 9 | 1990-2026 | miles de toneladas |  |
| `DAVAVIPPQ` | Valor de las ventas internas de productos petroquímicos | READ | 327 | 9 | 1990-2026 | millones de pesos |  |
| `DAVOEXPCDG` | Volumen de las exportaciones de petróleo crudo por destino geográfico | READ | 154 | 5 | 1990-2026 | miles de barriles diarios |  |
| `DAVAEXPCDG` | Valor de las exportaciones de petróleo crudo por destino geográfico | READ | 154 | 5 | 1990-2026 | millones de dolares |  |
| `DAPREXPCDG` | Precio de las exportaciones de petróleo crudo por destino geográfico | READ | 154 | 5 | 1990-2026 | dolares por barril |  |
| `DAVACEPPGN` | Valor del comercio exterior de productos petrolíferos y gas licuado | READ | 74 | 2 | 1990-2026 | millones de dolares |  |
| `DAVOCEPPGN` | Volumen del comercio exterior de productos petrolíferos y gas licuado | READ | 104 | 2 | 1960-2026 | miles de barriles diarios |  |
| `DAVOCEPP` | Volumen del comercio exterior de productos petroquímicos | READ | 74 | 2 | 1990-2026 | miles de toneladas |  |
| `DAVACEPP` | Valor del comercio exterior de productos petroquímicos | READ | 74 | 2 | 1990-2026 | millones de dolares |  |
| `DAVACEHCD` | Valor del comercio exterior de hidrocarburos y sus derivados | READ | 473 | 13 | 1990-2026 | millones de dolares |  |
| `DAVOCEHCD` | Volumen del comercio exterior de hidrocarburos y sus derivados | PARTIAL | 373 | 10 | 1960-2026 | miles de barriles diarios | mixed units: MMpcd, Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `DAPROC` | Producción de hidrocarburos líquidos | READ | 37 | 1 | 1990-2026 | miles de barriles diarios |  |
| `DAPROGN` | Producción de gas natural | READ | 37 | 1 | 1990-2026 | millones de pies cúbicos diarios |  |
| `DANPZST` | Número de pozos terminados | READ | 37 | 1 | 1990-2026 | pozos |  |
| `DAPRCCREF` | Proceso de petróleo crudo por refinería | PARTIAL | 37 | 1 | 1990-2026 | miles de barriles diarios | only one row came with the export, but the title announces a breakdown ('Proceso de petróleo crudo por refinería'): the detail rows are not in the annual export |
| `DAELPRPPR` | Elaboración de productos petrolíferos en el Sistema Nacional de Refinación | READ | 431 | 12 | 1990-2026 | miles de barriles diarios |  |
| `DAELPRPQPR` | Elaboración de productos petroquímicos en el Sistema Nacional de Refinación | READ | 37 | 1 | 1990-2026 | miles de toneladas |  |
| `DAVAVIPR` | Valor de las ventas internas de productos petrolíferos elaborados en el Sistema Nacional de Refinación | READ | 343 | 10 | 1990-2026 | millones de pesos |  |
| `DAVOVIPR` | Volumen de ventas internas de productos petrolíferos elaborados en el Sistema Nacional de Refinación | PARTIAL | 366 | 9 | 1960-2026 | miles de barriles diarios | mixed units: Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `DABALDIVPR` | Balanza de divisas de productos petrolíferos | READ | 111 | 3 | 1990-2026 | millones de dolares |  |
| `DAELPRCPG` | Elaboración de productos en Complejos Procesadores de Gas | PARTIAL | 146 | 4 | 1990-2026 |  | mixed units: (none), MMpcd (a row without its own unit carries the table's unit line); no unit printed for 111 figures (the table has no unit line) |
| `DAPRGCOCPG` | Proceso de gas y condensados en Complejos Procesadores de Gas | PARTIAL | 74 | 2 | 1990-2026 |  | mixed units: MMpcd, Mbd (a row without its own unit carries the table's unit line) |
| `DAVAVIPGPB` | Valor de ventas internas de productos elaborados en los Complejos Procesadores de Gas | READ | 222 | 6 | 1990-2026 | millones de pesos |  |
| `DABADIPGPB` | Balanza de divisas de productos elaborados en los Complejos Procesadores de Gas | READ | 111 | 3 | 1990-2026 | millones de dolares |  |
| `DAELPRPQPQ` | Elaboracion de productos petroquimicos en Complejos Petroquimicos | READ | 381 | 11 | 1990-2026 | miles de toneladas |  |
| `DAVAVIPPQO` | Valor de las ventas internas de productos petroquímicos elaborados en los Complejos Petroquimicos | PARTIAL | 327 | 9 | 1990-2026 | millones de pesos | 1 rows repeat a label under the same headings (the first: 'Otros', lines 15 and 17): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `DAVOVIPPQO` | Volumen de las ventas internas de productos petroquímicos elaborados en los Complejos Petroquimicos | PARTIAL | 327 | 9 | 1990-2026 | miles de toneladas | 1 rows repeat a label under the same headings (the first: 'Otros', lines 15 and 17): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `DABALDIPPQ` | Balanza de divisas de productos elaborados en Complejos Petroquimicos | READ | 74 | 2 | 1990-2026 | millones de dolares |  |

## Documentos e Información Institucional

58 entries: 39 READ, 19 PARTIAL, 0 NOT READ.

| Code | Title | State | Figures | Rows | Periods | Unit | Reason |
|---|---|---|---|---|---|---|---|
| `AEPSPMX1` | Estadísticas operativas seleccionadas. | PARTIAL | 2,126 | 60 | 1960-2026 | miles de barriles diarios | mixed units: MMpcd, Mbpced, Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `AEPSPMX2A` | Protección Ambiental | PARTIAL | 211 | 14 | 2010-2025 |  | mixed units: (none), MMpc, Mt, t (a row without its own unit carries the table's unit line); no unit printed for 176 figures (the table has no unit line) |
| `AEPSPMX3` | Recursos humanos | PARTIAL | 31 | 1 | 1996-2026 | plazas ocupadas | the unit line is not in parentheses: the last header line 'plazas ocupadas' is read as the unit |
| `AEPSPMX4` | Elaboración de productos petroquímicos | READ | 83 | 9 | 2009-2026 | miles de toneladas |  |
| `AEPSPMX5` | Elaboración de productos petroquímicos por centro de trabajo | READ | 838 | 26 | 1990-2026 | miles de toneladas |  |
| `RSVREG` | Reservas y producción de hidrocarburos totales | READ | 748 | 28 | 1990-2026 | millones de barriles de petróleo crudo equivalente |  |
| `RSVANL` | Reservas de hidrocarburos | PARTIAL | 2,368 | 21 | 1998-2025 | millones de barriles de petróleo crudo equivalente | one period per export: read year by year (1995-2026, stopped after 3 consecutive years without a figure); mixed units: MMMpc, MMb, MMbpce (a row without its own unit carries the table's unit line); 12 rows repeat a label under the same headings (the first: 'Subdirección de Producción Región Marina Noreste', lines 15 and 21): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `AEPSPEP3` | Perforación de pozos y explotación de campos | PARTIAL | 572 | 19 | 1990-2026 | pozos | mixed units: Mbpced, pozos (a row without its own unit carries the table's unit line); 1 rows repeat a label under the same headings (the first: 'Productivos', lines 14 and 17): the printed indentation does not tell the blocks apart; rows are kept apart by line |
| `AEPAPEP4` | Perforación de pozos | READ | 640 | 18 | 1990-2026 | pozos |  |
| `AEPSPEP5` | Produccion de hidrocarburos liquidos por region y activo | READ | 421 | 16 | 1990-2026 | miles de barriles diarios |  |
| `AEPSPEP6` | Produccion de hidrocarburos liquidos por region y tipo | READ | 185 | 5 | 1990-2026 | miles de barriles diarios |  |
| `AEPSPEP7` | Producción de petróleo crudo en campos seleccionados | READ | 1,020 | 41 | 1990-2026 | miles de barriles diarios |  |
| `ASIGSELC` | Producción de hidrocarburos líquidos en asignaciones seleccionadas | READ | 765 | 57 | 1990-2026 | miles de barriles diarios |  |
| `AEPSPEP8` | Producción de gas natural por región y activo | READ | 772 | 27 | 1990-2026 | millones de pies cúbicos diarios |  |
| `AEPSPEP9` | Producción de gas natural en campos seleccionados | READ | 1,792 | 77 | 1990-2026 | millones de pies cúbicos diarios |  |
| `ASIGSELG` | Producción de gas en asignaciones seleccionadas | READ | 2,902 | 369 | 1990-2026 | millones de pies cúbicos diarios |  |
| `AEPSPEP10` | Producción de gas natural por tipo en campos seleccionados | READ | 1,000 | 45 | 1990-2026 |  |  |
| `AEPSPEP11` | Produccion de hidrocarburos liquidos y gas natural por entidad federativa | PARTIAL | 1,117 | 35 | 1990-2026 | miles de barriles diarios | mixed units: MMpcd, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `AEPSPEP13` | Distribución de gas natural | READ | 659 | 20 | 1990-2026 | millones de pies cúbicos diarios |  |
| `DISTGAS18` | Distribución de gas natural (válido a partir de 2018) | READ | 677 | 24 | 1990-2026 | millones de pies cúbicos diarios |  |
| `AEPSTRI1` | Capacidad de proceso en plantas de gas | PARTIAL | 189 | 6 | 1990-2025 | millones de pies cúbicos diarios | the unit line is not in parentheses: the last header line 'millones de pies cúbicos diarios' is read as the unit; mixed units: Mbd, millones de pies cúbicos diarios (a row without its own unit carries the table's unit line) |
| `AEPSTRI2` | Proceso de gas y condensados por complejo | PARTIAL | 735 | 23 | 1990-2026 | millones de pies cúbicos diarios | mixed units: Mbd, millones de pies cúbicos diarios (a row without its own unit carries the table's unit line) |
| `AEPSTRI3` | Balance de gas natural seco | READ | 426 | 13 | 1990-2026 | millones de pies cúbicos diarios |  |
| `AEPSTRI4` | Elaboración de productos en complejos procesadores de gas | PARTIAL | 309 | 6 | 1960-2026 | miles de barriles diarios | mixed units: MMpcd, Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `AEPSTRI5` | Capacidad de proceso en refinerías | PARTIAL | 291 | 9 | 1990-2025 | miles de barriles diarios | mixed units: Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `AEPSTRI5A` | Capacidad de proceso por refinería | READ | 1,699 | 8 | 1990-2025 | miles de barriles diarios | one period per export: read year by year (1987-2026, stopped after 3 consecutive years without a figure) |
| `AEPSTRI6` | Elaboración de productos en refinerías | PARTIAL | 831 | 27 | 1990-2026 | miles de barriles diarios | mixed units: Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `AEPSTRI7` | Proceso de crudo y elaboración de productos petrolíferos por refinería | READ | 662 | 20 | 1990-2026 | miles de barriles diarios |  |
| `AEPSTRI8` | Capacidad por complejo petroquímico | PARTIAL | 312 | 10 | 1990-2025 | miles de toneladas | the unit line is not in parentheses: the last header line 'miles de toneladas' is read as the unit |
| `AEPSTRI9` | Elaboracion de Petroquimicos por centro de trabajo | PARTIAL | 2,406 | 82 | 1990-2026 | miles de toneladas | the unit line is not in parentheses: the last header line 'miles de toneladas' is read as the unit |
| `AEPSTRI10` | Volumen de ventas internas | PARTIAL | 1,402 | 36 | 1960-2026 | miles de barriles diarios | mixed units: MMpcd, Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `AEPSTRI11` | Valor de ventas internas | READ | 1,289 | 37 | 1990-2026 | millones de pesos |  |
| `AEPSTRI12` | Estaciones de servicio por entidad federativa | PARTIAL | 571 | 33 | 2000-2026 | número | the unit line is not in parentheses: the last header line 'número' is read as the unit |
| `ANE33BZ` | Volumen del comercio exterior de hidrocarburos y sus derivados | PARTIAL | 413 | 12 | 1960-2026 | miles de barriles diarios | mixed units: MMpcd, Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `ANE33AZ` | Valor del comercio exterior de hidrocarburos y sus derivados | READ | 494 | 15 | 1990-2026 | millones de dólares |  |
| `ANE35BZ` | Volumen de las exportaciones de petróleo crudo por destino geográfico | READ | 541 | 23 | 1990-2026 | miles de barriles diarios |  |
| `ANE35AZ` | Valor de las exportaciones de petróleo crudo por destino geográfico | READ | 541 | 23 | 1990-2026 | millones de dólares |  |
| `ANE37Z` | Precio promedio del petróleo crudo exportado | READ | 183 | 7 | 1990-2026 | dólares por barril |  |
| `ANE38Z` | Precio promedio del petróleo crudo exportado por destino geográfico | READ | 625 | 31 | 1990-2026 | dólares por barril |  |
| `ANE39BX` | Volumen del comercio exterior de productos petrolíferos y otros | READ | 1,047 | 40 | 1960-2026 | miles de barriles diarios |  |
| `ANE39AX` | Valor del comercio exterior de productos petrolíferos y otros | READ | 870 | 42 | 1990-2026 | millones de dólares |  |
| `ANE42Y` | Volumen del comercio exterior de petroquímicos | READ | 437 | 15 | 1990-2026 | miles de toneladas |  |
| `ANE41Y` | Valor del comercio exterior de petroquímicos | READ | 436 | 15 | 1990-2026 | millones de dólares |  |
| `INDI01` | Producción de hidrocarburos líquidos (Estructura por tipo vigente a partir de 2004, con información desde 2002) | READ | 287 | 10 | 1990-2026 | miles de barriles diarios |  |
| `INDI02` | Producción de gas natural | READ | 191 | 8 | 1990-2026 | millones de pies cúbicos diarios |  |
| `INDI03` | Proceso de gas y fraccionamiento de líquidos | PARTIAL | 327 | 9 | 1990-2026 |  | no unit printed for 327 figures (the table has no unit line) |
| `INDI04` | Elaboración de productos petrolíferos | READ | 344 | 9 | 1960-2026 | miles de barriles diarios |  |
| `INDI05` | Volumen de las ventas internas de productos petrolíferos y gas natural | READ | 525 | 12 | 1960-2026 | miles de barriles diarios |  |
| `INDI06` | Valor de las ventas internas de productos petrolíferos y gas natural | READ | 435 | 12 | 1990-2026 | millones de pesos |  |
| `INDI07` | Volumen de las exportaciones de petróleo crudo | READ | 263 | 9 | 1990-2026 | miles de barriles diarios |  |
| `INDI08` | Valor de las exportaciones de petróleo crudo | READ | 261 | 9 | 1990-2026 | millones de dólares |  |
| `INDI09` | Precio promedio de exportación de petróleo crudo | READ | 257 | 8 | 1990-2026 | dólares por barril |  |
| `INDI10` | Valor del comercio exterior de hidrocarburos y sus derivados | READ | 328 | 9 | 1990-2026 | millones de dólares |  |
| `INDI11` | Volumen de las exportaciones de productos petrolíferos, gas natural y petroquímicos | PARTIAL | 248 | 7 | 1990-2026 | miles de barriles diarios | mixed units: MMpcd, Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `INDI12` | Volumen de las importaciones de productos petrolíferos, gas natural y petroquímicos | PARTIAL | 349 | 8 | 1960-2026 | miles de barriles diarios | mixed units: MMpcd, Mt, miles de barriles diarios (a row without its own unit carries the table's unit line) |
| `INDI13` | Elaboración de productos petroquímicos | READ | 385 | 11 | 1990-2026 | miles de toneladas |  |
| `INDI14` | Volumen de las ventas internas de productos petroquímicos | READ | 327 | 9 | 1990-2026 | miles de toneladas |  |
| `INDI15` | Valor de las ventas internas de productos petroquímicos | READ | 327 | 9 | 1990-2026 | millones de pesos |  |
