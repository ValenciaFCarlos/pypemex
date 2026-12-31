# Known differences between annexes

The same figure is sometimes published with different values in different annexes. The library keeps what each annex says (`version_policy="all"`) or the most recently published annex (`"latest"`, the default); it does not reconcile them. This page lists the differences found, with the values exactly as published (MXN millions). **The cause of none of them is verified**: a restatement, a reclassification or a correction are possible readings, but no annex states the reason in the data, and none was checked against another source.

Compared on the 14 default annexes, with `version_policy="all"`, same concept, period, period type and currency (MXN), annual and closing-balance figures. Differences under 1 million are not listed, except the EBITDA 2022 one named in the brief.

## 1. The two differences named in the F5 brief

### `distribution_costs`, 2023

| Annex | 2023 annual | 2023Q4 |
|---|---:|---:|
| Anexos 4T23_D.xlsx | 15,792.23 | 7,169.42 |
| Anexos 4T24_D.xls | 12,678.91 | 5,085.04 |

Difference: 3,113.32 (annual) and 2,084.38 (Q4). The later annex shows lower 2023 costs. With `"latest"` the 4T24_D figure is returned. Cause: **not verified**.

Related, same concept: 2024 is 8,079.83 in 4T24_D and 8,184.04 in 4T25D (and in the unaudited Anexo 4T25.xls), a difference of 104.21; 2025 is 11,098.22 in the unaudited Anexo 4T25.xls and 15,798.22 in 4T25D, a difference of 4,700.00.

### `ebitda`, 2022

| Annex | 2022 annual | 2022Q4 |
|---|---:|---:|
| Anexos 4T22D.xls | 733,946.55 | 91,682.65 |
| Anexos 4T23_D.xlsx | 733,946.31 | 91,682.59 |

Difference: -0.24 (annual) and -0.06 (Q4). Tiny, but real (not floating-point noise). Cause: **not verified**. See also [annex_4T23_comparison.md](annex_4T23_comparison.md).

Other EBITDA differences: 2019 is 397,178.62 in 4T19D and 397,180.12 in 4T20_D (1.50); 2025 is 292,591.08 in the unaudited Anexo 4T25.xls and 284,103.96 in 4T25D (8,487.12).

## 2. Found while adding the F5 concepts

Same method, same caveat: the cause is not verified.

### 2019 in 4T19D vs 4T20_D (one constant gap of 65,799.06)

| Concept | 4T19D | 4T20_D | Difference |
|---|---:|---:|---:|
| `gross_profit` | 181,955.59 | 247,754.65 | 65,799.06 |
| `operating_income` | 37,029.62 | 102,828.68 | 65,799.06 |
| `net_result` | -347,911.04 | -282,111.98 | 65,799.06 |
| `total_equity` (closing) | -1,997,208.36 | -1,931,409.30 | 65,799.06 |

Four lines move by exactly the same amount. The inventory's control figures (net result 2019-2025 of -1.84 trillion, equity 2019 of -1.93) are the 4T20_D values, which the `"latest"` policy returns.

### Unaudited Anexo 4T25.xls vs audited Anexos 4T25D.xls (2025)

| Concept | Anexo 4T25.xls | Anexos 4T25D.xls | Difference |
|---|---:|---:|---:|
| `operating_cash_flow` | 340,343.18 | 155,222.64 | 185,120.54 |
| `net_result` | -45,201.62 | -81,665.46 | 36,463.84 |
| `gross_profit` | 281,948.55 | 259,917.28 | 22,031.27 |
| `operating_income` | 59,869.90 | 34,194.75 | 25,675.15 |
| `profit_duties_and_welfare_duty_paid` | -194,432.07 | -179,715.07 | 14,716.99 |
| `current_assets` (closing) | 510,957.90 | 502,236.04 | 8,721.86 |
| `total_equity` (closing) | -1,869,845.53 | -1,905,806.17 | 35,960.64 |
| `administrative_expenses` | 197,268.85 | 194,961.62 | 2,307.23 |
| `current_liabilities` (closing) | 1,031,259.57 | 1,032,777.06 | 1,517.49 |

The quarterly annexes of 2026 (1T26, 2T26, 3T26) carry the 4T25D values for the 2025 closing balances (cash, current assets, current liabilities, equity). The inventory's control figures use the audited ones (equity 2025 of -1.91, current ratio 2025 of 0.49). Smaller gaps (under 250): `finance_cost`, `foreign_exchange_result`, `total_sales_and_services_income`, `cash_and_cash_equivalents`, `petroleum_welfare_duty`.

### Other

- `operating_cash_flow` 2020: 56,119.97 in 4T20_D vs 65,293.67 in 4T21D (9,173.70).
- `shared_profit_duty_paid` 2020: -153,912.69 in 4T20_D vs -171,210.25 in 4T21D (17,297.57).
- `current_assets` 2019: 340,552.37 in 4T19D vs 343,035.04 in 4T20_D (2,482.67).
- `operating_cash_flow` 2024: 322,942.81 in 4T24_D and Anexo 4T25.xls vs 322,908.56 in 4T25D (34.24).

## 3. Lines whose label or scope changes between annexes

Not value differences, but they matter when reading a series:

- **Duties paid (cash-flow statement).** Annexes 4T20_D to 4T24_D and 1T25 print "Derechos por la utilidad compartida pagado" (shared-profit duty only; concept `shared_profit_duty_paid`). From 4T25D and the 2025 quarterly annexes the line reads "Derechos a la utilidad y Derecho del bienestar pagados" (concept `profit_duties_and_welfare_duty_paid`). They are different concepts and are **not merged**. 4T19D prints the line as "Impuestos pagados", which is not mapped.
- **Net result** (`net_result`) is the whole-group result, "Rendimiento (pérdida) neta del ejercicio", before the split into controlling and non-controlling.
- **Total equity** (`total_equity`) includes the non-controlling interest, as the annex prints it.
- The concepts in this catalog are not asserted to be equal to the SEC EDGAR concepts of similar names (`equity`, `current_assets`...): scope and period can differ, and no cross-source comparison was made.

## 3. Found while adding the F6 concepts

Same method and the same caveat: the cause is not verified. MXN millions, annual (`mark_to_market` and `notional` are closing balances).

### 2019 in 4T19D vs 4T20_D (one reclassification-like gap of 4,751.90)

| Concept | 4T19D | 4T20_D | Difference |
|---|---:|---:|---:|
| `interest_income` | 24,483.71 | 29,235.60 | 4,751.90 |
| `derivative_instruments_result` | -18,512.03 | -23,263.92 | -4,751.89 |
| `derivatives_cost` | -34,743.46 | -39,495.36 | -4,751.90 |
| `net_finance_income_cost` | -108,377.63 | -103,625.74 | 4,751.90 |

`interest_expense` is the same in both (-132,861.27). The gap moves the same amount between the interest-income line and the derivatives lines; it is not the 65,799.06 gap of section 2.

### 2021 in 4T21D vs 4T22D (derivatives)

| Concept | 4T21D | 4T22D | Difference |
|---|---:|---:|---:|
| `debt_derivatives_mark_to_market` | -704.87 | -701.30 | 3.57 |
| `debt_derivatives_notional_amount` | 629,254.96 | 641,595.37 | 12,340.41 |

### 2025 in the unaudited Anexo 4T25.xls vs the audited 4T25D

| Concept | Anexo 4T25.xls | Anexos 4T25D.xls | Difference |
|---|---:|---:|---:|
| `interest_income` | 22,536.99 | 11,918.62 | -10,618.37 |
| `interest_expense` | -150,166.94 | -149,980.63 | 186.32 |
| `net_finance_income_cost` | -127,629.95 | -138,062.01 | -10,432.06 |

The default policy returns the 4T25D figures (audited above unaudited for the same period).

### Anexo 4T25.xls, derivatives table

Sheet 32 prints `0` in the cell where the header "Al 31 de diciembre de" belongs. Its periods cannot be read without guessing, so that table is left unmapped; the audited `Anexos 4T25D.xls` carries the same table with its header and is mapped.


## 3. Found while adding the F7 concepts

- **Income tax label.** The line is "Impuesto sobre la renta y otros" in 4T19D to 4T24_D and "Impuesto sobre la renta" in 4T25D and the 2026 annexes. The 2024 annual figure is the same in 4T24_D and 4T25D (2,338.67), but whether the scope is the same is **not verified**. One concept (`income_tax`), the printed label is kept in `original_label`.
- **Maturity buckets are not comparable between annexes.** Annual annexes print calendar years ("enero 2026 - diciembre 2026"); the 2026 quarterly annexes print rolling windows ("octubre 2026 - diciembre 2026"). The bucket is part of the concept, so they are never mixed. The bare year row ("2025", "2023", "2020") has no stated meaning in the annex and is kept as `year_<n>` as printed; it is 0 except 988.04 (other currencies) in 4T23_D.
- **The maturity table has no year in its header** ("Al 31 de diciembre de"). The year comes from the workbook name and the table is read only if the header's date is the end of that quarter. `Anexo 4T25.xls` prints `0` in the header cell and is not mapped.
- **Debt total, unaudited vs audited 2025:** the maturity table total is 1,531,630.88 in `Anexo 4T25.xls` and 1,531,298.09 in `Anexos 4T25D.xls` (difference 332.79; cause not verified). Only the audited one is mapped.

## 4. Found while adding the F9 concepts

Same method and the same caveat: the cause is not verified. MXN millions, annual, compared on the 14 default annexes; only differences of 1 million or more.

| Concept | Period | Values by annex | Difference |
|---|---|---|---:|
| `wells_and_assets_impairment` | 2019 | 4T19D 97,082.21; 4T20_D 31,283.15 | 65,799.06 |
| `wells_and_assets_impairment` | 2025 | Anexo 4T25.xls -10,331.84; 4T25D 8,077.45 | 18,409.29 |
| `investing_cash_flow` | 2020 | 4T20_D -131,610.51; 4T21D -141,139.69 | 9,529.18 |
| `investing_cash_flow` | 2025 | Anexo 4T25.xls -231,446.09; 4T25D -235,277.39 | 3,831.30 |
| `investing_cash_flow` | 2019 | 4T19D -111,117.20; 4T20_D -111,298.80 | 181.60 |
| `financing_cash_flow` | 2025 | Anexo 4T25.xls -18,703.52; 4T25D 167,434.19 | 186,137.71 |
| `financing_cash_flow` | 2020 | 4T20_D 46,810.36; 4T21D 47,224.71 | 414.35 |
| `loans_obtained` | 2025 | Anexo 4T25.xls 897,917.72; 4T25D 891,182.70 | 6,735.02 |
| `loans_obtained` | 2020 | 4T20_D 1,288,621.68; 4T21D 1,288,129.87 | 491.81 |
| `loan_principal_payments` | 2025 | Anexo 4T25.xls -1,169,210.22; 4T25D -1,169,025.54 | 184.68 |
| `other_expenses` | 2025 | Anexo 4T25.xls 29,420.61; 4T25D 32,310.24 | 2,889.63 |
| `other_expenses` | 2019 | 4T19D 7,190.43; 4T20_D 7,211.69 | 21.26 |
| `depreciation_and_amortisation` | 2025 | Anexo 4T25.xls 153,105.63; 4T25D 153,518.66 | 413.03 |

- The 2019 impairment gap (65,799.06) is **exactly** the constant gap of section 2 (gross profit, operating income, net result and equity of 2019 in 4T19D vs 4T20_D). So that gap sits in the impairment line. Cause: not verified.
- `"latest"` returns the 4T20_D and 4T21D values above, and those are the ones that equal the 20-F (2020 investing: -141,139.69 vs 20-F -141,139.64; 2020 financing 47,224.71 equal).

### D&A: three figures in the same annex (4T25D, 2025, MXN millions)

| Where the annex prints it | Value |
|---|---:|
| Cash-flow statement, row 'Depreciación y amortización' (**mapped**; equals the 20-F 2019-2024) | 153,518.66 |
| Table 'Costos y gastos de operación', row 'Depreciación y amortización' (not mapped) | 153,503.24 |
| EBITDA reconciliation, '+ Depreciación' 67,069.71 and '+ Amortización' 94,960.00 (not mapped) | 162,029.71 |

The three are different measures; the library does not choose among them beyond the mapped row and does not add the reconciliation rows.

### Segment sales: 'Ventas totales' is not third-party sales

In the segment table, per column, 'Ventas totales' = 'Clientes externos' + 'Intersegmentos' + 'Ingresos por servicios' (4T25D, 2025, Exploración y Extracción: 334,876.90 = 222,212.03 + 112,646.99 + 17.89; Total column: 1,528,515.73 = 1,525,814.75 + 0 + 2,700.97). `segment_sales` is the row 'Ventas totales'. Since F10 'Clientes externos' is mapped too, as `segment_external_sales`: it is the row the Power BI dashboard reads (its 2025 Exploración y Producción value, 222,212,028,757 pesos, is that cell).

Two more facts of the same table, found in F10:

- The row 'Incentivo a los combustibles automotrices' (Federal Government) sits between 'Clientes externos' and 'Intersegmentos' in 2022 (111,863.96 million, only Transformación Industrial and Total) and is `segment_fuel_incentive`. The 4T23D annex prints a small 2023 figure for it (23.42 million), and the 2025 annex has no such row.
- Each year's value depends on the annex: Transformación Industrial 2024 'Clientes externos' is 628,919.01 in 4T24_D and 628,918.72 as the comparative of 4T25D. `version_policy="latest"` returns the newest (4T25D); `"all"` keeps each year in its own annex, as the dashboard does.

## 5. BDI against the annex (F15)

Both figures are kept, each with its source; nothing is reconciled. Annex 4T25D (audited), sheet 17 'Volumen de importaciones', 'Del 1 de enero al 31 de diciembre', against the BDI table INDI12 (annual, thousands of barrels per day):

| Product | Year | Annex 4T25D | BDI INDI12 | Difference |
|---|---|---:|---:|---:|
| Gasolinas automotrices (annex) / Gasolinas (BDI) | 2024 | 396.872596 | 397.811823 | +0.939 |
| Gasolinas automotrices (annex) / Gasolinas (BDI) | 2025 | 343.776253 | 337.594225 | -6.182 |
| Diésel | 2024 | 138.295835 | 137.492978 | -0.803 |
| Diésel | 2025 | 81.438273 | 81.177517 | -0.261 |

The cause is not known. The BDI row is `Gasolinas b` with the footnote "Incluye MTBE, producto petroquímico usado en la formulación de gasolinas"; the annex row is 'Gasolinas automotrices'. That the two rows have another scope is an observation, not a verified explanation, and nothing says why diesel differs. Liquefied gas (LPG) and fuel oil of INDI12 equal the annex in 2024 and 2025 (to 1e-6), as does natural gas ('Gas seco (MMpcd)': 737.747 and 843.120). `pm.pemex_bdi_table("INDI12")` returns the BDI figure as printed; the annex figure comes from `pm.pemex_annexes_tables()`.

Smaller differences found while adding the BDI controls:

- **INDI01, 2025.** 'Hidrocarburos líquidos (Mbd)' (annex sheet 1) is 1,635.48571310411; the BDI row `Total Hidrocarburos líquidos de PEP (con socios)` is 1,635.4857129342465 (difference 1.7e-7, the annex keeps fewer decimals in one cell). 2024 is equal to 1e-9.
- **INDI09 against the annex.** The BDI row is 'Total' of 'Precio promedio de exportación de petróleo crudo'; the annex row with the same figure is 'Mezcla mexicana (USD/b)'. Equal to 1e-9 in 2024 and 2025 (70.565300 and 61.111082). Whether the two are the same series by definition is not stated by either source; the equality of 15 digits in two years is the evidence.
- **INDI01 'Producción de PEMEX' (annex)** is the BDI row 'PEP (sin socios)', not 'PEP + PTRI' (the row I86 reads); the annex has no figure for the PTRI liquids.

## 6. Found in F19

### Percent change over a base that is zero, almost zero or on the other side of zero

The year-on-year change of the net result 2023 -> 2024 was printed as -9,675.8 %: the 2023 base is +8,151.66 million and 2024 is -780,587.96 million (Anexos 4T25D). The arithmetic is right and the number is useless: the base is positive, the result is a loss, and the percent only says that the swing is 96 times the base. It also happened in other years: net result 2022 (+133.9 %, from a loss of 294,775.88 million to a profit of 99,998.47) and four years of the operating result (2020 -161.3 %, 2021 +463.0 %, 2024 -113.0 %, 2025 +313.9 %).

Rule (formulas `yoy_*` and `ytd_variation_*`, version 2; `pypemex.calculations.formulas._percent_change`):

| Case | Value | Note |
|---|---|---|
| Base is zero, or within 0.01 million of zero (an absolute value below 10 thousand pesos) | NaN | `not meaningful: the base is zero or within 0.01 million of zero` |
| Base and current have opposite signs | NaN | `not meaningful: the sign changes between the base and the current value` |
| Anything else, including a change to exactly zero and any same-sign change however large | (current - previous) / abs(previous) x 100 | empty |

Why these three and no other threshold:

- **Zero:** the division is undefined.
- **Near zero:** 0.01 million is not a materiality threshold. The annexes are read at two decimals of a million, so a base under 0.01 is indistinguishable from zero in the source and the percent would measure rounding. The library does not say how small is "small" for a reader: a same-sign change over a tiny but visible base (1 -> 5,000 million is +499,900 %) keeps its value and the caller decides.
- **Sign change:** the percent of a change that crosses zero compares the size of the swing with a base on the other side of zero; it is not a rate of growth (a profit of 100 that becomes a loss of 100 reads as -200 %, and so would a drop from 100 to -100 whatever the scale of the business: the figure says nothing a reader can compare with another year). Between two losses the sign is the same and the percent keeps its usual reading (-100 -> -50 is +50 %: the loss halved).

The calculation result has a new column `note` (empty when the value is a number). A NaN row is kept, not dropped, so that a chart shows "n/a" with its reason instead of a missing year. The example page data (`examples/replica_web/data.json` and `data.js`) was rebuilt by `build_data.py` with the new formulas, because a test compares it with the build: exactly those six values (I30b 2020, 2021, 2024, 2025; I30c 2022, 2024) are now `null`, which the page already shows as "n/a", with the note in the data. `index.html`, `app.js` and `style.css` were not changed.

### DEXPH 2024: PDF 2,437.4 million, annex and inventory 2,549.3 million (111.9 apart)

Searched, in the cached text of the audited statements 2024 (page 123 of the PDF, note page 121) and 2025 (page 120):

- The note section "C. Derecho de Exploración de Hidrocarburos (DEXPH)" says only: the monthly quota in 2024 was 1,741.65 pesos per km2 of non-productive area (4,164.86 after 60 months, updated by the INPC); "Durante 2024 y 2023 Pemex Exploración y Producción causó este derecho por un total de $2,437,425 y $1,768,612 respectivamente, los cuales fueron registrados en el costo de ventas". The 2025 PDF repeats $2,437,425 for 2024 with no restatement.
- No other page of either PDF prints a DEXPH amount, an area in km2, a restatement, or the figures 2,549 or 111.86. The only places that name the duty are the section above and the paragraph that says that the duty was merged in 2025 into the Derecho Petrolero para el Bienestar.
- The neighbouring figure (activity tax, 5,660,511 thousand) is another item and does not explain the difference. The 111.86 million is close to the incentive 111,863,956 thousand printed for 2022 on the sales line, but that is a 2022 sales item and the two numbers are not equal (111,860.56 against 111,863.96 thousand): a coincidence, not an explanation.
- The annex row "Derechos a la exploración" (Anexos 4T25D, sheet 25) prints 2,549.29 for 2024 and 4.82 for 2025; the annex gives no definition of the line.

Conclusion: **the text does not explain the difference. SIN EVIDENCIA.** Neither figure is chosen or adjusted: `pemex_statement_tables` returns 2,437,425 thousand (`exploration_duty_note|accrued`, with its PDF and page) and `financials` returns 2,549.28555912 million (`hydrocarbon_exploration_duty`, with its annex); they are two concepts (the PDF note and the annex line), so each is its own series. `tests/test_pemex_statement_tables.py` pins the two values and their distance.

## 7. Found in F22 (operations, ratio and cost tables)

The 25 new concepts were compared across the annexes that print each period. Nothing below was corrected or chosen; each figure keeps its annex in `document`. The default delivery (`version_policy="latest"`) takes the most recently published annex per period; the control is the audited annex (`4T..D`). The cause of a difference is not known unless it says so.

### Production by block: the 2025 and 2026 annexes print the years one behind

Table "Producción de crudo / hidrocarburos líquidos por bloques" (sheet 4), row "Total", Mbd:

| Annex | What the table labels | What the figure is |
|---|---|---|
| `Anexos 1T25.xls` | annual columns 2021 and 2022: 1,705.36 and 1,756.41 | those are the 2020 and 2021 figures of the audited annexes (4T24_D: 2020 = 1,705.36; 2021 = 1,756.41). Quarters from 2023 are right (2023 1T = 1,872.68 in every annex). |
| `Anexos 1T26.xls` | every year one behind: last column "2025 1T" = 1,652.36 | 2026 1T (2T26 prints 1,652.36 as 2026 1T). |
| `Anexos 3T26.xls` | the same header (2021 to 2025) | the same values as 2T26 (which labels them 2022 to 2026), plus one quarter: 1,641.71, labelled "2025 3T", is 2026 3T. |

Evidence is the overlap with other annexes: the same figures appear in 2T26 (labelled correctly) one year later. Because the default delivery takes the latest annex, a mapped 1T26 or 3T26 table would have replaced the audited 2022-2025 figures by the figures of the following year.

**F23: two rules, both by comparing the printed year with the real period; nothing is corrected.** `pm.pemex_annexes_year_shifts()` lists what they find.

1. *Printed quarter against the quarter of the file* (`table_period`). The last quarter the table labels must be the quarter in the file name. 1T26 prints 2025 1T (file: 2026 1T) and 3T26 prints 2025 3T (file: 2026 3T): the table is **not mapped**; it would have delivered 11 and 13 values, none reaches the frame, so none can arrive as `latest`. The tables are counted in `unclassified_columns`.
2. *Printed year against the other annexes* (`adjacent_year_value`). A row is marked when other annexes print its concept and period with a different figure, and one of them prints this figure for the year before or after. When two annexes accuse each other, the one contradicted by more annexes is marked; a tie marks both. The row **is delivered, with its printed value and period**, and `page_or_table` ends with `YEAR_SHIFT_NOTE` (" | NOTE year shift: the annex prints this year one off from its data ..."); `frame.attrs["year_shift_rows"]` counts the rows. It needs the other annexes in the same call (with a single annex there is nothing to compare, and the rule finds nothing). It is tested only on the two quarters-layout concepts (production by block and by asset).

Result on the 14 default annexes: 4 rows marked, in both `version_policy="all"` and `"latest"`:

| Annex | Rows | What they are |
|---|---|---|
| `Anexos 1T25.xls` | 2021 and 2022 annual (1,705.36 and 1,756.41) | the 2020 and 2021 figures of the audited annexes. The 1T25 columns were not detected before F23. |
| `Anexos 4T20_D.xls` | 2016 annual (2,266.83) | the figure 4T19D prints for 2015 (4T19D prints 2016 = 2,153.53). Found by the rule, not known before. With `"latest"` this is the delivered 2016 figure (4T19D is older), so it reaches the user **with the note**. |
| `Anexos 4T23_D.xlsx` | 2018 annual (1,683.76) | the figure 4T22D prints for 2019 (4T21D and 4T22D print 2018 = 1,822.52). Found by the rule. The same annex prints 2019 = 1,676.00, which 4T22D prints as 1,683.76; the rule does not mark it (no other annex prints 1,676.00 for a neighbouring year), so it stays unmarked and **may be affected too**. |

With `"latest"` the two 1T25 rows are replaced by 2T25 and later annexes (they are only in `"all"`); the two others are delivered with the note. Not detected: an annual column shifted in an annex with no other annex to compare with, any column outside the two quarters-layout concepts, and a shift where every other annex was also shifted. The gas table (`natural_gas_production_by_asset_total`) has no such error.

### Differences between audited annexes (annual, more than 0.5 %)

Same period, same concept, two audited annexes. Restatements are normal (the 2025 annex restates 2024); the large ones are listed first. Not investigated unless noted.

| Concept | Period | Lower | Higher |
|---|---|---|---|
| `drilling_rigs_in_operation` | 2022 | 38.83 (4T22D) | 52.83 (4T23_D): 14.0000 apart before rounding |
| `ebitda_to_sales_ratio` | 2019 | 0.24 (4T19D) | 0.28 (4T20_D) |
| `petrochemicals_production_total` | 2019 | 1,632.45 (4T20_D) | 1,835.04 (4T19D) |
| `products_for_resale_purchases` (MXN) | 2020 | 273,341.47 (4T20_D) | 300,037.35 (4T21D) |
| `crude_production_by_block_total` | 2018 | 1,683.76 (4T23_D) | 1,822.52 (4T21D, 4T22D) |
| `sulfur_oxides_emissions` | 2023 | 1,033.30 (4T23_D) | 1,094.00 (4T24_D) |
| `crude_production_by_block_total` | 2016 | 2,153.53 (4T19D) | 2,266.83 (4T20_D) |
| `operating_costs_and_expenses` (MXN) | 2019 | 1,306,871.31 (4T20_D) | 1,372,670.37 (4T19D) |
| `petroleum_products_production` | 2024 | 901.39 (4T24_D) | 944.16 (4T25D) |
| `sulfur_oxides_emissions` | 2024 | 1,295.49 (4T25D) | 1,354.70 (4T24_D) |
| `drilling_rigs_in_operation` | 2019, 2021 | 57.92 (4T20_D); 49.75 (4T22D) | 59.67 (4T19D); 51.25 (4T21D) |
| `natural_gas_production_total` | 2019, 2020, 2022 | 3,689.64; 3,639.00; 3,865.83 | 3,768.11; 3,729.73; 3,940.88 |

Another 15 comparisons of annual figures differ by less than 1.8 % (total hydrocarbons 2022: 2,514.76 in 4T22D against 2,537.33 in 4T23_D; greenhouse gases 2022: 68.01 against 69.00). They are reproduced by `pm.financials(..., version_policy="all")`.

### Unaudited `Anexo 4T25.xls` against audited `Anexos 4T25D.xls` (2025)

| Concept | Unaudited | Audited |
|---|---:|---:|
| `operating_costs_and_expenses` (MXN millions) | 1,454,957.29 | 1,479,358.22 |
| `operating_costs_and_expenses`, 2025 4T | 324,981.88 | 349,382.81 |
| `working_capital` | -520,301.67 | -530,541.02 |

Same direction as the differences of F5 and F6 (the audited annex differs from the unaudited one in costs and the balance). No other new concept differs by 0.5 % or more between the two.

### Labels and units that change between annexes (no figure changes)

- **Title.** "Producción de crudo por tipo / por bloques" (to 4T24_D) became "Producción de hidrocarburos líquidos por tipo / por bloques" (the 2025 annexes). The 2024 figures are equal in both (heavy crude 921.715768 Mbd; production by block 2024 1T 1,819.75). One series. 4T22D calls the two tables "por Subdirección y Activos" with the same shape.
- **Unit text.** Total hydrocarbons: `Mbpced` everywhere except 4T23_D, which prints `MMbpced` over figures of the same size (2,537.33 for 2022). Greenhouse gases: `Mt` in 4T22D, `MMt` later (about 68 for 2022 in both). 3D seismic: `km` in 4T19D, `km2` later. USD per barrel of oil equivalent: `bpce` in 4T19D, `boe` later. The catalog delivers one unit per concept (`Mbpced`, `MMt`, `km2`, `USD/boe`) and keeps the printed label in `original_label`.
- **Segment name** of the selected indicators: "Pemex-Exploración y Producción" up to 4T24_D, "Pemex segmento de Exploración y Extracción" from the 2025 annexes (same row).
- **Deer Park.** The table's annual header is "Del 20 de enero al 31 de diciembre de" in every annex: not a calendar year, so no annual value is delivered (quarters only).
- **Rows added over time.** The safety table prints no greenhouse-gas row in 4T19D to 4T21D (the concept starts with 4T22D, which prints 2021 and 2022).

### Index sheet of `Anexos 4T21D.xls`

The sheet named *Índice* has no "Contenido" title; the detector took the first table it lists as a table of its own, so 4T21D counted 33 tables instead of 32. Fixed in `find_tables` (a sheet named *Índice* is an index), which changes the denominator from 479 to 478. No mapped figure changed.

## 8. Found in F25 (annual annexes before 2019)

Same method and same caveat: values as published (MXN millions), `version_policy="all"`, same concept, period, period type and currency; **the cause of none is verified**. The ten annual annexes 2009-2018 are now in the default selection; each is compared with the next annual annex that prints the same periods (annexes before 2013 print few comparable mapped tables, so the pairs are few). Counts of pairs (equal / differing by less than 1 million / by 1 million or more):

| Older annex | Newer annex | Pairs | Equal | < 1 | ≥ 1 |
|---|---|---:|---:|---:|---:|
| 2010 | 2011 | 1 | 0 | 0 | 1 |
| 2011 | 2012 | 1 | 0 | 0 | 1 |
| 2012 | 2013 | 1 | 1 | 0 | 0 |
| 2013 | 2014 | 2 | 1 | 0 | 1 |
| 2014 | 4T15D | 60 | 47 | 6 | 7 |
| 4T15D | 2016 | 80 | 52 | 8 | 20 |
| 2016 | 4T17D | 79 | 55 | 1 | 23 |
| 4T17D | 4T18D | 103 | 80 | 12 | 11 |
| 4T18D | 4T19D | 82 | 58 | 6 | 18 |

Examples, as printed:

| Concept | Period | Older annex | Value | Newer annex | Value | Difference |
|---|---|---|---:|---|---:|---:|
| `operating_cash_flow` | 2017 annual | 4T17D | 63,397.51 | 4T18D | 59,657.40 | 3,740.11 |
| `investing_cash_flow` | 2017 annual | 4T17D | -80,690.95 | 4T18D | -76,950.84 | -3,740.11 |
| `operating_cash_flow` | 2018 annual | 4T18D | 86,938.50 | 4T19D | 141,786.58 | -54,848.08 |
| `investing_cash_flow` | 2018 annual | 4T18D | -44,756.47 | 4T19D | -101,083.91 | 56,327.45 |
| `income_tax` | 2018 annual | 4T18D | -8,355.37 | 4T19D | 3,303.38 | -11,658.75 |
| `interest_income` | 2018 annual | 4T18D | 48,741.47 | 4T19D | 31,557.12 | 17,184.35 |
| `income_tax` | 2016 annual | 2016 annex (`161231_tablas_e.xls`) | -40,291.94 | 4T17D | -12,640.37 | -27,651.57 |
| `ebitda` | 2016 annual | 2016 annex | 686,663.99 | 4T17D | 296,527.19 | 390,136.80 |

- The 2017 cash-flow pair moves the same 3,740.11 from one line to the other (operating -3,740.11, investing +3,740.11 in the newer annex); a reclassification between the two lines is a reading, not a verified cause.
- **`ebitda` 2016 is not the same line.** The 2016 annex's sheet is titled "Reconciliación de los ingresos antes de intereses, impuestos, depreciación y amortización" and the 4T17D sheet "...depreciación, amortización, deterioro, y costo neto de beneficios a empleados". The two sheets print the same row label "(EBITDA)" with another definition. The library keeps both, each with its sheet in `page_or_table`; it does not choose. The same applies to any older EBITDA row before 4T17D.
- The Q4 rows of the 4T17D annex differ from the 4T18D ones for the same quarter in several concepts (for example `services_income` 2017Q4: -443.70 and 2,922.37); the two annexes were published a year apart.
- The 2009 annex maps no table, so it has no comparison.

## 9. Found in F27 (rows of the tables users search first)

Values as published, `version_policy="all"`, the same concept, period and period type; the cause of none is verified. Both figures are kept, each with its source.

| Quantity | Period | Source A | Value A | Source B | Value B | Difference |
|---|---|---|---:|---|---:|---:|
| EBITDA (`ebitda`; `ebitda_reconciliation\|ebitda` carries the same two) | 2016 annual | 2016 annex (`161231_tablas_e.xls`) | 686,663.99 | 4T17D | 296,527.19 | 390,136.80 |
| Gasoline imports (annex `import_volume\|motor_gasoline`, Mbd) | 2024 | 4T25D annex | 396.87 | BDI `INDI12` `gasolinas` | 397.81 | -0.94 |
| Gasoline imports, same pair | 2023 | 4T24_D annex | 421.51 | BDI `INDI12` `gasolinas` | 419.44 | 2.07 |
| Gasoline output (annex `petroleum_products_output\|motor_gasoline`, Mbd) | 2024 | 4T25D annex "Gasolinas automotrices" | 320.24 | BDI `INDI04` `gasolinas` | 290.29 | 29.95 |

- **EBITDA 2016.** The two definitions are the ones of section 8: the 2016 annex prints a reconciliation with a different set of lines than 4T17D. The two figures are kept. F27 maps every row of the reconciliation table, so the other reconciliation lines of each annex are delivered too, each in its own concept.
- **Gasoline output.** The annex figure for 2024 (320.24) equals the BDI line "gasolinas disponibles" (`INDI04|gasolinas_disponibles`, 320.24), not the BDI line "gasolinas" (290.29). The annex label says "Gasolinas automotrices"; which BDI definition it follows is a reading from the equality, not stated by either source. Both are delivered.
- **Gasoline imports.** The annex and the BDI differ by less than 1 Mbd in 2024 and by about 2 Mbd in 2023, and the annex differs from itself between 4T23_D (422.05) and 4T24_D (421.51) for 2023. The cause is not verified.
- The rows that used to be left to the raw layer are now concepts with their printed label as the name; where two annexes print the same concept with a different label the concept is the label's slug, so the two are two concepts and are not merged (for example `income_statement|impuesto_sobre_la_renta_y_otros` and `income_statement|impuesto_sobre_la_renta`).
- Rows of the block and asset production tables in 1T25 that sit in a column with a year-shift note (section "F23") carry the same note, not only the total row.

## 10. Found in F28 (reserves and the SHCP series of Pemex)

**SHCP against the annexes.** The SHCP file records flows on a **paid** (cash) basis in thousands of pesos; the annexes print the accrual income statement and the cash-flow statement of the audited statements. The twelve months of the file were added by the comparison (the library does not add them) and divided by 1,000. No pair is equal in three periods, so none of the 35 new SHCP series is *verified* by an annex; the figures below are kept as published, each with its source, and none is forced to match. The cause of the differences is **not verified** (the data dictionary of the SHCP defines the base "Pagado" and the unit, not the series).

| SHCP series (annual, millions of pesos) | Year | SHCP | Annex concept (workbook) | Annex | SHCP minus annex |
|---|---|---:|---|---:|---:|
| `XKC0106` Venta de Bienes y Servicios (Pemex) | 2023 | 818,283.24 | `sales_revenue\|total_sales_and_services_income` (4T24_D) | 1,719,937.61 | -901,654.37 |
| `XKC0106` | 2024 | 747,780.21 | same (4T25D) | 1,672,672.90 | -924,892.69 |
| `XKC0106` | 2025 | 776,024.54 | same (4T25D) | 1,528,515.69 | -752,491.15 |
| `XKC0113` Derechos y Enteros (Pemex), listed under spending | 2024 | 170,708.18 | `income_statement\|total_taxes_and_duties` (4T25D) | 290,281.20 | -119,573.01 |
| `XKC0113` | 2017 | 447,813.17 | `taxes_and_duties\|total_taxes_and_duties` (4T18D) | 332,980.04 | 114,833.13 |
| `XKC0113` | 2018 | 532,220.96 | same (4T18D) | 461,578.22 | 70,642.73 |
| `XKC0146` Inversión Física (Pemex) | 2023 | 315,641.52 | `cash_flow_statement\|investing\|purchases_of_property_plant_and_equipment` (4T24_D) | 256,863.00 | 58,778.52 |
| `XKC0146` | 2024 | 324,098.13 | same (4T25D) | 230,138.54 | 93,959.58 |
| `XKC0146` | 2025 | 221,059.49 | same (4T25D) | 226,078.16 | -5,018.66 |
| `XKC0157` Costo Financiero Neto Intereses (Pemex) | 2023 | 103,810.25 | `cash_flow_statement\|financing\|interest_paid` (4T24_D) | 144,050.34 | -40,240.09 |
| `XKC0157` | 2024 | 73,145.27 | same (4T25D) | 148,380.96 | -75,235.69 |
| `XKC0157` | 2025 | 139,954.72 | same (4T25D) | 149,914.57 | -9,959.85 |

- The 2025 value of `income_statement|total_taxes_and_duties` in the 4T25D annex is 715.76, which is not the total the same concept holds for 2024 (290,281.20); it was not compared and its reading was not examined in F28.
- The SHCP `XKC0171` ("Ingresos Propios sin Estatutarias") is equal to `XKC0104` ("Ingreso Propio") in every full year; `XKC0178` (external sales) is negative in 2025 (-136,035.6) and `XKC0177` + `XKC0178` = `XKC0106` (912,060.2 - 136,035.6 = 776,024.5). Those are relations inside one file: they are not used as a control (a row is never controlled by its own table).

**Reserves.**

- `HCSRSV` ("Reservas de Hidrocarburos, vigente a partir de 2003") and `RSVANL` ("Reservas de hidrocarburos") print the same figures for `Total`, `Probadas`, `Probables` and `Posibles` by region (equal in every period checked by the control); their regions have different printed names (`Región Marina Noreste` against `Subdirección de Producción Región Marina Noreste`), so the concepts differ by name and not by figure. Both are kept.
- **Two official totals in `RSVANL`.** `Total Valores oficiales dictaminados por CNH` (1999-2025) and `Total Valores oficiales de PEP (d)` (2022 and 2023 only; footnote (d): includes fields the CNH considers under evaluation). For 2022 the second prints 14,894.75 MMb of crude and the first 13,888.88; both are kept as two concepts and the second has no control (two periods).
- **The date of the figures.** The footnotes say the figures are at the start of the year ("al inicio del año", "al 1 de enero"); the note of the 2025 export cites the CNH ruling on the reserves "al 1 de enero de 2024" (11 June 2024). Which January the column year refers to is not stated clearly: the library keeps the printed column year as the period and does not shift it.
- `RSVREG` (F27): the raw layer gives the unit of its table ("millones de barriles de petróleo crudo equivalente") to its row `Reservas de gas seco (MMMpc)`, whose label prints another unit. **F29:** the mapped (homologated) layer now carries `MMMpc` for that row and the four regions under it; the raw and normalized layers (and every `cell_id`) are unchanged, so those cells still print the table's unit there. The same was found and corrected in the mapped layer for the rows under `Valor (MM$)`, `Valor (MMUS$)` and `Precios (US$/b)` of `MESTADOP`, `AEPSPMX1` and `DAESOPS` (docs/homologation_f29.md, section 1).
- Both tables flag "mixed units" in `pm.pemex_bdi_coverage` because each column prints its own unit (`MMb`, `MMbpce`, `MMMpc`); every cell carries the unit of its column.

## 11. Found in EXP-1 (annexes 2013T4-2024T4: which tables, how many cases; no figures)

Method: the 57 workbooks of 2013T4-2024T4 that are in the repository cache (quarterly and annual annexes), read with `version_policy="all"`; a case is one concept with the same currency, unit, period type and period printed in two or more workbooks. A case counts as different when the figures differ by more than one millionth of their size. **29,285 cases were printed in two or more workbooks and 10,214 of them print different figures.** The figures are not copied here. The cause of each is **not verified**; the count includes restatements of earlier years, tables that print their years one behind (below), and rows whose label repeats inside a table (those concepts end in `|2`, `|3`). The full list by concept and period, with the size class of each gap but not the figures, was written outside the repository.

By table family (`concept` before the first `|`), the families with 100 cases or more:

| Table family ( prefix) | Cases | Concepts | Cases over 1 % | First period | Last period |
|---|---:|---:|---:|---|---|
| `cash_flow_statement` | 863 | 91 | 634 | 2012 | 2024 |
| `petrochemicals_output` | 646 | 42 | 554 | 2014 | 2023Q3 |
| `balance_sheet` | 619 | 50 | 376 | 2012 | 2024 |
| `income_statement` | 590 | 65 | 415 | 2013 | 2024Q4 |
| `operating_costs` | 521 | 17 | 315 | 2013 | 2024Q4 |
| `natural_gas_production_by_asset` | 445 | 60 | 375 | 2009 | 2023Q3 |
| `import_volume` | 327 | 9 | 109 | 2013 | 2023Q4 |
| `export_volume` | 311 | 10 | 109 | 2013 | 2023Q4 |
| `domestic_sales_volume` | 291 | 8 | 15 | 2013 | 2023Q3 |
| `sales_revenue` | 283 | 19 | 82 | 2013 | 2024Q4 |
| `derivative_instruments` | 278 | 76 | 278 | 2014 | 2023Q1 |
| `ebitda_reconciliation` | 276 | 15 | 141 | 2013 | 2024Q4 |
| `production_statistics` | 205 | 13 | 73 | 2013 | 2023Q3 |
| `crude_oil_processing` | 189 | 5 | 29 | 2013 | 2023Q2 |
| `financial_ratios` | 186 | 8 | 135 | 2013 | 2024Q4 |
| `drilling_rigs` | 174 | 14 | 150 | 2013 | 2023Q2 |
| `safety_and_environment` | 174 | 12 | 123 | 2013 | 2023Q4 |
| `finance_costs_and_income` | 169 | 9 | 27 | 2013 | 2024Q4 |
| `crude_production_by_asset` | 169 | 17 | 147 | 2009 | 2013Q1 |
| `crude_production_by_block` | 168 | 29 | 140 | 2014 | 2023Q3 |
| `wells_completed_and_operating` | 135 | 5 | 57 | 2014 | 2023Q3 |
| `petroleum_products_output` | 135 | 6 | 52 | 2013 | 2023Q2 |
| `segment_operating_income` | 124 | 22 | 102 | 2013 | 2024 |
| `natural_gas_production_and_flaring` | 112 | 4 | 66 | 2014Q1 | 2023Q4 |
| `taxes_and_duties` | 109 | 11 | 99 | 2015 | 2024Q4 |
| 80 other families (fewer than 100 cases each) | 2,715 | 197 | 1,418 | | |

Size of the gap over all 10,214 cases: up to 0.01 %, 1,112; from 0.01 % to 1 %, 3,081; from 1 % to 100 %, 5,737; more than 100 % (sign or order of magnitude), 284.

What the new mappings add to this count: `crude_production_by_asset` 169 cases (147 over 1 %), `reference_information` 42, `ebitda_annual_history` 12 and `offshore_platforms` 5. The crude-by-asset cases have periods between 2009 and 2013Q1.

### Tables that print their years one behind or a wrong quarter (not mapped, not corrected)

Same rule as `1T26` and `3T26` (section 7): the last quarter that holds a figure is not the quarter of the workbook.

| Workbook | Table | What the header prints |
|---|---|---|
| `Anexos 3T22.xls` | Producción de crudo por bloques | every year one behind its data |
| `Anexo 1T24.xls` | Producción de crudo por bloques | every year one behind its data |
| `Anexos 2T15.xls`, `Anexos 3T15.xls` | Producción de gas natural por activo integral | the quarter label over the last column is `4T` in both (it should be the quarter of the workbook) |

### Other structure notes

- `150430_anexos_e.xls` is named after 30 April 2015 and listed on pemex.com as 2015Q1; the library's own period for a name that is a closing date is the quarter of that date (2015Q2), so `document_rank` and the maturity table treat it as 2015Q2.
- `Anexo_1T16.xls` is an xlsx (ZIP container) published under an `.xls` name; the downloader and the reader now go by the file signature.
- `Anexos 4T24_D.xls` is listed twice on pemex.com (annual and quarterly, two URLs, one file name). The cache holds one file per name (the annual one); the default selection now reads it once. Whether the two URLs hold the same workbook was not compared.
- `Anexo 4T25.xls`: the cell that should print the date of the debt-maturity table holds `0`, so the table is not mapped.
- `Anexo 1T18.xls` and `150430_anexos_e.xls`: the debt-maturity table prints "Al 31 de diciembre de" in a first-quarter workbook, so the date it describes is not the quarter of the workbook; not mapped.
- The 2013 annexes print their units as `(Ps. MM)` and `(U.S.$MM)` and the exchange rate as `Ps. / U.S.$`; the unit reader gives `millions` with MXN or USD to the first two and `ratio` to the rate.

## 12. Found in WH-2c (SEC: documents filed the same day; counts only, no figures)

Reading the cached companyfacts file with every version, 636 groups (concept, period type, period, date, currency, unit) exist; in 25 of them the most recent filing date holds two documents (a 6-K/A and a 6-K filed on the same day, fiscal year 2018, first half). In 2 of the 25 groups the two documents print different values. `version_policy="latest"` now keeps, among documents filed the same day, the one with the highest accession number (the last one sent), whatever its form type: one row per group (661 rows before, 636 after). The companyfacts file does not say which filing amends which (SIN EVIDENCIA); `version_policy="all"` keeps both.

## SEC EDGAR against the annexes (F34, recomputed in F37)

F34 set the SEC `companyfacts` series against the audited annexes but did not keep the figures. F37 recomputed them independently, offline (no identity, no network): the SEC file is the cached `companyfacts_CIK0000932782.json` (SHA256 `bc2a7ce2…cfd21`), the annexes are the cached audited annual annexes 2016 (`161231_tablas_e`) and 4T17D to 4T25D, read with the library's own cell reader and filtered to MXN (the USD columns of the same sheets are other values). MXN millions. SEC annual figures: form 20-F, fiscal year 1 January to 31 December, the latest filing; debt: balance-sheet date 31 December. Annex figure: the latest annex that prints the year. The SEC values are reported in MXN units and divided by 1,000,000.

**The two names for the same item are different concepts in the two sources, and the library does not merge them:** `net_profit_loss` (SEC, tag `ProfitLoss`) and `net_result` (annex); `revenue` (SEC, tag `Revenue`) and `total_sales_and_services_income` (annex); `borrowings` (SEC, tag `Borrowings`) and `total_financial_debt` (annex).

### Net result and total sales: they coincide

| Year | SEC `ProfitLoss` | Annex `net_result` | Diff | SEC `Revenue` | Annex `total_sales_and_services_income` | Diff |
|---|---:|---:|---:|---:|---:|---:|
| 2016 | -191,144.34 | -191,144.37 | 0.03 | 1,074,093.23 | 1,074,093.20 | 0.03 |
| 2017 | -280,850.62 | -280,850.67 | 0.05 | 1,397,029.72 | 1,397,029.70 | 0.02 |
| 2018 | -180,419.84 | -180,419.82 | -0.02 | 1,681,119.15 | 1,681,119.17 | -0.02 |
| 2019 | -282,112.02 | -282,111.98 | -0.05 | 1,401,971.19 | 1,401,971.23 | -0.05 |
| 2020 | -509,052.07 | -509,052.06 | 0.00 | 953,661.84 | 953,661.84 | 0.00 |
| 2021 | -294,775.88 | -294,775.88 | 0.00 | 1,495,628.62 | 1,495,628.62 | 0.00 |
| 2022 | 99,998.47 | 99,998.47 | 0.00 | 2,383,388.31 | 2,383,388.31 | 0.00 |
| 2023 | 8,151.66 | 8,151.66 | 0.01 | 1,719,937.62 | 1,719,937.61 | 0.01 |
| 2024 | -780,587.95 | -780,587.96 | 0.01 | 1,672,672.91 | 1,672,672.90 | 0.01 |

Largest absolute difference 2016-2024: 0.051 (net result) and 0.047 (sales). **F34 is confirmed: the two coincide within ±0.05 million.** Rounding is the only reading the data supports; the cause of the hundredths is not verified. Two notes on the vintages. For 2019 the SEC itself carries two values (-347,911.08 in the 20-F of 2020 and -282,112.02 from the 20-F of 2021), the same 65,799.06 gap as annexes 4T19D and 4T20_D (section 2); the table uses the later one, as the annex does. For 2017 the annexes 4T17D and 4T18D differ by 0.03.

### Financial debt: the SEC label `borrowings` does not coincide

| Year | Annex `total_financial_debt` | SEC `Borrowings` | Diff | Diff % |
|---|---:|---:|---:|---:|
| 2017 | 2,037,860.93 | 2,153,383.22 | 115,522.29 | +5.67 |
| 2018 | 2,082,286.43 | 1,913,377.22 | -168,909.21 | -8.11 |
| 2019 | 1,983,174.09 | 2,035,079.54 | 51,905.45 | +2.62 |
| 2020 | 2,258,727.32 | 2,232,694.12 | -26,033.20 | -1.15 |
| 2021 | 2,249,695.89 | 2,211,701.63 | -37,994.26 | -1.69 |
| 2022 | 2,091,464.00 | 1,853,421.78 | -238,042.21 | -11.38 |
| 2023 | 1,794,470.36 | 1,577,509.80 | -216,960.56 | -12.09 |
| 2024 | 1,978,772.26 | 1,745,481.07 | -233,291.18 | -11.79 |

**F34 is confirmed**: the range is -12.1 % to +5.7 % and the four figures it quoted are exact (2017: +115,522; 2018: -168,909; 2022: -238,042; 2024: -233,291).

### Which SEC labels reproduce the annex debt (hypothesis tested in F37)

Difference against the annex `total_financial_debt`, SEC combination minus annex (MXN millions, 31 December):

| Year | `Borrowings` alone | `ShorttermBorrowings` + `LongtermBorrowings` | + `CurrentPortionOfLongtermBorrowings` |
|---|---:|---:|---:|
| 2016 | no 31 Dec value | 0.001 | 0.001 |
| 2017 | 115,522.29 | 14.145 (0.000 against annex 4T17D) | 14.145 |
| 2018 | -168,909.21 | -0.312 | -0.312 |
| 2019 | 51,905.45 | 0.000 | 0.000 |
| 2020 | -26,033.20 | 0.000 | 772,410.00 |
| 2021 | -37,994.26 | -0.001 | -0.001 |
| 2022 | -238,042.21 | 0.000 | 0.000 |
| 2023 | -216,960.56 | 0.000 | 0.000 |
| 2024 | -233,291.18 | -0.001 | -0.001 |

**Result: hypothesis proved as a numerical reproduction.** For 2019-2024 the sum of the short-term and the long-term borrowings the SEC tags equals the annex financial debt in the six years, to at most 0.001 million (rounding); `Borrowings` alone matches in none. Adding `CurrentPortionOfLongtermBorrowings` is not supported: the only year-end value is 2020 (772,410.00, from a 6-K of 2021) and it breaks the match, which fits that label being already inside the long-term amount (not verified in the filing). Outside the tested window the sum also matches 2016 (0.001) and 2017 against the annex as first published (4T17D: 2,037,875.07; the later 4T18D prints 2,037,860.93, 14.14 less); 2018 differs by -0.31. 2015 cannot be tested (the SEC has the long-term borrowings, not the short-term ones) and 2025 is not in the SEC cache.

What this does and does not say. It shows that the annex figure equals `ShorttermBorrowings` + `LongtermBorrowings`; it does **not** establish why `Borrowings` is larger or smaller than that sum (`Borrowings` minus the sum is +115,508 in 2017, -168,909 in 2018, +51,905 in 2019, -26,033 in 2020, -37,994 in 2021, -238,042 in 2022, -216,961 in 2023 and -233,291 in 2024), nor which items the SEC puts in it. **Cause of the `Borrowings` gap: SIN EVIDENCIA.** The library does not change: the core returns every SEC tag as it is and does not choose or add labels; the sum is a reading the user can make (`pm.financials` returns the three tags as separate series).

### Dates and years that are not comparable

- The SEC reports `Borrowings` values dated **2018-12-28** (112,000.00) and other non-year-end dates (for example 240,550.00 on 2015-11-18 and 34,875.00 on 2019-11-25). They are not year-end balances and were left out of the table; do not read them as the 2018 closing debt (1,913,377.22 is dated 2018-12-31).
- **2015** exists only in the SEC for net result and sales (-712,567.40 and 1,161,760.39); the annexes begin in 2016. For debt the annexes print 2015 (1,493,381.84, from the 2016 annex) and the SEC `Borrowings` has no 2015 balance.
- **2025** exists only in the annexes (net result -81,665.46; sales 1,528,515.69; debt 1,531,298.09); the cached SEC file has no annual 2025 figure.
