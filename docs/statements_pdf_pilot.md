# Pilot: audited financial statements (PDF), debt by term

One table, end to end: the debt maturity horizon of the audited consolidated financial statements. Goal: V5 and V6 of the dashboard (I84), and a check of V2-V4 against the annexes. Nothing is published.

## What you type

```python
import pypemex as pm
df = pm.pemex_debt_maturity_horizon(years=[2023, 2024, 2025])   # unified long format, one row per printed cell
```

It is not part of `pm.financials()`. In `pm.sources()` the source `pemex_statements` has status `pilot`.

## Method

1. **Links are read, not built** (`sources/pemex_statements.py`). The results page of pemex.com has, in each year's tab (`tab-YYYY-a`), a link with the text "Estados Financieros Consolidados Dictaminados". The file names follow no pattern (`E.F. Consolidados 2025.pdf`, `efd_2024.pdf`, `PetroleosMexicanos_efc2023.pdf`, `2021_Pemex_EFCD.pdf`, `Dictamen Consolidado dic 2019.pdf`), so the year is the tab the link sits in. Links with other text (the results report, the annex PDFs) are ignored.
2. **Download.** Same rules as the annexes: no identity, `User-Agent: pypemex/<version>`, at most 1 request per second, a `HEAD` before every `GET` (type must be `application/pdf`, size at most 80 MB), the body checked against the declared size and the `%PDF-` signature, a cache, and a line in `manifest.jsonl` with url, date, SHA256 and version (`statements-<year>-<Last-Modified>`). In this pilot the cache is `.cache\` inside the repo (git-ignored).
3. **Extraction by content** (`extract/pemex_statements.py`, `pdfplumber`). Every page is read as text and the one that holds the row label "Vencimientos del total principal e intereses de la deuda (en moneda nacional)" is the table. The page number is never used (it was 82 to 104 in 2018-2025). Exactly one page must hold the label.
4. **Parsing, with checks.** The header is the run of tokens before the label: six years and "Total", the last year followed by "en adelante" (the layout splits it over two lines in some years). The amounts are the seven numbers after the label. The result is accepted only if: the six years are consecutive, the last one is the "en adelante" column, there are exactly seven amounts, the six buckets add to the printed total (to the thousand), and the page says "Cifras expresadas en miles de pesos". Otherwise `StatementFormatError`: that year is SIN EVIDENCIA, `pemex_debt_maturity_horizon()` skips it with a `UserWarning`, and nothing is guessed.
5. **Long format** (`normalize/pemex_statements.py`). One row per cell, as printed: `concept` `debt_maturity_horizon|2026` ... `debt_maturity_horizon|2031_onward`, `debt_maturity_horizon|total`; `original_label` is the row label plus the column header ("... | 2031 en adelante"); `unit` `thousands`, `currency` `MXN`; `period_type` `instant` at 31 December; `document` the file name as published; `page_or_table` `page N: horizonte de vencimientos de la deuda | <column>`. The library adds nothing and converts nothing.

V1 to V6 of the dashboard are the six printed columns in order. V5 is the fifth, V6 the sixth ("year + 6 en adelante").

## Which PDFs were read

| Fiscal year | File | Page | Result |
|---|---|---:|---|
| 2025 | E.F. Consolidados 2025.pdf | 82 | read |
| 2024 | efd_2024.pdf | 84 | read |
| 2023 | PetroleosMexicanos_efc2023.pdf | 83 | read |
| 2022 | PetroleosMexicanos_efc 2022.pdf | 85 | read |
| 2021 | 2021_Pemex_EFCD.pdf | 92 | read |
| 2020 | 2020_Pemex_EFCD.pdf | 96 | read |
| 2019 | Dictamen Consolidado dic 2019.pdf | 90 | read |
| 2018 | dictamen 2018.pdf | 104 | read (outside the pilot range; checked in the network test only) |

Eight of eight (2018-2025). The table has the same shape in the eight years (five years and one "en adelante" column, plus the total); the page, the file name and the line breaks of the header and of the row label change.

## What was checked

- **The printed figures.** The 56 amounts (8 years x 7 columns) read by `pdfplumber` were looked up as text in a second reading of the same PDFs with `pdftotext`: all 56 appear. The tests hold V1-V6 and the total of each year as constants typed from that second reading, not from the library.
- **V5 and V6 against the printed figure: 8 of 8 years (2018-2025); 7 of 7 in the offline tests (2019-2025).** Example 2025: V5 141,672,702 and V6 701,523,158 thousand pesos; 2024: 76,325,207 and 890,700,026; 2023: 85,575,793 and 809,824,298.
- **V2 to V4 against the annexes, within 0.002 million.** Offline, 2024 and 2025 (fixtures of the annexes). With the network, 2022, 2023, 2024 and 2025 (real annexes). The annex bucket is the sum of two published cells (pesos and other currencies), made by the test. The last annex bucket equals V5 + V6 (within 0.003 million), which is why the annex cannot give V5 alone.
- **Fixtures.** `tests/fixtures/statements_debt_horizon.json` holds, per year, the few lines of the located page as `pdfplumber` returned them (3.5 KB in all). `tests/pdf_builder.py` turns lines into a tiny PDF so the page search runs on a real PDF without a real PDF in the repo.

## What failed or was left out

- **Years before 2018 changed format and are not supported.** The first network run asked for every listed year (2003-2025; 23 PDFs, 53 MB in `.cache\`). None of the fifteen files of 2003-2017 was read; each was skipped with a warning and no value: 2003-2010 hold no page with the row label; 2011 and 2013-2016 print the label but not the unit text on that page; 2012 has headers the parser does not recognise; 2017 prints the header with "en" before the years. They were not forced: SIN EVIDENCIA. The pilot test now asks for 2018-2025.
- **Speed.** `pdfplumber` takes about 40 seconds per PDF (it reads every page to be sure the row is on one page only). The real-PDF test takes several minutes when the PDFs are cached.
- **What the row is.** "Principal and interest of the debt, in national currency", at the closing date. In 2019, 2024 and 2025 its total equals the closing balance of the debt movement note printed above it; the library does not assert that identity.
- **Only this table.** Other PDF tables (duties accrued, paid duties, the FX result of debt, debt by instrument, interest paid) are not read. See the Carlos report for the cost of extending the method.
