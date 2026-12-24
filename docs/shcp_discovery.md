# SHCP: discovery, licence and pilot (F16)

Source: the open-data CSV "Ingreso, gasto, financiamiento y resultados" of the Estadísticas Oportunas de Finanzas Públicas, published by the Secretaría de Hacienda y Crédito Público (SHCP). Goal: read the two SHCP concepts of the dashboard (I78, I79) with pypemex alone. Status: pilot (`pm.shcp_table`, `pm.shcp_update_status`); not part of `financials()`.

Everything below was checked on 2026-12-21.

## 1. The file

| Item | Value |
|---|---|
| Page that lists it | https://www.secciones.hacienda.gob.mx/es/estadisticas_oportunas/base_de_datos (row "Ingreso, gasto, financiamiento y resultados", period "2011-Actual", periodicity "Mensual") |
| URL | https://www.secciones.hacienda.gob.mx/work/models/estadisticas_oportunas/datos_abiertos_eopf/ingreso_gasto_finan.csv |
| HEAD (before the download) | 200, `Content-Type: text/csv`, `Content-Length: 140505067`, `Last-Modified: Mon, 30 Nov 2026 20:55:03 GMT`, `ETag: W/"140505067-1796072103057"`, `Accept-Ranges: bytes` |
| Downloaded | one GET, 140,505,067 bytes in 19 s, to `.cache\shcp\` (git-ignored; the CSV is not in the repository) |
| SHA256 | `f011abee05b5baa5176e37541b9a3246f9a625f645a7671d5bcdb5f6a0af9e75` |
| Requests | 1 HEAD + 1 GET to the file (at least 1 second apart), User-Agent `pypemex/0.0.1`, no email |
| Same file as the old project's? | Yes, byte for byte: `Cuenta_Publica_2011_Actual.csv` in the dashboard project has the same size and the same SHA256. The old name was inferred in F0 as unverified; now it is verified. |

The same page offers a `.zip` of the same file (4,366,563 bytes, HEAD of F0-bis), a data dictionary (`dic_datos_igfr_actual.pdf`) and metadata (`metadatos_igfr_actual.pdf`). **Neither PDF was read in F16** (both were read in F28: see `homologation_f28.md`; the dictionary defines the columns, not the series): opening the dictionary in the browser pane made the server answer with a file download, which was not retried (the authorization covered only the CSV). What follows comes from the data itself, not from the dictionary.

## 2. Licence

Evidence, in the order it was read:

1. The SHCP page above shows only a logo with the alternative text "libre uso Mx", whose link goes to `http://datos.gob.mx/libreusomx`. The page has no licence text of its own (read again on 2026-12-21; the link of the logo was listed from the page's HTML).
2. `http://datos.gob.mx/libreusomx` redirects to `https://www.datos.gob.mx/libreusomx`, which answers "Error 404 – Página no encontrada" (also on 2026-12-21; same result as F0-bis).
3. The original text **was** read at the historic host of the same portal: `https://historico.datos.gob.mx/libreusomx` ("Términos de libre uso MX de los Datos Abiertos del Gobierno de México"), on 2026-12-21. Relevant text, as printed:
   - "Usted puede: Hacer y distribuir copias del conjunto de datos y su contenido; Difundir y publicar el conjunto de datos y su contenido; Adaptar o reordenar el conjunto de datos y su contenido; Extraer total o parcialmente el contenido del conjunto de datos; Explotar comercialmente el conjunto de datos y su contenido, y; Crear conjuntos de datos derivados del conjunto de datos o su contenido."
   - Conditions: "Citar la fuente de origen de donde obtuvo el conjunto de datos: Nombre del conjunto de datos”, [Siglas de la Dependencia o Entidad de la Administración Pública Federal]; Liga de internet de los datos descargados, y la fecha de la de consulta en formato numérico [AAAA-MM-DD] …"; "No utilizar la información con objeto de engañar o confundir a la población variando el sentido original de la información y su veracidad."; "No aparentar que el uso que usted haga de los datos representa una postura oficial del Gobierno o que el mismo está avalado por la fuente de origen."
   - "Aviso sobre contenidos de terceros: Los términos de libre uso no lo autorizan para utilizar el contenido de terceros como pueden ser obras en cualquier formato que se encuentren dentro de los conjuntos de datos."
4. A different publication of the same SHCP data exists in the national catalogue: dataset `ingreso_gasto_financiamiento_publico_2011_actual` of https://www.datos.gob.mx (API `package_show`), whose record says `license_id: CC-BY-4.0` ("Creative Commons Attribution 4.0"), resource `repodatos.atdt.gob.mx/.../ingreso_gasto_financiamiento.csv` named "(2011-marzo 2026)". It is another file at another host (not downloaded, not compared); its licence is stated for that record only.

What this supports: the file at the Hacienda address is offered under the Libre Uso MX logo, and the original terms of Libre Uso MX were read; they allow copying, adapting and commercial use with citation of the source. What it does not support: any statement from the Hacienda host itself beyond the logo, and the dictionary and metadata PDFs, which were not read. **This is not legal advice**; the library does not redistribute the file (each user downloads it).

How pypemex meets the conditions: it does not alter the figures, it states in the `attribution` column the name of the data set, "SHCP" and the link, the manifest records the download date (`AAAA-MM-DD`), and the README says it is not official and does not represent an official position. The citation line a user should print is: «Ingreso, gasto, financiamiento y resultados (Estadísticas Oportunas de Finanzas Públicas)», SHCP; <URL above>; <date of consultation, from the manifest>.

## 3. Headers, periodicity, units

465,598 rows, 2,599 distinct `CLAVE_DE_CONCEPTO`, years 2011 to 2026, read in blocks of 500,000 rows. Sixteen columns:

`CICLO, MES, CLAVE_DE_CONCEPTO, NOMBRE, TEMA, SUBTEMA, SECTOR, AMBITO, TIPO_DE_INFORMACION, BASE_DE_REGISTRO, UNIDAD_DE_MEDIDA, PERIODO_INICIO, PERIODO_FINAL, FRECUENCIA, DIFUSION, MONTO`

| Column | What it holds in this file |
|---|---|
| `CICLO`, `MES` | year and Spanish month name ("Enero" … "Diciembre"). Varies per row. |
| `CLAVE_DE_CONCEPTO`, `NOMBRE` | the series: key and label. A key has one sector in the whole file (2,599 keys, none in two sectors). |
| `SUBTEMA` | Ingreso (120,932 rows), Gasto (220,690), Financiamiento (87,556), Resultado (36,420). |
| `SECTOR` | 58 values (public sector, federal government, each entity). |
| `MONTO` | the figure; may have decimals (for example 78868922.5) and may be negative (48,027 rows are). |
| `TEMA`, `AMBITO`, `TIPO_DE_INFORMACION`, `BASE_DE_REGISTRO`, `UNIDAD_DE_MEDIDA`, `FRECUENCIA`, `DIFUSION`, `PERIODO_INICIO` | one value in the whole file: "Ingreso Gasto Financiamiento y Resultados", "Federal", "Flujo", "Pagado", "Miles de Pesos", "Mensual", "30 días después del cierre del mes de referencia", "2011-01". |
| `PERIODO_FINAL` | one value too, **but it changes with every release**: "2026-10" today. It is the cut-off date (see section 6). |

- **Periodicity:** monthly flows. Each series has 190 rows (January 2011 to October 2026 = 15 × 12 + 10). The last year is partial: November and December 2026 have 36,809 rows against 39,198 for the other months.
- **Unit:** "Miles de Pesos" (thousands of pesos), base "Pagado" (paid), for every row. pypemex keeps this unit and does not convert.
- **What changes between releases:** `PERIODO_FINAL`, the number of rows (one more month), and possibly past values (the SHCP may revise the months of the current year; not observed: the old project's file and today's are the same bytes).
- Encoding: UTF-8 (read with `utf-8-sig`).

## 4. The keys: what identifies Pemex

The F0 inventory said `XAB`, `XAB21`, `XAB2120`, `XNA0101` and `XAC` were unverified. All five exist and are unique per month, with these labels and sectors:

| Key | `NOMBRE` | `SECTOR` |
|---|---|---|
| `XAB` | Ingresos del Sector Público | Sector Público Federal Presupuestario |
| `XAB21` | Ingresos Petroleros del Sector Público | Sector Público Federal Presupuestario |
| `XAB2120` | Ingresos Petroleros del Gobierno Federal | Sector Público Federal Presupuestario |
| `XNA0101` | Ingresos Presupuestarios del Gobierno Federal | Gobierno Federal Presupuestario |
| `XAC` | Gasto Neto Pagado del Sector Público | Sector Público Federal Presupuestario |

**None of the five identifies Pemex.** They are sector-wide: `XAB21` is *all* petroleum revenue of the public sector (the government's duties plus the income of Pemex), and `XAB` is all budgetary revenue. Pemex has its own sector in the file, `Petróleos Mexicanos (PEMEX)`, with keys that start with `XKC` (for example `XKC0104` "Ingreso de Finanzas Públicas Ingreso Propio (Pemex)", `XKC0130` total spending, `XKC0157` financial cost); the same keys with `XKB` are the rest of the non-financial entities without Pemex. `XKC0104` was checked against a published figure (section 5) and is delivered by the pilot; the other `XKC` series are in the file and readable with `pm.shcp_table(keys=[...])`, but were not checked.

## 5. The pilot and its controls

`pm.shcp_table(keys=None, first_year=2019, last_year=None)` reads the file in blocks and returns the unified long format: one row per series and month, `period_type = "month"` (new value of the schema), `period` "2025-01", `concept` `shcp|<key>`, `original_label` = `NOMBRE`, unit "Miles de Pesos", currency MXN, value as printed. The sector and the base are in `page_or_table`. **The library does not add the twelve months**: the annual figure of the dashboard (I78: "yearly sum of 12 months, paid") is a sum made by the user, so I78 is a `calc` row. The year the file holds only in part (2026, up to October) is marked in `page_or_table` and `frame.attrs["partial_periods"]`, and the call warns.

| Dashboard | Concept | Key | Used as |
|---|---|---|---|
| I78 IngresosPetrolerosSP | petroleum revenue of the public sector | `XAB21` | twelve months added |
| I79 IngresosSectorPublico | revenue of the public sector | `XAB` | twelve months added; the duties-to-revenue % is a division by the user |

Published figures (Cuenta Pública, SHCP, Tomo I, "Ingresos Presupuestarios", table "Ingresos ordinarios del sector público presupuestario", page 4 of each PDF; millions of pesos; the twelve months of the file added by the test and divided by 1,000):

| Series | Year | Published | File | Source |
|---|---|---:|---:|---|
| `XAB21` Petroleros | 2023 | 1,078,964.2 | 1,078,964.174 | Cuenta Pública 2024 |
| | 2024 | 958,914.7 | 958,914.689 | Cuenta Pública 2024 and 2025 |
| | 2025 | 1,221,937.8 | 1,221,937.832 | Cuenta Pública 2025 |
| `XAB` Total | 2023 | 7,039,359.8 | 7,039,359.795 | Cuenta Pública 2024 |
| | 2024 | 7,492,928.9 | 7,492,928.918 | Cuenta Pública 2024 |
| | 2025 | 8,228,666.3 | 8,228,666.278 | Cuenta Pública 2025 |
| `XAB2120` Petroleros, Gobierno Federal | 2023 / 2024 / 2025 | 342,412.0 / 203,942.4 / 239,783.2 | 342,412.038 / 203,942.413 / 239,783.207 | same tables |
| `XNA0101` Gobierno Federal ("Información complementaria") | 2024 / 2025 | 5,529,293.1 / 6,019,025.6 | 5,529,293.076 / 6,019,025.644 | same tables |
| `XKC0104` PEMEX | 2024 / 2025 | 754,972.3 / 982,154.6 | 754,972.277 / 982,154.625 | same tables |

URLs: https://www.cuentapublica.hacienda.gob.mx/work/models/CP/2024/tomo/I/I50.06.IPP.pdf and https://www.cuentapublica.hacienda.gob.mx/work/models/CP/2025/tomo/I/I50.06.IPP.pdf. The PDFs were read with `pdfplumber` from the copy the web-fetch tool left in its own folder; they are not in the repository. An independent third-party figure (CEFP note, based on SHCP: 958,871.1 for 2024) differs by 43.6 million from the Cuenta Pública and the file; it is not used (a different cut of the same year).

Years 2019 to 2022 have no published figure checked here; their control is **equality with the old project's table** `shcp_anual_2019_2025.csv` (a sum of the same file, 35 rows: five series × seven years; the test finds all 35 equal to within 1 thousand pesos, 34 exactly; `XAB` 2022 is 6,602,829,651.5 and the old file stored 6,602,829,651, a rounding). That control is labelled as "equal to the dashboard's file". Note it is the same bytes, so it checks the reading and the sum, not the data.

Tests: `tests/test_shcp.py` (fixture: an extract of 564 rows of six series, 2019 to October 2026, 151 KB; and, when the old project is on the machine, every fixture cell against its full file). Two tests marked `network` do one HEAD and read the cached real file; they never download.

## 6. Update date and how to detect a change

- The data are published about 30 days after the month closes (`DIFUSION`). The SHCP page "Estadísticas Oportunas" (https://presto.hacienda.gob.mx/EstoporLayout/estadisticas.jsp, read in F0-bis) said "Información a Octubre de 2026" and "Última Actualización: 30 Noviembre de 2026"; the HEAD of the file says `Last-Modified` 2026-11-30 20:55:03 GMT, and `PERIODO_FINAL` is "2026-10". Those three agree.
- **Cut-off date** = `PERIODO_FINAL` of the file (`pypemex.extract.shcp.data_through(path)`). **Release date** = `Last-Modified` of the file.
- **Detecting a change costs one HEAD:** `pm.shcp_update_status()` compares the online `Last-Modified` and `Content-Length` with those recorded in the manifest line of the cached file (`version` = `last-modified 2026-11-30T20:55:03Z; 140505067 bytes`) and returns `status` = `not cached`, `unchanged` or `changed`, plus the cached SHA256, the download date and the last month the cached file holds. If it says `changed`, `pm.shcp_table(refresh=True)` downloads the new file (a new manifest line; the SHA256 tells whether the bytes really differ).
- The file is rewritten whole each month: there is no incremental update.
- A layout change is not guessed: a different header, a row with another number of columns, an unknown month, a repeated (key, sector, year, month) or a missing key raises `ShcpFormatError`.

## 7. Not done or not verified

- The dictionary and metadata PDFs were not read (section 1).
- The meaning of the 2,593 other keys was not examined; only the six above are verified and delivered.
- Whether the SHCP revises past months was not observed (one release only).
- The mirror at datos.gob.mx (another file name, licence CC-BY-4.0) was not downloaded or compared with this file.
- The Cuenta Pública figures are of years 2023, 2024 and 2025; the dashboard's 2019 to 2022 rest on the old project's equality only.
