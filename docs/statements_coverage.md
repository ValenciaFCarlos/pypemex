# Audited statements (PDF): raw layer of every table, and what it covers

F21. Nothing is published. The eight audited consolidated statements of 2018-2025 (the PDFs of pemex.com that the library already downloads) are read into one raw layer: **every table of every page, one row per cell, nothing mapped to a concept**. Same rules as before: years 2018-2025 only (earlier years give a `UserWarning`, SIN EVIDENCIA, and are not even downloaded), labels as printed, the library adds up nothing, `User-Agent: pypemex/<version>`, at most 1 request per second, no new dependency (`pdfplumber`, already approved; the second reader `pdftotext` is a command line tool used only by `tools/statements_report.py`, never by the library).

```python
import pypemex as pm
cells = pm.pemex_statements_raw_cells()                     # all eight PDFs; prints "statements 3/8 2020 reading page 100/176"
cells = pm.pemex_statements_raw_cells(years=[2024, 2025], progress=False)
cov   = pm.pemex_statements_raw_coverage()                  # per PDF: pages, tables, cells, figures in and out of tables
cov   = pm.pemex_statements_raw_coverage(by_page=True)      # the same, per page
```

The first read of a PDF takes 35-45 s (the text of the 8 PDFs: about 5 minutes). The tables of each PDF are then kept in the cache (`.cache\pemex_statements\pemex_statements_raw\<file>.json`, keyed by the SHA256 of the PDF and by the version of the reader), and a later call takes about 1 s.

## What a row is

`document` (the file name as published), `year` (fiscal year of the PDF), `page`, `table` (number on the page, top to bottom), `row` and `column` (within the table, from 1), `header` (the column header over the cell, if the table has one), `original_text` (as printed, words joined by one space), `value` (the number, only if the text is one), `figure` (the text is a formatted amount: thousands separator or decimal point), `unit` and `unit_source`, `source`, `version` (from `manifest.jsonl`) and `attribution`. `document + page + table + row + column` never repeats (checked on the 77,607 rows).

- **Value.** Parentheses are negative (`(148,380,958)` is -148380958); `$`, `US$`, `U.S.` and the euro and yen signs before an amount, and `%` after it, are dropped; a dash (`—`, 11,077 cells) is not a figure and is not zero; a parenthesised one- or two-digit integer is a note reference (`(1)`) and has no value; a plain year (`2024`) has a value of 2024 and `figure` False.
- **Unit.** The nearest "miles de pesos" / "millones de dólares" line above the first figures of the table (`above figures`, 99.5% of the cells), else one inside it (`in table`), else none. 345 cells (0.4%) have no unit: the page prints none near them. 75,746 cells say `miles de pesos`, 774 `millones de dólares`, 742 `miles de dólares`.
- **Header.** The text of the cells above the first row that holds a formatted amount, over the same horizontal extent, skipping lone title lines. It is a heuristic: in a table with two stacked headers it holds both ("2024 (1)"), and a heading line of two or more cells that sits above the table can enter it.

## How the tables are found

The statements have no ruling lines (`pdfplumber`'s ruled-table detection finds a table in 26 of the 170 pages of the 2024 PDF, and its text-based detection breaks the figures into pieces: "20.26" and "83" in two cells). So the tables are found by the alignment of the words (`extract/pemex_statement_raw.py`):

1. the words of a page are grouped into lines (same baseline) and the words of a line into cells (a gap of 8 points or more starts a new cell; a `$`, `US$`, `U.S.` or euro/yen sign opens the cell of its amount; two formatted amounts in a row are two cells);
2. a *table line* is a line with a number in one of two or more cells (or a lone formatted amount). A cell that is a sentence with an amount in it ("... por un total de $1,443,437 y"), a line of eight or more one-word cells with more words than figures (a justified sentence) and a footnote reference (`(1)`) do not make a table line;
3. a table is a run of table lines (at most 30 points apart), the lines between them (wrapped labels, subtotals, headings), and up to four short lines right above the first one; a single-cell line of eight or more words that spans over half the page is prose and ends the table;
4. the columns are the horizontal extents of the cells; in each extent the row with the most cells is the reference, and no two cells of a row share a column.

Nothing is interpreted: no label is matched, no concept assigned, no page is looked up by number. The rows of a table are the printed lines (a label that wraps over two lines is two rows).

## What it finds and what it leaves out

Per PDF (`pm.pemex_statements_raw_coverage()`; the figures are the formatted amounts printed anywhere in the page, `1,234`, `(1,234)`, `12.5`):

| Year | File | Pages | Pages with tables | Tables | Cells | Figures printed | Figures in tables | Not in a table | Pages with figures not in a table | Pages with figures and no table |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2018 | dictamen 2018.pdf | 191 | 104 | 190 | 10,258 | 5,637 | 5,056 | 581 (10.3%) | 73 | 31 |
| 2019 | Dictamen Consolidado dic 2019.pdf | 169 | 94 | 175 | 9,720 | 5,638 | 4,959 | 679 (12.0%) | 74 | 32 |
| 2020 | 2020_Pemex_EFCD.pdf | 176 | 98 | 197 | 9,685 | 5,718 | 4,923 | 795 (13.9%) | 84 | 38 |
| 2021 | 2021_Pemex_EFCD.pdf | 177 | 98 | 187 | 9,658 | 5,681 | 4,895 | 786 (13.8%) | 91 | 37 |
| 2022 | PetroleosMexicanos_efc 2022.pdf | 153 | 92 | 185 | 10,040 | 5,760 | 5,079 | 681 (11.8%) | 75 | 27 |
| 2023 | PetroleosMexicanos_efc2023.pdf | 158 | 92 | 176 | 10,010 | 5,754 | 5,056 | 698 (12.1%) | 78 | 33 |
| 2024 | efd_2024.pdf | 170 | 91 | 152 | 9,442 | 5,538 | 4,861 | 677 (12.2%) | 82 | 38 |
| 2025 | E.F. Consolidados 2025.pdf | 153 | 89 | 157 | 8,794 | 5,063 | 4,452 | 611 (12.1%) | 75 | 29 |
| **All** | | 1,347 | 758 | 1,419 | 77,607 | 44,789 | 39,281 | 5,508 (12.3%) | 632 | 265 |

77,607 cells, 41,157 of them with a number (37,869 formatted amounts). **12.3% of the printed figures (5,508 of 44,789) are not in any table**: they are in sentences of the notes ("Durante 2024 ... causó este derecho por un total de $61,062,729 ..."; rates, exchange rates, amounts of debt issues). 265 pages print figures and have no table at all (pure prose pages of the notes). The lines are kept: `pemex_statements_raw_coverage` counts them and `read_raw_pdf(path).pages[n].lost` lists them (as printed, per page).

Other things the layer does not repair, all as printed:

- **305 cells hold a figure that the PDF font breaks** (`1 ,056,918`, `6 3,858,930`; 2018: 129, 2021: 147, 2020: 19, 2025: 10). They keep the printed text, have no value and `figure` is False. The mapped reader refuses them too (F12).
- A figure whose last digit the PDF dropped (`$1,101,026,21`) is kept as printed text with no value.
- A table that continues on the next page is two tables, one per page.
- A table with columns printed in an unusual layout (two stacked tables side by side) can put two columns in one: every cell is still there, its `column` is not.

## Second reading (pdftotext)

For 20 pages of each PDF, evenly spaced among the pages that print figures (160 pages), the formatted amounts of the raw tables were compared, as multisets, with those of `pdftotext -layout` on the same page (`.venv\Scripts\python tools\statements_report.py`). Written without `$`, parentheses, sign or `%`.

| Year | Pages | Figures in raw tables | Figures in pdftotext | Found in both | % of raw found by pdftotext | % of pdftotext found in raw tables |
|---:|---:|---:|---:|---:|---:|---:|
| 2018 | 20 | 788 | 883 | 788 | 100.0% | 89.2% |
| 2019 | 20 | 784 | 852 | 784 | 100.0% | 92.0% |
| 2020 | 20 | 533 | 615 | 533 | 100.0% | 86.7% |
| 2021 | 20 | 592 | 720 | 592 | 100.0% | 82.2% |
| 2022 | 20 | 711 | 836 | 711 | 100.0% | 85.0% |
| 2023 | 20 | 733 | 821 | 733 | 100.0% | 89.3% |
| 2024 | 20 | 864 | 934 | 864 | 100.0% | 92.5% |
| 2025 | 20 | 661 | 738 | 661 | 100.0% | 89.6% |
| **All** | 160 | 5,666 | 6,399 | 5,666 | 100.0% | 88.5% |

Every figure of the raw tables in the sample is also printed by the second reader on that page (5,666 of 5,666). The other direction is the loss: 88.5% of what `pdftotext` prints on those pages is in a raw table; the 733 left are the prose figures of section above (the pages where the two readings differ most are the pure prose pages 2018 p.109, 2019 p.148, 2023 p.47, 2021 p.88, 2024 p.78, 2025 p.79 and 2020 p.74: 0 figures in tables, 16-25 in the sentences). Nothing was forced: where the readings differ the difference is reported here.

Limits of this check: it is a count of the same amounts, not of their place; a figure printed twice in a page (a repeated total) is matched with one of its two copies. It does not check the row and column of a cell; that is the next test.

## The tables already mapped (F11-F13) come out of the raw layer

`tests/test_pemex_statement_raw.py::test_the_figures_of_the_mapped_tables_are_in_the_raw_layer_of_the_real_pdfs` (network-marked: it reads the eight PDFs of `.cache\`): every figure that the mapped readers return from a table (the debt maturity horizon, the cash flow rows, the debt movement note, debt by instrument and by currency with its totals: **620 values of 2018-2025**: 564 of `pemex_statement_tables` and 56 of the horizon) is a cell of the raw layer on the same page, with the same value and sign. 620 of 620. The figures that the mapped readers take from **sentences** (the exchange result and DEXTH/DEXPH: 80 values) are not in a table: the test checks that each one is in the lines that the layer reports as outside every table, which is where the coverage counts them.

During this work the first versions of the detector lost 54, 159 and then 15 of the 620 (a justified sentence under the horizon table that joined its columns; the euro and yen signs printed apart from their amounts; rate text wider than its column): each was fixed in the detector, none by touching the mapped readers. The mapped readers, their tables and their control figures are unchanged.

## What this is not

- Not a mapping: no concept, no label match, no choice between two figures that differ (the known differences stay in docs/known_differences.md).
- Not a complete read of the notes: the prose figures are listed, not parsed.
- The `header` and the column of a cell are the detector's, not the PDF's: the PDFs carry no table structure. Use `page` and `table` to look at the page.
