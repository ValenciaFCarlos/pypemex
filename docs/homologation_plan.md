# Homologation plan (F27)

Read with `python tools/homologation_plan.py` over the repository cache, before any new concept of F27. A cell is *open* when no concept takes it (`pm.coverage()` counts the same cells). Topics are the ones a user searches first; a topic is a grouping for this plan and the coverage report, not a concept (`pypemex.catalog.topics`). Within each topic the tables are ordered by open cells.

## Priority: topics by open cells

| # | Topic | BDI tables | BDI cells | BDI open | Annex tables | Annex cells | Annex open |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `production` | 35 | 29,882 | 29,595 | 18 | 19,161 | 18,239 |
| 2 | `revenue` | 11 | 5,158 | 4,723 | 15 | 34,254 | 30,789 |
| 3 | `refining_gasoline` | 45 | 28,935 | 28,066 | 4 | 4,900 | 4,596 |
| 4 | `trade` | 38 | 14,391 | 13,261 | 2 | 3,736 | 3,584 |
| 5 | `other` | 4 | 2,655 | 2,655 | 12 | 12,285 | 12,075 |
| 6 | `reserves` | 3 | 5,474 | 5,474 | 0 | 0 | 0 |
| 7 | `cash_flow` | 0 | 0 | 0 | 1 | 5,775 | 5,312 |
| 8 | `debt` | 0 | 0 | 0 | 11 | 6,691 | 5,073 |
| 9 | `financial_position` | 0 | 0 | 0 | 4 | 4,821 | 4,567 |
| 10 | `taxes_duties` | 0 | 0 | 0 | 2 | 2,225 | 1,958 |

## `debt`: Short- and long-term debt: financial debt, maturities, currency exposure, interest, derivatives

Annex tables (all 24 default workbooks):

| Table title | Workbooks | Cells | Open |
|---|---:|---:|---:|
| Instrumentos financieros derivados | 23 | 3,030 | 2,922 |
| Intereses a cargo e intereses a favor | 19 | 1,600 | 1,084 |
| Deuda financiera consolidada total | 19 | 477 | 315 |
| Exposición del principal de la deuda | 4 | 134 | 134 |
| Resultado integral de financiamiento | 3 | 120 | 120 |
| Exposición del principal de la deuda financiera | 19 | 478 | 114 |
| Perfil de vencimientos de la deuda | 4 | 104 | 104 |
| Deuda consolidada total | 4 | 100 | 100 |
| Perfil de vencimientos de la deuda financiera | 19 | 563 | 95 |
| Rendimiento (costo) financiero | 1 | 70 | 70 |
| Duración promedio de la exposición del principal de la deuda | 1 | 15 | 15 |

## `cash_flow`: Cash flow statement

Annex tables (all 24 default workbooks):

| Table title | Workbooks | Cells | Open |
|---|---:|---:|---:|
| Estados consolidados de flujo de efectivo | 23 | 5,775 | 5,312 |

## `revenue`: Income statement, sales revenue, costs and expenses, EBITDA, financial ratios, segments

BDI tables (code, cells, open cells):

| Code | Title | Cells | Open | Unit as printed |
|---|---|---:|---:|---|
| `AEPSTRI11` | Valor de ventas internas | 1,289 | 1,289 | millones de pesos |
| `RVALORI` | Valor de las ventas internas | 902 | 902 | millones de pesos |
| `QVALORI` | Valor de las ventas internas | 505 | 505 | millones de pesos |
| `DAVAVIPR` | Valor de las ventas internas de productos petrolíferos elaborados en el Sistema Nacional de Refinación | 343 | 343 | millones de pesos |
| `DAVAVIPPQO` | Valor de las ventas internas de productos petroquímicos elaborados en los Complejos Petroquimicos | 327 | 327 | millones de pesos |
| `INDI15` | Valor de las ventas internas de productos petroquímicos | 327 | 327 | millones de pesos |
| `DAVAVIPPQ` | Valor de las ventas internas de productos petroquímicos | 327 | 327 | millones de pesos |
| `DAVAVIPPGL` | Valor de las ventas internas de productos petrolíferos y gas licuado | 259 | 259 | millones de pesos |
| `DAVAVIPGPB` | Valor de ventas internas de productos elaborados en los Complejos Procesadores de Gas | 222 | 222 | millones de pesos |
| `GVALVIN_G` | Valor de ventas internas | 222 | 222 | millones de pesos |
| `INDI06` | Valor de las ventas internas de productos petrolíferos y gas natural | 435 | 0 | millones de pesos |

Annex tables (all 24 default workbooks):

| Table title | Workbooks | Cells | Open |
|---|---:|---:|---:|
| Información por segmentos | 18 | 12,259 | 11,264 |
| Estado de resultados consolidado | 23 | 6,358 | 4,920 |
| Ingresos por ventas y servicios | 23 | 4,306 | 4,200 |
| Costos y gastos de operación | 23 | 3,078 | 2,854 |
| Business Segment Information | 4 | 2,799 | 2,517 |
| Reconciliación de los ingresos antes de intereses, impuestos, depreciación y amortización | 22 | 1,834 | 1,728 |
| Información por Segmentos | 1 | 931 | 841 |
| Tipos de cambio y precios de referencias promedio | 18 | 817 | 753 |
| Indicadores financieros seleccionados | 23 | 719 | 673 |
| Indicadores financieros | 23 | 672 | 616 |
| Indicadores seleccionados | 23 | 289 | 237 |
| Reconciliación de los ingresos antes de intereses, impuestos, depreciación, amortización, deterioro, y costo neto de beneficios a empleados | 1 | 80 | 74 |
| EBITDA anual 2012-2017 | 1 | 72 | 72 |
| Otros resultados integrales | 1 | 30 | 30 |
| Rendimiento (pérdida) neto ajustado | 1 | 10 | 10 |

## `taxes_duties`: Taxes and duties (ISR, DUC, DEXTH, DEXPH, Derecho petrolero del bienestar)

Annex tables (all 24 default workbooks):

| Table title | Workbooks | Cells | Open |
|---|---:|---:|---:|
| Impuestos y derechos | 21 | 1,957 | 1,690 |
| Impuestos, derechos y aprovechamientos | 2 | 268 | 268 |

## `production`: Crude oil and natural gas production, wells, rigs, seismic

BDI tables (code, cells, open cells):

| Code | Title | Cells | Open | Unit as printed |
|---|---|---:|---:|---|
| `ASIGSELG` | Producción de gas en asignaciones seleccionadas | 2,902 | 2,902 | millones de pies cúbicos diarios |
| `MESTADOP` | Estadísticas operativas seleccionadas | 2,508 | 2,508 | MMpcd; Mbpced; Mt |
| `AEPSPMX1` | Estadísticas operativas seleccionadas. | 2,126 | 2,126 | MMpcd; Mbpced; Mt |
| `EGASCAM` | Producción de gas natural en campos seleccionados | 1,792 | 1,792 | millones de pies cúbicos diarios |
| `AEPSPEP9` | Producción de gas natural en campos seleccionados | 1,792 | 1,792 | millones de pies cúbicos diarios |
| `EGASRAI` | Producción de gas natural por región y activo | 1,177 | 1,177 | millones de pies cúbicos diarios |
| `DAESOPS` | Estadísticas operativas seleccionadas | 1,120 | 1,120 | MMpcd; Mbpced; Mt |
| `AEPSPEP11` | Produccion de hidrocarburos liquidos y gas natural por entidad federativa | 1,117 | 1,117 | MMpcd; miles de barriles diarios |
| `AEPSPEP7` | Producción de petróleo crudo en campos seleccionados | 1,020 | 1,020 | miles de barriles diarios |
| `AEPSPEP10` | Producción de gas natural por tipo en campos seleccionados | 1,000 | 1,000 | millones de pies cúbicos diarios |
| `EQUIPOS` | Equipos de perforación en operación por región y activo | 929 | 929 | número de equipos promedio |
| `ETERMIN` | Número de pozos terminados por región y activo | 798 | 798 | pozos |
| `EPERFO` | Número de pozos perforados por región y activo | 795 | 795 | pozos |
| `AEPSPEP8` | Producción de gas natural por región y activo | 772 | 772 | millones de pies cúbicos diarios |
| `ASIGSELC` | Producción de hidrocarburos líquidos en asignaciones seleccionadas | 765 | 765 | miles de barriles diarios |
| `DISTGAS18` | Distribución de gas natural (válido a partir de 2018) | 677 | 677 | millones de pies cúbicos diarios |
| `EQUIPOS01` | Equipos de perforación en operación por región y activo | 670 | 670 | equipos |
| `AEPSPEP13` | Distribución de gas natural | 659 | 659 | millones de pies cúbicos diarios |
| `EDISGN` | Producción y distribución de gas natural, vigente a partir de 2009 | 659 | 659 | millones de pies cúbicos diarios |
| `ETERMIN01` | Número de pozos terminados por región y activo | 656 | 656 | pozos |
| `EPERFO01` | Número de pozos perforados por región y activo | 647 | 647 | pozos |
| `AEPAPEP4` | Perforación de pozos | 640 | 640 | pozos |
| `PRODGASB18` | Producción de gas natural por regiones y activos | 623 | 623 | millones de pies cúbicos diarios |
| `EQPE20` | Equipos de perforación en operación | 603 | 603 | equipos |
| `PERF20` | Número de pozos perforados | 588 | 588 | pozos |
| `TERM20` | Número de pozos terminados | 587 | 587 | pozos |
| `AEPSPEP3` | Perforación de pozos y explotación de campos | 572 | 572 | Mbpced; pozos |
| `PROCRU18` | Producción de hidrocarburos líquidos por region y activo | 493 | 493 | miles de barriles diarios |
| `AEPSPEP5` | Produccion de hidrocarburos liquidos por region y activo | 421 | 421 | miles de barriles diarios |
| `INDI02` | Producción de gas natural | 191 | 191 | millones de pies cúbicos diarios |
| `AEPSPEP6` | Produccion de hidrocarburos liquidos por region y tipo | 185 | 185 | miles de barriles diarios |
| `DAPROC` | Producción de hidrocarburos líquidos | 37 | 37 | miles de barriles diarios |
| `DAPROGN` | Producción de gas natural | 37 | 37 | millones de pies cúbicos diarios |
| `DANPZST` | Número de pozos terminados | 37 | 37 | pozos |
| `INDI01` | Producción de hidrocarburos líquidos (Estructura por tipo vigente a partir de 2004, con información desde 2002) | 287 | 0 | miles de barriles diarios |

Annex tables (all 24 default workbooks):

| Table title | Workbooks | Cells | Open |
|---|---:|---:|---:|
| Producción de gas natural por activo integral | 22 | 6,895 | 6,605 |
| Principales estadísticas de producción | 23 | 2,036 | 1,960 |
| Producción de crudo por bloques | 9 | 1,908 | 1,788 |
| Equipos de perforación en operación promedio | 22 | 1,820 | 1,744 |
| Producción de hidrocarburos líquidos por bloques | 5 | 1,024 | 984 |
| Pozos terminados y en operación | 22 | 1,008 | 932 |
| Producción de crudo por activo | 4 | 868 | 868 |
| Producción de gas natural y envío de gas a la atmósfera | 23 | 782 | 706 |
| Producción de crudo por tipo | 18 | 700 | 642 |
| Producción de crudo por activo integral | 2 | 476 | 476 |
| PEMEX Producción de crudo por activo | 2 | 426 | 426 |
| Producción de gas por Subdirección y Activos | 1 | 336 | 322 |
| Información sísmica | 20 | 274 | 210 |
| Producción de crudo por Subdirección y Activos | 1 | 224 | 210 |
| Producción de hidrocarburos líquidos por tipo | 5 | 198 | 180 |
| Equipo y pozos en operación | 1 | 152 | 152 |
| Pozos terminados | 1 | 24 | 24 |
| Activo Integral Cantarell | 1 | 10 | 10 |

## `refining_gasoline`: Refining, fuels (gasoline, diesel, jet fuel, LPG), processing, domestic sales volume

BDI tables (code, cells, open cells):

| Code | Title | Cells | Open | Unit as printed |
|---|---|---:|---:|---|
| `REPETRE` | Elaboración de productos petrolíferos por refinería | 4,918 | 4,918 | miles de barriles diarios |
| `QEPTQC` | Elaboración de productos petroquímicos por complejo | 2,100 | 2,100 | miles de toneladas |
| `QEPTROQ` | Elaboración de productos petroquímicos | 1,755 | 1,755 | miles de toneladas |
| `AEPSTRI5A` | Capacidad de proceso por refinería | 1,699 | 1,699 | miles de barriles diarios |
| `AEPSTRI10` | Volumen de ventas internas | 1,402 | 1,402 | MMpcd; Mt; miles de barriles diarios |
| `RPETROL` | Elaboración de productos petrolíferos | 1,347 | 1,347 | Mt; miles de barriles diarios |
| `RVOLVIN` | Volumen de las ventas internas | 1,080 | 1,080 | Mt; metros cúbicos |
| `RPROREF` | Proceso de petróleo crudo por refinería | 987 | 987 | miles de barriles diarios |
| `AEPSPMX5` | Elaboración de productos petroquímicos por centro de trabajo | 838 | 838 | miles de toneladas |
| `AEPSTRI6` | Elaboración de productos en refinerías | 831 | 831 | Mt; miles de barriles diarios |
| `AEPSTRI2` | Proceso de gas y condensados por complejo | 735 | 735 | Mbd; millones de pies cúbicos diarios |
| `AEPSTRI7` | Proceso de crudo y elaboración de productos petrolíferos por refinería | 662 | 662 | miles de barriles diarios |
| `GBALGLP_G` | Balance de gas licuado | 633 | 633 | Mb; Miles de barriles diarios |
| `AEPSTRI12` | Estaciones de servicio por entidad federativa | 571 | 571 | número |
| `GBALGSE_G` | Balance de gas seco | 550 | 550 | millones de pies cúbicos diarios |
| `IPET22` | Estructura de precios de gasolinas y diesel | 507 | 507 | pesos por litro |
| `IPET31` | Estructura de precios de turbosina y combustóleo | 494 | 494 | pesos por litro |
| `QVOLVIN` | Volumen de las ventas internas | 461 | 461 | miles de toneladas |
| `DAELPRPPR` | Elaboración de productos petrolíferos en el Sistema Nacional de Refinación | 431 | 431 | miles de barriles diarios |
| `AEPSTRI3` | Balance de gas natural seco | 426 | 426 | millones de pies cúbicos diarios |
| `INDI13` | Elaboración de productos petroquímicos | 385 | 385 | miles de toneladas |
| `DAELPROPQS` | Elaboración de productos petroquímicos | 385 | 385 | miles de toneladas |
| `DAELPRPQPQ` | Elaboracion de productos petroquimicos en Complejos Petroquimicos | 381 | 381 | miles de toneladas |
| `DAVOVIPR` | Volumen de ventas internas de productos petrolíferos elaborados en el Sistema Nacional de Refinación | 366 | 366 | Mt; miles de barriles diarios |
| `DAELPROPGL` | Elaboración de productos petrolíferos y gas licuado | 349 | 349 | miles de barriles diarios |
| `DAVOVIPPGL` | Volumen de las ventas internas de productos petrolíferos y gas licuado | 349 | 349 | miles de barriles diarios |
| `DAVOVIPPQ` | Volumen de las ventas internas de productos petroquímicos | 327 | 327 | miles de toneladas |
| `INDI14` | Volumen de las ventas internas de productos petroquímicos | 327 | 327 | miles de toneladas |
| `INDI03` | Proceso de gas y fraccionamiento de líquidos | 327 | 327 |  |
| `DAVOVIPPQO` | Volumen de las ventas internas de productos petroquímicos elaborados en los Complejos Petroquimicos | 327 | 327 | miles de toneladas |
| `AEPSTRI8` | Capacidad por complejo petroquímico | 312 | 312 | miles de toneladas |
| `AEPSTRI4` | Elaboración de productos en complejos procesadores de gas | 309 | 309 | MMpcd; Mt; miles de barriles diarios |
| `AEPSTRI5` | Capacidad de proceso en refinerías | 291 | 291 | Mt; miles de barriles diarios |
| `GPROGAC_G` | Proceso de gas y condensados | 253 | 253 | MMpcd; Mbd; millones de pies cúbicos diarios |
| `GVOLVIN_G` | Volumen de ventas internas | 215 | 215 | MMpcd; Mbd; Mt |
| `AEPSTRI1` | Capacidad de proceso en plantas de gas | 189 | 189 | Mbd; millones de pies cúbicos diarios |
| `DAELPRCPG` | Elaboración de productos en Complejos Procesadores de Gas | 146 | 146 | MMpcd |
| `GPROD_G` | Elaboración de productos en complejos procesadores de gas | 146 | 146 | MMpcd; miles de barriles diarios |
| `AEPSPMX4` | Elaboración de productos petroquímicos | 83 | 83 | miles de toneladas |
| `DAPRGCOCPG` | Proceso de gas y condensados en Complejos Procesadores de Gas | 74 | 74 | MMpcd; Mbd |
| `DAELPRPQPR` | Elaboración de productos petroquímicos en el Sistema Nacional de Refinación | 37 | 37 | Mt |
| `DAPRCCREF` | Proceso de petróleo crudo por refinería | 37 | 37 | miles de barriles diarios |
| `GASOTERDI` | Gasolinas terminadas disponibles | 24 | 24 | miles de barriles diarios |
| `INDI05` | Volumen de las ventas internas de productos petrolíferos y gas natural | 525 | 0 | miles de barriles diarios |
| `INDI04` | Elaboración de productos petrolíferos | 344 | 0 | miles de barriles diarios |

Annex tables (all 24 default workbooks):

| Table title | Workbooks | Cells | Open |
|---|---:|---:|---:|
| Volumen de ventas en el país | 23 | 1,584 | 1,508 |
| Producción de petrolíferos | 23 | 1,272 | 1,196 |
| Proceso de gas natural y producción | 23 | 1,056 | 980 |
| Proceso de crudo | 23 | 988 | 912 |

## `trade`: Exports and imports (volume, value, price)

BDI tables (code, cells, open cells):

| Code | Title | Cells | Open | Unit as printed |
|---|---|---:|---:|---|
| `ANE39BX` | Volumen del comercio exterior de productos petrolíferos y otros | 1,047 | 1,047 | miles de barriles diarios |
| `ANE39AX` | Valor del comercio exterior de productos petrolíferos y otros | 870 | 870 | millones de dólares |
| `IVOLXPP` | Volumen del comercio exterior de productos petrolíferos y gas natural | 788 | 788 | miles de barriles diarios |
| `IVALXPT` | Valor del comercio exterior de productos petrolíferos y gas natural | 742 | 742 | millones de dólares |
| `ANE38Z` | Precio promedio del petróleo crudo exportado por destino geográfico | 625 | 625 | dólares por barril |
| `IPREXCO` | Precio de las exportaciones de petróleo crudo por destino geográfico | 623 | 623 | dólares por barril |
| `ANE35AZ` | Valor de las exportaciones de petróleo crudo por destino geográfico | 541 | 541 | millones de dólares |
| `IVOLXCO` | Volumen de las exportaciones de petróleo crudo por destino geográfico | 541 | 541 | miles de barriles diarios |
| `IVALXCO` | Valor de las exportaciones de petróleo crudo por destino geográfico | 541 | 541 | millones de dólares |
| `ANE35BZ` | Volumen de las exportaciones de petróleo crudo por destino geográfico | 541 | 541 | miles de barriles diarios |
| `IVOLXPQ` | Volumen del comercio exterior de productos petroquímicos | 495 | 495 | miles de toneladas |
| `IVALORX` | Valor del comercio exterior de hidrocarburos y sus derivados | 494 | 494 | millones de dólares |
| `ANE33AZ` | Valor del comercio exterior de hidrocarburos y sus derivados | 494 | 494 | millones de dólares |
| `IVALXPQ` | Valor del comercio exterior de productos petroquímicos | 494 | 494 | millones de dólares |
| `DAVACEHCD` | Valor del comercio exterior de hidrocarburos y sus derivados | 473 | 473 | millones de dolares |
| `ANE42Y` | Volumen del comercio exterior de petroquímicos | 437 | 437 | miles de toneladas |
| `ANE41Y` | Valor del comercio exterior de petroquímicos | 436 | 436 | millones de dólares |
| `ANE33BZ` | Volumen del comercio exterior de hidrocarburos y sus derivados | 413 | 413 | MMpcd; Mt; miles de barriles diarios |
| `IVOLUX` | Volumen del comercio exterior de hidrocarburos y sus derivados | 413 | 413 | miles de barriles diarios |
| `DAVOCEHCD` | Volumen del comercio exterior de hidrocarburos y sus derivados | 373 | 373 | MMpcd; Mt; miles de barriles diarios |
| `INDI10` | Valor del comercio exterior de hidrocarburos y sus derivados | 328 | 328 | millones de dólares |
| `INDI11` | Volumen de las exportaciones de productos petrolíferos, gas natural y petroquímicos | 248 | 248 | MMpcd; Mt; miles de barriles diarios |
| `ANE37Z` | Precio promedio del petróleo crudo exportado | 183 | 183 | dólares por barril |
| `DAPREXPCDG` | Precio de las exportaciones de petróleo crudo por destino geográfico | 154 | 154 | dolares por barril |
| `DAVOEXPCDG` | Volumen de las exportaciones de petróleo crudo por destino geográfico | 154 | 154 | miles de barriles diarios |
| `DAVAEXPCDG` | Valor de las exportaciones de petróleo crudo por destino geográfico | 154 | 154 | millones de dolares |
| `DABADIPGPB` | Balanza de divisas de productos elaborados en los Complejos Procesadores de Gas | 111 | 111 | millones de dolares |
| `DABALDIVPR` | Balanza de divisas de productos petrolíferos | 111 | 111 | millones de dolares |
| `DAVOCEPPGN` | Volumen del comercio exterior de productos petrolíferos y gas licuado | 104 | 104 | miles de barriles diarios |
| `DABALDIPPQ` | Balanza de divisas de productos elaborados en Complejos Petroquimicos | 74 | 74 | millones de dolares |
| `DAVOCEPP` | Volumen del comercio exterior de productos petroquímicos | 74 | 74 | miles de toneladas |
| `DAVACEPPGN` | Valor del comercio exterior de productos petrolíferos y gas licuado | 74 | 74 | millones de dolares |
| `DAVACEPP` | Valor del comercio exterior de productos petroquímicos | 74 | 74 | millones de dolares |
| `IVOLXPA` | Volumen de las exportaciones de petróleo crudo por país de destino | 37 | 37 | miles de barriles diarios |
| `INDI12` | Volumen de las importaciones de productos petrolíferos, gas natural y petroquímicos | 349 | 0 | MMpcd; Mt; miles de barriles diarios |
| `INDI07` | Volumen de las exportaciones de petróleo crudo | 263 | 0 | miles de barriles diarios |
| `INDI08` | Valor de las exportaciones de petróleo crudo | 261 | 0 | millones de dólares |
| `INDI09` | Precio promedio de exportación de petróleo crudo | 257 | 0 | dólares por barril |

Annex tables (all 24 default workbooks):

| Table title | Workbooks | Cells | Open |
|---|---:|---:|---:|
| Volumen de exportaciones | 23 | 2,087 | 2,011 |
| Volumen de importaciones | 23 | 1,649 | 1,573 |

## `reserves`: Hydrocarbon reserves

BDI tables (code, cells, open cells):

| Code | Title | Cells | Open | Unit as printed |
|---|---|---:|---:|---|
| `RSVANL` | Reservas de hidrocarburos | 2,368 | 2,368 | MMMpc; MMb; MMbpce |
| `HCSRSV` | Reservas de Hidrocarburos, vigente a partir de 2003 | 2,358 | 2,358 | MMMpc; MMb; MMbpce |
| `RSVREG` | Reservas y producción de hidrocarburos totales | 748 | 748 | millones de barriles de petróleo crudo equivalente |

## `financial_position`: Balance sheet (assets, liabilities, equity)

Annex tables (all 24 default workbooks):

| Table title | Workbooks | Cells | Open |
|---|---:|---:|---:|
| Balance general consolidado | 11 | 2,269 | 2,141 |
| Estado de Situación Financiera | 9 | 2,047 | 1,939 |
| Balance General Consolidado | 3 | 369 | 351 |
| Patrimonio | 3 | 136 | 136 |

## `other`: Everything else (safety, environment, petrochemicals, human resources, visits)

BDI tables (code, cells, open cells):

| Code | Title | Cells | Open | Unit as printed |
|---|---|---:|---:|---|
| `AEPSTRI9` | Elaboracion de Petroquimicos por centro de trabajo | 2,406 | 2,406 | miles de toneladas |
| `AEPSPMX2A` | Protección Ambiental | 211 | 211 | MMpc; Mt; t |
| `AEPSPMX3` | Recursos humanos | 31 | 31 | plazas ocupadas |
| `NVISWEB` | Número de visitas a las páginas de eBDI | 7 | 7 | número |

Annex tables (all 24 default workbooks):

| Table title | Workbooks | Cells | Open |
|---|---:|---:|---:|
| Producción de petroquímicos | 21 | 5,188 | 5,116 |
| Petróleos Mexicanos, Organismos Subsidiarios y Compañías Subsidiarias | 1 | 2,790 | 2,790 |
| Principales estadísticas Deer Park | 11 | 1,937 | 1,915 |
| Seguridad industrial y protección ambiental | 23 | 1,313 | 1,197 |
| Plataformas en operación | 7 | 308 | 308 |
| Información de referencia | 5 | 258 | 258 |
| Producción de petroquímicos secundarios | 1 | 228 | 228 |
| Petróleos Mexicanos, Subsidiary Entities and Subsidiary Companies | 1 | 167 | 167 |
| Operating Offshore Platforms | 1 | 44 | 44 |
| Principales licitaciones | 1 | 29 | 29 |
| Principales descubrimientos al 31 de diciembre de 2010 | 1 | 18 | 18 |
| Licitaciones superiores a los Ps. 100 MM en el 4T10 | 1 | 5 | 5 |


## F28: reserves and the SHCP, in the order they were worked

Order = open cells (cells with no concept), largest first, as in F27. The numbers are from `docs/homologation_f28_coverage_before.txt`.

| # | Target | Open cells before | Why it was open | What was done |
|---:|---|---:|---|---|
| 1 | BDI `reserves` (`HCSRSV`, `RSVANL`) | 4,726 | the same four regions are printed under `Total`, `Probadas`, `Probables` and `Posibles`, all at indent 0, so (heading, label, column) repeats four times | a block head (the nearest row above that starts with one of the four words) goes into the concept; the raw layer and every `cell_id` are untouched |
| 2 | SHCP, unit `Petróleos Mexicanos (PEMEX)` (`XKC...`, 36 series, 6,840 rows) | 6,650 (6,840 rows less the 190 of `XKC0104`) | only 6 series were mapped in F16 | the 36 series, named by a rule, with the control attempt against the annexes and the 20-F |
| 3 | SHCP, the rest of the file (2,558 series, 457,808 rows) | 457,808 | other sectors and units, not Pemex | **not worked**: not Pemex; the order below is for a later phase |

SHCP open rows by sector after F28 (the sector is the unit printed in the file; Pemex has none open):

| Sector or unit | Series | Rows | Open |
|---|---:|---:|---:|
| Sector Público Federal Presupuestario | 476 | 89,276 | 88,516 |
| Gobierno Federal Presupuestario | 266 | 48,568 | 48,378 |
| Sector Paraestatal Financiero | 58 | 11,020 | 11,020 |
| Otros Organismos y Empresas Bajo Control Presupuestal Directo (Histórico) | 72 | 9,432 | 9,432 |
| Sector Paraestatal No Financiero Bajo Control Presupuestario Directo | 40 | 7,600 | 7,600 |
| each of the other 53 units (one series per month and concept) | up to 36 | up to 6,840 | the same |

In the sectors of the federal government the series that touch Pemex by name (petroleum revenue, duties on hydrocarbons, transfers of the Fondo Mexicano del Petróleo, physical investment of the hydrocarbons sector) are the next ones to map; none is Pemex's own spending or revenue.
