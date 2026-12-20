# Annex tables not mapped to the catalog

Generated from the real annexes (14 default workbooks: audited annual from 2019, quarterly from 2025) with `pm.pemex_annexes_tables()` and the catalog. A table is *mapped* when at least one catalog concept took a row from it. Index sheets are not counted.

- **Before F5:** 479 tables detected, 77 mapped, **402 unmapped**.
- **After F5:** 479 detected, 98 mapped, **381 unmapped**.

Titles are grouped as printed (accents and case ignored). "Unmapped before" is the group of the 402; "after" is what is still unmapped once the F5 concepts are in. "Sheets" are the sheet numbers where the unmapped tables sit across the annexes: the numbers move between years, which is why tables are found by title.

| Title | Unmapped before | Unmapped after | Annexes | Sheets | Relation to the inventory |
|---|---:|---:|---:|---|---|
| Principales estadísticas de producción | 15 | 15 | 14 | 1, 2 | Operations data; the inventory takes it from the BDI (section 4). BDI is out of scope for this mission. |
| Costos y gastos de operación | 14 | 14 | 14 | 21, 22, 23, 24 | Not used by the inventory. |
| Equipos de perforación en operación promedio | 14 | 14 | 14 | 8, 9, 10 | Operations data; not in the inventory. |
| Exposición del principal de la deuda financiera | 14 | 14 | 14 | 29, 30, 31, 32 | Inventory: debt in USD, 84 % (section 8). The annex prints shares (0.8399), not amounts; a different table shape. |
| Impuestos y derechos | 14 | 7 | 14 | 23, 24, 25, 26 | Inventory: DUC / DEXTH / DEXPH / DPB (section 2, today from PDF). F5 mapped only the DPB row; DUC, extraction duties and exploration duties remain. |
| Indicadores financieros | 14 | 14 | 14 | 19, 20, 21, 22 | Not used by the inventory. |
| Indicadores financieros seleccionados | 14 | 14 | 14 | 26, 27, 28, 29 | Not used by the inventory. |
| Indicadores seleccionados | 14 | 14 | 14 | 24, 25, 26, 27 | Not used by the inventory. |
| Ingresos por ventas y servicios | 14 | 14 | 14 | 20, 21, 22, 23 | Not used by the inventory. |
| Instrumentos financieros derivados | 14 | 14 | 14 | 30, 31, 32, 33 | Inventory: DerivadosFinancieros (section 2). Not a periodic table; layout differs. |
| Intereses a cargo e intereses a favor | 14 | 14 | 14 | 22, 23, 24, 25 | Inventory: costo financiero / ingreso financiero (sections 2 and 7). Same figures as the income statement and cash flow lines. |
| Perfil de vencimientos de la deuda financiera | 14 | 14 | 14 | 28, 29, 30, 31 | Inventory: V1 = 345.2 (section 8) = short_term_debt. The annex splits it by currency group; reaching it needs a sum, which the library does not do. |
| Pozos terminados y en operación | 14 | 14 | 14 | 7, 8, 9 | Operations data; not in the inventory. |
| Proceso de crudo | 14 | 14 | 14 | 9, 10, 11 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Proceso de gas natural y producción | 14 | 14 | 14 | 11, 12, 13 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de gas natural y envío de gas a la atmósfera | 14 | 14 | 14 | 5 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de petrolíferos | 14 | 14 | 14 | 10, 11, 12 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Seguridad industrial y protección ambiental | 14 | 14 | 14 | 13, 14, 15, 16 | Operations data; not in the inventory. |
| Tipos de cambio y precios de referencias promedio | 14 | 14 | 14 | 17, 18, 19, 20 | Not used by the inventory (it has no exchange rate or Brent series). |
| Volumen de exportaciones | 14 | 14 | 14 | 15, 16, 17, 18 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Volumen de importaciones | 14 | 14 | 14 | 16, 17, 18, 19 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Volumen de ventas en el país | 14 | 14 | 14 | 14, 15, 16, 17 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de gas natural por activo integral | 13 | 13 | 13 | 6 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de petroquímicos | 13 | 13 | 13 | 12, 13, 14 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Información sísmica | 12 | 12 | 12 | 7 | Operations data; not in the inventory. |
| Principales estadísticas Deer Park | 11 | 11 | 11 | 13, 14, 15 | Operations data; not in the inventory. |
| Estado de Situación Financiera | 9 | 0 | 9 | 26, 27 | Not used by the inventory. |
| Producción de crudo por tipo | 9 | 9 | 9 | 3 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de crudo por bloques | 8 | 8 | 8 | 4 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Balance general consolidado | 5 | 0 | 5 | 25, 26, 27, 28 | Not used by the inventory. |
| Producción de hidrocarburos líquidos por bloques | 5 | 5 | 5 | 4 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de hidrocarburos líquidos por tipo | 5 | 5 | 5 | 3 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Operating Offshore Platforms | 1 | 1 | 1 | 8 | Not used by the inventory. |
| Producción de crudo por Subdirección y Activos | 1 | 1 | 1 | 4 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| Producción de gas por Subdirección y Activos | 1 | 1 | 1 | 6 | Operations data; the inventory takes production, processing, sales, export and import series from the BDI (out of scope). |
| **Total** | **402** | **381** | | | |

## Per annex

| Annex | Detected | Mapped before | Unmapped before | Mapped after | Unmapped after |
|---|---:|---:|---:|---:|---:|
| Anexo 4T25.xls | 35 | 6 | 29 | 8 | 27 |
| Anexos 1T25.xls | 34 | 5 | 29 | 6 | 28 |
| Anexos 1T26.xls | 35 | 6 | 29 | 8 | 27 |
| Anexos 2T25.xls | 35 | 6 | 29 | 8 | 27 |
| Anexos 2T26.xls | 35 | 6 | 29 | 8 | 27 |
| Anexos 3T26.xls | 35 | 6 | 29 | 8 | 27 |
| Anexos 4T19D.xls | 33 | 5 | 28 | 6 | 27 |
| Anexos 4T20_D.xls | 32 | 5 | 27 | 6 | 26 |
| Anexos 4T21D.xls | 33 | 5 | 28 | 6 | 27 |
| Anexos 4T22D.xls | 34 | 5 | 29 | 6 | 28 |
| Anexos 4T23_D.xlsx | 35 | 5 | 30 | 6 | 29 |
| Anexos 4T24_D.xls | 34 | 5 | 29 | 6 | 28 |
| Anexos 4T25D.xls | 35 | 6 | 29 | 8 | 27 |
| Anexos_3T25.xls | 34 | 6 | 28 | 8 | 26 |
| **Total** | **479** | **77** | **402** | **98** | **381** |

Notes:

- The annexes before 2025 (4T19D to 4T24_D) and 1T25 print no Derecho petrolero del bienestar row, so the taxes table stays unmapped there (7 tables).
- Not every unmapped table is worth mapping: the production, processing and trade-volume tables belong to the BDI side of the inventory.
