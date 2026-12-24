# Homologation F27: more concepts, with their controls

Read on 2026-12-24 over the repository cache (`.cache`). Nothing is published. Figures come from Pemex and the other sources named below; pypemex is not official. The plan that came first is [homologation_plan.md](homologation_plan.md); the literal `pm.coverage()` outputs are [homologation_coverage_before.txt](homologation_coverage_before.txt) and [homologation_coverage_after.txt](homologation_coverage_after.txt); the per-topic output is [homologation_topics_after.txt](homologation_topics_after.txt); the concepts, one section per table, are in [homologation_concepts.md](homologation_concepts.md).

```python
import pypemex as pm
pm.coverage()              # unchanged definition: cells of the raw layer taken by a concept
pm.coverage_by_topic()     # F27: the same cells by topic, split into previous / verified / no control
pm.homologation_controls() # F27: one line per homologated row: the figure that reproduces it, or none
```

## Before and after

| Source | Unit | Cells | Homologated before | % | Homologated after | % | of which new and verified | new, no control |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `pemex_annexes` | cells | 93,848 | 7,655 | 8.16 | 41,841 | 44.58 | 3,087 | 31,099 |
| `pemex_bdi` | cells | 86,495 | 2,721 | 3.15 | 62,538 | 72.30 | 33,089 | 26,728 |
| `pemex_statements` | cells | 37,869 | 616 | 1.63 | 616 | 1.63 | not worked | not worked |
| `sec` | facts | 7,116 | 1,146 | 16.10 | 1,146 | 16.10 | not worked | not worked |
| `shcp` | rows | 465,598 | 1,140 | 0.24 | 1,140 | 0.24 | not worked | not worked |

The definition of *homologated* is the one of F23 (a row of the library's own mappers points at the cell and carries its figure; a cell counts once). The cells that were homologated before (7,655 and 2,721) are the same and keep the tests they had. **Only the new cells are split**: *verified* = the series of the concept is reproduced by another published figure (below); *no control* = homologated, with a concept, a unit and a period as printed, and nothing more claimed. No-control cells are not counted as verified anywhere.

By topic (`pm.coverage_by_topic()`; the topic is a grouping of tables by their printed title, `pypemex.catalog.topics`):

| Source | Topic | Cells | Before | Verified | No control | Open | Homologated % |
|---|---|---:|---:|---:|---:|---:|---:|
| annexes | `debt` | 6,691 | 1,618 | 174 | 2,325 | 2,574 | 61.53 |
| annexes | `cash_flow` | 5,775 | 463 | 93 | 2,813 | 2,406 | 58.34 |
| annexes | `revenue` | 34,254 | 3,465 | 1,837 | 5,097 | 23,855 | 30.36 |
| annexes | `taxes_duties` | 2,225 | 267 | 215 | 599 | 1,144 | 48.58 |
| annexes | `production` | 19,161 | 922 | 434 | 11,674 | 6,131 | 68.00 |
| annexes | `refining_gasoline` | 4,900 | 304 | 152 | 1,670 | 2,774 | 43.39 |
| annexes | `trade` | 3,736 | 152 | 0 | 1,476 | 2,108 | 43.58 |
| annexes | `financial_position` | 4,821 | 254 | 126 | 2,338 | 2,103 | 56.38 |
| annexes | `other` | 12,285 | 210 | 56 | 3,107 | 8,912 | 27.46 |
| BDI | `revenue` (value of domestic sales) | 5,158 | 435 | 2,932 | 1,464 | 327 | 93.66 |
| BDI | `production` | 29,882 | 287 | 13,435 | 9,353 | 6,807 | 77.22 |
| BDI | `refining_gasoline` | 28,935 | 869 | 6,243 | 12,922 | 8,901 | 69.24 |
| BDI | `trade` | 14,391 | 1,130 | 10,479 | 2,241 | 541 | 96.24 |
| BDI | `reserves` | 5,474 | 0 | 0 | 748 | 4,726 | 13.66 |
| BDI | `other` | 2,655 | 0 | 0 | 0 | 2,655 | 0.00 |

The BDI has no tables on debt, cash flow, or taxes and duties; those topics are in the annexes only.

## What was added

**Annexes (`pypemex.catalog.annex_tables`).** 32 tables are read row by row: every row that prints a figure under a period column is one concept `<table key>|<name>` (or `<table key>|<heading>|<name>`). The tables are: income statement, balance sheet, cash-flow statement, sales revenue, operating costs, taxes and duties, EBITDA reconciliation, finance costs and income, consolidated debt, derivative instruments, export, import and domestic sales volume, production statistics, crude processing, petroleum products, gas processing, petrochemicals, gas production and flaring, crude by type, wells, rigs, seismic, crude by block and gas by asset (the two with a year over 1T..4T), financial ratios and indicators, exchange rates and prices, safety and environment and Deer Park. The rows users search first have an English name from a rule; the others take the printed label as a slug, as the BDI does. A cell the F6-F25 concepts already take is not read twice, so those concepts keep their cells and their tests. The rows of a block whose total carries the year-shift note (known_differences.md, F23) carry the same note.

**BDI (`BDI_TABLES_F27`, `BDI_RAW_PATH_TABLES`).** 64 more tables are read by the strict reader and 34 by the printed path of the raw layer (heading, label, column header), in all 98 tables on top of the eight of F20. A table enters only if the path is unique per period (it is checked on every run, `normalize_raw_path`), and by the raw layer only if its state is READ. The unit of every cell is the one the raw layer reads for that row, not the table's: the strict reader gives a "miles de barriles diarios" unit to rows that print `Mt` or `MMpcd`, and about 1,400 cells of the 64 tables would have had the wrong unit. The values are the same as in the raw layer, cell by cell (checked on every one of the 64 tables).

Left out and why: 30 of the 136 tables (they stay in the raw layer): those whose row path repeats under no printed heading (`Otros` under several groups, reserves by category and region in `HCSRSV` and `RSVANL`: 468 repeated paths each), the PARTIAL ones and the ones with no annual header. The reserves are only partly covered for that reason (`RSVREG`, 748 cells).

## Controls: what verified means

A concept is a row followed through the workbooks (annexes) or one printed line (BDI). **Verified**: its series of figures is reproduced, in the same period, by the series of **one other row of another table** (of the BDI, the annexes or the 20-F), in at least three periods and in at least three quarters of the periods where it has a figure of 5 or more. Tolerance: one part per million inside a source, 0.06 across sources (the BDI prints one decimal, the 20-F rounds to millions). A row is never its own control, nor is another row of its own table. One equal figure can be a coincidence; a series of them is not. A pair that matched in only two periods across sources was seen (a gas field of an assignment and an LPG price) and the rule now asks for three.

What this proves and what it does not. It proves that a figure is printed the same in two places (another table of the BDI, another table of the annex, the 20-F). It does **not** prove that two tables measure the same thing when their series differ (see known_differences.md, section 9) nor that the label means what the English name says. In the BDI many tables are views of the same data (`DAPROC` and `INDI01`, `IVOLUX` and `ANE33BZ`): two BDI tables that repeat each other count as two places, which is a weaker control than an annex against the BDI or the 20-F. In the 20-F facts the balance-sheet items are in USD only (the annex prints MXN and a convenience USD column at a different rate), so the balance sheet has little control.

Controls with a published figure, in `tests/test_f27_homologation.py` (offline: the rule on hand-made series and grids; with `PYPEMEX_RUN_NETWORK=1`: the repository cache):

| Figure | Annex concept | Published figure | Status |
|---|---|---|---|
| Taxes and duties 2024 (income statement) | `income_statement\|total_taxes_and_duties` | 290,281.20 = the cash-flow line `taxes_and_duties_on_profit` | verified (two tables of 4T25D) |
| Finance income 2025 | `income_statement\|finance_income` | 11,918.62 = `interest_income` (control_figures.md, F9) | verified |
| Cash in the debt table 2024, 2025 | `consolidated_debt\|cash_and_cash_equivalents` | 88,841.83 and 162,651.29 = the balance sheet | verified |
| Domestic sales 2024, 2025 | `sales_revenue\|domestic\|*` | the parts add up to the printed `domestic_sales` (977,651.65; 987,969.20), and the products to `petroleum_products` | verified (a published total against its published parts; the test adds, the library does not) |
| Liquid hydrocarbons 2024 | `production_statistics\|explotacion\|liquid_hydrocarbons` | 1,759.05 Mbd = BDI `DAPROC` | verified (annex against BDI) |
| Natural gas 2024 | `production_statistics\|explotacion\|natural_gas` | 4,572.01 MMpcd = BDI `DAPROGN` | verified |
| Crude processed 2024 | `production_statistics\|transformacion_industrial\|crude_oil_processed` | 905.61 Mbd = BDI `DAPRCCREF` | verified |
| Domestic gasoline sales 2024 | `domestic_sales_volume\|motor_gasoline` | 667.72 Mbd = BDI `INDI05` | verified |
| Gasoline output 2024 | `petroleum_products_output\|motor_gasoline` | 320.24 Mbd = BDI `INDI04` "gasolinas disponibles", not "gasolinas" (290.29) | verified, with the difference documented |
| Crude exports 2024 | `crude_export_volume` | 806.13 Mbd = BDI `INDI07` total | verified |
| Total assets 2025, liabilities 2024, net debt 2025, capex 2024, welfare duty 2025, export sales 2025, gasoline imports 2025 | see the test | the cells of 4T25D | the library returns the published cell (no second source) |

The rest of the new concepts are verified or not by the rule above, row by row (`pm.homologation_controls()`, `homologation_concepts.md`); the ones with no counterpart are marked **no control**. The largest groups: crude production by block and gas production by asset (quarterly figures, no other table prints them), the derivative instruments, the USD columns of the annexes, the Deer Park and safety tables, and the balance sheet.

## Not done

- `pemex_statements` (PDF), `sec` and `shcp` are unchanged: the time went to the BDI and the annexes, the two sources the mission named.
- The 4,726 open reserve cells (`HCSRSV`, `RSVANL`) need the category (proved, probable, possible) that the file prints as a row with figures and not as a heading, so their path is not unique; a reader that knows that layout is the next step.
- Open annex cells: the segment information (684 + 272 cells per annual workbook, a table with segments in the columns), the older workbooks whose tables have another title, and the variation columns ("Variación"), which the annexes print as a ratio of two printed figures and which are not mapped.
- The names of the rows that took their printed label (not an English name) are as printed, in Spanish, as in the BDI; an English name needs a reading of the label and was given only to the rows users search first.
