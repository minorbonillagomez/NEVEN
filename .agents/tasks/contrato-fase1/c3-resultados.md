# Paso C (C1-C4): resultados

Rama `contrato-fase1`, worktree `F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1`. No se tocó C++, ni `C:\NEVEN`, ni `CHAT.md`, ni `/api/functions`. ROC y Cholesky siguen congelados (sus aliases y sidecars no cambiaron).

## B1.b: uso de los aliases antes de borrar

Búsqueda de los 28 nombres (`scripts` `_c3_scan.py` y `_c3_scan2.ps1`, salidas `_c3_scan.txt` y `_c3_scan2.txt` en esta carpeta).

| Dónde se buscó | Alcance | Resultado |
|---|---|---|
| Libros del repositorio | 21 `.xlsx/.xlsm`, todas las fórmulas de todas las hojas | 0 fórmulas con un alias a borrar |
| Libros de `C:\NEVEN` | 39 libros | 0 |
| Libros del autor (`F:\ordenar`, con subcarpetas) | 93 libros | 0 |
| Texto: documentación, TaskPane/Studio/DataLab, código, tests (repo y `C:\NEVEN`) | llamadas `NevenX.R/NEVEN.R("alias"` y nombre entre comillas en código | 2 coincidencias, ambas en `.kiro/contexto/CHAT_ARCHIVO_2026.md` (notas históricas, no uso) |

La única coincidencia en libros es `_xll.J.Clustering(...)` en `JULIA.xlsx` (6 fórmulas, repo, `C:\NEVEN` y `F:\ordenar`). Es la función Julia `J.Clustering` (k-medias), no el alias R `Clustering` que se borró.

Resultado por alias:

| Acción | Aliases |
|---|---|
| Borrados (13, uso cero) | `Clustering`, `Correlacion`, `Cor`, `Histograma`, `Hist`, `BoxPlot`, `Box`, `Scatter`, `Dispersion`, `Correlaciones`, `CorrPlot`, `Barras`, `BarChart` |
| Redirigidos al nombre real | `HClust` a `Jerarquico`; `Davidson` y `MacKinnon` a `DavidsonMacKinnon`; `GLS` a `FGLS`; `Heckman` a `Heckit`; `HAC` a `NeweyWest`; `Cointegracion` y `ErrorCorrection` a `ECM`; `VectorAR` a `VAR` |
| Retirados porque pasaron a ser la función real | `FGLS`, `Heckit`, `NeweyWest`, `RESET`, `ECM`, `VAR` (y `ACP`, ver B2) |

`aliases.json` y la tabla `.neven_aliases` de `R4XCL-0-NevenX.R` se editaron a la vez (43 aliases en cada una, mismo destino; el lint CF-06 da 43 de 43). `R4XCL-0-NevenX.R` sigue en ASCII, sin BOM y con 51 llaves abiertas y 51 cerradas (INV-NX-01/02).

## B1.a: las 8 funciones nuevas

Archivos: `R4XCL-RG-Econometria.R` (`FGLS`, `NeweyWest`, `RESET`, `DavidsonMacKinnon`, `Heckit`), `R4XCL-ST-Multivariadas.R` (`ECM`, `VAR`), `R4XCL-AD-ClusteringJerarquico.R` (`Jerarquico`). Firma: las 7 posiciones del contrato y los extras desde la 8.

| Función | Extras (posición) |
|---|---|
| `FGLS` | `NivelAlpha` (8) |
| `NeweyWest` | `Rezagos` (8), `NivelAlpha` (9) |
| `RESET` | `Potencia` (8), `NivelAlpha` (9) |
| `DavidsonMacKinnon` | `SetDatosXB` (8, regresores del modelo B), `NivelAlpha` (9) |
| `Heckit` | `SetDatosS` (8, indicador 0/1), `SetDatosXSeleccion` (9, opcional), `NivelAlpha` (10) |
| `ECM` | `MaxRezagos` (8), `CriterioSel` (9), `NivelCoint` (10), `TipoPrueba` (11) |
| `VAR` | `MaxRezagos` (8), `CriterioSel` (9), `TipoConst` (10), `HorizontePron` (11) |
| `Jerarquico` | `K` (8), `Metodo` (9), `Distancia` (10) |

`TipoOutput` 0 devuelve la lista de salidas sin leer datos; 1 a n eligen la tabla o el texto de la función `.Studio`. Los sidecars de las 8 apuntan a la función real (`function_name_xll`), llevan `categoria`, `tipo_outputs` con las salidas reales y `nevenx_positions` coherente con el envoltorio. El lint da CF-05: 25 de 25 (antes 8 fantasmas).

Cuatro fallos que ya existían en el código y que impedían usarlas (el skip de `test_rg_econometrico.R` los ocultaba):

| Archivo | Fallo | Arreglo |
|---|---|---|
| `RG_Newey_West.Studio.R` | `as.data.frame(coeftest)` devuelve una columna con lmtest 0.9.40: `undefined columns selected` | `as.data.frame(unclass(coeftest_nw))` |
| `RG_Davidson_MacKinnon.Studio.R` | `jtest[2, "t"]` ya no existe: `non-numeric argument` | `jtest[2, "t value"]` |
| `ST_ECM.Studio.R` | `ca.jo` exige K >= 2 y el criterio de información elegía 1 | `p_opt <- max(2L, p_opt)` |
| `R4XCL-0-Interno-1.R` (`R4XCL_INT_DATOS_NUMERO`) | Una sola columna X sin Y: `unlist(SetFiltrado)` incluía la columna de pesos y duplicaba las filas | `unlist(SetFiltrado[,1])` |

Comprobado en R 4.6.1 con rangos como matrices de listas con encabezado (así los entrega ControlR): `c3_wrappers_check.R` y `src/tests/test_contrato_envoltorios.R` (nuevo, 107 expectativas, 0 fallos).

## B2: ACP

- `R.ACP` es ahora `AD_ACP.C`: `ACP <- function(...)` en `R4XCL-AD-ACP.R` y `AD_ACP.C <- ACP`. Las dos son la misma función (probado con `identical`). La descripción y la lista de procedimientos se corrigieron para que coincidan con el código.
- La `ACP` de `R4XCL-RG-ML-Avanzado.R` se eliminó. No existe `R.ACPResumen`.
- Salida de la ACP de ML que no existía en `AD_ACP.C`: el informe visual en el Viewer (ML 5). Se agregó como `TipoOutput = 14` de `R.ACP()` (usa `.ml_html_report`, que sigue en `ML-Avanzado`). Las demás salidas de ML (1 varianza, 2 cargas, 3 coordenadas, 4 valores propios) ya existen en `AD_ACP.C` con otro formato: 8, 4, 5 y 8.
- Salida 11 corregida: usaba `p`, `nombresX` e `ind.sup`, que no existen. Ahora prepara `SetDatosPredecir` con `R4XCL_INT_DATOS`, exige las mismas columnas que `SetDatosX` y proyecta con `princomp` ajustado con los datos sin escalar. Comprobado: las coordenadas de 3 observaciones nuevas coinciden con `predict(princomp(X, cor = TRUE), newdata)` (diferencia máxima 1e-8) y sin datos nuevos devuelve los scores.
- Sidecar `R4XCL-AD-ACP.json`: `function_name_xll` pasa a `ACP`; se agregó la salida 14 y `categoria`. `aliases.json` y `.neven_aliases`: `AD_ACP.C` y `PCA` apuntan a `ACP`.

Qué cambia para los libros que usan `=R.ACP` (de ML-Avanzado):

- El segundo argumento deja de ser el número de componentes y pasa a ser `Escala`. Una fórmula `=R.ACP(X, 2, 1)` se lee ahora como `Escala = 2` y `Filtro = 1`, sin aviso. Hay que reescribirla como `=R.ACP(X, , , TipoOutput)`.
- La primera fila del rango debe ser el encabezado (antes no).
- `TipoOutput` cambia de significado (ML 1, 2, 3, 4, 5 pasan a 8, 4, 5, 8, 14) y se devuelven todos los componentes, no solo los `nc` pedidos.
- Ningún libro del repositorio, de `C:\NEVEN` ni de `F:\ordenar` usa `=R.ACP`; el único con ACP es `R4XL-ACP.xlsx`, que llama `=R.AD_ACP.C(...)` y sigue igual.

## B3

| Archivo | Decisión aplicada |
|---|---|
| `R4XCL-RG-Binaria.R`, `R4XCL-FX-Aleatorios.R`, `R4XCL-AD-ACP.R`, `R4XCL-RG-2SLS.R` | Se conserva la versión del repositorio (sin cambios en esta fase). |
| `R4XCL-0-UT-InstalaPaqueterias.R` | Se conserva la del repositorio. Prueba hecha: el archivo analiza y carga sin errores en R 4.6.1, define `UT_INSTALACION_LOCAL` y `UT_INSTALACION_WEB`, y `UT_INSTALACION_WEB` incluye `AER`, `sampleSelection`, `vars`, `urca`, `lmtest` y `sandwich` (`c3_utinstala.R`). **No se ejecutó ninguna instalación** (requiere red y modifica la biblioteca de R). Falta esa prueba en una máquina con red antes de desplegar. |
| `functions.jl` | `KNN` y `Regresion` vuelven a llamar a `JML_KNN` y `JML_Regresion` (versión de producción) y se corrigió el comentario falso. Se conserva el borrado de `TestAdd` y `EigenValues`. |

## C4: una sola ubicación

Se retiraron de `src/Install/functions` diez archivos de código: `DS_Wooldridge_Benchmark.Studio.R`, `RG_2SLS`, `RG_Davidson_MacKinnon`, `RG_FGLS`, `RG_HECKIT`, `RG_Newey_West`, `RG_RESET`, `ST_ECM`, `ST_VAR` (`.Studio.R`) y `TM_TextAnalysis.Studio.py`. Las cuatro copias idénticas y las cinco que diferían tienen su versión en `src/libreria` (la de `libreria` es posterior: sin el literal `eval(parse)` de comentarios). Los sidecars `.json` siguen en `src/Install/functions`.

Dependencias comprobadas: `Build-Setup.ps1` sincroniza `Install\functions` (ahora solo `.json`) y `libreria\R`, `libreria\JULIA`, `libreria\Python`; `Install-NEVEN.ps1` copia `libreria\R\*.R`, `JULIA\*.jl` y `PYTHON\*.py` a `functions`; los tests R (`test_mr_roc_cholesky.R`, `test_named_args_r.R`) solo leen sidecars de `Install/functions`; `datalab_handler.py` carga `.Studio.py` desde el directorio de funciones de producción. Solo se editó un comentario de `Build-Setup.ps1`.

## C2 (CF-12)

Se corrigieron las 14 documentaciones señaladas: `=NEVEN.R/r/j/p("Nombre", ...)` pasa a la forma directa (`=R.Nombre(...)`, `=P.nombre(...)`, `=J.nombre(...)`) o a `=NevenX.R(...)`, y las citas a `_function_aliases` pasan a `aliases.json` (el servidor HTTP lo lee en `neven_http_server.py:4293`). Se editó también `.kiro/steering/neven-pre-cambios.md`, que tenía la misma cita. El lint da 0 coincidencias de CF-12 (antes 49 en 14 archivos). `COMO_AGREGAR_FUNCIONES.md` (tres copias) lleva un aviso que remite a `CONTRATO_FUNCIONES.md` y conserva su parte de Data Lab.

## Hallazgo sin corregir (decisión pendiente del autor)

`R4XCL_INT_FILTRAR` desalinea el `Filtro` una fila: la máscara se aplica a la matriz con la fila de encabezado incluida. Con el caso de `ensayo-huecos` (Y de 12 filas, Filtro 0,0,1,0,0,1,0,0,1,0,0,1) la función usa las filas 1,3,4,6,7,9,10,12 en lugar de 1,2,4,5,7,8,10,11. Los residuos que da hoy (0,1217; -0,0779; ...) no coinciden con los de `lm` sobre las filas correctas (0,2358; -0,2981; -0,4072; 0,4970; 0,4085; -0,6079; 0,3831; -0,2112), que son exactamente los esperados de `make_ensayo.py`. Afecta a toda función R que reciba `Filtro` (`c3_filtro.R`). No se tocó porque cambia resultados y las reglas piden medir y activar de forma controlada.

## Verificación

- `ctest -C Release` en `src/Build` del worktree (configurado con las dependencias de `src/Build/_deps` del checkout principal): 466 de 466 pasan (incluye `RLibraryTests.NoEvalParseInRLibraryFiles`, que fallaba antes).
- Rscript 4.6.1, testthat: `test_contrato_envoltorios.R` (nuevo), `test_named_args_r.R`, `test_mr_roc_cholesky.R`, `test_r_object_to_slots.R`: sin fallos.
- Python: `test_neven_lint.py` y `test_sidecars_roc_cholesky.py`: 12 pasan.
- `neven_lint.py`: CF-05 25/25, CF-06 43/43, CF-01 167/177, CF-12 0 coincidencias.
- No se corrió `test_rg_econometrico.R`: carga primero los archivos de `C:\NEVEN\functions`, es decir, la versión de producción y no la de la rama.
