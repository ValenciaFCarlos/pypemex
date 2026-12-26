# BDI discovery and pilot (F14), eight tables and catalog (F15)

The Base de Datos Institucional (BDI) of Pemex, `https://ebdi.pemex.com/bdi/`. Goal: find how its tables are downloaded, map the eight BDI indicators of `docs/replica_gap_analysis.md` to tables, and run one indicator end to end. Nothing is published. Figures come from Pemex ("Información proporcionada por PEMEX / Information provided by PEMEX"); pypemex is not official.

## What you type

```python
import pypemex as pm
df = pm.pemex_bdi_table("INDI07", first_year=2019, last_year=2025)   # unified long format, one row per figure and year
```

It is not part of `pm.financials()`. In `pm.sources()` the source `bdi` has status `pilot`.

## How the BDI works (checked on 2026-12-21 against the live site)

No account, login, CAPTCHA or other access control was met. A session cookie (`JSESSIONID`) is created by the first request; it is a server-side session, not a sign-in. The site shows a notice that the current month is only complete after the Estadísticas Petroleras are published and that using data outside that period is the user's responsibility.

| Step | Request | Evidence |
|---|---|---|
| Tree of tables | `GET herramientas.do?action=getChildren&lang=es&operation=get_children&node=<id>` returns JSON (`CUADROS` > `EXTWEB`, `DATABR`, `DOCINST`) | `js/dist/tree.js`; 19 folders and 103 nodes crawled under `EXTWEB` and `DATABR` |
| Open a table | `GET bdiController.do?action=cuadro&cvecua=<code>` (HTML, monthly view of the current year; also opens the session) | `cvecua` is the id of a leaf of the tree |
| Choose period | `POST bdiController.do?action=cuadro&subAction=applyOptions` with the form fields below | read from `js/dist/parametrosT1.js` (`processOptions`) and tested |
| Export | `GET bdiController.do?action=cuadro&subAction=exportar&format=csv` (or `xls`) | answers `text/csv`, UTF-8, no `Content-Disposition` |

The export is "the table currently in the session": the parameters travel in the POST, not in the export URL. The fields of the POST for an annual table of 2019-2026: `datosde=REALES`, `periodicidad=12` (1 monthly, 2 bimonthly, 3 quarterly, 6 half-yearly, 12 annual), `mesini=01`, `anoini=2019`, `mesfin=12`, `anofin=2026`, `lineaParametros=ANUAL,01/2019-12/2026,REALES`, `lineaParametrosLabel=ANUAL,01/2019-12/2026,OBSERVADO`, `nParam=0`, the `*Flag` and `avanzadas` fields as `null`. Years 1960-2028 are offered. Without the POST, the export is the default monthly view of the current year (11 columns, Jan-Nov 2026).

Rules kept: `User-Agent: pypemex/<version>`, at most 1 request per second, a HEAD before every GET (the POST is the form's own submit and has no HEAD), a cache in `.cache\pemex_bdi\` (git-ignored) and a manifest line (url, date, SHA256, version) per download. Each table costs 5 requests.

## Layout of the CSV

Lines: institution; optional department; title; `(unit)`; blank; `,"OBSERVADO-ANUAL",...`; blank; `,"I/2019","I/2020",...` (`I/<year>` is one annual column); the rows (four spaces of indentation per level); footnotes (`a. ...`, `(1) ...`, `MMpcd = ...`). A row with no values is a section heading ("Por región") or a footnote. `N/D` means the BDI has no figure: no row is written. The last row repeats the first total and is ignored. The reader (`extract/pemex_bdi.py`) refuses any other layout instead of guessing.

Concept: `bdi|<code>|<section>|<row>`, for example `bdi|INDI07|por_region|america`. `original_label` is the printed row label (with its footnote mark, "Istmo a"); the footnote mark is only removed from the concept, and only if the table's own notes define it. `unit` is the printed unit; a row that prints another unit (`(MMpcd)`, `(Mt)`) takes it; `INDI05` natural gas prints none and gets none.

## Mapping of the eight indicators

All eight tables were exported by the library on 2026-12-21 and compared with the files the old dashboard project downloaded by hand on 2026-12-01 (`datos_originales\producción`): **byte-identical in 8 of 8** (so the table code is the one the old project used, INDI01/04/05/06/07/08/09/12). The tree places INDI04-06 under "Petróleos Mexicanos" (`PMXWEB`); INDI01, 07, 08, 09 and 12 are **not listed in the tree** but the table pages answer for those codes (the tree has `DAPROC` and `IVOLXCO` families with similar titles). The `cvecua` of the old project is not written in its scripts: the code comes from the file names and from the live test above.

| Indicator | Table (`cvecua`) | Rows | Published control figure | Status |
|---|---|---|---|---|
| I86 Total Pemex production | INDI01 Producción de hidrocarburos líquidos | `total_hidrocarburos_liquidos_de_pemex_pep_ptri` | none found (the annexes' production sheets were not mapped); old project 2019 value of the PEP row equal | read, no published control (F15: equal to the dashboard's file) |
| I87 Production of PEP with partners | INDI01 | `total_hidrocarburos_liquidos_de_pep_con_socios` | **annex 4T25D sheet 1 'Hidrocarburos líquidos (Mbd)'** 2024 and 2025 equal (1e-9 and 1.7e-7) | **PASS (F15)** |
| I88 Crude export volume, by type and destination | INDI07 Volumen de las exportaciones de petróleo crudo | `total`, `istmo`, `maya`, `olmeca`, `zapoteco`, `por_region|america`, `europa`, `lejano_oriente` | **annex 4T25D sheet 16 'Crudo (Mbd)'**: total, Istmo, Maya, Olmeca, Zapoteca 2024 and 2025 equal (to 1e-9) | **PASS** |
| I89 Export value, total | INDI08 Valor de las exportaciones de petróleo crudo | `total` | none; equal to the old project's file (12,951.063399 for 2025) | read; control: equal to the dashboard |
| I90 Export price, total and by type | INDI09 Precio promedio de exportación de petróleo crudo | `total`, `istmo`, `maya`, `olmeca`, `zapoteco` | **annex 4T25D sheet 18 'Mezcla mexicana (USD/b)'**: total 2024 and 2025 equal (70.565300, 61.111082); types: old project's file only | **PASS (F15, total)** |
| I91 Imports by product | INDI12 Volumen de las importaciones de productos petrolíferos, gas natural y petroquímicos | `total`, `gas_licuado`, `gasolinas`, `diesel`, `combustoleo`, `otros` | annex 4T25D sheet 17: LPG and fuel oil equal; **gasolines and diesel differ** (annex diesel 81.438, BDI 81.178 for 2025; annex gasolines 343.776, BDI 337.594) | partly checked; the definitions of the two rows differ |
| I92 Sales value by oil product | INDI06 Valor de las ventas internas de productos petrolíferos y gas natural | the table has 10 product rows and `gas_natural`; **which 9 the dashboard reads is SIN EVIDENCIA** (the inventory gives no list) | none; equal to the old project's file | read; control: equal to the dashboard |
| I93 Share of PEP crude exported | no table: I88 `total` / I87 | calculation layer | | inputs I88 and I87 checked (F15); not computed here |

INDI07 and INDI08 give the same types and destinations (Istmo, Maya, Olmeca, Zapoteco; América, Europa, Lejano Oriente, África). Olmeca and Zapoteco have `N/D` before 2023; África is `N/D` every year.

## F15: the eight tables, the partial year and the catalog

- **Tests.** Each of the eight tables has a test against the old project's file (`tests/fixtures/bdi/old_project_key_values.json`: 2019, 2024, 2025 and 2026 of the key rows, typed by a script from the raw CSV, not through the library) and, where the annex prints the figure, against annex 4T25D: INDI01 (PEP with and without partners, heavy crude), INDI04 (diesel, fuel oil), INDI05 (total, natural gas), INDI07, INDI09 (total) and INDI12 (LPG, fuel oil, natural gas) for 2024 and 2025. **INDI06 and INDI08 have no published figure: their control is "equal to the dashboard's file".** The fixtures are excerpts of the CSV files (layout lines, notes and the rows an indicator reads), not whole files; when the old project is on the machine, a test also checks that every excerpt cell equals the same cell of the whole old file.
- **Current year.** The rows of the calendar year the BDI is still filling say so in `page_or_table` ("partial year: only the months published so far, not annualised") and the frame lists them in `frame.attrs["partial_periods"]` (lost by operations that rebuild the frame, such as `pd.concat`; the note in `page_or_table` is not). Values are untouched and the existing `UserWarning` is unchanged.
- **Catalog.** `pm.pemex_bdi_catalog()` reads the menu (two requests per folder, 19 folders, about 40 seconds the first time) and returns code, title, path, `in_tree` and `read`; it downloads no table. The result is in [bdi_catalog.md](bdi_catalog.md): 86 menu entries (85 distinct codes) under `EXTWEB` and `DATABR`, plus the 5 read codes that the menu does not list. `DOCINST` was not walked. The tree is cached in `pemex_bdi\tree_es.json` with a manifest line.

## Limits found

- **The current year is partial.** The annual column of 2026 is the sum of the months published: INDI08 2026 annual (10,582.370041 million USD) equals the sum of its ten monthly figures Jan-Oct (10,582.370041), and November is `N/D`. `pemex_bdi_table()` warns when the current year is in the result. The 2026 rows are not a full year and the library does not annualise anything. Observed on INDI08 only; the other tables behave the same way in the old project's notes ("2026 PRELIMINAR"), which is not a second proof.
- **The table is a snapshot.** The cache keeps the file of the first download; use `refresh=True` for newer figures. All eight tables were identical between the old file (2026-12-01) and the library download (2026-12-21), the current year included (no month was published in between).
- **Other tables change layout** (tried with the same method, 2019-2025):
  - `MESTADOP` (Estadísticas operativas seleccionadas) exports, but rows carry units inside their labels (`(Mbpced)`) that the table does not define in notes; the reader would give them the table unit. Not verified: do not use.
  - `IVOLXCO` (exports by destination) has blocks (each crude type, then its destinations): the reader stops with "the concept is not unique" instead of mixing blocks.
  - `IVOLXPA` (exports by country) exported only the total row in the annual view; the country rows were not found.
  - `RPROREF` (crude processed by refinery) does not return a table page with this method.
  - `PROCRU18` (production by region and asset) is read (112 figures) but was not checked against anything.
- **The site answers wrongly now and then.** In about 4 of 12 repeated runs of the network test (made within minutes of each other) the first attempt failed: once the export was 3,734 bytes while its HEAD announced 1,825, once the table page did not come back as a table; and one DNS lookup failed. Not reproduced on demand. The library checks that the export is the annual table and as long as its HEAD said, and on a mismatch repeats the three requests once with a new session (`BdiExportMismatch`); after the retry the 4 following runs passed. In F15 a further failure appeared in the full network run: HTTP 302 on the open-table request of INDI01 (three repeats of the same table a minute later were fine). It is now treated like the other mismatches (one retry with a new session, then `BdiExportMismatch`). The cause is not known (the site sits behind a load balancer cookie, `NSC_wt_fcej`, which is an observation, not a diagnosis).
- **Language.** The tables were requested in Spanish. The `language=en` view of the tree was not explored.
- **Not done.** Monthly and quarterly periods, the `xls` export, the Datos Abiertos tables (`DA...`) and the tables of the other tree branches. Whether the export of a table equals the annex rows is checked only for the rows listed above.

## F20: every table of the menu, the raw layer and the coverage

- **All tables, one method.** The 90 distinct codes of the mission (85 of `EXTWEB` and `DATABR`, plus the 5 the library reads) and the 46 more that the third branch `DOCINST` lists were exported with the documented method for the range 1960-2026 (about 6 s per table at 1 request per second, `User-Agent: pypemex/<version>`, a HEAD before each GET, a manifest line with SHA256 per file). No login, CAPTCHA or access control appeared in any request (the code now stops at HTTP 401/403 or a login page and calls the table BLOCKED, without retrying; it did not occur). Result in [bdi_coverage.md](bdi_coverage.md): 136 distinct codes, 91 READ, 45 PARTIAL, 0 NOT READ, 86,495 figures.
- **`DOCINST` holds tables, not documents.** `tree.js` sends every leaf of every branch to the same `cuadro&cvecua=<id>` page, so the 58 leaves of `DOCINST` (Anuario Estadístico: 43; Estadísticas Petroleras `INDI01`-`INDI15`: 15) are tables. That is where `INDI01`, `INDI07`, `INDI08`, `INDI09` and `INDI12` are listed: the "codes the menu does not list" of F14 are in `DOCINST`. `pm.pemex_bdi_documents()` lists the branch (nothing downloaded to build the list).
- **The raw reader keeps what is printed.** It does not require a concept to be unique (a row is identified by its line in the file), keeps the printed headings above a row and takes the unit as printed: the unit line of the table, a unit in the row label (`(MMpcd)`), a row that is only `(unit)`, or a column header (`MMMpc`). It tolerates the three layouts met after F14: plain-year columns (`2019`, band `OBSERVADO`), a unit line without parentheses, and tables that print one period with a dimension in the columns (refineries, reserve classes), which are exported once per year.
- **What changed in what F14/F15 wrote.** `RPROREF` and `IVALXCO`/`RVALORI`, which "did not return a table" in earlier attempts, were read on a later try: the site answers wrongly now and then (six of the 136 tables needed a second pass in this run). The codes with an underscore (`GPROD_G`, `GBALGSE_G`, ...) were refused by the first version of the code check and now pass it. `IVOLXCO` (blocks of types and destinations) and `IVOLXPA` (only the Total row in the annual view) are read in the raw layer as PARTIAL; `MESTADOP` (units in labels) is PARTIAL with each row's own unit. `PROCRU18` is READ, still not checked against any other source.
- **Not checked.** Only the eight mapped tables are compared with the annex and with the old project's files. The other 128 tables are as the BDI prints them; that a table equals another source was not verified.

## Control figures

The pilot indicator is I88 (INDI07). The test `test_control_figures_of_the_pilot_i88_equal_the_annex_and_the_old_project` types the annex figures by hand (not read from the library). In the offline tests, excerpts of the eight CSV files of the live export (`tests/fixtures/bdi`, about 12 KB) and the recorded menu tree are the fixtures. The network test downloads INDI07 and INDI08 into `.cache\` and compares finished years with the fixtures and the annex.

## F33: why a fresh download read fewer cells than the repository cache

**Question.** A fresh download on 2026-12-25 gave 85,092 BDI cells and the repository cache has 86,495 (-1,403).

**Method.** The cache of the repository (offline, `pemex_bdi_coverage(cache_dir=".cache")`) against three downloads of the whole menu, each into an empty cache inside the repository (`.cache_f33/run1`, `run2`, `run3`; ignored by git), 136 codes, about 26 minutes each at 1 request per second. Per code and literal: [bdi_f33_before.txt](bdi_f33_before.txt) (repository cache against downloads 1 and 2, library as it was) and [bdi_f33_after.txt](bdi_f33_after.txt) (repository cache against download 3, library after F33; there the column `run1` is download 3). The comparison is `tools/f33_compare.py`.

| | Cells | Codes that differ from the repository cache |
|---|---:|---|
| Repository cache | 86,495 | |
| Download 1 (library as it was) | 86,196 (-299) | `INDI09` (-257, whole table), `HCSRSV` (-42, one year) |
| Download 2 (library as it was, empty cache again) | 85,404 (-1,091) | `EQPE20` (-603), `DAVACEPP` (-74), `AEPSTRI8` (-312) whole tables; `RSVANL` (-102, two years) |
| Download 3 (library after F33, empty cache) | 86,495 (0) | none |

**What was proved.**

- The result of a fresh download is **not stable**: two downloads with the same code and an empty cache each gave different totals (86,196 and 85,404), and different codes failed in each.
- Every difference is (a) **a whole table absent** or (b) **fewer years in a table that is read year by year** (`HCSRSV`, `RSVANL`: one export per year, a failed year is left out). There is no (c): of the 278 (download 1) and 275 (download 2) CSV files that were downloaded and exist in the repository cache, **0 differ by a single byte**, and every code that was read has the same number of cells. Nothing was removed or reformatted inside a table.
- The reasons the library recorded for the failures: `unexpected Content-Type 'text/html' for the export of <code>` (the site answers a web page instead of the CSV) and `HTTP 302 for HEAD of ...cvecua=DAVACEPP` (a redirect). Before F33 only a redirect or a body that did not match its HEAD was retried (once); the `text/html` answer was refused without a retry, the table became `NOT READ` and the total silently lost its cells.
- **The site did not return incomplete data that the library accepted**: the failures were detected (as errors), not accepted. The fault was after the detection: no retry for `text/html`, one retry for the others, and no warning to the user that the result was incomplete.
- Download 3 recorded 17 retries that succeeded: `did not return a table` (the page was not the table: `MESTADOP`, `REPETRE`, `DAELPROPQS`, `DAELPRPQPR`, `AEPSPMX3`), an export whose body was not the one its HEAD announced (`RVOLVIN`: 166,954 bytes received, 25,633 announced; `IVOLXPQ`, `REPETRE`) and `text/html` (`NVISWEB`). The checks already in the code caught them and a new session recovered them; the total is 86,495 and the codes are the same as in the repository cache.

**What there is no evidence for.** *Which* tables were missing in the 2026-12-25 download that gave 85,092: that cache was not kept (the repository holds only its total), so its per-code table cannot be built. The mechanism above reproduces losses of the same kind and size (299 and 1,091 cells) and explains every difference in the downloads that can be inspected; it is **not demonstrated** that the 1,403 cells were exactly this. What would settle it: `pemex_bdi_coverage()` of that cache, with its `reason` column.

**What changed in the library.**

- An export answered as `text/html` is a `BdiExportMismatch` like the other transient answers. Up to 3 attempts per table (`MAX_ATTEMPTS`), each with a new session and a `BdiIncompleteWarning` that says why; after the third the table is refused as before.
- A download that still leaves a table out (or a year of a table read year by year) ends with one `BdiIncompleteWarning` naming the codes and saying the result is incomplete; the reason of each stays in `pemex_bdi_coverage()`.
- No minimum-rows validation against a catalog was added: every failure seen was already detected by the checks that exist (type, size against HEAD, annual columns), so a threshold would have caught nothing more.
- The cache and the manifest are written atomically and read tolerantly; see "Where the cache is, and interruptions" in the README.
