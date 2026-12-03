# Contrato único de funciones: Fase 0 (medir y fijar la línea base)

Rama `contrato-fase0` (worktree `.worktrees\contrato-fase0`), base `e88e551`. No se cambió el comportamiento de ninguna función: solo se añadieron ficheros. No se copió nada a `C:\NEVEN`, no se tocaron servicios ni `/api/functions`, ROC/AUC y Cholesky quedan intactos, y `CHAT.md` no se editó. El rebase y el merge ff los hace el paso siguiente.

## 1. Qué se versionó

Fuente de verdad: `C:\NEVEN\functions`. Los 131 ficheros de producción están inventariados con sha256 completo en `inventario-produccion.json` (producción, Dist, y copias del repositorio medidas antes de esta fase).

Se copiaron byte a byte (`[System.IO.File]::Copy`) 28 ficheros de código que no estaban en `src\libreria`. El hash de cada copia se comparó con el de producción: 28 de 28 iguales. Ningún `.R` tiene BOM y todos tienen las llaves balanceadas. Varios tienen caracteres no ASCII (acentos en cadenas y comentarios, ver CF-07); no se cambió su contenido. Dist (`src\Install\Dist\functions`, ignorado por git) es idéntico a producción en los 28. Git guarda los blobs con LF (`core.autocrlf=true` del sistema, igual que todo el repositorio): los 14 ficheros que en producción tienen CRLF difieren de su blob solo en los finales de línea, y en el árbol de trabajo los 28 son idénticos a producción (hash comprobado antes del commit).

| Fichero (bajo `src/libreria/`) | sha256 (= producción) | Igual a producción | Dist | Bytes |
|---|---|---|---|---|
| JULIA/Ejemplo_J.jl | `0f1945e576e48765497cb7e408b2922a45848731c89b825d419b87af1fda2403` | si | = | 448 |
| JULIA/J4XCL-ML-Avanzado.jl | `6d03ac63b4cd32ec9449f61b9a4feae38c61e5635d9be5aebec0ef0a477e292e` | si | = | 26369 |
| JULIA/R4XCL-0-NevenX.jl | `3a649e8f83d2b41f91576027e13ebc6181ce79be429838725358ace640508b41` | si | = | 374 |
| PYTHON/Ejemplo_P.py | `1960e30b90dca25b7aca2a13c9e1732009dac9267b0e3be15a6e0d759cd915f1` | si | = | 579 |
| PYTHON/TM_TextAnalysis.Studio.py | `24d813f3978be6c99da55529bc330f9447d62911d7491302fcdb5c6a8a17c5cd` | si | = | 24139 |
| PYTHON/bridge_excel_reader.py | `f09f3128e525734cb27acab6fec7629a1696c5c0ce694cf42c869395615df2db` | si | = | 4289 |
| PYTHON/bridge_functions.py | `bd8b679022935415f674f644d094604b52aa17bf28c4676ab7e0759af42ac934` | si | = | 2802 |
| PYTHON/bridge_send.py | `286978d4c2ccc780c050f7493f017ab985ccb361bc6f95cd6261a3df9af6acd5` | si | = | 4663 |
| PYTHON/bridge_viewer.py | `cf2d8d0fdabfe0f937707f5af33e2ffd97278e3eb50c4d7ef6274f932b84eead` | si | = | 920 |
| PYTHON/dashboard_builder.py | `de1b012da1e3af2e710d69bf2a63210a7817790c9ae16c042e3e077c622d264e` | si | = | 15626 |
| PYTHON/data_studio.py | `a6f2c7bf088c4273bbeff4e884bd8a03f0dfc0faff6457fa235bbbcc274f1590` | si | = | 30587 |
| PYTHON/geo_visualization.py | `d17aa7deda80220e7873c7c2b7905e4658bbac785e58a541099c9fa4e29f09a0` | si | = | 13084 |
| PYTHON/ml_classification.py | `f25b991b7f156f6c5d1659d745f997073a305c66561e0755cfdf5c3e0e94a098` | si | = | 17606 |
| PYTHON/ml_regression.py | `f9eb97cb7a4a800ea5ee52eb25e6aa0ac8a589e05bc4eabe8a8d31f38004341c` | si | = | 16854 |
| PYTHON/network_graph.py | `5935536b4fe8b1f83186a1c15747523d3d578876256fd41fc36c1902f5fa9270` | si | = | 8613 |
| PYTHON/text_analysis.py | `6def342f3a719ac3f16036f0377be6c7f66bbac1402c7d74524b5a30116aff12` | si | = | 21664 |
| PYTHON/timeline_viewer.py | `98d785e94ed86a16169ea3fa75535254225be26b37aa76d557297c0d7e39e5ef` | si | = | 8251 |
| PYTHON/z_geo_live.py | `9942f16026e02cac7587c52092f51d32f10a5317b26d33a62a17641f6f45a831` | si | = | 5017 |
| R/DS_Wooldridge_Benchmark.Studio.R | `19b9eb431b4381e7cbb044d415b6a872b37049683b71bfd8b9f7a46d6c473f0b` | si | = | 19112 |
| R/Ejemplo_R.r | `b96381a99c395d2892b4f3546582c341b7506a0d0cfa5e15704b73b2bac6b23e` | si | = | 528 |
| R/R4XCL-RG-ML-Avanzado.R | `3fdfa32fdb254239ce875377ec57ea1138ea1085f3b3be4c7b229e7599375e3a` | si | = | 20487 |
| R/R4XCL-UT-Paquetes.R | `7a83cbeecc5229a35160dc12d8b0604dc6dae1592a61daa893c84445de994a94` | si | = | 2483 |
| R/RG_Davidson_MacKinnon.Studio.R | `81b879a533361ce2821edb75c84d0cd8fac03df0fc9bbb54eed9e11a01aaf38b` | si | = | 6224 |
| R/RG_FGLS.Studio.R | `1e88aae1e3dfd2729c26b6c2c59c282c7849d1cc7e995f095af6fc74dbb7681a` | si | = | 6561 |
| R/RG_Newey_West.Studio.R | `1903db4a5c8ffbd0188baf550f184fac234ce79e4f684b9f64f7c61c7a75891f` | si | = | 5211 |
| R/RG_RESET.Studio.R | `f5564952f8bb9b75fda60f926f9bcb2f87acdaf24de449dab20965afe08ea8e1` | si | = | 5373 |
| R/ST_ECM.Studio.R | `264af6109b1d54cac9df8470f8451ac92b2052e08eecc9a5336e9fa1dbae129b` | si | = | 9229 |
| R/ST_VAR.Studio.R | `1d729d3585ee5b0c2e1896767ee8486ab08cd1f54deb48c3f002a6bbcbfd1553` | si | = | 7307 |

Ocho de estos ficheros (`DS_Wooldridge_Benchmark.Studio.R`, `RG_Davidson_MacKinnon.Studio.R`, `RG_FGLS.Studio.R`, `RG_Newey_West.Studio.R`, `RG_RESET.Studio.R`, `ST_ECM.Studio.R`, `ST_VAR.Studio.R` y `TM_TextAnalysis.Studio.py`) ya estaban versionados en `src\Install\functions`, donde son idénticos a producción. Se copiaron también a `src\libreria` porque el encargo pedía todo lo que no estuviera en `src\libreria`. Quedan duplicados; la Fase 1 debe elegir un solo sitio (propuesta en §4, punto 5).

**Diferencias que se reportan y no se corrigieron** (el encargo es solo versionar lo ausente):

| Fichero | Situación | Diferencia con producción |
|---|---|---|
| `src/NEVEN-SIM/libreria/JULIA/J4XCL-ML-Avanzado.jl` | copia antigua en NEVEN-SIM | difiere de producción; la de `src/libreria/JULIA` es la de producción |
| `src/libreria/JULIA/functions.jl` | versionado | 17 líneas distintas (producción 647 líneas, repo 644) |
| `src/libreria/R/R4XCL-0-UT-InstalaPaqueterias.R` | versionado | 307 líneas distintas (producción 407, repo 228) |
| `src/libreria/R/R4XCL-AD-ACP.R` | versionado | 11 líneas distintas |
| `src/libreria/R/R4XCL-FX-Aleatorios.R` | versionado | 8 líneas distintas |
| `src/libreria/R/R4XCL-RG-Binaria.R` | versionado | 3 líneas distintas |
| `src/libreria/R/R4XCL-RG-2SLS.R` | versionado | solo finales de línea |
| 17 sidecars `.json` en `src/Install/functions` o `src/functions`, y `AGENT_INSTRUCTIONS.md` y `SIDECAR_FORMAT.md` en `src/docs` | versionados | difieren de producción: 3 sidecars y `AGENT_INSTRUCTIONS.md` solo en finales de línea; el resto en contenido (p. ej. los 6 sidecars `RG_*`/`ST_*`). Detalle en `inventario-produccion.json` (campo `repo`) |

Dist frente a producción (el encargo pedía el diff):

| Fichero | Diferencia |
|---|---|
| `aliases.json` | Dist (3.247 B) no tiene los alias ROC, AUC, CurvaROC ni Cholesky/Choleski |
| `J4XCL-MT-Matematicas.jl` | Dist (16.625 B) no tiene `JM_Cholesky` |
| `R4XCL-0-NevenX.R` | Dist (17.706 B) no tiene los alias de ROC y Cholesky |

Es decir, Dist es anterior al despliegue de ROC/Cholesky. El repositorio (`src/libreria`) coincide con producción en los dos últimos y en `aliases.json` (`src/Install/functions`).

## 2. Línea base del lint

Script: `src/scripts/neven_lint.py` (modo informe, siempre sale con 0). Test: `src/tests/test_neven_lint.py` (comprueba que corre y que el informe contiene CF-01..CF-12). Informes: `linea-base.md` y `linea-base.json` (esta carpeta). Se ejecutó sobre el repositorio y, en paralelo, sobre `C:\NEVEN\functions`; ambos coinciden salvo donde se indica.

Comando: `python src/scripts/neven_lint.py --prod-dir C:\NEVEN\functions --out-json ...\linea-base.json --out-md ...\linea-base.md`

| Regla | Aplicables | Cumplen | No cumplen | Observación |
|---|---|---|---|---|
| CF-01 nombre único / sin colisión | 170 | 159 | 11 | `R:ACP` (alias de `AD_ACP.C` y función real); 10 funciones Julia definidas a la vez en `functions.jl` y en un `J4XCL-*.jl`: `JC_Transformar`, `JC_Utilidades`, `JML_Clasificacion`, `JML_Clustering`, `JML_Estadistica`, `JM_Algebra`, `JM_Calculo`, `JM_EDO`, `JO_Optimizar`, `KNN` |
| CF-02 firma estándar de 7 posiciones | 108 | 0 | 108 | Ninguna función cumple. 42 usan un subconjunto de los nombres estándar en orden relativo correcto (opción B de D3). 10 ponen Y antes que X |
| CF-03 `TipoOutput` con default 0 | 108 | 36 | 72 | 43 sin `TipoOutput`; 27 con default 1 (13 Python, 7 Julia, 7 R); 2 escritas `TipoOutPut` |
| CF-04 metadato mínimo | 124 | 14 | 110 | 91 con descripción, 58 con categoría, 15 con `tipo_outputs`; 16 funciones Python públicas sin `register_function` |
| CF-05 sidecar con función existente | 25 | 17 | 8 | los 8 fantasma (abajo) |
| CF-06 alias con destino existente | 62 | 34 | 28 | los 28 fantasma (abajo) |
| CF-07 `.R` ASCII sin BOM y llaves balanceadas | 75 | 13 | 62 | 0 con BOM, 0 con llaves desbalanceadas; los 62 fallan solo por bytes no ASCII |
| CF-08 sin `library()` top-level | 75 | 75 | 0 | 0 en columna 0. Los 30 ficheros que cita la auditoría usan `library()`/`require()` indentado dentro de funciones (listados en el detalle) |
| CF-09 aridad ≤ 16 | 108 | 108 | 0 | |
| CF-10 versionada | 95 | 95 | 0 | antes de esta fase fallaban 28 de 95 ficheros de código de producción (los 28 copiados en §1) |
| CF-11 test dorado (heurística) | 108 | 9 | 99 | solo `MM_Cholesky`, `MR_Lineal`, `MR_ROC`, `R:`/`P:` `instalar`, `paquetes`, `verificar` aparecen en algún test |
| CF-12 documentos | 447 | 433 | 14 | 51 coincidencias en 14 ficheros (`NEVEN.x("Nombre", ...)` y `_function_aliases`) |

D4 (encabezado en la fila 1) no se puede medir de forma estática; queda para los tests dorados.

**Los 8 sidecars fantasma** (`function_name_xll` sin función en el código):

1. `R4XCL-AD-ClusteringJerarquico.json` → `AD_ClusteringJerarquico.C`
2. `RG_Davidson_MacKinnon.json` → `MR_Davidson_MacKinnon`
3. `RG_FGLS.json` → `MR_FGLS`
4. `RG_HECKIT.json` → `MR_HECKIT`
5. `RG_Newey_West.json` → `MR_Newey_West`
6. `RG_RESET.json` → `MR_RESET`
7. `ST_ECM.json` → `ST_ECM`
8. `ST_VAR.json` → `ST_VAR`

**Los 28 aliases fantasma** (de `aliases.json`, destino inexistente): `AD_Correlacion.C` (`Correlacion`, `Cor`), `GR_Histograma.C` (`Histograma`, `Hist`), `GR_BoxPlot.C` (`BoxPlot`, `Box`), `GR_Scatter.C` (`Scatter`, `Dispersion`), `GR_Correlaciones.C` (`Correlaciones`, `CorrPlot`), `GR_Barras.C` (`Barras`, `BarChart`), `AD_ClusteringJerarquico.C` (`Clustering`, `HClust`), `MR_Davidson_MacKinnon` (`Davidson`, `MacKinnon`), `MR_FGLS` (`FGLS`, `GLS`), `MR_HECKIT` (`Heckit`, `Heckman`), `MR_Newey_West` (`NeweyWest`, `HAC`), `MR_RESET` (`RESET`), `ST_ECM` (`ECM`, `Cointegracion`, `ErrorCorrection`), `ST_VAR` (`VAR`, `VectorAR`). La lista exacta, alias por alias, está en `linea-base.md`.

Dos ajustes de medición frente al informe de investigación: la comparación de nombres no distingue mayúsculas (Excel tampoco; `ST_AutoRegresivos` del alias existe como `ST_Autoregresivos`) y `NEVEN.Chart.*` se trata como función del XLL. Con ellos salen exactamente 8 y 28. `aliases.json` y la tabla `.neven_aliases` del despachador contienen los mismos 62 alias con los mismos destinos.

## 3. Ensayo de huecos

Libro: `ensayo-huecos.xlsx` (hojas `LEEME`, `Datos`, `DatosML`, `Ensayo`). Datos sintéticos propios. Se abrió con openpyxl para verificarlo (4 hojas, 8 fórmulas matriciales). Lo ejecuta el usuario en Excel con R, Julia y Python activos.

Cada columna de `Ensayo` es un caso, con su control sin hueco al lado:

| Caso | Fórmula | Si compacta (A) | Si no compacta y aplica el defecto (B) |
|---|---|---|---|
| R1 | `=R.KNN(X,Y,,1)` | ayuda con `K=1` | métricas con `K=5` |
| R2 | `=R.MR_Lineal(Y,X,,,Filtro,,,12)` | no sale la columna de 8 residuos (resumen o error) | columna de 8 residuos: 0,2358; -0,2981; -0,4072; 0,497; 0,4085; -0,6079; 0,3831; -0,2112 |
| J1 | `=J.JML_KNN(X,Y,,1)` | lista de ayuda de 5 líneas | `Accuracy: ...%` con `K=3` (la hipótesis C da error por `nothing`) |
| P1 | `=P.KNN(X,Y,,1)` | métricas con `K=1` | métricas con `K=5` (la hipótesis C da error por `None`) |

El usuario escribe A, B, C u O en la fila 9 de cada columna y devuelve la hoja o una captura. Los esperados son inferencias del código (report.md §1.5), no mediciones; los residuos de R2 se calcularon con mínimos cuadrados sobre los 8 datos que deja pasar el filtro. Si un control (sin hueco) no coincide con B, ese caso no es concluyente. Las celdas sobrantes de cada bloque muestran `#N/A`, es normal.

## 4. Propuesta de Fase 1 (ordenada, sin tocar C++)

Todo lo que sigue respeta D1 a D6: forma `Motor.Procedimiento(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, [extras desde la 8])`, nombres cortos, errores `#NEVEN! Motor.Proc: mensaje`. Ningún nombre existente deja de funcionar.

1. **Documento único `CONTRATO_FUNCIONES.md`** en `src/docs`. Contiene la firma de 7 posiciones fijas (D1 a D3), el encabezado interno (D4), el formato de error (D5), los nombres cortos con los largos como alias (D6), cómo añadir una función en R, Julia y Python y el papel del sidecar. Sustituye a `COMO_AGREGAR_FUNCIONES.md` y a la parte de `NevenX` de `SIDECAR_FORMAT.md`. Entradas: este informe y `decisiones.md`.
2. **Corregir la documentación** que el lint ya localiza (CF-12): las 51 coincidencias de `NEVEN.x("Nombre", ...)` y de `_function_aliases` en 14 ficheros, y reducir las cuatro copias de `COMO_AGREGAR_FUNCIONES.md` a una. La forma correcta es `=P.Nombre(...)` o `=NEVEN.P.Call("Nombre", ...)`.
3. **Limpiar los fantasmas** (CF-05, CF-06). Para cada uno de los 8 sidecars y los 28 aliases el autor decide entre borrar o implementar; hay que decidir primero porque `GR_*.Studio.R` y `*.Studio.R` existen con otros nombres (p. ej. `RG_FGLS.Studio.R` frente a `MR_FGLS`). Si se borra, se hace en `aliases.json` y en la tabla `.neven_aliases` a la vez (hoy son idénticas); eso toca `R4XCL-0-NevenX.R` y exige ASCII sin BOM y llaves balanceadas (INV-NX-01/02).
4. **Resolver las colisiones de CF-01**: `ACP` (alias de `AD_ACP.C` y función propia de `ML-Avanzado`) y las 10 funciones Julia duplicadas entre `functions.jl` y los módulos `J4XCL-*.jl`. El autor decide cuál es el canónico; hoy gana el último que se carga.
5. **Una sola ubicación por función**: elegir `src/libreria` y retirar los 8 duplicados de `src/Install/functions` (o a la inversa), y regularizar las 6 funciones versionadas que difieren de producción (§1) tras confirmar con el autor que producción es la buena.
6. **Lint obligatorio para funciones nuevas con lista blanca.** Añadir a `neven_lint.py` un modo `--enforce` y un fichero `src/scripts/neven_lint_allowlist.json` generado desde la línea base: las funciones y ficheros que existen hoy (los de `linea-base.json`) quedan exentos; una función nueva debe cumplir CF-01, CF-02 (firma de 7 posiciones), CF-03, CF-04, CF-05, CF-06, CF-07, CF-08, CF-09, CF-10 y CF-12. El test pasa de informar a fallar solo para lo que no está en la lista blanca. CF-11 pasa a obligatorio cuando exista el helper de test dorado.
7. **Plantillas por motor** (`src/libreria/PLANTILLAS/`): una función mínima en R, Julia y Python con las 7 posiciones, `TipoOutput=0` como ayuda, metadato y `register_function` para Python. Reemplazan `Ejemplo_R.r`, `Ejemplo_J.jl` y `Ejemplo_P.py`.
8. **Actualizar la ontología** (P2 `libreria_r`, `sidecars_json`, `dispatcher_nevenx`) antes de la Fase 2: `INV-NX-03` y `INV-LR-03` cambian con el formato de error `#NEVEN!` y la posición fija de `TipoOutput`.

Antes de la Fase 2 (motor) hace falta el resultado del ensayo del punto 3: si los motores compactan, el cambio de omitidos altera resultados y se activa por motor con una opción en `neven-config.json`.

## 5. Pruebas

Suite de Python en el worktree (`python -m pytest`, sin `PYTHONDONTWRITEBYTECODE`), ejecutada fichero por fichero con límite de 150 s porque con el servidor de producción y los motores en marcha tres ficheros se cuelgan. Resultado: 564 pasados, 18 fallos y 2 errores en los 36 ficheros que terminan; `test_neven_lint.py` pasa.

- **Colgados (3 ficheros):** `test_http_server_6_1.py`, `test_http_server_7_5.py` y `test_http_server_7_6.py` (llaman a manejadores que usan los pipes reales de ControlR). Se colgaron igual en la base `e88e551` extraída con `git archive` (100 s de límite).
- **Fallos que no figuran en `python_baseline_failures.txt`:** 7. Son 3 de `test_http_server_6_5.py` (`TestNoPipeClientReturns503`, `TestBrokenPipeReconnect`) y 4 de `test_start_studio_4_4.py` (`TestEnabledLanguagesControlProcessLaunch`). Los mismos 12 fallos de esos dos ficheros (3 y 9) ocurren en la base `e88e551` sin mis cambios: dependen de que producción esté corriendo. El resto de los 18 fallos y los 2 errores están en el fichero de línea base.
- **Fallos nuevos causados por esta fase:** 0.

Comando del lint: `python src/scripts/neven_lint.py --prod-dir C:\NEVEN\functions --out-json ...\linea-base.json --out-md ...\linea-base.md` (sale con 0).
