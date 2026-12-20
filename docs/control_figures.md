# Control figures: which annex is the reference

**Reference for control: the audited annex (`4T..D`).** A control figure of the inventory (`insumos/pemex_inventario_datos.md`, section 8) is verified against the audited annual annex, not against a quarterly or unaudited one. The tests do it with `Anexos 4T25D.xls` for 2024-2025 and with the audited annexes 4T20_D to 4T24_D for the earlier years of a series (the real-download test, `PYPEMEX_RUN_NETWORK=1`).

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
