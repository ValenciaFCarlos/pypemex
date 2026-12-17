# Annex `Anexos 4T23_D.xlsx` vs `Anexos 4T22D.xls` and `Anexos 4T24_D.xls`

Informational only. Nothing was overwritten: with `version_policy="latest"` the
existing rule decides which presentation wins. Values are MXN millions as
published; compared with `version_policy="all"`, same concept, period, period
type and currency.

Key figures (MXN millions):

| Concept | Year | 4T22D | 4T23_D | 4T24_D | 4T23 - 4T22 | 4T23 - 4T24 |
|---|---|---:|---:|---:|---:|---:|
| federal_government_contributions | 2022 | 188,306.72 | 188,306.72 | - | 0.00 | - |
| federal_government_contributions | 2023 | - | 166,615.12 | 166,615.12 | - | 0.00 |
| total_financial_debt | 2022 | 2,091,464.00 | - | - | - | - |
| total_financial_debt | 2023 | - | 1,794,470.36 | 1,794,470.36 | - | 0.00 |
| short_term_debt | 2023 | - | 477,221.59 | 477,221.59 | - | 0.00 |
| long_term_debt | 2023 | - | 1,317,248.76 | 1,317,248.76 | - | 0.00 |
| domestic_sales | 2022 | 1,192,714.21 | 1,192,714.21 | - | 0.00 | - |
| domestic_sales | 2023 | - | 948,666.74 | 948,666.74 | - | 0.00 |
| export_sales | 2022 | 1,073,424.79 | 1,073,424.79 | - | 0.00 | - |
| export_sales | 2023 | - | 767,551.51 | 767,551.51 | - | 0.00 |
| services_income | 2022 | 5,385.35 | 5,385.35 | - | 0.00 | - |
| services_income | 2023 | - | 3,695.94 | 3,695.94 | - | 0.00 |
| segment_sales\|total | 2022 | 2,383,388.31 | 2,383,388.31 | - | 0.00 | - |
| segment_sales\|total | 2023 | - | 1,719,937.62 | 1,719,937.62 | - | 0.00 |

A "-" means that workbook does not carry that period for that concept (4T22D
has no 2023; 4T24_D has no 2022 flows; 4T22D debt is a 2022 balance, 4T23_D a
2023 balance).

## Differences found (every comparable row)

- 4T23_D vs 4T22D: 39 rows compared, 32 identical, 7 with a non-zero difference.
  Six are floating-point noise (< 1e-9). One is real but tiny:
  `ebitda` 2022 annual 733,946.31 (4T23_D) vs 733,946.55 (4T22D), -0.24; and
  `ebitda` 2022Q4 91,682.59 vs 91,682.65, -0.06.
- 4T23_D vs 4T24_D: 42 rows compared, 36 identical, 6 with a non-zero difference.
  Four are floating-point noise. Two are real:
  `distribution_costs` 2023 annual 15,792.23 (4T23_D) vs 12,678.91 (4T24_D),
  +3,113.32; 2023Q4 7,169.42 vs 5,085.04, +2,084.38. The later annex shows
  lower 2023 distribution costs; the cause (restatement or reclassification) is
  not stated in the data and was not verified.
- Rows only in 4T23_D (not comparable): the 2023 USD rows (the other two
  workbooks carry no 2023 USD figures for those concepts) and nothing else.
- Contributions, debt and revenue (sales, services, segment totals): no differences.
