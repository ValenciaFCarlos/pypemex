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
- **Speed (F11).** `pdfplumber` took about 40 seconds per PDF per table. Since F12 the text of each PDF is read once and cached; see below.
- **What the row is.** "Principal and interest of the debt, in national currency", at the closing date. In 2019, 2024 and 2025 its total equals the closing balance of the debt movement note printed above it; the library does not assert that identity.
- **Only this table (F11).** F12 adds five more tables and a one-pass text cache; see below.

---

# F12: one pass per PDF and five more tables

Nothing is published. Same rules as above (years 2018-2025, content search, as printed, thousands of pesos, original labels, the library adds nothing).

## What you type

```python
df = pm.pemex_statement_tables(years=[2023, 2024, 2025])                  # every table below
df = pm.pemex_statement_tables(years=[2024], tables=["cash_flow", "extraction_duty"])
```

`tables` is any of `cash_flow`, `debt_interest`, `exchange_result`, `extraction_duty`, `exploration_duty`. Years before 2018 give a `UserWarning` ("SIN EVIDENCIA") and no rows; their PDFs are not even downloaded. A table that does not follow the recognised format in one PDF is skipped with a `UserWarning` naming the year and the table.

## One pass

`extract/pdf_text.py` reads the text of every page of a PDF once and saves it as `<cache>/pemex_statements/pemex_statements_text/<file>.json`, with the SHA256 of the PDF. Every table (the horizon of the pilot too) reads the pages from there. A PDF with another SHA256, or a damaged file, is read again. Measured on the 2024 PDF (170 pages):

| | Before | After |
|---|---:|---:|
| One table | 34.6 s (a full `pdfplumber` read per table) | 0.003-0.03 s from the cached text |
| Six tables (horizon + five) | about 208 s (6 x 34.6) | 36.3 s the first time (read + five tables), 0.13 s afterwards |
| Pilot horizon test, 8 PDFs | several minutes | seconds (the text of the 8 PDFs is cached) |

The first read of the eight PDFs took 36-51 s each.

## What is read (concept `<table>|<kind>`, thousands of pesos, as printed)

| Table | Concepts | Where | Years per PDF |
|---|---|---|---|
| Cash flow statement | `cash_flow\|duties_and_taxes_paid` (2018-2024), `cash_flow\|profit_duties_and_welfare_duty_paid` (2025), `cash_flow\|interest_paid` | the page that has the heading "Estados consolidados del flujo de efectivo" and the row | 3 |
| Debt movement note | `debt_movement\|interest_accrued`, `debt_movement\|interest_paid` | the page with "Movimientos de la deuda:" | 2 |
| Exchange result | `exchange_result\|net`, `exchange_result\|debt` | the sentence "PEMEX registró ... en cambios ... la variación cambiaria de la deuda por ..." | 3 |
| DEXTH | `extraction_duty_note\|accrued`, `\|paid_net`, `\|credit_applied`, `\|net_of_credit` | the sentences under "Derecho de Extracción de Hidrocarburos (DEXTH)" | 1-2 |
| DEXPH | `exploration_duty_note\|accrued`, `\|paid` | the sentences under "Derecho de Exploración de Hidrocarburos (DEXPH)" | 1-2 |

Each is read only if exactly one page holds it, the years are printed and as many as the amounts, every amount has the printed shape (a figure the layout breaks, like "109,402, 970", is not repaired: SIN EVIDENCIA) and the unit line is on the page. Negative amounts are the parenthesised ones. One row per printed figure and year, `period_type` `annual`, `document` the PDF, `page_or_table` "page N: ...". A year printed in two PDFs (a comparative column) is one row in each; 80 (concept, year) pairs are printed twice and all agree.

The DEXTH and DEXPH figures are sentences of a note ("causó este derecho por un total de $61,062,729"), not a table; the library reads the sentence only when its wording is the recognised one.

## What was checked

- Each of the 160 figures read from the eight PDFs (2018-2025) was found on the same page by a second reader, `pdftotext`. The test constants were typed from that second reading.
- DEXTH 2024: 45,279,797 thousand (the amount left after the decree credit; 61,062,729 caused, 15,782,932 credited) = 45,279.8 million = the annex line, within 0.001 million.
- Duties paid equal the annex lines (millions) in 2019 and 2021-2025; the net exchange result equals the annex line in 2018-2025. These two are compared in the network test (real annexes); 2023-2025 and 2024-2025 also offline with the annex fixtures.
- Fixtures: `tests/fixtures/statements_simple_tables.json` holds, for each year, the located pages trimmed to the relevant lines with their real page numbers (54 KB in all). `tests/pdf_builder.py` rebuilds a small PDF from them so the read-once path runs on a real PDF.

## What does not agree or changed (reported, nothing forced)

1. **DEXPH 2024: PDF 2,437,425 thousand (2,437.4 million) vs annex and inventory 2,549.3 million.** 111.9 million apart. The PDF prints "$2,437,425" in the 2024 and 2025 PDFs. The activity tax of the same note (5,660,511) does not explain it. The control figure 2,549.3 is the annex line; the PDF does not print it. I75 stays without evidence. **F19 re-read the note** (2024 PDF page 123, 2025 PDF page 120) and every other page that names the duty: the text defines the quota per km2 and the amount caused, and nothing else, so it does not explain the difference; see docs/known_differences.md section 6.
2. **DEXTH and DEXPH before 2021 are "paid", not "accrued".** 2018-2020 say "realizó pagos netos de este derecho" (DEXTH) and "realizó pagos de este derecho" (DEXPH); 2021 onward say "causó". Concepts `paid_net` and `paid` versus `accrued`; not merged. The 2021 PDF prints the 2020 amounts again with "causó", same numbers (37,673,573 and 1,068,598).
3. **From 2023 the DEXTH sentence has three amounts**: caused, decree credit and what is left. 2023: 65,399,868, 17,840,810 and 47,559,058; 2024: 61,062,729, 15,782,932 and 45,279,797. The 2025 PDF prints no 2025 amount (the duties became the Derecho Petrolero del Bienestar) and repeats the 2024 sentences.
4. **The duties-paid row changed label in 2025** ("Derechos a la utilidad y Derecho Petrolero del bienestar pagados"; before, "Derechos e impuestos a la utilidad pagados", and in 2018-2019 "Impuestos pagados" and "Impuestos y derechos a la utilidad pagados"). The 2025 row is another concept; its 2023 and 2024 columns are the same numbers as before.
5. **Duties paid 2020 differ from both annexes**: PDF -172,369,522; 4T20 annex -153,912,687; 4T21 annex -171,210,252. Other years agree.
6. **Interest paid has two printed figures in 2022 and 2023**: cash flow -153,956,690 and -144,050,336; debt note -154,017,189 and -144,121,371. The other years are equal.
7. **The sign of the debt exchange variation is opposite** in the note sentence (178,825,721 gain in 2025) and in the debt movement table ("Variación cambiaria (178,825,721)" reduces the debt). `exchange_result|debt` is the sentence.
8. **Years before 2018** are not read (see above).

## What is left in the PDF

Nothing of I80 and I81: see F13 below.

---

# F13: debt by instrument and by currency (I80, I81)

Nothing is published. Same rules (years 2018-2025, content search, as printed, original labels, nothing added up in the library).

## What you type

```python
df = pm.pemex_statement_tables(years=[2025], tables=["debt_by_instrument"])   # 2025 and 2024, one row per printed cell
```

`debt_by_instrument` is now one of the tables; the default (all tables) includes it.

## The table

In the debt note each PDF prints one table per year, on its own page: the closing year and the one before. For each currency group (dólares, euros, yenes, pesos, UDI, otras monedas) the instruments with the rate, the maturity, the amount in pesos ("Moneda nacional") and, for dollars, euros and yen, the amount in that currency ("Moneda extranjera"), then the totals. The page is found by its heading line "En dólares estadounidenses" and the year printed above it, never by page number. Pages by PDF: 2018 p.102; 2019 p.88-89; 2020 p.94-95; 2021 p.90-91; 2022 p.83-84; 2023 p.81-82; 2024 p.82-83; 2025 p.80-81.

| Concept (`<table>\|<group>\|<instrument>\|<column>`) | What |
|---|---|
| `debt_by_instrument\|usd\|bonds\|mxn` | the row, amount in thousands of pesos |
| `debt_by_instrument\|usd\|bonds\|foreign` | the same row in thousands of US dollars (`currency` USD; EUR and JPY for those groups) |
| `debt_by_currency\|usd\|total\|mxn` and `\|foreign` | "Total en dólares estadounidenses"; euros (2018-2022) and pesos have a total only when the note prints one |
| `debt_totals\|principal` | "Total del principal en moneda nacional" |
| `debt_totals\|accrued_interest` | "Intereses devengados" |
| `debt_totals\|contractor_notes` | "Documentos por pagar a contratistas" (2018-2021; 2022 prints a dash, no cell) |
| `debt_totals\|principal_and_interest` | "Total principal e intereses de la deuda" (1,531,298,090 in 2025) |

Groups: `usd`, `eur`, `jpy`, `mxn`, `udi`, `other_currencies` ("Otras monedas", not printed in 2025). `period_type` is `instant` (31 December); `original_label` is the printed instrument label. One slug per printed label: a label that changed is not merged with the old one (the 2018 PDF says "Financiamiento por venta y posterior arrendamiento", the 2019 PDF says "Financiamiento de proyecto" for the same 30,903,650). The rate and maturity text of each row and the short-term / long-term split below the totals are not read.

## When it reads and when it does not

Per year page, every line must be a group heading, a row (a known instrument label, the maturity phrase and amounts of the printed shape: two for dollars, euros and yen, one for the rest), a "Total en ..." row under its own group, rate text without amounts, or the totals block, whose labels must be exactly the expected ones with one amount each. The unit line must be on the page. Otherwise that year of that PDF is skipped with a `UserWarning` (SIN EVIDENCIA) and the other year is kept. In the 2023 PDF the 2023 table has its monetization row label and a subtotal rotated in the layout, so it is SIN EVIDENCIA there; the 2024 PDF prints 2023 again, readable. Years before 2018 (2017 in the 2018 PDF) are not read.

## What was checked

- **Published totals, 8 of 8 years.** The test adds the rows (the library does not): the rows in pesos equal the printed "Total del principal en moneda nacional"; principal + interest (+ contractor notes) equal the printed total debt, which equals the annex "Deuda financiera total" (millions) with the real annexes in 2019-2025 (network test; 2018 differs, see below) and with the annex fixture in 2024 and 2025: 1,531.3 (2025), 1,978.8 (2024), 1,794.5 (2023), 2,091.5, 2,249.7, 2,258.7, 1,983.2 and 2,082.3 (2022 to 2018).
- **By currency in 2023, 2024 and 2025** against the printed rows, and the printed subtotals of dollars, euros and pesos against their rows, in pesos and in the currency.
- **Second reader.** All 484 cells read from the eight PDFs were found on the same page by `pdftotext`; the test constants were typed from that reading.
- **A year in two PDFs** (2018-2022, 2024) gives the same figures in each PDF, with the one exception below.
- Fixture: `tests/fixtures/statements_debt_tables.json` holds the 16 table pages of the eight PDFs (39 KB). `tests/pdf_builder.py` now encodes cp1252 so the euro and yen signs and the dash survive the round trip through a built PDF.

## What does not agree or changed (reported, nothing forced)

0. **Total debt 2018: PDF 2,082,286,116 thousand vs the 4T19D annex 2,082,286.428 million.** 0.312 million apart (the only annex that prints 2018 as closing debt). Both round to 2,082.3. The other seven years agree within 0.001 million. Not forced.
1. **2019 euro direct credit: 546,544 thousand euros in the 2019 PDF, 546,554 in the 2020 PDF.** The 2019 PDF's euro total (14,444,111) equals the 2020 PDF's rows (13,897,557 + 546,554), not its own (13,897,557 + 546,544 = 14,444,101). Both figures are kept with their document; neither is chosen.
2. **The foreign cells are in thousands of that currency**, but the page states only "Cifras expresadas en miles de pesos". It follows from the arithmetic (915,387,717 / 50,949,129 = 17.9667, the printed exchange rate); it is not printed.
3. **The rows change between years**: Préstamos bancarios and Crédito al comprador disappear, Factoraje plus and Monetización de Bonos del Gobierno Federal appear and disappear, and 2025 has no "Otras monedas". Nothing is carried over.
4. **The dashboard's instrument grouping is not reproduced.** The note groups the rows by currency; any grouping across currencies and any percentage is a sum or a division and was not made here.

---

# F21: the raw layer of every table of the eight PDFs

Nothing is published. The mapped tables above (F11-F13) read what they need by content; F21 reads **all** the tables of the eight audited PDFs (2018-2025) into a raw layer, one row per cell, without mapping anything. The method, the cell definition, the coverage per PDF and the second reading are in [statements_coverage.md](statements_coverage.md).

```python
cells = pm.pemex_statements_raw_cells()               # 77,607 cells, 1,419 tables, 1,347 pages; progress on stderr
cov = pm.pemex_statements_raw_coverage()              # per PDF (by_page=True: per page)
cells = pm.pemex_statements_raw_cells(years=[2025], progress=False)
```

- **Result.** 758 of 1,347 pages hold at least one table; 1,419 tables and 77,607 cells in all (8,794 to 10,258 cells per PDF); 41,157 cells have a number. 87.7% of the formatted amounts printed (39,281 of 44,789) are in a table; the other 5,508 are in sentences of the notes and are counted, not read.
- **Second reading.** On 160 sampled pages, all 5,666 figures of the raw tables are printed on the same page by `pdftotext`; 88.5% of what `pdftotext` prints there is in a raw table (the rest is prose).
- **The mapped tables.** The 620 values that F11-F13 return from tables (horizon, cash flow, debt movement, debt by instrument and currency, with totals) are cells of the raw layer on the same page with the same value (network-marked test, `.cache\`); the 80 values read from sentences (exchange result, DEXTH, DEXPH) are in the lines the layer reports as outside every table. The mapped readers were not changed.
- **Progress.** `pemex_statements_raw_cells`, `pemex_statements_raw_coverage`, `pemex_bdi_raw_cells` and `pemex_bdi_coverage` print one line per step to stderr (`statements 3/8 2020 reading page 100/176`, `BDI 12/136 INDI07`); `progress=False` silences them.
- **What is lost.** Prose figures (12.3%), 305 cells whose figure the PDF font breaks (`1 ,056,918`; kept as printed, no value), and the structure the PDF does not carry (headers and columns are the detector's). 2018 and 2021 hold most of the broken figures.
