# Replica gap analysis: Pemex dashboard vs pypemex

Goal: replicate the Pemex financial dashboard using only pypemex. This document lists, page by page, each indicator the dashboard uses, whether pypemex delivers it today, which source would deliver it otherwise, and its state. It changes nothing in pypemex or in the dashboard project.

## 1. What was read

- the local data inventory (a working file, not in the repository): section 7 (analyst rules), section 8 (control figures), and the rest for sources and methods.
- The dashboard project, read only (as in F0C): the report definition (pages, visuals and the fields each reads), the semantic model measures (the concept each one reads), and its KPI dictionary and measure list.
- pypemex: `src/pypemex/catalog/` (SEC and annex concepts), `sources/registry.py` (sources and status), `tests/` (which concepts have a value asserted) and `docs/` (control figures, known differences, unmapped annex tables).
- Revision F23 (this one): `pm.coverage()` measures coverage by cells (homologated cells over the cells with a figure in each raw layer; annexes 10.09 %, BDI 3.15 %, PDFs 1.63 %, SEC 16.10 % of facts, SHCP 0.24 % of rows; docs/coverage_by_cells.md), and the year shift of the annex tables is detected by rule (`pm.pemex_annexes_year_shifts()`, docs/known_differences.md section 7). No status of section 3 changes. The dashboard project was not read again.
- Revision F21: the eight audited PDFs (2018-2025) are read into a raw layer, every table of every page, one row per cell, nothing mapped (`pm.pemex_statements_raw_cells()`, `pm.pemex_statements_raw_coverage()`, docs/statements_coverage.md). No status of section 3 changes; the long functions show progress.
- Revision F19: three gaps that the pilot page showed. `pypemex.series` (core) returns one concept as a plot-ready series; the percent-change formulas (I30, I47) return NaN with the note "not meaningful" over a zero, almost-zero or sign-crossing base (version 2); the DEXPH 2024 difference was searched in the PDF notes and stays SIN EVIDENCIA. No status of section 3 changes (88 PASS, 4 PENDING, 1 SIN EVIDENCIA). The dashboard project was not read again.
- Revision F17: the calculations layer exists (`pypemex.calculations`, 71 formulas, section 5). The statuses of the table are unchanged (they say that the inputs are available); section 5 says which calc rows now have a formula and which stay SIN EVIDENCIA. The dashboard project was not read again.
- Revision F16: the SHCP open-data file was downloaded once (140.5 MB, SHA256 in docs/shcp_discovery.md) and read in blocks; I78 and I79 move to PASS with published control figures (Cuenta Pública 2023-2025). The dashboard project was read only for `extraer_shcp.py` and its cleaned table.
- Revision F13: the PDF adapter reads the debt note by instrument and by currency (every printed row of two years per PDF, with the printed totals) and moves I80 and I81 to PASS (docs/statements_pdf_pilot.md). The dashboard project was not read again.
- Revision F12: the PDF adapter reads each PDF once (text kept in the cache) and five more tables or note sentences of the audited statements: duties paid, interest paid (cash flow and debt note), the exchange result of the debt, DEXTH and DEXPH. It moves I61, I69, I74 and I85 to PASS and I75 to SIN EVIDENCIA (docs/statements_pdf_pilot.md). The dashboard project was not read again.
- Revision F11: a pilot PDF adapter reads one table of the audited financial statements, the debt maturity horizon, and closes I84 (docs/statements_pdf_pilot.md). The dashboard project was not read again.
- Revision F10: the dashboard project was read again, read only (report definition of the year-to-date table, the cleaned tables, the script behind the segment tooltip, the debt table and its source PDFs) to close I49, I71, I72 and I84; the statuses below reflect that. The revision before it was F9: the annex rows for D&A, the investing and financing flows were mapped, and four mapped concepts got published-figure tests; the statuses below reflect that. The test suite was run (the project's own virtual environment; nothing new installed). The inventory does not say how the PDF rows were extracted, so PDF items are treated as manual.

## 2. Reading rules

- **Status.** `PASS`: pypemex delivers the base data today through a catalog concept that a test or control figure checks against a published value. `PENDING`: a source is known but pypemex does not deliver the base data, or no test checks it. `SIN EVIDENCIA`: the link between the dashboard and a source could not be verified.
- **Layer.** `core` is a figure a source prints. `calc` needs a sum, difference, ratio, share, average or aggregate over years: it belongs to the optional calculations layer (`pypemex.calculations`), never to the core. For `calc` rows, `PASS` means every input is available and checked today. Since F17 `pypemex.calculations` holds the formulas (section 5): 39 of the 41 calc rows have one; I31 and I44 do not (SIN EVIDENCIA).
- **Future source** (for `PENDING`): `Annexes` is a source pypemex already has, where only a row must be mapped or verified (no new adapter). `PDF`, `BDI` and `SHCP` are sources that were not built when the PENDING rows were written (since F11 a pilot PDF adapter exists; since F12 it reads the debt maturity horizon, duties and interest paid, the exchange result of the debt, DEXTH and DEXPH; debt by instrument and by currency are still not read) (since F14 `bdi` is a pilot, see docs/bdi_discovery.md; since F16 `shcp` is a pilot, see docs/shcp_discovery.md).
- The dashboard shows 2019-2025 plus a preliminary 2026. The SEC `companyfacts` file has no FY2025 annual statements (docs/phase2_guide.md), so FY2025 comes from the annexes. Series 2019-2024 of catalog concepts are checked through the control figures of 2024-2025 and the network test, not year by year.
- A base figure that a visual reads only inside a ratio or a stack (for example I02, I06, I07) is listed on the page of that visual.
- An indicator shown on several pages keeps one `Ixx` and is counted once in the totals.

## 3. Indicator table by page

### 01 Resumen Ejecutivo (executive summary)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I01 | Revenue (Ingresos) | Total sales and services income of the year | Revenue | `total_sales_and_services_income` (annexes); `revenue` (SEC) | — | core | PASS |
| I05 | EBITDA reported by Pemex | EBITDA of the Pemex reconciliation table; never recomputed | EBITDA | `ebitda` | — | core | PASS |
| I20 | EBITDA margin | I05 / I01 | EBITDA, Revenue | Inputs: I05, I01 | — | calc | PASS |
| I04 | Net result (Resultado neto) | Net profit or loss of the year | ProfitLoss | `net_result` (annexes); `net_profit_loss` (SEC) | — | core | PASS |
| I10 | Operating cash flow (Flujo de operación) | Net cash from operating activities | CashFlowsFromUsedInOperatingActivities | `operating_cash_flow` _Note: Audited and unaudited 2025 annexes differ (docs/known_differences.md)._ | — | core | PASS |
| I17 | Total financial debt (Deuda financiera total) | Closing balance of financial debt | DeudaFinancieraTotal | `total_financial_debt` _Note: Control figure verified for 2025 only. The dashboard takes 2019-2024 from XBRL (sum of two labels); equality with the annex series is not verified._ | — | core | PASS |
| I25 | Debt / EBITDA | I17 / I05 | DeudaFinancieraTotal, EBITDA | Inputs: I17, I05 _Note: Control figure (2025) reproduced by a test that divides._ | — | calc | PASS |
| I29 | Cumulative loss 2019-2025 and years with a loss | Sum of I04 over 2019-2025; count of years below zero | ProfitLoss x 7 years | Inputs: I04 _Note: Control figure 'not verified: needs a sum' (docs/control_figures.md)._ | — | calc | PASS |
| I31 | Executive findings (4 bullets) | Text built from the year-on-year change of I04, I17, I20, I01, I10 | I04, I17, I20, I01, I10 | Inputs: I04, I17, I20, I01, I10 _Note: The text templates are dashboard presentation, not data._ | — | calc | PASS |
| I06 | Distribution costs (Gastos de distribución) | Distribution, transport and sales costs | DistributionCosts | `distribution_costs` _Note: The same year differs between annexes (docs/known_differences.md); `latest` returns the newest annex._ | — | core | PASS |
| I07 | Administrative expenses (Gastos de administración) | Administrative expenses of the year | AdministrativeExpense | `administrative_expenses` (annexes); `administrative_expense` (SEC) | — | core | PASS |
| I32 | Cost structure (cost of sales, distribution, administration) | I22, I06, I07 and each one's share | I22, I06, I07 | Inputs: I22, I06, I07 | — | calc | PASS |
| I37 | Key-indicators table (EBITDA margin, operating margin, Debt/EBITDA, current ratio) with previous year | Four ratios and their previous-year value | I19, I20, I23, I25 | Inputs: I19, I20, I23, I25 | — | calc | PASS |
| I30 | Year-on-year change and up / down / n-a labels | (current - previous) / abs(previous) for revenue, operating result, net result, EBITDA, debt, operating cash flow | I01, I03, I04, I05, I17, I10 (two years) | Inputs: I01, I03, I04, I05, I17, I10 _Note: Presentation logic of the cards. The same labels for investing and financing flows use I11 and I12, now available. F19: the percent is NaN with the note "not meaningful" when the base is zero, almost zero or the sign changes (net result 2023 -> 2024 was -9,675.8 %)._ | — | calc | PASS |

### 02 Estado de Resultados (income statement)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I01 | Revenue (Ingresos) | = I01 | = I01 | `total_sales_and_services_income` (annexes); `revenue` (SEC) | — | core | PASS |
| I02 | Gross profit (Utilidad bruta) | Gross profit of the year | GrossProfit | `gross_profit` (annexes, SEC) | — | core | PASS |
| I03 | Operating result (Rendimiento de operación) | Operating profit or loss of the year | ProfitLossFromOperatingActivities | `operating_income` (annexes); `operating_profit_loss` (SEC) | — | core | PASS |
| I04 | Net result (Resultado neto) | = I04 | = I04 | `net_result` (annexes); `net_profit_loss` (SEC) | — | core | PASS |
| I18 | Gross margin | I02 / I01 | GrossProfit, Revenue | Inputs: I02, I01 | — | calc | PASS |
| I19 | Operating margin | I03 / I01 | ProfitLossFromOperatingActivities, Revenue | Inputs: I03, I01 | — | calc | PASS |
| I20 | EBITDA margin | = I20 | = I20 | Inputs: I05, I01 | — | calc | PASS |
| I21 | Net margin | I04 / I01 | ProfitLoss, Revenue | Inputs: I04, I01 _Note: Control figure (2024) reproduced by a test that divides._ | — | calc | PASS |
| I22 | Cost of sales (Costo de ventas) | I01 - I02 (dashboard definition, includes impairment) | Revenue, GrossProfit | Inputs: I01, I02 _Note: Not the annex row `direct_cost_of_sales` (see I63)._ | — | calc | PASS |
| I32 | Cost structure (cost of sales, distribution, administration) | = I32 | = I32 | Inputs: I22, I06, I07 | — | calc | PASS |
| I33 | Index 2019 = 100 (revenue, cost of sales, EBITDA) | Value of the year / value of 2019 x 100 | I01, I22, I05 | Inputs: I01, I22, I05 | — | calc | PASS |
| I34 | Income statement waterfall (8 steps) | Revenue, cost and impairment, distribution, administration, other operating (residual), finance cost, FX loss, duties and other (residual), to net result | I01, I22, I06, I07, I03, I08, FX result, I04 | Inputs: I01, I22, I06, I07, I03, I08, `foreign_exchange_result`, I04 _Note: Two steps are residuals (differences). FX result: annex `foreign_exchange_result`, control figure 2024 verified._ | — | calc | PASS |
| I35 | EBITDA waterfall (net result + finance cost + D&A + duties and other residual) | I04 + I08 + I09 + residual = I05 | I04, I08, I09, I05 | Inputs: I04, I08, I09, I05 | — | calc | PASS |

### 03 Flujo de Efectivo (cash flow)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I10 | Operating cash flow (Flujo de operación) | = I10 | = I10 | `operating_cash_flow` | — | core | PASS |
| I11 | Investing cash flow (Flujo de inversión) | Net cash from investing activities | CashFlowsFromUsedInInvestingActivities | `investing_cash_flow` (annexes) _Note: Series 2019-2024 equal the 20-F within 0.05 million (network test); 2025 from the audited annex._ | — | core | PASS |
| I12 | Financing cash flow (Flujo de financiamiento) | Net cash from financing activities | CashFlowsFromUsedInFinancingActivities | `financing_cash_flow` (annexes) _Note: Same check as I11._ | — | core | PASS |
| I43 | Flow after investment, yearly and cumulative | I10 + I11 and its running sum | I10, I11 | Inputs: I10, I11 _Note: The dashboard itself says it is its own calculation, not a Pemex figure._ | — | calc | PASS |
| I28 | EBITDA to cash conversion | I10 / I05 | Operating cash flow, EBITDA | Inputs: I10, I05 | — | calc | PASS |
| I05 | EBITDA reported by Pemex | = I05 | = I05 | `ebitda` | — | core | PASS |

### 04 Inversión (investment)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I39 | Investment of the year (Inversión del año) | - I11 | CashFlowsFromUsedInInvestingActivities | Inputs: I11 | — | calc | PASS |
| I40 | Reinvestment (Reinversión) | abs(I11) / I09 | I11, I09 | Inputs: I11, I09 | — | calc | PASS |
| I41 | Investment as % of revenue | abs(I11) / I01 | I11, I01 | Inputs: I11, I01 | — | calc | PASS |
| I42 | Cumulative investment 2019-2025 | Sum of I39 | I11 x 7 years | Inputs: I11 (2019-2025) | — | calc | PASS |
| I09 | Depreciation and amortisation | D&A of the year | DepreciationAndAmortisationExpense | `depreciation_and_amortisation` (annexes, cash-flow adjustment row) _Note: Equal to the 20-F figure 2019-2024 (test, within 0.01 million). The costs table and the EBITDA reconciliation print other D&A figures (docs/known_differences.md)._ | — | core | PASS |

### 05 Balance y Liquidez (balance sheet and liquidity)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I13 | Cash (Efectivo) | Cash and equivalents at closing | CashAndCashEquivalents | `cash_and_cash_equivalents` | — | core | PASS |
| I14 | Current assets (Activo circulante) | Closing balance | CurrentAssets | `current_assets` | — | core | PASS |
| I15 | Current liabilities (Pasivo circulante) | Closing balance | CurrentLiabilities | `current_liabilities` | — | core | PASS |
| I23 | Current ratio (Razón circulante) | I14 / I15 | CurrentAssets, CurrentLiabilities | Inputs: I14, I15 _Note: Control figures 2024 and 2025 reproduced by a test that divides._ | — | calc | PASS |
| I24 | Working capital (Capital de trabajo) | I14 - I15 | CurrentAssets, CurrentLiabilities | Inputs: I14, I15 | — | calc | PASS |
| I16 | Equity (Patrimonio) | Total equity at closing | Equity | `total_equity` (annexes); `equity` (SEC) | — | core | PASS |

### 06 Deuda y Financiamiento (debt and financing)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I17 | Total financial debt (Deuda financiera total) | = I17 | = I17 | `total_financial_debt` | — | core | PASS |
| I25 | Debt / EBITDA | = I25 | = I25 | Inputs: I17, I05 | — | calc | PASS |
| I26 | Interest coverage (Cobertura de intereses) | I05 / I08 | EBITDA, FinanceCosts | Inputs: I05, I08 | — | calc | PASS |
| I27 | Implied cost of debt (Costo implícito) | I08 / average of I17 at the previous and the current closing | FinanceCosts, DeudaFinancieraTotal (two closings) | Inputs: I08, I17 (t and t-1) _Note: Needs the previous closing; 2019 shows n/a on the dashboard._ | — | calc | PASS |
| I08 | Finance cost (Costo financiero) | FinanceCosts line of the income statement, shown positive | FinanceCosts | `finance_cost` (annexes); `finance_costs` (SEC) _Note: Sign handling (the annex prints some lines negative) is for the user or the calculations layer._ | — | core | PASS |
| I12 | Financing cash flow (Flujo de financiamiento) | = I12 | = I12 | `financing_cash_flow` (annexes) _Note: Same check as I11._ | — | core | PASS |

### 07 Riesgos Financieros (financial risks)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I23 | Current ratio (Razón circulante) | = I23 | = I23 | Inputs: I14, I15 | — | calc | PASS |
| I25 | Debt / EBITDA | = I25 | = I25 | Inputs: I17, I05 | — | calc | PASS |
| I26 | Interest coverage (Cobertura de intereses) | = I26 | = I26 | Inputs: I05, I08 | — | calc | PASS |
| I16 | Equity (Patrimonio) | = I16 | = I16 | `total_equity` (annexes); `equity` (SEC) | — | core | PASS |
| I38 | Trend and best / worst year of the four risk cards | Max and min of I23, I25, I26, I16 over 2019-2025 | I23, I25, I26, I16 | Inputs: I23, I25, I26, I16 | — | calc | PASS |

### 08 KPIs Estratégicos (strategic KPIs)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I36 | CAGR 2019-2025 of revenue, EBITDA and debt | (last / first)^(1/6) - 1 | I01, I05, I17 (2019 and 2025) | Inputs: I01, I05, I17 | — | calc | PASS |
| I44 | Best / worst year table (10 indicators) | Best and worst year of revenue, EBITDA, EBITDA margin, net margin, debt, Debt/EBITDA, interest coverage, current ratio, EBITDA to cash, reinvestment | 10 indicators | Inputs: all ten indicators are available | — | calc | PASS |
| I45 | Annual KPI table (10 indicators) | The same 10 indicators by year | 10 indicators | Inputs: all ten indicators are available | — | calc | PASS |

### 09 Preliminar 2026 (preliminary 2026, not audited)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I46 | Year to date 2026 vs 2025: revenue, operating result, EBITDA, net result, operating cash flow (5 cards) | Cumulative figure to the last 2026 quarter, and the same period of 2025 | Revenue, operating result, EBITDA, ProfitLoss, operating cash flow (cumulative) | Same concepts as I01, I03, I05, I04, I10, with `period_type` `cumulative` (2025-2026 quarterly annexes are in the default set) _Note: F10: a test asserts the nine-month 2025 and 2026 figure of each of the five against the 3T26 annex (offline fixture and real download). 2026 is preliminary, not audited._ | — | core | PASS |
| I47 | Year-to-date variation % (5 cards) | (2026 - 2025) / abs(2025) | I46 | Inputs: I46 | — | calc | PASS |
| I48 | Quarterly revenue, EBITDA and net result, 2025 vs 2026 (3 charts) | One column per quarter | Revenue, EBITDA, ProfitLoss by quarter | Same concepts with `period_type` `quarter` _Note: The quarters of 2025 come from the 2026 annexes (comparatives)._ | — | core | PASS |
| I49 | Year-to-date table by concept (dim_concepto), 2025 vs 2026, and variation | Cumulative value per concept for both years and the change | Five concepts: Revenue, ProfitLossFromOperatingActivities, EBITDA, ProfitLoss, CashFlowsFromUsedInOperatingActivities | The same five concepts as I46 (`total_sales_and_services_income`, `operating_income`, `ebitda`, `net_result`, `operating_cash_flow`), `cumulative`, 2025-9M and 2026-9M _Note: F10 read the table's filter in the dashboard report: it shows five concepts, not the 20 that the quarterly file holds (the other 15 feed other visuals). The five are asserted against the 3T26 annex (offline fixture and real download). The variation is a calculation (I47). 2026 is preliminary._ | — | core | PASS |

### 10 Aportaciones Federales (federal contributions)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I50 | Federal Government contributions (Aportaciones GF), yearly | Cash capital contributions of the Federal Government | AportacionesGF | `federal_government_contributions` _Note: Seven-year series verified by the network test (docs/control_figures.md)._ | — | core | PASS |
| I51 | Cumulative contributions 2019-2025 and yearly mean | Sum of I50; sum / 7 | AportacionesGF x 7 years | Inputs: I50 | — | calc | PASS |
| I52 | Year-to-date contributions 2026 (Jan-Sep) | Cumulative contributions to Q3 2026 | AportacionesGF (cumulative) | `federal_government_contributions`, `cumulative` _Note: Preliminary; the 2026 figure itself is not asserted by a test._ | — | core | PASS |
| I53 | Principal payments on loans (Pagos de principal) | Cash-flow row 'Pagos de principal de préstamos' | PagosPrincipal | `loan_principal_payments` _Note: Verified against the published cells 2024-2025 and the 20-F 2019-2024; printed negative. The leases row is another row and is not picked._ | — | core | PASS |
| I54 | Loans obtained (Préstamos obtenidos) | Cash-flow row on loans obtained through financial institutions | PrestamosObtenidos | `loans_obtained` _Note: Same checks as I53._ | — | core | PASS |
| I55 | Net debt reduction, mean 2019-2025, with and without GF | I53 - I54; mean of 7 years; minus I50 for 'without GF' | I53, I54, I50 | Inputs: I53, I54, I50 _Note: The inventory's control figure (mean net reduction 2019-2025, +66.1 with GF and -132.6 without) is reproduced by the network test, which does the arithmetic; payments are printed negative._ | — | calc | PASS |
| I56 | Contributions / principal payments % (yearly and Jan-Sep 2026) | I50 / I53 | I50, I53 | Inputs: I50, I53 | — | calc | PASS |
| I57 | Years to repay the debt (with and without GF) | I17 / mean net reduction (I55) | I17, I55 | Inputs: I17, I55 | — | calc | PASS |
| I58 | Conversion efficiency | Cumulative net reduction / cumulative contributions | I55, I50 | Inputs: I55, I50 | — | calc | PASS |
| I59 | Contribution simulator (simulated contribution and simulated debt) | A user parameter applied 1:1 to the debt (dashboard assumption) | I50 (2025 or 2026 year to date), I17 (2025 or 2026 Q3) | Inputs: I50, I52, I17 _Note: The 1:1 assumption is an analyst rule, not a source fact: calculations layer only._ | — | calc | PASS |
| I60 | Net flow Government to Pemex, 2025 | Contributions - duties and taxes paid (cash flow) | AportacionesGF, DerechosImpuestosPagados 2025 | Inputs: I50, `profit_duties_and_welfare_duty_paid` _Note: Control figure 2025 verified by a test._ | — | calc | PASS |
| I61 | Duties and taxes paid (DerechosImpuestosPagados), series 2019-2025 | Cash-flow line of duties and taxes paid, one value per year | DerechosImpuestosPagados | `profit_duties_and_welfare_duty_paid` (2025 verified) and `shared_profit_duty_paid` (earlier annexes); PDF: `cash_flow\|duties_and_taxes_paid` (2018-2024) and `cash_flow\|profit_duties_and_welfare_duty_paid` (2025), `pemex_statement_tables()` _Note: F12: the audited cash-flow statement is read for 2018-2025 as printed (thousands of pesos, negative). It equals the annex line in 2019 and 2021-2025 (within 0.001 million); **in 2020 it does not**: the PDF prints -172,369,522, the 4T20 annex -153,912,687 and the 4T21 annex -171,210,252 (no verified cause). The 2025 line has another label and scope (it adds the welfare duty): two concepts, not merged._ | — | core | PASS |

### Tooltip tt_cascada (waterfall breakdown, pages 01-02)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I62 | Sales in Mexico, export sales, service income | Breakdown of revenue | VentasMexico, VentasExportacion, IngresosServicios | `domestic_sales`, `export_sales`, `services_income` | — | core | PASS |
| I63 | Direct cost of sales | Row 'costo de ventas' of the income statement | CostoVentasDirecto | `direct_cost_of_sales` | — | core | PASS |
| I64 | Impairment of wells and assets | Impairment (reversal) of wells, pipelines and property | DeterioroPozos | `wells_and_assets_impairment` _Note: 2024 and 2025 equal the published cells and close the gross-profit identity (test). 2019 differs between 4T19D and 4T20_D (docs/known_differences.md)._ | — | core | PASS |
| I65 | Other income (Otros ingresos) | Other income of the year | OtrosIngresos | `other_income` | — | core | PASS |
| I66 | Other expenses (Otros gastos) | Other expenses of the year | OtrosGastos | `other_expenses` _Note: 2024 and 2025 equal the published cells; 2025 closes the operating-result identity (test)._ | — | core | PASS |
| I67 | Financial result detail: finance cost, finance income, derivatives result | Lines of the interest table | CostoFinanciero, IngresoFinanciero, DerivadosFinancieros | `interest_expense`, `interest_income`, `derivative_instruments_result` _Note: The inventory takes these from the PDF; the annex figures are tested only against the published cells, not against the PDF (docs/control_figures.md)._ | — | core | PASS |
| I68 | FX result (CambiosNeto) and its trend | Gain or loss in exchange | CambiosNeto | `foreign_exchange_result` _Note: Control figure 2024 verified._ | — | core | PASS |
| I69 | FX result, debt part (CambiosDeuda) | Part of the exchange result attributed to debt | CambiosDeuda | `exchange_result\|debt` (PDF note, `pemex_statement_tables()`) _Note: F12: the sentence 'variación cambiaria de la deuda por ...' of the audited statements, 2016-2025 (three years per PDF), as printed, thousands of pesos; the net exchange result of the same sentence equals the annex `foreign_exchange_result` in 2018-2025. Example 2025: 178,825,721; 2024: -261,416,691. It is not the 'Variación cambiaria' row of the debt movement table, which has the opposite sign._ | — | core | PASS |
| I70 | Segment operating result | Operating result by segment (E&P, Industrial Transformation, Logistics, Trading companies, Corporate, Deer Park) | SegRendOper|segment | `segment_operating_income|<segment>` _Note: Per-segment values asserted by a test._ | — | core | PASS |
| I71 | Segment sales | Sales by segment | SegVentas\|segment | `segment_external_sales\|<segment>` maps the annex row 'Clientes externos' _Note: F10: the dashboard's SegVentas is 'Clientes externos' (third parties): its 2025 Exploración y Producción value, 222,212,028,757 pesos, is the annex cell 222,212.02875704 million; 'Ventas totales' prints 334,876.9. Tested against the 4T25D cells and the real annexes of 2022, 2024 and 2025. `segment_sales\|<segment>` keeps mapping 'Ventas totales', which the dashboard does not read. The dashboard's 'Corporativo y otros' takes the column 'Otras Compañías Subsidiarias' in 2025 (23,667.2); pypemex keeps the printed column names._ | — | core | PASS |
| I72 | Segment: fuel incentive of the Federal Government (2022) | Extra segment printed only in 2022 | SegVentas\|, SegRendOper\| for the incentive | `segment_fuel_incentive\|industrial_transformation` and `segment_fuel_incentive\|total` map the annex row 'Incentivo a los combustibles automotrices' _Note: F10: 2022 = 111,863.956 million (dashboard: 111,863,956,131 pesos), only in Transformación Industrial; the test checks that external + incentive + services equals 'Ventas totales' in the Total column. The dashboard reads it only for sales; it has no operating-result row for it. The 4T23D annex also prints 23.421 million for 2023, which the dashboard does not show. The 2025 annex has no such row._ | — | core | PASS |

### Tooltip tt_renta (duties and taxes, page 10)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I73 | Shared-profit duty accrued (DUC) | Accrued DUC | DUC | `shared_profit_duty` _Note: Printed from 4T19D to 4T25D; absent from the 2026 quarterly annexes._ | — | core | PASS |
| I74 | Hydrocarbon extraction duty accrued (DEXTH) | Accrued extraction duty | DEXTH | `hydrocarbon_extraction_duty` exists, but the annexes print it only from the 2025 annexes plus PDF `extraction_duty_note\|...` _Note: F12: the note of the audited statements prints the amount for 2018-2024. 2024 net of the decree credit is 45,279,797 thousand = 45,279.8 million = the annex. Wording changes: 2018-2020 say 'pagos netos' (paid, `paid_net`), 2021-2024 say 'causó' (accrued); 2023 and 2024 also print the credit and the amount left (`credit_applied`, `net_of_credit`). The 2021 PDF prints the 2020 figure again as 'causó', same amount. The library does not merge the kinds._ | — | core | PASS |
| I75 | Hydrocarbon exploration duty accrued (DEXPH) | Accrued exploration duty | DEXPH | `hydrocarbon_exploration_duty` exists, but the annexes print it only from the 2025 annexes plus PDF `exploration_duty_note\|...` _Note: F12: the audited note prints, for 2024, 2,437,425 thousand pesos (2,437.4 million); the annex line 'Derechos a la exploración' and the inventory control figure say 2,549.3 million. They differ by 111.9 million and no cause was found in the PDF (the activity tax of 5,660,511 does not explain it). Which figure the dashboard shows for 2019-2023 is not verified, so the link is SIN EVIDENCIA. The PDF series 2018-2024 is delivered as printed (2018-2020 'paid', 2021-2024 'accrued'). F19: the note was read again (quota per km2 and the amount caused, nothing more) and no page of the 2024 or 2025 PDF explains the 111.9 million: SIN EVIDENCIA confirmed, both figures kept with their source (docs/known_differences.md section 6)._ | Financial statements (PDF) | core | SIN EVIDENCIA |
| I76 | Petroleum welfare duty accrued (DPB) | Accrued DPB, exists from 2025 | DPB | `petroleum_welfare_duty` | — | core | PASS |
| I77 | Income tax accrued (ISR) | Accrued income tax | ISR | `income_tax` _Note: Verified against the published cell only; the label changed between annexes and equality of scope is not verified._ | — | core | PASS |
| I61 | Duties and taxes paid (DerechosImpuestosPagados), series 2019-2025 | = I61 | = I61 | `profit_duties_and_welfare_duty_paid` (2025 verified) and `shared_profit_duty_paid` (earlier annexes) | — | core | PASS |
| I78 | Petroleum revenue of the public sector (IngresosPetrolerosSP) | Yearly sum of 12 months, paid | IngresosPetrolerosSP | `pm.shcp_table(['XAB21'])`, concept `shcp\|XAB21` ('Ingresos Petroleros del Sector Público', monthly, thousands of pesos); the year is the sum of its twelve rows, made by the user _Note: F16: 2023, 2024 and 2025 added by the test equal the Cuenta Pública 2024 and 2025 table (1,078,964.2; 958,914.7; 1,221,937.8 million); 2019-2022 equal the old project's table only (labelled 'equal to the dashboard's file'; same file, same SHA256). `XAB21` is sector-wide, not Pemex's own revenue (docs/shcp_discovery.md). Moved from core to calc: the source prints months, the sum is not in the core._ | — | calc | PASS |
| I79 | Public-sector budgetary revenue and the duties-to-revenue % of the tooltip | IngresosSectorPublico and duties as a share of it | IngresosSectorPublico | Inputs: `pm.shcp_table(['XAB'])`, concept `shcp\|XAB` ('Ingresos del Sector Público'), and the duties of I61 _Note: F16: the twelve months of 2023, 2024 and 2025 added by the test equal the Cuenta Pública total (7,039,359.8; 7,492,928.9; 8,228,666.3 million); 2019-2022 equal the old project's table only. The sum and the division are the user's; which duties the dashboard divides was not read again._ | — | calc | PASS |

### Tooltip tt_deuda (debt by creditor, page 06)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I80 | Debt by instrument (bonds, notes, credits, project financing, other, accrued interest) | Closing debt by instrument and its share of principal | fact_deuda Instrumento | PDF: `debt_by_instrument\|<currency>\|<instrument>\|mxn` (every printed row of the debt note, 2018-2025) and `debt_totals\|principal`, `\|accrued_interest`, `\|principal_and_interest` _Note: F13: the rows add up to the printed 'Total del principal en moneda nacional' in 8 of 8 years (the test adds), and principal + accrued interest + contractor notes equal the printed total (1,531,298,090 in 2025; 1,794,470,357 in 2023; equal to the annex 'Deuda financiera total' in 7 of 8 years with the real annexes; 2018 differs by 0.312 million). The note groups the rows by currency; how the dashboard groups instruments across currencies (and its percentages) was not verified: grouping and shares are sums and divisions, left out of the library. Instrument labels that changed between PDFs are kept apart (2018: 'Financiamiento por venta y posterior arrendamiento' vs 'Financiamiento de proyecto')._ | Financial statements (PDF) | core | PASS |
| I81 | Debt by currency, amounts (USD, MXN, EUR, JPY, UDI) | Closing principal by currency and its share | fact_deuda Moneda | PDF: `debt_by_instrument\|<usd,eur,jpy,mxn,udi,other_currencies>\|<instrument>\|mxn` (pesos) and `\|foreign` (US dollars, euros, yen), and `debt_by_currency\|<usd,eur,mxn>\|total\|...` where the note prints the group total _Note: F13: amounts, not shares: 2025 dollars 70,209,303 thousand (1,261,429,484 thousand pesos), euros 2,461,090 (51,922,592), yen 79,982,394 (9,165,982), pesos 135,830,336, UDI 43,138,222; 2024 and 2023 also checked. The foreign cells are in thousands of that currency (inferred: 915,387,717 / 50,949,129 = 17.9667, the printed exchange rate; the page states only 'miles de pesos'). No product of a share and the principal is made._ | Financial statements (PDF) | core | PASS |
| I82 | Debt exposure by currency, in percent | Share of principal in each currency | debt_exposure | `debt_exposure|by_currency|<currency>` _Note: The USD share is verified by a control figure. Delivered in percent, one row per cell._ | — | core | PASS |
| I83 | Debt maturing within one year (V1) | Sum of the two published cells (pesos plus other currencies) of the first year | Maturity table cells | `debt_maturity|pesos|<bucket>` and `debt_maturity|other_currencies|<bucket>`; V1 needs their sum _Note: Control figure verified by a test that adds the two cells; the library does not add._ | — | calc | PASS |
| I84 | Debt maturities V2 to V6 | Buckets after the first year | Maturity table cells | V2-V4: `debt_maturity\|pesos\|<bucket>` and `debt_maturity\|other_currencies\|<bucket>` (annexes); V5 and V6: `debt_maturity_horizon\|<year>` and `debt_maturity_horizon\|<year>_onward` (financial statements, PDF pilot) _Note: F11: the pilot reads the debt maturity horizon of the audited statements, as printed, in thousands of pesos. V5 and V6 (the fifth and sixth printed columns) equal the figure printed in the PDF for 2019-2025 (and 2018); V2, V3 and V4 equal the annex buckets (pesos plus other currencies, a sum made by the test) within 0.002 million for 2022-2025 with the real annexes (offline for 2024 and 2025). The last annex bucket equals V5 + V6. The pilot source is not in `financials()`._ | — | calc | PASS |
| I85 | Interest paid in the year and accrued interest (debt tooltip) | Interest paid; accrued interest | fact_deuda Intereses | PDF: `cash_flow\|interest_paid`, `debt_movement\|interest_paid` and `debt_movement\|interest_accrued` (`pemex_statement_tables()`) _Note: F12: 2018-2025 as printed. The cash-flow line and the debt-note line are the same figure except in 2022 (-153,956,690 vs -154,017,189) and 2023 (-144,050,336 vs -144,121,371); both are printed and neither is corrected. Which one the dashboard uses is not verified._ | — | core | PASS |

### Tooltips tt_operacion and tt_petroleo (operating context, page 02)

| Id | Indicator | Definition | Base data | Delivered today (catalog concept) | Future source | Layer | Status |
|---|---|---|---|---|---|---|---|
| I86 | Total Pemex production (ProdPemexTotal) | Liquid hydrocarbon production, mbd | fact_operacion: INDI01 | Readable with the BDI pilot (`pm.pemex_bdi_table`, INDI01 row `total_hidrocarburos_liquidos_de_pemex_pep_ptri`); no independent published figure, so not PASS (control: equal to the dashboard's file, F15) _Note: The annexes have unmapped operating tables (docs/unmapped_annex_tables.md); whether they equal the BDI series is not verified._ | BDI | core | PENDING |
| I87 | Production of PEP with partners (ProdPEPConSocios) | mbd | fact_operacion: INDI01 | `pm.pemex_bdi_table("INDI01")`, row `total_hidrocarburos_liquidos_de_pep_con_socios` _Note: F15: 2024 and 2025 equal the annex 4T25D sheet 1 'Hidrocarburos líquidos (Mbd)' (1,759.045264 and 1,635.485713; the 2025 cells differ by 1.7e-7); the table equals the old project's file._ | BDI | core | PASS |
| I88 | Crude export volume, total, by type and by destination (Olmeca, Istmo, Maya, Zapoteco, America, Europe, Far East) | mbd | fact_operacion: INDI07 | BDI pilot: `pm.pemex_bdi_table("INDI07")`, concepts `bdi\|INDI07\|total`, `istmo`, `maya`, `olmeca`, `zapoteco`, `por_region\|america`, `europa`, `lejano_oriente` _Note: F14: total, Istmo, Maya, Olmeca and Zapoteco of 2024 and 2025 equal the annex 4T25D 'Crudo (Mbd)' (sheet 16); the table equals the old project's file byte for byte (docs/bdi_discovery.md)._ | BDI | core | PASS |
| I89 | Export value, total (ExpValTotal) | Millions of USD | fact_operacion: INDI08 | Readable with the BDI pilot (`pm.pemex_bdi_table`, INDI08 row `total`); no independent published figure, so not PASS (control: equal to the dashboard's file, F15) _Note: The annexes have unmapped operating tables (docs/unmapped_annex_tables.md); whether they equal the BDI series is not verified._ | BDI | core | PENDING |
| I90 | Export price, total and by crude type | USD per barrel | fact_operacion: INDI09 | `pm.pemex_bdi_table("INDI09")`, concepts `bdi\|INDI09\|total`, `istmo`, `maya`, `olmeca`, `zapoteco` _Note: F15: the total of 2024 and 2025 (70.565300, 61.111082) equals the annex 4T25D sheet 18 'Mezcla mexicana (USD/b)' to 1e-9; the annex labels it with the mix, not as export price. The four types have no published figure: control 'equal to the dashboard's file' only._ | BDI | core | PASS |
| I91 | Imports by product (total, fuel oil, diesel, LPG, gasoline, other) | mbd | fact_operacion: INDI12 | Readable with the BDI pilot (`pm.pemex_bdi_table`, INDI12 (LPG and fuel oil equal the annex; gasolines and diesel differ)); no independent published figure, so not PASS (control: equal to the dashboard's file, F15) _Note: The annexes have unmapped operating tables (docs/unmapped_annex_tables.md); whether they equal the BDI series is not verified._ | BDI | core | PENDING |
| I92 | Sales value by oil product (9 lines) | Millions of MXN | fact_operacion: INDI06 | Readable with the BDI pilot (`pm.pemex_bdi_table`, INDI06 (which 9 of 10 rows is SIN EVIDENCIA)); no independent published figure, so not PASS (control: equal to the dashboard's file, F15) _Note: The annexes have unmapped operating tables (docs/unmapped_annex_tables.md); whether they equal the BDI series is not verified._ | BDI | core | PENDING |
| I93 | Share of PEP crude exported | I88 total / I87 | ExpVolTotal, ProdPEPConSocios | Inputs: I88, I87 _Note: F15: both inputs (I88 total, I87) are checked; since F17 the formula is `crude_export_share`._ | BDI | calc | PASS |

### Portada (cover) and Notas y fuentes (notes and sources)

No data indicator: these pages carry text and navigation only; no model field is read. Nothing to cover.

## 4. Totals

The table has 107 rows on 14 page groups (10 pages and 4 tooltip groups; the cover and notes pages have none) and 93 distinct indicators. The totals count each indicator once. Before F9: 53 PASS (see git history, commit 447ac50); before F10: 72 PASS (commit 47a7953); before F11: 75 PASS (commit 8a109c3); before F12: 76 PASS (commit 7ab444d); before F13: 80 PASS (commit 44da5cb); before F14: 82 PASS (commit fa85a43); before F15: 83 PASS (commit a0f7e17); before F16: 86 PASS (commit 6281b45).

| State | Core | Calc | Total |
|---|---:|---:|---:|
| PASS | 47 | 41 | 88 |
| PENDING | 4 | 0 | 4 |
| SIN EVIDENCIA | 1 | 0 | 1 |
| **All** | 52 | 41 | 93 |

- **Available today:** 88 of 93 (was 86 before F16, 83 before F15, 82 before F14, 80 before F13, 76 before F12, 75 before F11, 72 before F10, 53 before F9): 47 core figures and 41 calculated indicators whose inputs are all available and checked (since F17 39 of the 41 have a formula in `pypemex.calculations`; see section 5).
- **Moved from PENDING to PASS in F9: 19** (7 core: I09, I11, I12, I53, I54, I64, I66; 12 calc: I35, I39, I40, I41, I42, I43, I44, I45, I55, I56, I57, I58).
- **Moved to PASS in F10: 3** (core: I49, I71, I72). I84 stayed PENDING and changed layer (core to calc): V2-V4 were delivered, V5 and V6 were not.
- **Moved to PASS in F11: 1** (calc: I84). V5 and V6 come from the PDF pilot and V2-V4 are verified against the annexes.
- **Moved to PASS in F12: 4** (core: I61, I69, I74, I85). I75 moved from PENDING to SIN EVIDENCIA: the PDF note and the control figure disagree.
- **Moved to PASS in F13: 2** (core: I80, I81).
- **Moved to PASS in F14: 1** (core: I88). The other six BDI series (I86, I87, I89-I92) are readable by the pilot but have no published control figure; I93 is a calculation.
- **Moved to PASS in F15: 3** (core: I87, I90; calc: I93). I87 equals the annex 'Hidrocarburos líquidos (Mbd)' in 2024 and 2025; I90 total equals the annex 'Mezcla mexicana (USD/b)' (the four crude types have no published figure); I93 has both inputs (I88, I87) checked. I86, I89, I91 and I92 stay PENDING: the old project's file is the only control (I86 is PEP + PTRI, and the annex prints PEP only; I89 and I92 have no annex row; I91 gasolines and diesel differ from the annex).
- **Moved to PASS in F16: 2** (calc: I78, I79). The SHCP file gives the monthly series `XAB21` and `XAB`; their yearly sums for 2023, 2024 and 2025 equal the Cuenta Pública tables (millions of pesos, one decimal), and 2019-2022 equal the old project's table. I78 moved from core to calc because the source prints months and the yearly figure is a sum (the same rule as I83). Totals by layer: core 53 to 52, calc 40 to 41.
- **Missing:** 4 PENDING and 1 SIN EVIDENCIA.

### Missing indicators by source

Each PENDING indicator has exactly one gap source, so `blocked only by it` and `depends on it` agree.

| Rank | Source | Indicators unlocked | Which |
|---:|---|---:|---|
| 1 | BDI | 4 | I86, I89, I91, I92 |

Check: 4 PENDING = 4 (BDI); with 1 SIN EVIDENCIA (I75) and 88 PASS the total is 93. No PENDING indicator waits on the financial-statement PDF any more. No indicator is waiting on a row of the annexes any more.

What is left in the annexes: nothing as a row to map. I49, I71 and I72 closed in F10; I84 closed in F11: V5 and V6, which the annex merges into one bucket, come from the financial-statement PDF.

## 5. Items that need a sum or calculation (calculations layer)

41 indicators: I18, I19, I20, I21, I22, I23, I24, I25, I26, I27, I28, I29, I30, I31, I32, I33, I34, I35, I36, I37, I38, I39, I40, I41, I42, I43, I44, I45, I47, I51, I55, I56, I57, I58, I59, I60, I78, I79, I83, I84, I93.

Related cases that stay out of the core: V1 maturity is the sum of two published cells (I83), and so is each of V2-V4 (I84); a USD debt amount is no longer a share times the principal: since F13 the PDF prints it (I81); the net debt reduction is a difference (I55); the cumulative loss is a sum (I29). None is written into a core table.

### Status of the formulas (F17)

`pypemex.calculations` (README in the package). 71 formulas, each with definition, reference, unit, assumptions, limitations, control figure, a version and a pinned source hash. Results are `derived=True`, `calc_` concepts, with the formula, its version, the inputs and the pypemex version in columns. 39 of the 41 rows have a formula; 2 are SIN EVIDENCIA.

| Group | Indicators | Formula status |
|---|---|---|
| Definition in inventory section 7 or 8 and a published control figure reproduced by a test | I21 (-46.7 %), I23 (0.36 and 0.49), I25 (5.39x), I29 (-1.84 billones, 5 of 7; network test), I51 (1.39 billones), I55 (+66.1 and -132.6; network test), I60 (+215.6 mmdp), I83 (345.2 mmdp), I93 (64.9 % and 35.5 %) | implemented, control figure PASS |
| Same, published figure checked as arithmetic on the published cells (no inventory figure) | I24, I26, I27, I28, I58, I59 | implemented; the definition is in section 7, the test divides the published cells |
| Control figure from another publication | I78 and I79 (revenue sums equal the Cuenta Publica 2023-2025); I84 V2-V4 (published annex cells, summed); I38 (equity 2019-2025 equals the inventory series; network test) | implemented, control figure PASS |
| Definition only in this analysis (dashboard reading), not in inventory section 7 or 8: SIN EVIDENCIA in the inventory | I18, I19, I20, I22, I30, I32, I33, I34, I35, I36, I39, I40, I41, I42, I43, I47, I56, I57, I79 (percent of duties) | implemented as read here; the tests reproduce identities and arithmetic on the published cells (for example the waterfall residuals close the published net result and EBITDA), not a figure the inventory states |
| No new formula, a table of formulas by year | I37 (`KPI_TABLE_I37`), I45 (`KPI_TABLE_I45`; revenue, EBITDA and debt are core figures) | composition |
| Not implemented, SIN EVIDENCIA | I31 (four text bullets: dashboard presentation, no definition in the sources), I44 (best and worst year: which one is best for debt or coverage is not defined; I38 delivers max and min) | none |

F19: the formulas of I30 and I47 are at version 2 (the other 59 stay at 1). A percent change over a base that is zero, within 0.01 million of zero or on the other side of zero is NaN with the note "not meaningful" (docs/known_differences.md section 6); the result has a new column `note`.

Parts left out of a row that has a formula: the up / down / n-a labels of I30 (no threshold in the sources), the January-September 2026 figure of I56, and which duties the dashboard divides in I79 (not verified). The year-to-date variation (I47) is the cumulative figure as published; 2026 is never annualised. Totals of section 4 are unchanged: they count indicators whose inputs are available.

## 6. Findings that change the plan

1. **Done in F9: the three annex mappings.** `depreciation_and_amortisation`, `investing_cash_flow` and `financing_cash_flow` come from the cash-flow statement. 2019-2024 equal the 20-F (SEC companyfacts) within 0.05 million (network test); 2025 is the audited annex. That unblocked 11 indicators (I09, I11, I12, I35, I39, I40, I41, I42, I43, I44, I45).
2. **Done in F9: four concepts verified.** `loan_principal_payments` and `loans_obtained` equal the 20-F 2019-2024 and the annex 2025; the inventory's mean net reduction (+66.1 with GF, -132.6 without) is reproduced. `wells_and_assets_impairment` and `other_expenses` equal the published cells and close the gross-profit and operating-result identities of 2025. That moved I53 to I58, I64 and I66.
3. **Done in F10: segment sales (I71) is the row 'Clientes externos'.** The dashboard's 2025 Exploración y Producción value (222,212,028,757 pesos) equals that annex cell, not 'Ventas totales' (334,876.9). Now mapped as `segment_external_sales`; `segment_sales` keeps 'Ventas totales'. The earlier question to the owner is closed.
4. **The PDFs were needed for** DEXTH and DEXPH before 2024, the paid-duties series, the FX result of debt, debt by instrument, debt amounts by currency, and interest paid. Since F13 all of them are read (items 11 and 12).
5. **BDI feeds only tooltip rows.** Seven BDI series groups and one share are read by the dashboard. The model also loads production by type, processing and sales volumes, but no measure reads them, so they are outside the replica.
6. **SHCP feeds two tooltip rows (closed in F16).** Three more SHCP concepts are loaded in the model and no measure reads them; the pilot reads them too (`XAB2120`, `XNA0101`, `XAC`) and `XKC0104` (own income of Pemex), all checked.
7. **Not compared here**: the annex debt series 2019-2024 against the dashboard's XBRL-based series.
8. **Done in F11: the PDF pilot (I84).** `pemex_debt_maturity_horizon()` reads the debt maturity horizon of the audited statements (2019-2025, plus 2018) by the content of its row label; V5 and V6 equal the printed figure in every year; the PDFs before 2018 have another layout and are not read (docs/statements_pdf_pilot.md).
9. **Done in F10: the three other annex gaps.** I72 (the 2022 fuel incentive) is a row of the segment table, now `segment_fuel_incentive`. I49 reads five concepts, all delivered (the earlier '20 concepts' was the whole quarterly file). I84: the annex prints five maturity buckets where the audited PDF prints six, so V5 and V6 stay with the PDF; V2-V4 are annex buckets summed over two currency blocks.
10. **D&A has three annex figures.** The cash-flow row (153,518.7 for 2025) is the one equal to the 20-F; the costs table prints 153,503.2 and the EBITDA reconciliation prints depreciation 67,069.7 plus amortisation 94,960.0. Only the first is mapped.
11. **Done in F12: simple PDF tables (I61, I69, I74, I85) and one disagreement (I75).** Each PDF is read once (about 35-50 s) and its text is cached by SHA256; every table then reads from the cache in milliseconds. 160 figures of 2018-2025 were also found on the same page by a second reader (`pdftotext`); the 80 (concept, year) pairs that two PDFs both print agree. Findings: 2018-2020 DEXTH and DEXPH use 'paid' wording, not 'accrued'; the 2025 duties-paid row has another label; the cash-flow and debt-note interest paid differ in 2022 and 2023; 2020 duties paid differ from both annexes; DEXPH 2024 is 2,437.4 in the PDF note and 2,549.3 in the annex and the inventory. Debt by instrument (I80) and by currency (I81) stayed PENDING until F13.
12. **Done in F13: debt by instrument and by currency (I80, I81).** One table in the debt note of each PDF (closing year and the year before, one page each); `extract_debt_by_instrument` reads every printed row (about 30 per year) as two cells, pesos and the currency of the group, plus the printed totals, from the cached text. 484 cells of 2018-2025 were also found on the same page by `pdftotext`. The 2023 table of the 2023 PDF is garbled (SIN EVIDENCIA; the 2024 PDF prints it again); the 2017 table of the 2018 PDF is not read. Findings: the 2018 total debt is 2,082,286,116 thousand in the PDF and 2,082,286.428 million in the 4T19D annex; the 2019 PDF prints the euro direct credit as 546,544 thousand euros and the 2020 PDF prints 546,554 for the same year; the 2019 euro total (14,444,111) equals the 2020 rows, not the 2019 ones (off by 10). Both figures are kept with their document.

13. **Done in F14: BDI discovery and pilot (I88).** The BDI is public; a table is exported in three requests (open, POST of the period options, export CSV). The eight tables are INDI01, 04, 05, 06, 07, 08, 09 and 12 and equal the old project's files byte for byte. I88 is PASS against the annex; I91 matches the annex for LPG and fuel oil and differs for gasolines and diesel; the current year of the BDI holds only the published months.

14. **Done in F15: the eight BDI tables with tests, the partial year marked, the catalog.** Each of INDI01, 04, 05, 06, 07, 08, 09 and 12 has a test against the old project's file; 16 rows have a published annex figure for 2024 and 2025 (INDI01, 04, 05, 07, 09, 12); INDI06 and INDI08 have none (control: equal to the dashboard's file). The rows of the current year carry a note in `page_or_table` and `frame.attrs["partial_periods"]`. `pm.pemex_bdi_catalog()` lists the 86 entries of the BDI menu without downloading any table (docs/bdi_catalog.md).

15. **Done in F16: SHCP discovery, licence and pilot (I78, I79).** One CSV of 140.5 MB (monthly, 2011 to October 2026, same bytes as the old project's `Cuenta_Publica_2011_Actual.csv`); `XAB`, `XAB21`, `XAB2120`, `XNA0101` and `XAC` exist and are sector-wide, not Pemex (Pemex's own sector uses `XKC...` keys). The Libre Uso MX terms were read at the original (`historico.datos.gob.mx/libreusomx`; the `www` address gives 404). Detecting a new release is one HEAD (`pm.shcp_update_status()`). See docs/shcp_discovery.md.

16. **Done in F17: the calculations layer.** 71 formulas; the core does not import them (architecture test). The seven-year control figures need the real annexes (network test: cumulative loss -1.84 billones, 5 of 7 years with a loss, equity 2019-2025, mean net reduction +66.1 and -132.6). Money from the SEC (whole pesos) is converted to millions; when annex and SEC print the same period the annex wins. A user can replace any formula with their own function; the result is marked `formula_origin="user"`.

17. **Done in F19: the three gaps the pilot page showed.** (a) `pypemex.series(frame, concept, currency=, period_type=, source=, from_year=, to_year=, on_conflict=)` is in the core: one row per period with value, unit, currency, source, document and version; it never sums, interpolates or converts, and two rows for one period raise an error that lists both sources (or come back together with `on_conflict="all"`). (b) The percent change (I30, I47) is NaN with the note "not meaningful" over a zero, near-zero (< 0.01 million) or sign-crossing base: 12 formulas moved to version 2 and the result has a `note` column. On the page data this turns six values into `null` (I30b 2020, 2021, 2024, 2025; I30c 2022, 2024), among them net result 2023 -> 2024 (-9,675.8 %). (c) DEXPH 2024 (2,437.4 against 2,549.3): the PDF note was re-read and does not explain the difference; SIN EVIDENCIA, both figures kept.

18. **Done in F20: every table of the BDI menu is read into a raw layer.** `pm.pemex_bdi_raw_cells()` returns one row per printed figure (table code, row label, column label, period, value, unit as printed, source, version, partial-year mark; nothing mapped to a concept) and `pm.pemex_bdi_coverage()` gives every menu entry a state with its reason (docs/bdi_coverage.md). Result: of the 91 rows of the catalog (86 menu entries plus the 5 codes the library reads), 63 READ, 28 PARTIAL, 0 NOT READ; the third branch `DOCINST`, which turned out to hold 58 more table pages (46 new codes), brings it to 136 distinct codes (91 READ, 45 PARTIAL, 0 NOT READ) and 86,495 figures. **No indicator changes state**: I86, I89, I91 and I92 stay PENDING because they still lack a published figure to compare with; a second BDI table with the same series (for example the Anuario `ANE35AZ` for I89) is the same source, not a control. The eight mapped tables keep their control figures (the raw layer equals the mapped reader cell by cell, test). The `DOCINST` tables `INDI02`, `INDI03`, `INDI10` and `INDI11` and the other Anuario tables are read but not mapped to any indicator.

19. **Done in F21: every table of the eight audited PDFs is read into a raw layer.** `pm.pemex_statements_raw_cells()` returns one row per cell (document, year, page, table, row, column, header, text as printed, value, unit as printed; nothing mapped) and `pm.pemex_statements_raw_coverage()` says what is found and what is not (docs/statements_coverage.md). Result: 1,347 pages, 758 with tables, 1,419 tables and 77,607 cells; 12.3% of the printed figures (5,508 of 44,789) are in sentences of the notes, not in a table, and are counted but not read; 305 cells hold a figure that the PDF font breaks (kept as printed, no value). A second reader (`pdftotext`) found all 5,666 figures of the raw tables on 160 sampled pages; the 620 values that the mapped readers (I61, I80, I81, I84, I85) take from tables are cells of the raw layer on the same page (test with the real PDFs); the 80 taken from sentences (I69, I74, I75) are in the lines the layer reports as left out. **No indicator changes state.** The long functions (the PDF layer and `pemex_bdi_raw_cells`) print their progress and can be silenced with `progress=False`.

20. **Done in F23: coverage by cells and the year shift of the annexes.** Table coverage (472 of 478 annex tables mapped) said a table has a row mapped, not how much of it; `pm.coverage()` counts cells: 5,689 of 56,399 annex figures (10.09 %), 2,721 of 86,495 BDI figures (3.15 %, the eight mapped tables are 100 % and the other 128 are 0 %), 616 of 37,869 PDF figures (1.63 %), 1,146 of 7,116 SEC facts (16.10 %) and 1,140 of 465,598 SHCP rows (0.24 %). The percentages are low because the library maps concepts, not tables. The production-by-block table printed years off by one in more annexes than the three known: the rule "the figure equals what the other annexes print for the adjacent year" marks 4 delivered rows (1T25: 2; 4T20_D: 1; 4T23_D: 1) with a note, and the quarter rule leaves 1T26 and 3T26 unmapped (24 values that would have been delivered). No value was corrected; with the default `version_policy="latest"` two marked rows are delivered, with the note. No indicator changes state.

## 7. Limits of this analysis

- The dashboard was read from its source files, not rendered. Which visual triggers a tooltip was taken from the page names and the measures; the dictionary itself leaves one trigger (the contributions tooltip) as SIN EVIDENCIA.
- Since F15 BDI figures of INDI01, INDI04, INDI05, INDI07, INDI09 and INDI12 were compared with the annex (the 2025 and 2024 annual columns); since F16 the SHCP figures of I78 and I79 (2023-2025) were compared with the Cuenta Pública. Gap sources come from the inventory and the pypemex docs.
- PASS means the concept is in the catalog and a test checks a value of it against a published figure. For the series 2019-2024 of I09, I11, I12, I53 and I54 the check is year by year against the 20-F; for the other concepts the series is not compared year by year.
- The dashboard was re-read in F10 only for I49, I71, I72 and I84 (report definition, cleaned tables, segment-tooltip script and source PDFs; nothing was changed there). The script that wrote the segment rows into the cleaned table is still not in the dashboard project: the row was identified by comparing values. The other definitions come from the first reading.
- F13: the PDF figures of I80 and I81 are as printed (thousands of pesos, and thousands of dollars, euros or yen); that the dashboard's instrument grouping and percentages are reproducible from them was not checked (the dashboard was not read again).
- F12: the PDF figures of I61, I69, I74, I75 and I85 are as printed (thousands of pesos) and were not compared with the dashboard's own tables (the dashboard was not read again); PASS means a published PDF figure is delivered and checked, as in the other rows. That I74 and I75 are 'accrued' in the dashboard for 2019-2020 was not verified: the PDFs of those years say 'paid'.
- F23: the cell coverage counts a cell homologated when a mapper's row points at it; it is not a measure of correctness (that is the control figures). The year-shift rule needs other annexes in the same call and tests only the two quarters-layout concepts; a column shifted in every annex that prints it would not be marked, and the 2019 figure of 4T23_D (1,676.00) may be shifted without being detected.
- F21: the raw layer of the PDFs is found by the alignment of the words (the statements have no ruling lines), so the `header` and the `column` of a cell are the detector's, not the PDF's; the figures of the notes' sentences are outside it (12.3%), a table that runs over two pages is two tables, and the second reading compares amounts, not their place. Nothing in the raw layer is checked against the annexes beyond the mapped tables.
- F20: the raw layer of the BDI is as printed: the hierarchy of a row (`section`) comes from the printed indentation, which the BDI does not keep consistent, and 45 of the 136 tables are PARTIAL (mixed units, a label that repeats under the same headings, no unit line, or only the Total row); the reason of each is in docs/bdi_coverage.md. Nothing in the raw layer is checked against the annex except the eight mapped tables.
- F11: the figures of I84 now come from PDFs downloaded from pemex.com by the pilot adapter (not from the dashboard project). The PDF figures are as printed (thousands of pesos); the other PDF-only indicators (I61, I69, I74, I75, I80, I81, I85) were not touched. That the dashboard's own V5 and V6 equal these figures was not compared: it was read, not rerun.
