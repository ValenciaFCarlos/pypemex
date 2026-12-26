# Data licences and terms, source by source

What was **verified** (read in the page or the file, with the date) and what is **NO EVIDENCE**. This is a record of what was read, **not legal advice**. The MIT licence of pypemex covers the code only, never the data. pypemex does not bundle the data of the sources in the package: each user downloads it from the official source and is bound by that source's terms.

Evidence of the checks of 2026-12-17 and 2026-12-21 is kept in the maintainer's working notes (not in the repository); the quotes below are as printed on the sites.

## Summary

| Source | Terms read | Redistribution of data | Attribution |
|---|---|---|---|
| Pemex annexes and audited PDFs (pemex.com) | portal conditions of use read (2026-12-17) | **restricted**: written consent required; see below | "proporcionada por PEMEX" |
| BDI (ebdi.pemex.com) | licence text read (2026-12-17) | **prohibited** without consent; internal use of your own company | "proporcionada por PEMEX" |
| SEC EDGAR | rate limit read; reuse licence **NO EVIDENCE** | NO EVIDENCE | none required found |
| SHCP | Libre Uso MX original text read (2026-12-21); text on the SHCP host itself NO EVIDENCE | allowed with citation | cite dataset, agency, link, date |
| Reserve publications (Pemex E&P 2015, 2019, 2020; CNH 2021, 2023) | notice "Derechos Reservados" read in the 2019 and 2020 files (2026-12-25) | **not redistributed**: the library does not download or ship them; only a few printed totals are kept as control values, with citation | "proporcionada por PEMEX" |

## Pemex: BDI, annexes and audited PDFs

Terms of use linked from the BDI footer: `https://www.pemex.com/Paginas/limite_de_responsabilidad.aspx` (read 2026-12-17). Verified, as printed (in Spanish):

- The licence is "limitada, no exclusiva, no transferible, no sub-licenciable e irrevocable" to access, consult, download, process, manipulate and transmit the information "única y exclusivamente para fines internos de su propia empresa".
- Any other use without prior written consent "queda estrictamente prohibido".
- The user may not edit or modify the information, use it for commercial purposes, or redistribute it or publish it "en un foro público incluyendo ... Internet".
- Mandatory attribution: "proporcionada por PEMEX" or "información proporcionada por PEMEX", with a link to www.pemex.com next to the data.
- The user may not give the impression of being sponsored, validated or approved by Petróleos Mexicanos.
- The BDI notice says use of the information outside the published period is the user's responsibility because it may be incomplete or not validated.
- The general portal conditions forbid reproducing, republishing, distributing or commercializing the reference material without prior written consent, and the services they cover include the annual reports, the financial statements and the quarterly financial reports, that is, the annexes and the audited PDFs.

What this means for pypemex (inference, not legal advice):

- The library downloads on the user's machine and does not ship data. That fits "internal use".
- Transforming (homologating, converting) data and publishing the result may conflict with the clauses above. **Decision taken by the maintainer: no consent was requested from Pemex.** Users who publish results derived from Pemex data are on their own and should read the terms.
- The repository contains a demo, `examples/replica_web/`. It is **not** in the wheel. Decision taken by the maintainer (F35-F36): **kept** are the code of the page (`index.html`, `app.js`, `style.css`, `build_data.py`), `control_figures.json` and the vendored Chart.js (MIT, with its licence); **removed from every commit** are `data.json`, `data.js` (figures derived from the annexes) and `screenshot_page1.jpg` (a capture of the page with those figures). Anyone can regenerate the data on their own machine with `build_data.py`; that is internal use, see above.
- Pemex material carries "Derechos Reservados"; the BDI notice limits the information to internal use. pypemex does not ship Pemex data and the clean history contains none of the derived page data.
- pypemex shows the attribution in the `attribution` column of every row and says it is not official.

NO EVIDENCE: whether Pemex would consent to redistribution; whether the annex files themselves (as opposed to the BDI) carry a narrower licence than the portal conditions; terms of the PDFs beyond the portal conditions.

## SEC EDGAR

- API `https://data.sec.gov/api/xbrl/companyfacts/CIK0000932782.json` answered with JSON without authentication or key; the SEC page on its APIs says they "do not require any authentication or API keys" (read 2026-12-17).
- `https://www.sec.gov/about/developer-resources` states a limit of 10 requests per second per user, with IP blocking on excess (read 2026-12-17). pypemex makes at most 1 per second and declares `User-Agent: <name> <email>`.
- NO EVIDENCE: the exact User-Agent wording the SEC requires (the page refers to a questions page that was not opened; the library follows the declared-identity practice) and any reuse licence or terms for the data.
- The identity the user types is used only in the `User-Agent` header of the request to the SEC; it is not stored or logged.

## SHCP (Libre Uso MX)

- The statistics page of the SHCP shows only the "libre uso Mx" logo linking to `datos.gob.mx/libreusomx`, which answered 404 on 2026-12-17 and 2026-12-21. The page has no licence text of its own.
- The original terms were read at the historic host `https://historico.datos.gob.mx/libreusomx` on 2026-12-21. They allow copying, distributing, publishing, adapting, extracting, deriving and commercial exploitation, conditional on citing the source (dataset name, agency, link, consultation date as AAAA-MM-DD), not misleading about the original meaning, and not suggesting an official government position. Third-party content inside datasets is not covered.
- A different record of the same data in the national catalogue says `CC-BY-4.0`; it is another file at another host, not downloaded or compared.
- NO EVIDENCE: licence text published on the SHCP host itself; the data dictionary and metadata PDFs were not read.

## Not used

The Fondo Mexicano del Petróleo: none of the candidate domains resolved on 2026-12-17; no source was built.

## Reserve publications (Pemex, CNH), read 2026-12-25 (F31)

Five PDF were downloaded once for reading and **deleted from the local cache on 2026-12-25 (F32)**; none was ever in the repository and the library neither downloads nor redistributes them. Their URL and SHA-256 are recorded in [control_figures.md](control_figures.md) so the reading can be repeated by anyone who fetches them from the source.

- **Pemex Exploración y Producción**, *Evaluación de las reservas de hidrocarburos* at 1 January 2019 and 2020: the second page prints "© 2019/2020 Pemex Exploración y Producción. Derechos Reservados" and that no part may be reproduced, stored or transmitted by any means, "ya sea para uso personal o lucro", without prior written authorization from Pemex Exploración y Producción. The 2015 publication (21 pages) prints no such notice that was found.
- **CNH** (gob.mx) report of 1 January 2021 and resolution CNH.E.06.01-2023: no licence or reuse text was found in the text of either PDF.
- What pypemex does: it fixes a few printed totals (Pemex total, probadas, probables, posibles, one decimal, 2015-2020) in `src/pypemex/validate/reserves_published.py` as control values, each with its publication and page. It does not download, copy or redistribute the files or their text, and no sentence of them is quoted. Whether quoting figures under that notice is allowed was not settled.
- NO EVIDENCE: written consent from Pemex Exploración y Producción; the terms of the gob.mx site for these CNH documents; whether the numbers alone are covered by the notice; any publication of reserves for 2022, 2024, 2025 and 2026 (none was read).
