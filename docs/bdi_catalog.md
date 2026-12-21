# BDI catalog (tables of the Pemex Base de Datos Institucional)

The menu of `https://ebdi.pemex.com/bdi/`, read on 2026-12-21 with `pm.pemex_bdi_catalog()` (19 folders, 103 nodes: 86 table entries under `EXTWEB` "Información estadística por proceso" and `DATABR` "Datos Abiertos"). **No table was downloaded to build it**: only the menu (`herramientas.do?action=getChildren`, two requests per folder, at most 1 per second). The third branch of the menu, `DOCINST` (Documentos e Información Institucional), is listed at the end of this page (F20): its leaves open as table pages too. Figures come from Pemex ("Información proporcionada por PEMEX / Information provided by PEMEX"); pypemex is not official.

```python
import pypemex as pm
pm.pemex_bdi_catalog()   # columns: code, title, path, in_tree, read
```

`read` = yes means `pm.pemex_bdi_table(code)` (the **mapped** reader, with concepts) is verified for that code (annual view; see [bdi_discovery.md](bdi_discovery.md)). Since F20 **every table of the menu is also in the raw layer** `pm.pemex_bdi_raw_cells()` (one row per printed figure, nothing mapped), each with a state READ / PARTIAL / NOT READ and its reason in [bdi_coverage.md](bdi_coverage.md): 91 READ, 45 PARTIAL, 0 NOT READ over 136 distinct codes. `read` is still about the mapped reader only. Five read codes (INDI01, INDI07, INDI08, INDI09, INDI12) are not in `EXTWEB`/`DATABR`; since F20 we know they sit in `DOCINST` ("Estadísticas Petroleras"); they are listed at the end. `HCSRSV` sits in two folders of the menu and appears twice.

Totals: 91 rows = 86 menu entries (85 distinct codes) + 5 codes read but not in the menu; 8 read.

## Información estadística por proceso > Petróleos Mexicanos

| Code | Title | Read |
|---|---|---|
| `MESTADOP` | Estadísticas operativas seleccionadas | no |
| `INDI04` | Elaboración de productos petrolíferos | yes |
| `INDI13` | Elaboración de productos petroquímicos | no |
| `INDI05` | Volumen de las ventas internas de productos petrolíferos y gas natural | yes |
| `INDI06` | Valor de las ventas internas de productos petrolíferos y gas natural | yes |
| `INDI14` | Volumen de las ventas internas de productos petroquímicos | no |
| `INDI15` | Valor de las ventas internas de productos petroquímicos | no |
| `IPET22` | Estructura de precios de gasolinas y diesel | no |
| `IPET31` | Estructura de precios de turbosina y combustóleo | no |

## Información estadística por proceso > Exploración y Producción > Reservas, equipos y pozos > Vigente hasta 2001

| Code | Title | Read |
|---|---|---|
| `EQUIPOS01` | Equipos de perforación en operación por región y activo | no |
| `EPERFO01` | Número de pozos perforados por región y activo | no |
| `ETERMIN01` | Número de pozos terminados por región y activo | no |

## Información estadística por proceso > Exploración y Producción > Reservas, equipos y pozos > Vigente a partir de 2002 a 2019

| Code | Title | Read |
|---|---|---|
| `HCSRSV` | Reservas de Hidrocarburos, vigente a partir de 2003 | no |
| `EQUIPOS` | Equipos de perforación en operación por región y activo | no |
| `EPERFO` | Número de pozos perforados por región y activo | no |
| `ETERMIN` | Número de pozos terminados por región y activo | no |

## Información estadística por proceso > Exploración y Producción > Reservas, equipos y pozos > Vigente a partir de 2020 a la fecha

| Code | Title | Read |
|---|---|---|
| `HCSRSV` | Reservas de Hidrocarburos, vigente a partir de 2003 | no |
| `EQPE20` | Equipos de perforación en operación | no |
| `PERF20` | Número de pozos perforados | no |
| `TERM20` | Número de pozos terminados | no |

## Información estadística por proceso > Exploración y Producción > Petróleo crudo > Vigente a partir de 2018 a la fecha

| Code | Title | Read |
|---|---|---|
| `PROCRU18` | Producción de hidrocarburos líquidos por region y activo | no |

## Información estadística por proceso > Exploración y Producción > Gas natural > Vigente 2017

| Code | Title | Read |
|---|---|---|
| `EGASRAI` | Producción de gas natural por región y activo | no |
| `EGASCAM` | Producción de gas natural en campos seleccionados | no |
| `EDISGN` | Producción y distribución de gas natural, vigente a partir de 2009 | no |

## Información estadística por proceso > Exploración y Producción > Gas natural > Vigente a partir de 2018 a la fecha

| Code | Title | Read |
|---|---|---|
| `PRODGASB18` | Producción de gas natural por regiones y activos | no |
| `DISTGAS18` | Producción y distribución de gas natural, vigente de 2018 a 2019 | no |

## Información estadística por proceso > Operaciones Industriales > Sistema Nacional de Refinación

| Code | Title | Read |
|---|---|---|
| `RPROREF` | Proceso de petróleo crudo por refinería | no |
| `RPETROL` | Elaboración de productos petrolíferos | no |
| `GASOTERDI` | Gasolinas terminadas disponibles | no |
| `REPETRE` | Elaboración de productos petrolíferos por refinería | no |
| `RVOLVIN` | Volumen de las ventas internas | no |
| `RVALORI` | Valor de las ventas internas | no |

## Información estadística por proceso > Operaciones Industriales > Complejos Procesadores de Gas

| Code | Title | Read |
|---|---|---|
| `GPROD_G` | Elaboración de productos en complejos procesadores de gas | no |
| `GPROGAC_G` | Proceso de gas y condensados | no |
| `GBALGSE_G` | Balance de gas seco | no |
| `GBALGLP_G` | Balance de gas licuado | no |
| `GVOLVIN_G` | Volumen de ventas internas | no |
| `GVALVIN_G` | Valor de ventas internas | no |

## Información estadística por proceso > Operaciones Industriales > Complejos Petroquímicos

| Code | Title | Read |
|---|---|---|
| `QEPTROQ` | Elaboración de productos petroquímicos | no |
| `QEPTQC` | Elaboración de productos petroquímicos por complejo | no |
| `QVOLVIN` | Volumen de las ventas internas | no |
| `QVALORI` | Valor de las ventas internas | no |

## Información estadística por proceso > Comercio Internacional

| Code | Title | Read |
|---|---|---|
| `IVOLXCO` | Volumen de las exportaciones de petróleo crudo por destino geográfico | no |
| `IVALXCO` | Valor de las exportaciones de petróleo crudo por destino geográfico | no |
| `IPREXCO` | Precio de las exportaciones de petróleo crudo por destino geográfico | no |
| `IVOLXPA` | Volumen de las exportaciones de petróleo crudo por país de destino | no |
| `IVOLXPP` | Volumen del comercio exterior de productos petrolíferos y gas natural | no |
| `IVALXPT` | Valor del comercio exterior de productos petrolíferos y gas natural | no |
| `IVOLXPQ` | Volumen del comercio exterior de productos petroquímicos | no |
| `IVALXPQ` | Valor del comercio exterior de productos petroquímicos | no |
| `IVOLUX` | Volumen del comercio exterior de hidrocarburos y sus derivados | no |
| `IVALORX` | Valor del comercio exterior de hidrocarburos y sus derivados | no |

## Información estadística por proceso > Visitas a eBDI

| Code | Title | Read |
|---|---|---|
| `NVISWEB` | Número de visitas a las páginas de eBDI | no |

## Datos Abiertos

| Code | Title | Read |
|---|---|---|
| `DAESOPS` | Estadísticas operativas seleccionadas | no |
| `DAELPROPGL` | Elaboración de productos petrolíferos y gas licuado | no |
| `DAELPROPQS` | Elaboración de productos petroquímicos | no |
| `DAVOVIPPGL` | Volumen de las ventas internas de productos petrolíferos y gas licuado | no |
| `DAVAVIPPGL` | Valor de las ventas internas de productos petrolíferos y gas licuado | no |
| `DAVOVIPPQ` | Volumen de las ventas internas de productos petroquímicos | no |
| `DAVAVIPPQ` | Valor de las ventas internas de productos petroquímicos | no |
| `DAVOEXPCDG` | Volumen de las exportaciones de petróleo crudo por destino geográfico | no |
| `DAVAEXPCDG` | Valor de las exportaciones de petróleo crudo por destino geográfico | no |
| `DAPREXPCDG` | Precio de las exportaciones de petróleo crudo por destino geográfico | no |
| `DAVACEPPGN` | Valor del comercio exterior de productos petrolíferos y gas licuado | no |
| `DAVOCEPPGN` | Volumen del comercio exterior de productos petrolíferos y gas licuado | no |
| `DAVOCEPP` | Volumen del comercio exterior de productos petroquímicos | no |
| `DAVACEPP` | Valor del comercio exterior de productos petroquímicos | no |
| `DAVACEHCD` | Valor del comercio exterior de hidrocarburos y sus derivados | no |
| `DAVOCEHCD` | Volumen del comercio exterior de hidrocarburos y sus derivados | no |
| `DAPROC` | Producción de hidrocarburos líquidos | no |
| `DAPROGN` | Producción de gas natural | no |
| `DANPZST` | Número de pozos terminados | no |
| `DAPRCCREF` | Proceso de petróleo crudo por refinería | no |
| `DAELPRPPR` | Elaboración de productos petrolíferos en el Sistema Nacional de Refinación | no |
| `DAELPRPQPR` | Elaboración de productos petroquímicos en el Sistema Nacional de Refinación | no |
| `DAVAVIPR` | Valor de las ventas internas de productos petrolíferos elaborados en el Sistema Nacional de Refinación | no |
| `DAVOVIPR` | Volumen de ventas internas de productos petrolíferos elaborados en el Sistema Nacional de Refinación | no |
| `DABALDIVPR` | Balanza de divisas de productos petrolíferos | no |
| `DAELPRCPG` | Elaboración de productos en Complejos Procesadores de Gas | no |
| `DAPRGCOCPG` | Proceso de gas y condensados en Complejos Procesadores de Gas | no |
| `DAVAVIPGPB` | Valor de ventas internas de productos elaborados en los Complejos Procesadores de Gas | no |
| `DABADIPGPB` | Balanza de divisas de productos elaborados en los Complejos Procesadores de Gas | no |
| `DAELPRPQPQ` | Elaboracion de productos petroquimicos en Complejos Petroquimicos | no |
| `DAVAVIPPQO` | Valor de las ventas internas de productos petroquímicos elaborados en los Complejos Petroquimicos | no |
| `DAVOVIPPQO` | Volumen de las ventas internas de productos petroquímicos elaborados en los Complejos Petroquimicos | no |
| `DABALDIPPQ` | Balanza de divisas de productos elaborados en Complejos Petroquimicos | no |

## Read by the library but not listed in the menu

| Code | Title | Read |
|---|---|---|
| `INDI01` | Producción de hidrocarburos líquidos | yes |
| `INDI07` | Volumen de las exportaciones de petróleo crudo | yes |
| `INDI08` | Valor de las exportaciones de petróleo crudo | yes |
| `INDI09` | Precio promedio de exportación de petróleo crudo | yes |
| `INDI12` | Volumen de las importaciones de productos petrolíferos, gas natural y petroquímicos | yes |

## Documentos e Información Institucional (`DOCINST`), added in F20

The third branch of the menu was listed with `pm.pemex_bdi_documents()` (64 nodes: 6 folders and 58 leaves; two requests per folder, nothing downloaded to build the list). The name says "documents", but the site treats every leaf as the others: `js/dist/tree.js` sends a leaf to `bdiController.do?action=cuadro&cvecua=<id>`, the same table page. So they are tables, and F20 read them like the rest (state per table in [bdi_coverage.md](bdi_coverage.md)). Folders: *Anuario Estadístico* (Petróleos Mexicanos consolidado, Exploración y Extracción, Operaciones Industriales, Comercio Internacional: 43 leaves) and *Estadísticas Petroleras* (`INDI01`-`INDI15`: 15 leaves). Seven of the 58 codes (`INDI04`, `INDI05`, `INDI06`, `INDI13`, `INDI14`, `INDI15`, `DISTGAS18`) also sit under `EXTWEB`/`DATABR`; the other 51 are listed only here: the 5 codes the library reads (`INDI01`, `INDI07`, `INDI08`, `INDI09`, `INDI12`), `INDI02`, `INDI03`, `INDI10` and `INDI11` (not mapped), and the Anuario tables.

`pm.pemex_bdi_catalog(include_docinst=True)` adds these leaves (144 rows).

| Code | Title | Folder | Also in `EXTWEB`/`DATABR` |
|---|---|---|---|
| `AEPSPMX1` | Estadísticas operativas seleccionadas. | Anuario Estadístico > Petróleos Mexicanos (consolidado) | no |
| `AEPSPMX2A` | Protección Ambiental | Anuario Estadístico > Petróleos Mexicanos (consolidado) | no |
| `AEPSPMX3` | Recursos humanos | Anuario Estadístico > Petróleos Mexicanos (consolidado) | no |
| `AEPSPMX4` | Elaboración de productos petroquímicos | Anuario Estadístico > Petróleos Mexicanos (consolidado) | no |
| `AEPSPMX5` | Elaboración de productos petroquímicos por centro de trabajo | Anuario Estadístico > Petróleos Mexicanos (consolidado) | no |
| `RSVREG` | Reservas y producción de hidrocarburos totales | Anuario Estadístico > Exploración y Extracción | no |
| `RSVANL` | Reservas de hidrocarburos | Anuario Estadístico > Exploración y Extracción | no |
| `AEPSPEP3` | Perforación de pozos y explotación de campos | Anuario Estadístico > Exploración y Extracción | no |
| `AEPAPEP4` | Perforación de pozos | Anuario Estadístico > Exploración y Extracción | no |
| `AEPSPEP5` | Produccion de hidrocarburos liquidos por region y activo | Anuario Estadístico > Exploración y Extracción | no |
| `AEPSPEP6` | Produccion de hidrocarburos liquidos por region y tipo | Anuario Estadístico > Exploración y Extracción | no |
| `AEPSPEP7` | Producción de petróleo crudo en campos seleccionados | Anuario Estadístico > Exploración y Extracción | no |
| `ASIGSELC` | Producción de hidrocarburos líquidos en asignaciones seleccionadas | Anuario Estadístico > Exploración y Extracción | no |
| `AEPSPEP8` | Producción de gas natural por región y activo | Anuario Estadístico > Exploración y Extracción | no |
| `AEPSPEP9` | Producción de gas natural en campos seleccionados | Anuario Estadístico > Exploración y Extracción | no |
| `ASIGSELG` | Producción de gas en asignaciones seleccionadas | Anuario Estadístico > Exploración y Extracción | no |
| `AEPSPEP10` | Producción de gas natural por tipo en campos seleccionados | Anuario Estadístico > Exploración y Extracción | no |
| `AEPSPEP11` | Produccion de hidrocarburos liquidos y gas natural por entidad federativa | Anuario Estadístico > Exploración y Extracción | no |
| `AEPSPEP13` | Distribución de gas natural | Anuario Estadístico > Exploración y Extracción | no |
| `DISTGAS18` | Distribución de gas natural (válido a partir de 2018) | Anuario Estadístico > Exploración y Extracción | yes |
| `AEPSTRI1` | Capacidad de proceso en plantas de gas | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI2` | Proceso de gas y condensados por complejo | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI3` | Balance de gas natural seco | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI4` | Elaboración de productos en complejos procesadores de gas | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI5` | Capacidad de proceso en refinerías | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI5A` | Capacidad de proceso por refinería | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI6` | Elaboración de productos en refinerías | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI7` | Proceso de crudo y elaboración de productos petrolíferos por refinería | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI8` | Capacidad por complejo petroquímico | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI9` | Elaboracion de Petroquimicos por centro de trabajo | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI10` | Volumen de ventas internas | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI11` | Valor de ventas internas | Anuario Estadístico > Operaciones Industriales | no |
| `AEPSTRI12` | Estaciones de servicio por entidad federativa | Anuario Estadístico > Operaciones Industriales | no |
| `ANE33BZ` | Volumen del comercio exterior de hidrocarburos y sus derivados | Anuario Estadístico > Comercio Internacional | no |
| `ANE33AZ` | Valor del comercio exterior de hidrocarburos y sus derivados | Anuario Estadístico > Comercio Internacional | no |
| `ANE35BZ` | Volumen de las exportaciones de petróleo crudo por destino geográfico | Anuario Estadístico > Comercio Internacional | no |
| `ANE35AZ` | Valor de las exportaciones de petróleo crudo por destino geográfico | Anuario Estadístico > Comercio Internacional | no |
| `ANE37Z` | Precio promedio del petróleo crudo exportado | Anuario Estadístico > Comercio Internacional | no |
| `ANE38Z` | Precio promedio del petróleo crudo exportado por destino geográfico | Anuario Estadístico > Comercio Internacional | no |
| `ANE39BX` | Volumen del comercio exterior de productos petrolíferos y otros | Anuario Estadístico > Comercio Internacional | no |
| `ANE39AX` | Valor del comercio exterior de productos petrolíferos y otros | Anuario Estadístico > Comercio Internacional | no |
| `ANE42Y` | Volumen del comercio exterior de petroquímicos | Anuario Estadístico > Comercio Internacional | no |
| `ANE41Y` | Valor del comercio exterior de petroquímicos | Anuario Estadístico > Comercio Internacional | no |
| `INDI01` | Producción de hidrocarburos líquidos (Estructura por tipo vigente a partir de 2004, con información desde 2002) | Estadísticas Petroleras | no |
| `INDI02` | Producción de gas natural | Estadísticas Petroleras | no |
| `INDI03` | Proceso de gas y fraccionamiento de líquidos | Estadísticas Petroleras | no |
| `INDI04` | Elaboración de productos petrolíferos | Estadísticas Petroleras | yes |
| `INDI05` | Volumen de las ventas internas de productos petrolíferos y gas natural | Estadísticas Petroleras | yes |
| `INDI06` | Valor de las ventas internas de productos petrolíferos y gas natural | Estadísticas Petroleras | yes |
| `INDI07` | Volumen de las exportaciones de petróleo crudo | Estadísticas Petroleras | no |
| `INDI08` | Valor de las exportaciones de petróleo crudo | Estadísticas Petroleras | no |
| `INDI09` | Precio promedio de exportación de petróleo crudo | Estadísticas Petroleras | no |
| `INDI10` | Valor del comercio exterior de hidrocarburos y sus derivados | Estadísticas Petroleras | no |
| `INDI11` | Volumen de las exportaciones de productos petrolíferos, gas natural y petroquímicos | Estadísticas Petroleras | no |
| `INDI12` | Volumen de las importaciones de productos petrolíferos, gas natural y petroquímicos | Estadísticas Petroleras | no |
| `INDI13` | Elaboración de productos petroquímicos | Estadísticas Petroleras | yes |
| `INDI14` | Volumen de las ventas internas de productos petroquímicos | Estadísticas Petroleras | yes |
| `INDI15` | Valor de las ventas internas de productos petroquímicos | Estadísticas Petroleras | yes |

