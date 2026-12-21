# BDI catalog (tables of the Pemex Base de Datos Institucional)

The menu of `https://ebdi.pemex.com/bdi/`, read on 2026-12-21 with `pm.pemex_bdi_catalog()` (19 folders, 103 nodes: 86 table entries under `EXTWEB` "Información estadística por proceso" and `DATABR` "Datos Abiertos"). **No table was downloaded to build it**: only the menu (`herramientas.do?action=getChildren`, two requests per folder, at most 1 per second). The third branch of the menu, `DOCINST` (Documentos e Información Institucional), holds documents, not tables, and is not listed. Figures come from Pemex ("Información proporcionada por PEMEX / Information provided by PEMEX"); pypemex is not official.

```python
import pypemex as pm
pm.pemex_bdi_catalog()   # columns: code, title, path, in_tree, read
```

`read` = yes means `pm.pemex_bdi_table(code)` is verified for that code (annual view; see [bdi_discovery.md](bdi_discovery.md)). **For every other code nothing is promised**: the layout was not checked (the ones tried are in the discovery document). Five read codes (INDI01, INDI07, INDI08, INDI09, INDI12) are not in the menu, but their table pages answer; they are listed at the end. `HCSRSV` sits in two folders of the menu and appears twice.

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
