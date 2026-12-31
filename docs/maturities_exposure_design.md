# Design: debt maturities by currency, exposure in percent, income tax (F7)

Proposal written before the implementation. Two table shapes are new: neither has a period header with a year, and one prints shares instead of amounts. The unified long format (15 columns since WH-2a; 14 when this was written) does not change; what changes is how a row says *which cell it is*.

## Rule that applies to all three

One row per published cell. Original labels kept (accents and all). Nothing is summed, converted between currencies or reconciled. The one transformation is the percent rule below.

## 1. Maturities by currency (`Perfil de vencimientos de la deuda financiera`)

The annex prints, at one closing date, two column groups (`MXN millones`, `USD millones`: the same amounts in two currencies) and rows in two blocks: *En pesos mexicanos* and *En otras monedas*, each with a subtotal and one row per maturity bucket.

Long-format columns for a maturity row:

| Column | Value |
|---|---|
| `concept` | `debt_maturity\|<denomination>\|<bucket>` (same pipe convention as the segment concepts) |
| `original_label` | the bucket label as printed, e.g. `enero 2026 - diciembre 2026` |
| `period_type` / `period` / `date` | `instant`; the closing year (`2025`) or quarter (`2026Q3`) |
| `currency` | `MXN` or `USD`: the currency of the figure, from the column unit |
| `unit` | `millions` |
| `value` | the published amount |

- `<denomination>`: `pesos` (*En pesos mexicanos*), `other_currencies` (*En otras monedas*). It says how the debt is denominated, not the currency of the figure. The library does not split *other currencies* (the annex does not).
- `<bucket>`: the printed range as ISO months, `2026-01_2026-12`; an open range (*enero 2030 en adelante*) is `2030-01_onward`; a bare year row (`2025`, `2023`) is `year_2025`, carried as printed (the annex does not say what it means, and the library does not guess). The printed total and the two subtotals are published cells too: `debt_maturity|total|total`, `debt_maturity|pesos|total`, `debt_maturity|other_currencies|total`. A test sums the buckets and compares them with the printed subtotal; the library never does.
- Buckets are **not comparable across annexes** as printed: 4T25D uses calendar years, 3T26 uses rolling windows (*octubre 2027 - septiembre 2028*). Because the bucket is part of the concept, nothing is mixed.
- **The year is not in the table.** The header says only *Al 31 de diciembre de*. The year comes from the workbook name (`4T25D` is 2025, `3T26` is 2026Q3). The row is kept only if the header's day and month match the end of that quarter; otherwise it is not mapped and is counted in `frame.attrs["unclassified_columns"]`. A guess is never made.

## 2. Exposure in percent (`Exposición del principal de la deuda financiera`)

The annex prints shares (0.8399) in three column groups: *Por moneda*, *A tasa fija*, *A tasa flotante*, each with two closing dates, and rows `Total`, then one row per currency under *Por moneda* only.

| Column | Value |
|---|---|
| `concept` | `debt_exposure\|by_currency\|<row>`, `debt_exposure\|fixed_rate\|total`, `debt_exposure\|floating_rate\|total` |
| `original_label` | `<row label> \| <group label>`, e.g. `Dólares de E.U.A. \| Por moneda` |
| `unit` | `percent` |
| `currency` | empty: a share has no currency (the row says which currency it is about) |
| `value` | the published fraction × 100 |

- `<row>`: `total`, `us_dollars`, `mexican_pesos`, `euros`, `francs`, `pounds`, `yen`, `udis` (literal translations of the printed labels; no ISO code is assumed).
- **Percent rule:** the annex stores 0.8399342…; the library delivers `83.99342…` with `unit="percent"`. This is a change of scale of the same cell, not a calculation. The cell reference in `page_or_table` points to the original.
- Each column has its own closing date (*Al 31 de diciembre de 2025*, *Al 30 de septiembre de 2026*), read from the header as in the other balance tables.
- No amount is derived from a percent (the inventory's "1,261.4 mmdp in USD" would be 84 % × the principal: that is a product, so it is reported, not implemented).

## 3. Income tax (ISR)

`Impuesto sobre la renta` (accrued) is a row of the *Impuestos y derechos* table, one concept: `income_tax`, inventory name `ISR`. The label changed from *Impuesto sobre la renta y otros* (4T19D to 4T24_D) to *Impuesto sobre la renta* (4T25D onward). The 2024 annual figure is the same in 4T24_D and 4T25D (2,338.67), which supports reading them as one line; whether the scope is the same is **not verified** and is listed in known_differences.md. The printed label is kept in `original_label`, so the change stays visible. Not mapped: *Impuestos diferidos* (a different line, not requested).
