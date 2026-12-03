# Inventario de impacto: quitar rownames "1..n" de las salidas de R hacia Excel

Fecha: 02-12-2026. Solo lectura: no se cambio codigo, ni `C:\NEVEN`, ni CHAT.md. Base: worktree `.worktrees/sin-rownames` (rama `sin-rownames`, desde `3082b98`). Autor: aprobo quitar los ids de fila 1..n y dejar solo el resultado con su encabezado.

Nota del orquestador (02-12, ver `NOTA-orquestador.md`): `racp-registro` ya esta desplegado (`C:\NEVEN\functions\R4XCL-AD-ACP.R` sha256 `3735A5B9...089B0F`). El paquete de este cambio NO debe incluir `R4XCL-AD-ACP.R`, solo `ControlR.exe` y lo que cambie aqui; no marcar racp-registro como reemplazado.

## 1. Rutas que agregan rownames (codigo)

| # | Ruta | Que hace hoy | Afecta a Excel | Accion propuesta |
|---|------|--------------|----------------|------------------|
| 1 | `src/ControlR/src/rinterface_common.cc:648-656` (`SEXPToVariable`, rama data.frame) | Emite `add_rownames` solo si `isString(getAttrib(R_RowNamesSymbol))`. Los nombres automaticos (compactos o enteros, p. ej. `df[keep,]` con filas 1,2,4) llegan como entero y NO se emiten. Los de tipo caracter ("1".."n" de `resid()`, `fitted()`, `predict()`) SI. | Si | Aplicar el predicado aqui |
| 2 | `rinterface_common.cc:732-740` (misma funcion, rama con `dimnames`, matrices) | Emite `dimnames[[1]]` sin ningun filtro ni `isString`. | Si (matrices con nombres de fila, p. ej. `cor()`, `cbind` con rownames) | Aplicar el MISMO predicado (nombres exactamente "1".."n" no se emiten). En el barrido no aparecio ninguna matriz con "1..n", pero la ruta existe |
| 3 | `src/Core/include/type_conversions.h:485-523` (`VariableToXLOPER`) | Si `rownames_size()==rows` agrega una columna a la izquierda con `""` en la cabecera. | Si (consumidor) | Sin cambio: al no emitir rownames desde ControlR, no se agrega la columna |
| 4 | `type_conversions.h:340-396` (variante COM/`CComVariant`) | Misma logica de columna extra. | Consumidor | Sin cambio, mismo motivo |
| 5 | `src/TaskPane/pipe_client.py:593-650` (Studio `/api/r`, `/api/python`, `/api/julia`) | Lee `colnames`, `rows`, `cols` y `data`; NO lee `rownames`. | No | Sin cambio. (La transposicion ya anotada en CHAT es otro defecto: reordena column-major; no se toca aqui) |
| 6 | DataLab `r_object_to_slots.R` / `datalab_handler.py` | Serializa tablas con `jsonlite::toJSON(as.data.frame(val), dataframe="rows")`. Verificado con Rscript: rownames caracter "1".."n" NO salen en el JSON; los significativos salen como `_row`. El propio `r_object_to_slots` devuelve un data.frame con rownames automaticos (enteros), que ControlR no emite. | No | Sin cambio. Es un precedente de la misma regla |
| 7 | NevenX (`R4XCL-0-NevenX.R`) | Despacha a la misma funcion y devuelve su resultado a ControlR; sus propias tablas de ayuda usan `rownames(t1) <- NULL` (l.149, 185). | Solo via ruta 1/2 | Sin cambio propio; hereda la regla |
| 8 | ControlJulia, ControlPython | No usan `rownames` (busqueda en `src`: solo ControlR y Core). | No | Sin cambio |
| 9 | Funciones R de la libreria que nombran filas | Excel (no Studio): `R4XCL-GR-QuickPlot.R:45` (`rownames(mat) <- x_vals`, matriz interna para `barplot`, no se devuelve); `R4XCL-RG-2SLS.R:150` (`rownames(WuHausman)` usado como columna de texto). `.Studio.R`: `cbind(Variable = rownames(...))` y `rownames(x) <- NULL` ya convierten a columna o limpian. | - | Ninguna funcion Excel nombra filas expresamente con enteros |

## 2. Barrido con Rscript (datos sinteticos)

Script: `barrido.R` (esta carpeta). R 4.6.1, se cargan `startup.r` y los .R de `src/libreria/R` en el mismo orden alfabetico que el XLL. Datos: n=30 con encabezado como los envia Excel (matriz de listas), con y sin `Filtro` (2 filas excluidas). Cada funcion visible con `TipoOutput` 0..16. Resultados crudos: `barrido.csv` y `barrido2.csv` (reintento con argumentos corregidos). Criterio de "emite hoy": data.frame con `row.names` de tipo caracter, o matriz con `dimnames[[1]]`. Clasificacion del nombre: `DEFECTO_1..n` (exactamente "1".."n"), `ENTEROS_NO_CONSECUTIVOS`, `significativo`.

Totales: 32 funciones, 852 + 239 llamadas (primer barrido y reintento), de ellas 373 dieron error (TipoOutput inexistente, paquete no instalado, o argumento de prueba mal armado). Resultado: **22 llamadas con `DEFECTO_1..n`**, **0 con enteros no consecutivos** (con estos datos), 40 con nombres significativos.

Columnas: TipoOutput que hoy emiten "1..n" (los que cambian) | con nombres significativos (no cambian) | sin rownames (no cambian) | no medidos por error.

| Funcion | Cambian | Significativos | Sin rownames | No medidos |
|---|---|---|---|---|
| `MR_Lineal` | 2, 3, 8, 12 | - | 0, 1, 6, 7, 9, 10, 11, 14, 15, 16 | 4, 5, 13 |
| `MR_Binario.C` | 2, 3 | 6 | 0, 1, 8, 10, 11, 12, 13, 14, 15, 16 | 4, 5, 7, 9 |
| `MR_Poisson.C` | 2, 3 | - | 0, 1, 4, 5, 9, 10, 11, 12, 13, 14, 15, 16 | 6, 7, 8 |
| `MR_2SLS` | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 | - |
| `MR_ROC` | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 | - |
| `AD_ACP.C` | - | 1, 2, 4, 8, 9, 10 | 0, 3, 5, 6, 7, 11, 12, 14 | 13, 15, 16 |
| `ACP` | - | 1, 2, 4, 8, 9, 10 | 0, 3, 5, 6, 7, 11, 12, 14 | 13, 15, 16 |
| `AD_KMedias.C` | 2 | 4, 5 | 0, 1, 3, 6, 7, 9, 11, 12, 13, 14, 15, 16 | 8, 10 |
| `AD_ArbolDeDecision.C` | 4, 8 | 2, 7 | 0, 1, 3, 5, 6, 10, 11, 12, 13, 14, 15, 16 | 9 |
| `AD_NonParRolCor` | - | - | - | NA |
| `MM_Algebra.C` | - | 5, 8 | 0, 1, 2, 3, 4, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16 | - |
| `MM_Cholesky` | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 | - |
| `Jerarquico` | - | - | 0, 1, 2, 3, 4 | 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `DavidsonMacKinnon` | - | - | 0 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `FGLS` | - | - | 0, 1, 2, 3, 4 | 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `Heckit` | - | - | 0 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `NeweyWest` | - | - | 0, 1, 2, 3 | 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `RESET` | - | - | 0, 1, 2, 3 | 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `ECM` | - | 3 | 0, 1, 2, 4 | 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `VAR` | - | 3 | 0, 1, 2, 4 | 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `MR_Tobit.C` | - | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `MR_PanelData.C` | - | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `MR_SVM` | - | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `ST_Autoregresivos` | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 | - |
| `ST_SeriesTemporales` | - | - | 0, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16 | 1, 8 |
| `ST_Filtro` | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 | - |
| `KNN` | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 | - |
| `RandomForest` | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 | - |
| `GradientBoosting` | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 | - |
| `RedNeuronal` | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 | - |
| `FX_Muestreo` | - | - | - | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 |
| `FX_Distancias` | - | - | - | NA |

Que cambia (funcion, TipoOutput, forma): 
- `MR_Lineal` 2, 3, 8, 12: `n x 1` + columna de ids -> `n x 1`. El caso 12 es el del autor (`R4XCL_Residuos`); 2, 3 y 8 son del mismo patron (`data.frame(x = resid/fitted)`).
- `MR_Binario.C` 2, 3 y `MR_Poisson.C` 2, 3: igual.
- `AD_KMedias.C` 2 (centros por cluster) y `AD_ArbolDeDecision.C` 4 y 8 (tabla `cptable`): `k x (m+1)` -> `k x m`.
- `R4XCL-RG-SeriesTiempo.R:140,152,174` (`data.frame(predict(a, n.ahead=6, se.fit=TRUE))`): por inspeccion de codigo podria emitir nombres; `ST_Autoregresivos` en el barrido no los emitio. No medido con otros datos.

No medidos (limitaciones): paquetes ausentes en este R (`margins`, `usdm`, `ResourceSelection`; `Extraer_outputs` no se encuentra, la usan MR_Lineal 13, MR_Binario 9, MR_Poisson 8, AD_ACP 13, AD_KMedias 10, AD_ArbolDeDecision 9); `MR_Tobit.C`, `MR_PanelData.C`, `MR_SVM` y `FX_Muestreo` fallan con los datos sinteticos probados. De `MR_SVM` TipoOutput 1 hay evidencia en el libro guardado (`data.frame("Y estimado"=Y_Pred)`, valor cacheado con ids 1,2,3): **cambia**.

Funciones que Fase 2 migre al contrato quedan cubiertas por la regla en C++.

## 3. Numeracion no consecutiva: evidencia

1. **Con `Filtro` los ids se renumeran.** Probado (`_noconsec.R`): `MR_Lineal(..., Filtro con filas 3 y 10, TipoOutput=12)` devuelve rownames "1".."10". `R4XCL_INT_DATOS` reconstruye el data.frame tras filtrar. **Correccion a `defectos-post-despliegue.md`**, que decia que tras un `Filtro` salen "1","2","4": con el codigo actual (Filtro corregido) no ocurre.
2. **Los no consecutivos aparecen cuando `lm`/`glm` descartan filas con NA** (`na.action`): con NA en Y filas 4 y 7, `TipoOutput=12` da "1","2","3","5","6","8","9","10","11","12". Con Filtro + NA: "1","2","4","5","7","8","9","10". Son posiciones dentro del conjunto ya filtrado, no numeros de fila de la hoja. Afectan a las funciones que usan `lm`/`glm` con `resid/fitted/predict`: MR_Lineal 2, 3, 8, 12; MR_Binario.C 2, 3; MR_Poisson.C 2, 3.
3. **Ninguna funcion Excel de la libreria nombra filas con enteros expresamente.** Los unicos `rownames<-` de funciones Excel son `QuickPlot` (interno) y `Cholesky` (`dimnames(A) <- NULL`). Los `rownames` con significado son texto (nombres de variable, "Variabilidad TOTAL", "r <= 1").
4. Un data.frame con filas filtradas por subconjunto (`df[keep,]`) lleva enteros no consecutivos, pero ControlR hoy NO los emite (llegan como entero, no como caracter). No cambia.
5. Excepcion con significado: `AD_KMedias.C` TipoOutput 2 (`Modelo` centros): los nombres "1".."k" son el numero de cluster. Hoy se ve la columna 1..k junto a las coordenadas; con el cambio se pierde esa columna. Ver DUDA.
6. Codigo del usuario via `=NEVEN.R("codigo")` (30 formulas indirectas en los libros, casi todas `1+1`, `install.packages` o `as.data.frame(...)`): podria nombrar filas con enteros (p. ej. anios "2019","2020"). Una regla estricta ("1..n" exacto) los conservaria; la regla ancha propuesta ("enteros positivos crecientes") los quitaria.

### Decision propuesta

Regla en `SEXPToVariable`, en las dos rutas (data.frame y dimnames de matriz), como funcion pura `IsDefaultRowNames` probada sin R:

- **No emitir** nombres que sean enteros positivos en texto (sin ceros a la izquierda, sin repetidos) en orden estrictamente creciente: cubre "1".."n" y los ids con huecos ("1","2","4"...).
- **Conservar** todo lo demas (texto, repetidos, desordenados, cero o negativos).

Justificacion: la libreria no nombra filas con enteros; los no consecutivos son ids de observacion generados por `lm`/`glm` al descartar NA, que es el mismo tipo de dato que el autor decidio quitar. Costo: un `data.frame` que el usuario nombre con anios ("2019","2020",...) tambien se quitaria (ver DUDA). Ademas se pierde la pista de que filas se descartaron (la columna de resultados queda mas corta que los datos de entrada, sin senal).

## 4. Libros (openpyxl, solo lectura)

Script: `escanea_libros.py`; detalle por formula en `libros.json`. Alcance: repo (sin `.worktrees`), `C:\NEVEN` y `F:\ordenar` recursivo, `.xlsx/.xlsm/.xls/.xlsb`, sin `~$`.

- Archivos: 213 (80 repo, 39 `C:\NEVEN`, 94 `F:\ordenar`); 86 de contenido distinto (hash SHA-256); 1 no leido (`F:\ordenar\Tareas pendientes del Comite Ejecutivo de abril.xls`, formato .xls).
- Formulas `R.<funcion>(...)`: 138 en contenido unico (41 libros unicos), 383 contando copias (114 archivos). Otras 30 formas indirectas (`NEVEN.R(...)`, `NevenX.R(...)`).
- El `TipoOutput` se leyo del literal, de la celda referenciada (valor guardado) o del defecto de la funcion. Clasificacion de las 138: **6 AFECTAN**, 90 sin cambio, 4 no medidas por error de barrido, 11 de funciones no barridas (Pivot, Dashboard, Map, Esquisse, GR_PlotlyView, TextMining, DB_*), 27 sin parametro `TipoOutput` o nombre no vigente (`MR_Lineal.C`, `TestAdd`, `UT_*`).
- Referencias a columnas desplazadas (formulas del mismo libro, graficos, nombres definidos sobre las columnas a la derecha del ancla): **0** en todos los casos afectados.

### Celdas que cambian (ancla, rango guardado, hoja)

| Libro (copias) | Hoja | Celda | Funcion y TipoOutput | Rango guardado | Observacion |
|---|---|---|---|---|---|
| `.agents\tasks\contrato-unico\ensayo-huecos-v2.xlsx` (1) | Ensayo | E12 | `MR_Lineal` 12 | E12:E41 (1 col) | El autor lo ajusto; tras el cambio E12 muestra los residuos con encabezado |
| idem | Ensayo | F12 | `MR_Lineal` 12 | F12:F41 (1 col) | Otra formula igual a E12 en la columna siguiente: quedara duplicada (revisar el layout) |
| `.agents\tasks\contrato-unico\ensayo-huecos.xlsx` (1) | Ensayo | D12 | `MR_Lineal` 12 | D12:D41 | Libro de ensayo |
| idem | Ensayo | E12 | `MR_Lineal` 2 (celda E11) | E12:E41 | Valor guardado con ids |
| `src\Install\Dist\examples\Excel\BONILLA\R4XL-ArbolDecision.xlsx` (4 copias: Dist, `src\libreria\EJEMPLOS`, `C:\NEVEN\examples`, `F:\ordenar\NEVEN\NEVEN\ejemplos`) | ARBOLES DECISION | D1 | `AD_ArbolDeDecision.C` 4 | D1:I14 | Valor guardado: columna 1 vacia en cabecera con 1,2,3... y luego CP, nsplit, rel error, xerror, xstd. Pasa a D1:H14 |
| `...\BONILLA\R4XL-KMedias.xlsx` (4 copias, mismas rutas) | KMEANS | D1 | `AD_KMedias.C` 2 | D1:H5 | Ids = numero de cluster (ver DUDA). Pasa a D1:G5 |
| `...\BONILLA\R4XL-SVM.xlsx` (4 copias) | Support Vector Machine | M1 | `MR_SVM` 1 (celda K1) | M1:N151 | Valor guardado con ids 1,2,3 y "Y estimado". Pasa a una columna (M1:M151) |

No medidas, sin senal de ids en el valor guardado (riesgo bajo; confirmar al abrir): `R4XL-PanelData.xlsx` PANEL DATA B4 (`MR_PanelData.C` 1, B4:B91), `R4XL-Tobit.xlsx` TOBIT E1 (`MR_Tobit.C` 1, E1:E32), `WOOLDRIDGE\CAP03.xlsm` hoja "3.6" N1 (`MR_Lineal` 5, N1:O5, necesita `usdm`), `R4XL-Pivote.xlsx` PIVOT J4 y UNION C15, `R4XL-TextMining.xlsx` Hoja1 A9, y 8 formulas de `F:\ordenar\PRUEBA JULIA 0.xlsm` (Pivot, Dashboard, Map, Esquisse, GR_PlotlyView).

Sin cambio (medido): las 54 formulas `MR_Lineal` con `TipoOutput` 1 (resumen), las de `MR_Lineal` 0 y 11, las `ACP`/`AD_ACP.C` (7 con defecto, 3 con celda), `KNN`. Los libros CAP03..CAP07b y `R4XL-RegresionLineal*`, `OLS-IA` usan `TipoOutput` 1 u 11, no 12, y sus rangos de `MR_Lineal` de 1 columna no muestran ids hoy.

Indirectas (`NEVEN.R`/`NevenX.R`): `OLS-IA.xlsx` Hoja3 I1 (`NevenX.R("MR_Lineal",...,1,0,...)`), `Prueba NEVEN (13OCT2026|21OCT2026|version 1)` Hoja1 F1/F13 (`NevenX.R("AD_ACP.C",...,2)` y `...,99)`): ACP 1/2/99 no emiten rownames en el barrido. Las demas son codigo libre (`1+1`, `data(...)`, `install.packages`).

## 5. Pruebas que debe cubrir el cambio (para el paso de implementacion)

- GTest sobre `IsDefaultRowNames`: `{"1","2","3"}` no emite; `{"a","b","c"}` emite; `{"1","2","4"}` segun la decision del autor; vacio y n=1.
- Rscript: `MR_Lineal(...,12)` (8 filas) y el caso con NA.
- En Excel real (recompilar `ControlR.exe`): `=R.MR_Lineal(...,12)` desborda una columna con `R4XCL_Residuos`; `R4XL-KMedias.xlsx` y `R4XL-ArbolDecision.xlsx` se ven sin la columna de ids.
## 6. DUDA PARA EL AUTOR

Ver el mensaje final del paso: (a) ids con huecos por filas descartadas (NA), (b) numero de cluster en `AD_KMedias.C` TipoOutput 2, (c) nombres de fila que sean anios u otros enteros crecientes puestos por el usuario.

## 7. Decision D9 aplicada (implementacion)
Regla ancha en IsDefaultRowNames (src/ControlR/include/r_rownames.h), usada en las dos rutas de SEXPToVariable. AD_KMedias.C TipoOutput 2 ahora devuelve R4XCL_Cluster (1..k) como primera columna con encabezado, luego Centros.<variable>; el ejemplo esperado de R4XL-KMedias (KMEANS D1) queda D1:H5 con cabecera R4XCL_Cluster (mismo ancho que hoy, la columna de ids vacia pasa a tener encabezado). Julia/Python: sin cambio (no usan rownames).
