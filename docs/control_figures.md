# Control figures: which annex is the reference

**Reference for control: the audited annex (`4T..D`).** A control figure of the inventory (the local data inventory, a working file that is not in the repository, section 8) is verified against the audited annual annex, not against a quarterly or unaudited one. The tests do it with `Anexos 4T25D.xls` for 2024-2025 and with the audited annexes 4T20_D to 4T24_D for the earlier years of a series (the real-download test, `PYPEMEX_RUN_NETWORK=1`).

## What the library returns by default

`version_policy="latest"` (default) returns, per concept, period, period type and currency, **the most recently published annex**: later period first, and for the same period the audited one above the unaudited one. It does not choose the audited annex as such, and it does not reconcile anything.

- For an annual figure that an unaudited annex also prints, the audited annex wins when both belong to the same period (example: `interest_income` 2025 is 11,918.62 from 4T25D, not 22,536.99 from the unaudited Anexo 4T25.xls).
- A later annex wins over an earlier one even when both are audited (2019 comes from 4T20_D, not 4T19D; the inventory's 2019 figures are the 4T20_D ones).
- The 2026 quarterly annexes are later than 4T25D. Where they re-print a 2025 closing balance, they carry the 4T25D value (see [known_differences.md](known_differences.md)).
- `version_policy="all"` keeps every presentation, with `document` saying which annex each figure comes from. Use it to compare with the audited annex.

## Control figures and their status

Verified = reproduced from the published cells of the audited annex by a test (`tests/test_pemex_annexes.py`; the long series by the network test).

| Inventory figure | Value | Annex | Status |
|---|---|---|---|
| Deuda financiera total 2025 | 1,531.3 mmdp | 4T25D | verified |
| Vencimientos a un año 2025 (= short-term debt) | 345.2 mmdp | 4T25D | verified |
| Deuda / EBITDA 2025 | 5.39x | 4T25D | verified (the test divides; the library does not) |
| Aportaciones GF 2019-2025 | 122.1, 46.3, 316.4, 188.3, 166.6, 156.5, 395.3 mmdp | 4T20_D to 4T25D | verified (network test) |
| Patrimonio 2024, 2025 | -1.98, -1.91 billones | 4T25D | verified |
| Razon circulante 2024, 2025 | 0.36, 0.49 | 4T25D | verified |
| Margen neto 2024 | -46.7 % | 4T25D | verified |
| Perdida cambiaria neta 2024 | 304.5 mmdp | 4T25D | verified (also printed by the interest table) |
| DerechosImpuestosPagados 2025 | 179.7 mmdp | 4T25D | verified |
| Flujo neto con el Gobierno 2025 | +215.6 mmdp | 4T25D | verified (395.3 - 179.7) |
| Resultado neto acumulado 2019-2025, años con pérdida, reduccion neta | -1.84 billones, 5 of 7, ... | | not verified: needs a sum over years, which is a calculation |
| Deuda en USD 84 % | | | not verified: the annex prints shares in another table (not mapped) |
| Production, processing and trade series | | | out of scope (BDI) |
| CostoFinanciero, IngresoFinanciero, DerivadosFinancieros, DUC, DEXTH, DEXPH (inventory, from the financial-statement PDFs) | | 4T25D for 2024-2025 | **not verified**: the inventory has no control figure for them and the PDFs are not compared. The annex figures are tested only against the published cells |

The inventory's DEXTH / DEXPH are matched to the annex rows "Derechos a la extracción / exploración" by label; that they are the same measure as in the financial statements is a reading, not a check.

## F7: debt maturities, exposure and income tax

| Inventory figure | Value | Annex | Status |
|---|---|---|---|
| Deuda financiera total 2025 | 1,531.3 mmdp | 4T25D, maturity table (`debt_maturity\|total\|total`) | verified: same cell value as the debt table |
| V1, maturities within one year, 2025 | 345.2 mmdp | 4T25D | verified, **by a test that adds two published cells** (pesos 145,993.65 + other currencies 199,234.32 for 2026). The library delivers the two cells; it does not add them |
| Deuda en USD 2025 | 84 % | 4T25D, exposure table (`debt_exposure\|by_currency\|us_dollars`, 83.99) | verified as a share (0.8399 printed) |
| Deuda en USD 2025, 1,261.4 mmdp | 1,261.4 | | **not implemented**: it is 84 % times the principal, a product. The annex prints no USD amount of principal |
| ISR (causado) | 2024: 2,338.67; 2025: 2,194.40 (MXN millions) | 4T24_D, 4T25D | verified against the published cell only; the inventory takes ISR from the financial-statement PDFs and has no control figure for it |

Exposure is delivered as percent (`unit="percent"`, the printed fraction times 100, no currency). The maturity cells keep both unit columns (MXN and USD), one row per cell.

## F9: cash flows, D&A, loans, impairment and other expenses

| Inventory figure | Value | Annex | Status |
|---|---|---|---|
| Reducción neta media 2019-2025, con GF | +66.1 mmdp por año | 4T20_D to 4T25D | verified by the network test (it adds: -principal payments - loans obtained, mean of 7 years) |
| Reducción neta media 2019-2025, sin GF | -132.6 mmdp por año | same, minus the mean of the contributions | verified by the same test |
| PagosPrincipal, PrestamosObtenidos 2019-2024 | see test | 4T20_D to 4T25D | equal to the 20-F (RepaymentsOf / ProceedsFromBorrowings) to 0.06 million; 2025 equals the published cell |
| DepreciationAndAmortisationExpense 2019-2024 | see test | 4T20_D to 4T25D, cash-flow row | equal to the 20-F; 2025 (153,518.66) is the published cell, not checked against a 20-F (none exists yet in companyfacts) |
| Flujos de inversión y de financiamiento 2019-2024 | see test | same | equal to the 20-F to 0.06 million; 2025 (-235,277.39 and +167,434.19) is the published cell. Operating + investing + financing = 87,379.44, the published net change in cash |
| DeterioroPozos, OtrosGastos 2024-2025 | 53,477.58 and 8,077.45; 15,545.35 and 32,310.24 | 4T25D | verified as published cells; 2025 closes gross profit (revenue - cost of sales - impairment) and operating income (offline test). The inventory has no control figure for them |

## Reserves (F31)

Control of the reserve columns of the BDI (`HCSRSV`, `RSVANL`, `RSVREG`) with official publications. Read with pdfplumber on 2026-12-25 from five PDF downloaded once to the ignored cache and **deleted on 2026-12-25 (F32)** because the Pemex publications of 2019 and 2020 print "Derechos Reservados" ([data_licenses.md](data_licenses.md)); they were never in the repository. Unit: MMbpce, **Pemex total remanent reserve**, one decimal as printed. The figures are fixed in `src/pypemex/validate/reserves_published.py`; the tests (`tests/test_f31_reserves_control.py`) do not need the PDFs.

| Year | Cut-off | Source (PDF page) | Total (3P) | Probadas (1P) | Probables | Posibles | BDI |
|---|---|---|---|---|---|---|---|
| 2015 | 1 Jan 2015 | Pemex, *Reservas al 1 de enero de 2015*, Cuadro A4 (16) | 37,404.8 | 13,017.4 | 9,966.1 | 14,421.3 | equal |
| 2016 | row of the 1 Jan 2019 publication | Pemex 2019, Cuadros 3.1, 3.3, 3.9, 3.11 (33, 36, 44, 46) | 22,223.0 | 9,632.0 | 6,452.2 | 6,138.9 | equal |
| 2017 | same | same | 22,148.5 | 8,561.8 | 6,566.6 | 7,020.1 | equal |
| 2018 | same | same | 21,088.9 | 7,694.7 | 6,529.1 | 6,865.1 | equal |
| 2019 | 1 Jan 2019 | same | 20,452.6 | 7,010.3 | 6,605.6 | 6,836.7 | equal |
| 2020 | 1 Jan 2020 | Pemex 2020, Cuadros 3.1, 3.3, 3.11 (35, 39, 50); probables from the text (45) | 17,962.0 | 7,041.9 | 6,143.3 | 4,776.8 | equal (row *Valores Oficiales CNH*) |

- **2020, two sets kept.** The publication prints *Valores Oficiales CNH* (a) and *Valores Pemex* (b). The BDI carries (a). Values (b): total 19,534.9, probadas 7,216.2, probables 6,395.6, posibles 5,923.1.
- **2020 probables, printed error.** Cuadro 3.9 prints for the 2020 row (a) the same figures as the probadas row (7,041.9); the text of PDF page 45 prints 6,143.3 (a) / 6,395.6 (b). The text figure is used; the table row is not.
- **2015 columns.** The table prints a header with the volumes grouped; the figure used is the remanent reserve in petroleum crude equivalent, which equals the BDI to the decimal in the four categories. The assignment of the column is read from that equality and the magnitude (the original volume is ten times larger), not from a clear header.
- **2021 and 2023: not comparable.** CNH, 1 January 2021 (Tabla 2, PDF page 11), national: 1P 7,985.2, 2P 15,248.8, 3P 22,847.0 MMbpce; BDI 2021 (Pemex): probadas 7,319.5, 3P 19,311.3. CNH, 1 January 2023 (CNH.E.06.01-2023, PDF pages 9-10), national: 1P 8,162.4, 2P 15,137.6, 3P 23,080.8; BDI 2023: probadas 7,448.0, 3P 19,047.4. The BDI figures are below the national ones, as a part is below the whole, and cannot be reproduced. The CNH report of 2021 also splits by assignment (Asignaciones 1P 6,690.5, 2P 11,814.3, 3P 17,252.9; Asignaciones de Resguardo 134.6, 742.5, 1,371.2): it does not equal the BDI either, and what the BDI includes is not stated. No claim is made about the reason.
- **2022, 2024, 2025, 2026: SIN EVIDENCIA** (no publication read; the DOF figure of 2024 cited in F29 is national and was not opened here).
- **Status.** The twelve concepts that follow the Pemex total, probadas, probables and posibles in MMbpce (`HCSRSV`, `RSVANL`, `RSVREG`) are *verified by the official publication* for 2015-2020 (6 of 6 years each). The rest of the reserve concepts (regions, crudo, líquidos, gas seco, memorandum, *Total Valores oficiales de PEP*) keep the weak control of the BDI: no published figure was read for them.

Files read (downloaded 2026-12-25, one time; deleted afterwards; the URL and the SHA-256 as downloaded let anyone fetch and check the same file):

| File | URL | Bytes | SHA-256 |
|---|---|---|---|
| Pemex 2015 | https://www.pemex.com/ri/Publicaciones/Reservas%20de%20Hidrocarburos%20Archivos/20150909%20Reservas%20al%201%20de%20enero%202015_e.pdf | 517,787 | e3168f9bc910b73ef73853835b788d70ec241f00fa438a02c63cf0a8fe05b0f3 |
| Pemex 2019 | https://www.pemex.com/ri/Publicaciones/Reservas%20de%20hidrocarburos%20evaluaciones/20190101_rh_e.pdf | 9,084,006 | cc61f71b922bb7d707d058fbc2dece085553d97e15b04779591d3adf8ca4f35c |
| Pemex 2020 | https://www.pemex.com/en/investors/publications/Reservas%20de%20hidrocarburos%20evaluaciones/20200101_rh_e.pdf | 20,221,491 | cdecc2849190ed1432c17543d1f39e5e554fdd7f744229f55b49520524a736eb |
| CNH 2021 | https://www.gob.mx/cms/uploads/attachment/file/631695/2021.04.20._DSD_-_OdG_Reservas_al_1-ene-2021._vf-web-CNH.pdf | 2,088,917 | b8fc9b0e71acf39f574efe106066c7620b034656da95ea455453c5befa0c97ad |
| CNH 2023 | https://www.gob.mx/cms/uploads/attachment/file/826795/II.1_Resolucion_CNH.E.06.01-2023.pdf | 4,151,629 | 2057f0075dd2fcb2c0be760acf47b4b532e344153633244a5c7aac91f7170dab |
