# F43: catalog snapshot against the figures already known

Measured on 2026-12-28 with `python tools/build_catalog.py snapshot --cache-dir .cache` (the repository cache of the F38 measurement, no new download; Python 3.14, SEC read from the cached `companyfacts` file, so no identity was needed). The snapshot refuses to be written if its data points per source differ from `pm.coverage()` or its control split differs from `pm.coverage_by_topic()`; both checks passed. Nothing was adjusted.

| Known figure | In the snapshot | Same? | Why |
|---|---|---|---|
| BDI: 136 tables, 86,495 cells | 136 tables read, 86,495 cells read (67,264 with a concept, in 108 tables) | yes | the complete download of the repository cache; the BDI is a live site and a fresh download can be incomplete (F33) |
| Annexes: 1,322 concepts | 1,322 distinct concepts | yes | |
| Annexes: 25,702 rows in the default | not a snapshot figure | not comparable | 25,702 is the number of **rows** that `pm.financials(sources=["pemex_annexes"])` returns by default (`version_policy="latest"`, one presentation per concept and period). The snapshot counts **data points** (cells of all 24 workbooks that a concept takes, each cell once): 42,383. The 2,466 annex **series** (concept, unit and currency) exceed the 1,322 concepts because the same concept printed in another unit or currency is another series. Re-run today, the default still returns 25,702 rows and 1,322 concepts |
| 71 formulas | 71 | yes | `pypemex.calculations.list_formulas()` |
| SHCP: 36 series of Pemex | 36 series of the Pemex unit (`XKC...`) among 41 | yes, with 5 more | the other five (`XAB`, `XAB21`, `XAB2120`, `XAC`, `XNA0101`) are sector-wide series of the six verified in F16 (the sixth, `XKC0104`, is one of the 36); they are in the 41 series and the 7,790 rows of the coverage table |
| Coverage of F38: 42,383, 67,264, 616, 1,146 and 7,790 cells with a concept | same five figures | yes | the series add up to them source by source |

Other figures of the snapshot that need a note:

- **119,199 data points and 5,324 series are sums over five sources.** The same figure can be in the annexes and in the 20-F (and in several BDI tables); they are counted in each source, so the total is not a number of distinct facts.
- **SEC: 34 series from 18 concepts, 1,146 data points.** One series per concept and currency (MXN and USD). The data points are the facts of `version_policy="all"` (every presentation, restated figures included); the default `latest` returns 661 rows from the same facts.
- **Audited PDFs and SEC are "not classified".** The library has no control rule for them (the README table of F38 already said so), so their data points are in no control column.
- **The reserve totals checked against Pemex publications in F31 are counted as weak.** `pm.coverage_by_topic()` has no class for that check; the catalog follows it so that its counts are the library's.
- **Years of a series** come from the periods of its cells (BDI, annexes) or the dates of its rows (SEC, SHCP, PDFs). A BDI or SHCP series that ends in 2026 holds the months published so far, not a full year.
