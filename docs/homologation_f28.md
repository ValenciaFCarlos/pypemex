# Homologation F28: reserves and the SHCP, and what each kind of "verified" means

Read on 2026-12-24 over the repository cache (`.cache`). Nothing is published. Figures come from Pemex, the SHCP and the other sources named below; pypemex is not official. The literal `pm.coverage()` and `pm.coverage_by_topic()` outputs are [homologation_f28_coverage_before.txt](homologation_f28_coverage_before.txt) and [homologation_f28_coverage_after.txt](homologation_f28_coverage_after.txt); the reserve concepts, one line each, are in [homologation_reserves.md](homologation_reserves.md); the differences found are in [known_differences.md](known_differences.md), section 10; the order of work is the F28 section of [homologation_plan.md](homologation_plan.md).

## What "verified" means (read this before the numbers)

Not every control weighs the same. `pm.coverage_by_topic()` splits `verified` into `verified_bdi`, `verified_annex`, `verified_sec` and `verified_shcp` by where the figure that reproduces the concept sits. The rule is the one of F27 (`pypemex.validate.homologation_control`): the series of the concept is reproduced, in the same period and within tolerance, by the series of **one other row of another table**, in at least three periods and in at least three quarters of the periods that have a figure of 5 or more. In the order of strength:

| Kind | Column | What it proves | What it does not prove |
|---|---|---|---|
| **Published figure** (SHCP Cuenta Pública, the inventory's control figures of section 8, the 20-F) tested one by one | `previous` (the series of F6-F25 and the six SHCP series of F16, each with its test) | that the library returns the figure another publication prints | that the label means the same in both |
| **20-F of the SEC** (`companyfacts`) | `verified_sec` | the same figure is printed by Pemex in its filing | nothing about units that the 20-F does not carry (it has no volumes of reserves, see below) |
| **An annex** (another table of the annexes, or an annex against the BDI) | `verified_annex` | the same figure is printed in two documents of Pemex | that two tables measure the same thing when their series differ |
| **Another table of the BDI** | `verified_bdi` | the same figure is printed in two tables of the BDI. **The weakest**: many BDI tables are views of the same data, so this is one publication seen twice | that the figure is right; an error in the source would repeat in both |
| **No control** | `no_control` | nothing beyond a concept, a unit and a period as printed. It is homologated and **not** counted as verified | |

A control used in a test but not by the rule (for example, in `tests/test_f28_reserves_shcp.py` the `Total` of reserves equals the sum of `Probadas`, `Probables` and `Posibles`) is internal arithmetic of the table, it is not counted as verified, and the library never adds.

## Before and after

| Source | Unit | Cells | Homologated before | % | Homologated after | % | Verified (all kinds) | No control |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| BDI, topic `reserves` | cells | 5,474 | 748 | 13.66 | 5,474 | 100.00 | 5,371 (all `verified_bdi`) | 103 |
| BDI, all | cells | 86,495 | 62,538 | 72.30 | 67,264 | 77.77 | 38,460 (38,451 `verified_bdi`, 9 `verified_annex`) | 26,083 |
| SHCP, all | rows | 465,598 | 1,140 | 0.24 | 7,790 | 1.67 | 0 new (1,140 `previous`, each with a published-figure test) | 6,650 |
| Annexes, SEC, PDFs | | | unchanged | | unchanged | | | |

BDI `reserves`: before, only `RSVREG` (748 cells, no control); after, `HCSRSV` (2,358) and `RSVANL` (2,368) too. The 103 cells without control are `RSVREG` production rows (not reserves) and the `RSVANL` row `Total Valores oficiales de PEP`, which exists for two years only. No existing `cell_id` changed: the 86,495 identifiers of the BDI are the same before and after (checked by running the code of the previous commit and comparing them one by one; the 3,744 reserve cells whose label repeats were already told apart by their CSV line, which is the position the identifier already used).

SHCP by SUBTEMA of the file (`pm.coverage_by_topic()`, source `shcp`): revenue 3,230 of 120,932 rows (2.67 %), expenditure 3,420 of 220,690 (1.55 %), financing 570 of 87,556 (0.65 %), balance 570 of 36,420 (1.57 %). Pemex (`XKC...`, 36 series, 6,840 rows) is now fully mapped; the other 457,808 rows belong to other sectors and are not worked.

## Reserves: why the paths repeated and what was done

HCSRSV and RSVANL print one block per category: a row with figures (`Total`, `Probadas (3)`, `Probables`, `Posibles`) followed by the same four regions, each block separated by a blank line. **Every row is at indent 0**, and the category is a row with figures, not a heading, so the raw reader sees the region rows as `(heading "", label "Región Sur", column "Crudo MMb")` four times per year: 12 repeated labels per file, 468 repeated paths per table over the years, 3,744 cells that share their fields and were already told apart by their CSV line.

The fix is in the mapped layer only (`normalize_raw_path(block_heads=...)`, `pypemex.sources.pemex_bdi.BDI_BLOCK_HEADS`): the head of the block that holds the row (the printed label of the nearest row above that starts with `Total`, `Probadas`, `Probables` or `Posibles`) goes into the concept, and footnote marks of the labels and column headers are dropped for these two tables (`(2)` in one and `(b)` in the other print the same thing). The raw layer, the `cell_id` of every cell and the values do not change; the test compares the figures cell by cell.

Control for reserves: **only other tables of the BDI** (`HCSRSV`, `RSVANL`, `RSVREG` repeat each other). The local data inventory of the project (a working file, not in the repository; section 8) has no figure of reserves, and the 20-F in the cache (`companyfacts`) carries reserves only as the standardized measure in USD (`StandardizedMeasureOfDiscountedFutureNetCashFlows...`) and no volume in barrels: there is no figure to compare the volumes with, which is **SIN EVIDENCIA** in the sources read. The 20-F text itself (not in the cache) was not read. A web search for an independent publication of the 3P figure of 1 January 2025 found nothing usable.

Definitions: the tables print no definition of `Probables` or `Posibles`; for `Probadas` the footnote says that the SEC definitions are used (since 2003; RSVANL: applied retroactively from 1998). The notes mention the categories 1P, 2P and 3P but do not say which row is which, so no row is called 1P, 2P or 3P. See [homologation_reserves.md](homologation_reserves.md).

## SHCP: dictionary, concepts and controls

- **The dictionary and the metadata exist and were read** (`dic_datos_igfr_actual.pdf`, 76,242 bytes, and `metadatos_igfr_actual.pdf`, 78,869 bytes; fetched once each, kept in `.cache`, not in the repository; the PDFs print an address for questions that is not copied here). The dictionary defines the 16 columns and the sectors and units: unit "Miles de pesos"; base "Pagado: los flujos se registran en base al efectivo o equivalentes"; frequency monthly; type "Flujo"; diffusion 30 days after the month closes. It does **not** define any series (`CLAVE_DE_CONCEPTO` is "la clave que identifica a la serie"; `NOMBRE` "el nombre que identifica a la serie"): **what a series measures has no evidence beyond its printed name**. The English names in `pypemex.catalog.shcp` come from a rule and are names, not definitions.
- **What is Pemex.** The unit `Petróleos Mexicanos (PEMEX)` has 36 series (`XKC...`); `XKB...` is the same list for the rest of the direct-control paraestatal sector without Pemex. Pemex is the only one mapped.
- **Controls attempted.** (1) Against the annexes and the 20-F by the rule of F27 (annual sum of the twelve months in millions, for the comparison only): no pair is reproduced in three periods. The SHCP file records payments, the annexes and the 20-F print the accrual statements: `XKC0106` is about half of the sales of the annex; investment and interest paid come close in 2025 and not in 2023 or 2024 (known_differences.md, section 10). (2) Against Cuenta Pública: only the six series of F16 have a published-figure test (`docs/shcp_discovery.md`); a table of the Cuenta Pública with the Pemex series was **not searched** in F28. Result: the 35 new series are `no_control` (6,650 rows), none is counted as verified.
- Using `pm.shcp_table(keys=list(pypemex.sources.shcp.SHCP_MAPPED_KEYS))` returns the 41 series; the library does not add months.

## Not resolved

- A published figure for the volumes of reserves, to move the reserve cells above the weakest control.
- A Cuenta Pública table (or another publication) for the Pemex series of the SHCP other than `XKC0104`; the six series of F16 keep their tests.
- Which January the reserve column year refers to (F29: SIN EVIDENCIA, see [homologation_f29.md](homologation_f29.md), section 4). The unit of the `RSVREG` row `Reservas de gas seco (MMMpc)` was corrected in F29 (section 1).
- The other 457,808 rows of the SHCP file (other sectors) and the SHCP series that touch Pemex by name in the federal-government sectors.

## SHCP denominators (F29)

`pm.coverage()` gives two percentages for the SHCP, both in the same row. They answer different questions:

| Column | Denominator | Value |
|---|---|---:|
| `percent` | all 465,598 rows of the file (Pemex, the public sector, the federal government, banks and funds, other organisms) | 7,790 / 465,598 = 1.67 % |
| `pemex_percent` | the 6,840 rows of Pemex only (`XKC...`, 36 series x 190 months) | 6,840 / 6,840 = 100 % |

The first says how much of the file the library covers; the second, how much of Pemex. 458,758 rows (98.5 %) are not Pemex: 19.7 % are the public sector as a whole (`Sector Público Federal ...`), 10.5 % the federal government, 6.9 % paraestatal aggregates, 41.4 % other single organisms and 20.1 % banks and funds (table in [homologation_f29.md](homologation_f29.md), section 2). "Mapped" is not "verified": none of the 36 Pemex series is `verified`.
