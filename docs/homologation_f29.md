# F29: units printed in the row, SHCP denominator, controls and reference date of the reserves

pypemex is not official. Everything below was read from the repository cache; the literal outputs are in [homologation_f29_before_after.txt](homologation_f29_before_after.txt).

## 1. Rows that carried the wrong unit

The raw layer gives a row the unit of the table's unit line unless the label matches its unit pattern. Labels and headings that print another unit were therefore left under the table's line. Found by comparing every label and heading of the 136 tables with the unit the raw layer assigned (`unit_source = table`):

| Table | Printed (label or heading) | Unit the mapped layer had | Mapped cells now in the printed unit |
|---|---|---|---:|
| `RSVREG` | `Reservas de gas  seco (MMMpc)` (and the four regions under it) | millones de barriles de petróleo crudo equivalente | 115 `MMMpc` |
| `MESTADOP` | headings `Valor (MM$)`, `Valor (MMUS$)`, `Precios (US$/b)`, label `Gas natural (US$/MMBtu)` | miles de barriles diarios | 549 `MM$`, 148 `MMUS$`, 363 `US$/b`, 37 `US$/MMBtu` |
| `AEPSPMX1` | same headings | miles de barriles diarios | 323 `MM$`, 310 `MMUS$`, 182 `US$/b` |
| `DAESOPS` | same headings | miles de barriles diarios | 148 `MM$`, 259 `MMUS$`, 37 `US$/b` |

2,471 mapped cells (75 concepts) in total. The unit is the printed token, as printed (`MMMpc`, `MM$`): nothing is expanded or converted. `Producción de hidrocarburos (d) (Mmbpce)` in `RSVREG` prints `Mmbpce`, which is the table's own unit, and was not changed.

**Evidence for `MMMpc`.** The same figures are printed in the column `Memorandum Reservas de gas seco MMMpc` of `HCSRSV`: the `RSVREG` gas row equals that column's total for the 23 years both print (test `test_rsvreg_gas_row_is_the_memorandum_column_of_hcsrsv_in_mmmpc`; 2025: 21,381.3 in both). The values are not barrels (21,381 against 17,349 of 3P in the same table and year).

**Evidence for the rest.** Test `test_every_corrected_unit_is_printed_in_the_csv_line_or_in_a_row_above_it` reads the exports and finds `(<unit>)` printed in each of them; the offline tests use the printed text of `RSVREG`.

**No `cell_id` changed.** The unit enters the hash, but the normalized layer takes the unit of the raw layer, which is not touched; only the mapped (homologated) rows use the corrected unit (`pypemex.normalize.printed_units`, used by `normalize_raw_path` and the F27 strict reader). Compared one by one: 86,495 cells, same order, same `cell_id`, and no change in unit, value, period, concept or `homologated`; the digest of the sorted ids is pinned in a test. The 5,275 controls of the BDI and annexes are identical before and after (3,529 `no_control`, 1,746 `verified`).

**Not corrected, on purpose.** 2,938 raw cells under a heading that prints a volume unit (`Hidrocarburos totales (Mbpced)`, `Gas natural (MMpcd)`, `Petroquímicos (Mt)`; tables `AEPSPEP11`, `AEPSPMX1`, `AEPSTRI10`, `AEPSTRI2`, `AEPSTRI6`, `DAESOPS`, `GPROGAC_G`, `GVOLVIN_G`, `MESTADOP`, `RPETROL`) keep the unit of the table's line, because there the table line and the heading are both printed volume units and some children are shares or sub-items of the heading. This is likely the same defect for `Petroquímicos (Mt)` rows; it needs a decision.

## 2. SHCP: what the 465,598 rows are

Counted over the whole file (every row has a figure), by the first three characters of `CLAVE_DE_CONCEPTO` and by the printed `SECTOR`:

| Group | Rows | Series | % of the file |
|---|---:|---:|---:|
| Pemex (`XKC...`, sector "Petróleos Mexicanos (PEMEX)") | 6,840 | 36 | 1.47 |
| Public sector as a whole (`Sector Público Federal ...`: `XAA`, `XAB`, `XAC`, `XAD`, `XDA`, `XDB`, `XOA`, `FF0`) | 91,478 | 491 | 19.65 |
| Federal government (`Gobierno Federal Presupuestario`: `XNA`, `XNB`, `XBA`-`XBC`) | 48,638 | 267 | 10.45 |
| Paraestatal sector aggregates (`XKA`, `XKB`, `XCD`, `XLZ`) | 32,300 | 170 | 6.94 |
| Other single organisms and companies (CFE, IMSS, ISSSTE, Lotería, ASA, IMP, ...) | 192,672 | 1,142 | 41.38 |
| Financial entities (banks and funds, `IF0`, `IF1`, `IF2`) | 93,670 | 493 | 20.12 |
| **Not Pemex** | **458,758** | | **98.53** |

`XAB...` alone (the "Ingresos del Sector Público" family) has 5,320 rows (28 series). So the "other" rows are not just the public sector in general: most are other organisms (41 %), banks and funds (20 %) and the public-sector aggregates (20 %).

### Two percentages, both in `pm.coverage()`

- `percent` (unchanged): mapped rows / **all** rows of the file = 7,790 / 465,598 = **1.67 %**.
- `pemex_percent` (new; with `pemex_cells` and `pemex_homologated`, SHCP row only): mapped rows of Pemex / **rows of Pemex only** = 6,840 / 6,840 = **100 %**.

The second figure says that all 36 Pemex series are mapped; the first that the library still ignores 98.5 % of the file because it does not map other sectors (the 5 non-Pemex series mapped, 950 rows, are public-sector and federal-government ones). Neither says "verified": the 36 Pemex series are `no_control` (see the F28 document).

## 3. Control for the reserves

**(a) SEC `companyfacts` (cached, CIK 932782, 281 tags).** Tags about reserves: `StandardizedMeasureOfDiscountedFutureNetCashFlowsRelatingToProvedOilAndGasReserves` (USD, us-gaap 2014-2017, srt 2015-2025, 36 facts), its `...PeriodIncrease Decrease` (USD, 2015-2025), `FutureNetCashFlowsRelatingToProvedOilAndGasReserves{CashInflows, DevelopmentCosts, NetCashFlows, ProductionCosts, TenPercentAnnualDiscount...}` (USD, 2015-2021), `SalesAndTransfersOfOilAndGasProducedNetOfProductionCosts` (USD), and `StatutoryReserve` / `OtherReserves` (equity reserves, MXN and USD, not hydrocarbons). The only units in the whole file are `USD`, `MXN`, `MXN/USD`, `EUR`, `pure`, `Exchange_Rate` and `shares`: **no tag is a volume (barrels or cubic feet)**.

**(b) Comparison with the BDI:** not possible with this file. **SIN EVIDENCIA** (volume of reserves in the SEC file).

**(c) Public pages found (nothing downloaded; for the maintainer to decide):**

| Candidate | URL | What it prints |
|---|---|---|
| Secretaría de Energía, *Plan de Desarrollo del Sector Hidrocarburos* (DOF note 5798065; date read from the page: 4 August 2026) | https://dof.gob.mx/nota_detalle_popup.php?codigo=5798065 | national 1P 8,383, 2P 15,530, 3P 23,146 MMbpce at 1 January 2024 (CNH). It is the national total (all operators), not Pemex alone; the BDI 2024 column for Pemex is 3P 18,900.9 and 1P 7,488.8 (`RSVREG`), which is below the national figure, as expected, and cannot be reproduced exactly |
| Same figures reported by the press (not official) | https://www.bloomberglinea.com/latinoamerica/mexico/reservas-probadas-de-petroleo-de-mexico-caen-a-su-nivel-mas-bajo-en-el-sexenio-de-amlo/ | 1P and 3P at 1 January 2024 |
| CNH resolutions of 2024 (gob.mx) | https://www.gob.mx/cms/uploads/attachment/file/891312/II.1_Resolucion_CNH.E.01.01-2024.pdf | not the resolution cited by the BDI notes (`CNH.37.01/2024`, 11 June 2024), which was **not found**; check whether it is the right one before using it |
| Pemex 20-F (SEC, filing for 2025) | via the SEC site | proved reserves only (press, not checked: 1P 7,472 MMbpce at the end of 2025, proved dry gas 11.02 Tcf); the 20-F text is not in the cache |

For 2025 the press says the CNH did not publish a report before it was dissolved, so there may be no official dictamen for the 2025 column. Nothing here is used as a control; `verified` for reserves keeps meaning "another table of the BDI" only.

## 4. Which date each year of the reserves refers to

Read from the printed notes of the three tables (the same note appears in the yearly exports 2019-2026):

- `HCSRSV`: header `OBSERVADO <year>`; note (1) on the title, "Cifras al inicio del año"; note: "Las reservas de hidrocarburos 1P, 2P y 3P reportadas por Petróleos Mexicanos al 1 de enero de 2024, fueron dictaminadas el 11 junio de 2024 ... resolución CNH.37.01/2024".
- `RSVANL`: note (a), "Cifras al 1 de enero"; same dictamen of 11 June 2024.
- `RSVREG`: note (a), "Cifras al 1 de enero"; same dictamen.

What is printed: the figures are at the start of the year (1 January); one dictamen is cited, for 1 January 2024. What is **not** printed: that the column `2024` is that 1 January 2024 (nor which January the columns `2025` and `2026` are; `2026` prints `N/D`). The reading "column Y = 1 January of Y" is natural but the same note is attached to every yearly export, including 2019, so it is not evidence about any one column. **SIN EVIDENCIA** for the mapping column → date. What would settle it: a Pemex or CNH publication that lists the 1P/2P/3P of Pemex with the 1 January date next to the figures (the SENER page above gives national 1 January 2024 totals only).
