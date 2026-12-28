# Replica web page: pilot of page 1

Pilot F18. One page of the Pemex dashboard rebuilt as a static web page whose numbers come only from pypemex. Nothing is hosted: the repository is public and holds only the code that builds the page, and no hosting is configured. The page is an unofficial replica; it shows "Information provided by PEMEX" and an unofficial notice.

Folder: `examples/replica_web/`.

| File | What it is |
|---|---|
| `build_data.py` | Uses `pypemex.financials` (Pemex annexes) and `pypemex.calculations`; writes `data.json` and `data.js` |
| `control_figures.json` | The published control figures (literal numbers, with their source) |
| `index.html`, `style.css`, `app.js` | The page: plain HTML, CSS and JavaScript |
| `vendor/chart.umd.min.js`, `vendor/LICENSE-chartjs.md` | Chart.js 4.5.1 (MIT), local copy |
| `data.json`, `data.js` | Generated data (same content; see "Findings" for why there are two). **Not in the repository**: generate them with `build_data.py` (see "Regenerate the data") |

## The page

Page 1 of the dashboard, "01 Resumen Ejecutivo" (executive summary), chosen from `docs/replica_gap_analysis.md`, section 3. Years 2019-2025 (audited); the preliminary 2026 belongs to another page. Text is in English; Pemex labels are shown as the annexes print them (for example "Rendimiento (pérdida) neta del ejercicio" in `data.json`).

Indicators of the page, with the id of the gap analysis:

| Id | Indicator | Shown as | Status of the page |
|---|---|---|---|
| I01 | Revenue | card, chart | available, control match |
| I05 | EBITDA reported by Pemex | card, chart | available, control match |
| I20 | EBITDA margin | card, chart, key-indicators table | available, no control |
| I04 | Net result | card, chart | available, control match |
| I10 | Operating cash flow | card, chart | available, control match |
| I17 | Total financial debt | card, chart | available, control match |
| I25 | Debt / EBITDA | card, chart, table | available, control match |
| I29 | Cumulative net result 2019-2025 and years with a loss | table | available, control match (both) |
| I06 | Distribution costs | cost table | available, control match |
| I07 | Administrative expenses | cost table | available, control match |
| I22, I32 | Cost of sales and the cost structure (shares) | doughnut, table | available, no control |
| I37 | Key indicators with previous year (I19, I20, I23, I25) | table | available; I23 control match, I19 and I20 no control |
| I30 | Year-on-year change (six series) | line under each card | available, no control |
| I31 | Executive findings (four text bullets) | panel | **not available**: SIN EVIDENCIA, no definition in the sources and no formula in `pypemex.calculations` |
| I30 labels | Up / down / n-a labels | not drawn | **not available**: SIN EVIDENCIA, no threshold defined |

No indicator of the page is PENDING. I31 (and the labels of I30) are the two SIN EVIDENCIA items; the page says so with the reason instead of showing a text of its own.

When two sources differ, the card names the one it shows: each card prints the annex it comes from (for example the 2025 debt comes from `Anexos 3T26.xls`, which re-prints the audited closing balance; `docs/known_differences.md`).

## Regenerate the data

**`data.json` and `data.js` are not in this repository.** They hold figures derived from Pemex data and the Pemex terms restrict republishing (`docs/data_licenses.md`), so they were removed from the whole history. The page does not draw without them (it shows "data.js was not found"), and the tests that need them are skipped with a message that says so. To generate them, run the command below; it writes both files next to `build_data.py`. The capture `screenshot_page1.jpg` was removed too and is not regenerated.

From the repository root, with the repository's virtual environment (no SEC identity is needed: the page uses the annexes only):

```
.venv\Scripts\python.exe examples\replica_web\build_data.py
```

The annexes are taken from the pypemex cache (default `~/.cache/pypemex`; `--cache-dir .cache` uses the repository's) and downloaded from pemex.com only if missing. The command prints the number of indicators available and the control summary.

## Open the page

Open `examples/replica_web/index.html` in a browser (double click). No internet and no server are needed: Chart.js is local and the data is loaded with a `<script>` tag from `data.js`. If the page shows "data.js was not found", run the command above.

## Control table

Same page, last section. For each indicator it shows the value shown, the published control figure, and the result: `match`, `does not match`, `no control` (no published figure exists) or `not available`. The control figures are literal numbers in `control_figures.json`: the published cells of the audited annex 4T25D (as asserted in `tests/test_pemex_annexes.py`) and the inventory control figures recorded in `docs/control_figures.md`. Result of the run: 26 rows, 12 `match`, 14 `no control`, 0 `does not match`.

## Tests

`tests/test_replica_web.py`. Offline: the files and the pinned Chart.js SHA256, no call to the internet in the page, `data.js` equals `data.json`, the build script reads nothing but pypemex, an indicator that pypemex does not deliver becomes "not available" with its reason, a wrong value is a mismatch. With `PYPEMEX_RUN_NETWORK=1` (it uses the annexes in `.cache`): builds the data and checks that the twelve control figures match, that 23 indicators are available and exactly I31 and the I30 labels are not, and that the committed `data.json` is what the build gives (that last comparison is skipped when `data.json` is not present).

## Chart.js

Version 4.5.1, MIT licence, from jsDelivr `https://cdn.jsdelivr.net/npm/chart.js@4.5.1/dist/chart.umd.min.js`; 208,522 bytes; SHA256 `48444a82d4edcb5bec0f1965faacdde18d9c17db3063d042abada2f705c9f54a`. The licence text is `vendor/LICENSE-chartjs.md` (from the same package version). One HEAD, then one GET of each file.

## Visual check

The page was opened in the browser pane of the desktop app through a temporary `http://127.0.0.1` server (the standard library `http.server` of the virtual environment, stopped afterwards) and captured at 1280 px width (the capture, `screenshot_page1.jpg`, is no longer in the repository). Seven cards, four charts, the doughnut, the three tables and the control table drew without console errors, and the page requested only its four local files. **SIN EVIDENCIA:** opening by double click (`file://`) was not checked, because the pane shows a `file://` page as a static snapshot without its scripts; the page uses only `<script src>` (no `fetch`), which browsers load from `file://`, but this is not verified. The phone layout and other browsers were not checked either.

## Findings: gaps of pypemex that the pilot showed

1. **No page-ready series.** `financials()` returns long rows with both MXN and USD, annual, quarterly and instant periods. The page code has to filter by concept, period type, currency and year, and to stop when a year has zero or more than one row. A helper that returns one series per concept would remove that code from every consumer. _Closed in F19 in the library: `pypemex.series(frame, concept, ...)`; the page code was not changed._
2. **Two indicators have no formula** (I31 and the labels of I30): the pilot shows them as not available. Known from F17; now visible on the page.
3. **The year-on-year change can be unreadable.** I30 net result 2024 is -9,675.8 % (the base, 2023, is 8,151 million); the formula follows its definition, but a card with that figure needs a rule that the sources do not give. _Closed in F19: the formula has a rule (version 2) and returns NaN with the note "not meaningful"; the page data was rebuilt and those values are `null`; see docs/known_differences.md section 6._
4. **Only 12 of 26 page values have a published control figure.** Margins, cost shares, year-on-year changes and the operating margin have none: they are checked by identities in `tests/test_calculations.py`, not against a published number.
5. **Source rotulada differs inside one page.** The 2025 debt cites `Anexos 3T26.xls` while the other 2025 cards cite `Anexos 4T25D.xls`, because the `latest` policy takes the newest annex that prints the year. The value is the audited one (control matches), but a user may find the mixture strange; a policy "audited annex only" does not exist.
6. **The calculation rows carry their inputs as a JSON text** (`inputs` column). Embedded in the page data they make `data.json` 88 KB; the page needs only the formula and its version.
7. **`file://` and JSON.** A page opened by double click cannot `fetch` a JSON file in common browsers, so the build also writes `data.js`. The two files hold the same data (a test checks it).
8. **The cache must exist.** The data test and `build_data.py` need the annexes in the cache; on a clean machine the first run downloads them from pemex.com (the page itself never touches the network).
