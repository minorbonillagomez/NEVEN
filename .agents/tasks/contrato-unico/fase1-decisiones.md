# Contrato único, Fase 1: informe para decisión del autor (Paso B)

Rama `contrato-fase1`. Es un informe: no se implementó B1, B2 ni B3. No se tocó C++, ni `C:\NEVEN` (solo lectura), ni `CHAT.md`, ni `/api/functions`. ROC y Cholesky siguen congelados. Las decisiones vinculantes son D1-D7, F1-1..F1-4 (`decisiones.md`).

Fuentes: `fase0.md`, `report.md`, `argumentos-directos.md`, `linea-base.json`, `inventario-produccion.json`, código del worktree (`src/libreria`, `src/Install/functions`) y producción (`C:\NEVEN\functions`). Banco de pruebas de ACP: `acp_compare.R` y `acp_compare.out.txt` (esta carpeta del plan: `.agents\tasks\contrato-fase1\`), ejecutado con `Rscript` de R 4.6.1.

Lectura rápida de lo encontrado:

- Los 8 sidecars fantasma no son archivos huérfanos: su `function_name` (el `.Studio`) existe y funciona en Studio. Lo que falta es la función de Excel (`function_name_xll`). Borrar el sidecar entero rompería Studio. "Borrar" significa quitar solo `function_name_xll` y `nevenx_positions`.
- Ninguna de las 28 aliases fantasma aparece en un libro del repositorio. Sí aparecen en la documentación, en el catálogo del agente de IA y en la skill `econometria`, que enseñan fórmulas que hoy fallan.
- `AD_ACP.C` y la `ACP` de `ML-Avanzado` dan los mismos valores propios y cargas, pero difieren en argumentos, encabezado, salidas y en la escala de las coordenadas (1,0%).
- De las 6 funciones repo ≠ producción, 3 son correcciones de errores reales del repositorio (producción llama a una función inexistente o a un archivo inexistente), 1 es solo fin de línea y 2 requieren decisión (`functions.jl`, `InstalaPaqueterias`).

---

## B1. Sidecars y aliases fantasma (F1-1)

Cómo se leyó: "fantasma" = el nombre de destino no existe como función de Excel en `C:\NEVEN\functions` ni en `src/libreria`. Búsqueda del nombre en todo el repositorio (`git grep`), en producción, y en las fórmulas de todos los libros `.xlsx/.xlsm` del repositorio.

Hechos comunes a los 8 sidecars:

- Cada sidecar declara `function_name` (p. ej. `RG_FGLS.Studio`) y `file` (`RG_FGLS.Studio.R`). Esa función existe, recibe `data.frame` y devuelve "slots" para Studio con `r_object_to_slots()`. No tiene parámetro `TipoOutput` y no entrega una matriz para una celda.
- `function_name_xll` y `nevenx_positions` apuntan a una función de Excel (`MR_FGLS`, ...) que nunca se escribió. El Tab Ayuda (`neven_http_server.py:4317`) lista como "usable desde Excel" toda función con `function_name_xll`, así que hoy muestra 8 fórmulas que fallan.
- Si se llama `=NevenX.R("MR_FGLS", ...)` el despachador responde `NevenX: proceso 'MR_FGLS' no encontrado.` (`R4XCL-0-NevenX.R`, rama `is.null(fn)`).
- Llamar a la función Studio por nombre desde NevenX (`=NevenX.R("RG_FGLS.Studio", ...)`) pasaría el filtro de nombres de argumento, pero devolvería la lista de slots. No lo probé en Excel.
- No existe ninguna fórmula `R.<nombre>` de estos 8 en los libros del repositorio.
- Borrar `function_name_xll` también exige quitar los alias asociados en `aliases.json` y en la tabla `.neven_aliases` de `R4XCL-0-NevenX.R` (INV-NX-01/02: ASCII sin BOM, llaves balanceadas).

### B1.a. Ocho sidecars

| # | Sidecar → `function_name_xll` | Qué se encontró | Riesgo de borrar (quitar `function_name_xll`) | Recomendación |
|---|---|---|---|---|
| 1 | `R4XCL-AD-ClusteringJerarquico.json` → `AD_ClusteringJerarquico.C` | Existe `AD_ClusteringJerarquico.Studio(data, K, Escala, Metodo, Distancia)` en `R4XCL-AD-ClusteringJerarquico.Studio.R`. No hay función XLL. Los alias `Clustering` y `HClust` apuntan a ella. En Julia, `J.Clustering` es k-medias (6 usos en `JULIA.xlsx`), no jerárquico. | Bajo: ningún libro lo usa. Se pierde la entrada del Tab Ayuda y la skill/docs pierden la referencia. | **Implementar** `R.Jerarquico` (envoltorio de 7 posiciones; `K`, `Metodo` y `Distancia` en posiciones 8-10). Si no se implementa, quitar `function_name_xll`. El alias `Clustering` debe borrarse en cualquier caso (choca en significado con `J.Clustering`). |
| 2 | `RG_Davidson_MacKinnon.json` → `MR_Davidson_MacKinnon` | Existe `RG_Davidson_MacKinnon.Studio(data_Y, data_X_A, data_X_B, NivelAlpha)`. Cubierta por `test_rg_econometrico.R` (solo la versión Studio). Citada en documentación y ontología. | Bajo para libros (0). Medio para documentación y agente de IA (cita la función). | **Implementar** `R.DavidsonMacKinnon`: `SetDatosX`=A, `SetDatosY`=Y, segundo conjunto X_B en posición 8, `NivelAlpha` en 9 (permitido por D3). |
| 3 | `RG_FGLS.json` → `MR_FGLS` | Existe `RG_FGLS.Studio(data_Y, data_X, NivelAlpha)`. Ejemplo citado en `decisiones.md` F1-1. | Bajo (0 libros). Documentación y skill `econometria` ya la mencionan. | **Implementar** `R.FGLS` (7 posiciones, `NivelAlpha` en 8). Es la más sencilla de las 8. |
| 4 | `RG_HECKIT.json` → `MR_HECKIT` | Existe `RG_HECKIT.Studio(data_Y_obs, data_X_outcome, data_S_binary, data_X_selection, NivelAlpha)`. Documentada en `Diccionario_Funciones.md` como `MR_HECKIT`. | Bajo (0 libros). | **Implementar** `R.Heckit`: `SetDatosY`=Y observada, `SetDatosX`=X de resultado, `S_binary` en 8, `X_selection` en 9, `NivelAlpha` en 10. Es la de mayor esfuerzo por tener 4 rangos. |
| 5 | `RG_Newey_West.json` → `MR_Newey_West` | Existe `RG_Newey_West.Studio(data_Y, data_X, Rezagos, NivelAlpha)`. | Bajo (0 libros). | **Implementar** `R.NeweyWest` (`Rezagos` en 8, `NivelAlpha` en 9). |
| 6 | `RG_RESET.json` → `MR_RESET` | Existe `RG_RESET.Studio(data_Y, data_X, Potencia, NivelAlpha)`. | Bajo (0 libros). | **Implementar** `R.RESET` (`Potencia` en 8, `NivelAlpha` en 9). |
| 7 | `ST_ECM.json` → `ST_ECM` | Existe `ST_ECM.Studio(data_Series, MaxRezagos, CriterioSel, NivelCoint, TipoPrueba)`. Un solo rango de entrada. Aparece en `functions_catalog.json`, `kg_function_map.json`, `neven_ai_service.py`, `TaskPane/lang/en.js`, skill `econometria` (`NevenX.R("ST_ECM", ...)`). | Medio: el agente de IA y la skill generan fórmulas con este nombre. | **Implementar** `R.ECM` (`SetDatosX`=serie; parámetros en 8-11). |
| 8 | `ST_VAR.json` → `ST_VAR` | Existe `ST_VAR.Studio(data_Series, MaxRezagos, CriterioSel, TipoConst, HorizontePron)`. Mismas referencias que `ST_ECM`, además `taskpane.html` y `INTEGRACION_ONTOLOGIA.md`. | Medio, igual que `ST_ECM`. | **Implementar** `R.VAR` (parámetros en 8-11). |

Elementos a favor de implementar los 8: las dependencias R ya están pedidas en la versión del repositorio de `UT_INSTALACION_WEB` (agrega `AER`, `sampleSelection`, `vars`, `urca`, `lmtest`, `sandwich`; ver B3 #2), y las 7 funciones `.Studio` existentes ya tienen prueba (`test_rg_econometrico.R`). Costo: un envoltorio R por función que prepare los datos con `R4XCL_INT_DATOS`, llame a la función Studio y aplane los slots según `tipo_outputs` del sidecar (0 = ayuda). No requiere C++. Alternativa de costo mínimo: quitar `function_name_xll` y `nevenx_positions` de los 8 sidecars y sus aliases; Studio sigue igual.

### B1.b. Veintiocho aliases

Los alias de las filas 1-14 dependen de la decisión del sidecar correspondiente (si se implementa la función, el alias queda válido porque su destino existirá). Las filas 15-28 no tienen sidecar.

| # | Alias → destino | Qué se encontró | Riesgo de borrarlo | Recomendación |
|---|---|---|---|---|
| 1 | `Clustering` → `AD_ClusteringJerarquico.C` | Destino inexistente. `J.Clustering` ya es k-medias. | Ninguno en libros; el nombre confunde entre motores. | **Borrar** (aunque se implemente `Jerarquico`) |
| 2 | `HClust` → `AD_ClusteringJerarquico.C` | Destino inexistente; Studio sí existe. | Ninguno. | Redirigir a `Jerarquico` si se implementa; si no, borrar |
| 3 | `Davidson` → `MR_Davidson_MacKinnon` | Destino inexistente; Studio sí existe. | Ninguno. | Redirigir si se implementa; si no, borrar |
| 4 | `MacKinnon` → `MR_Davidson_MacKinnon` | Igual que 3. | Ninguno. | Igual que 3 |
| 5 | `FGLS` → `MR_FGLS` | Destino inexistente; Studio `RG_FGLS.Studio`. | Ninguno. | Redirigir a `FGLS` (nombre corto oficial) si se implementa; si no, borrar |
| 6 | `GLS` → `MR_FGLS` | Igual que 5. | Ninguno. | Igual que 5 |
| 7 | `Heckit` → `MR_HECKIT` | Destino inexistente; Studio `RG_HECKIT.Studio`. | Ninguno. | Redirigir si se implementa; si no, borrar |
| 8 | `Heckman` → `MR_HECKIT` | Igual que 7. | Ninguno. | Igual que 7 |
| 9 | `NeweyWest` → `MR_Newey_West` | Destino inexistente; Studio sí existe. | Ninguno. | Redirigir si se implementa; si no, borrar |
| 10 | `HAC` → `MR_Newey_West` | Igual que 9. | Ninguno. | Igual que 9 |
| 11 | `RESET` → `MR_RESET` | Destino inexistente; Studio sí existe. | Ninguno. | Redirigir si se implementa; si no, borrar |
| 12 | `ECM` → `ST_ECM` | Destino inexistente; Studio sí existe. | Ninguno en libros; skill/IA lo citan. | Redirigir si se implementa; si no, borrar |
| 13 | `Cointegracion` → `ST_ECM` | Igual que 12. | Ninguno. | Igual que 12 |
| 14 | `ErrorCorrection` → `ST_ECM` | Igual que 12. | Ninguno. | Igual que 12 |
| 15 | `VAR` → `ST_VAR` | Destino inexistente; Studio sí existe. | Ninguno. | Redirigir si se implementa; si no, borrar |
| 16 | `VectorAR` → `ST_VAR` | Igual que 15. | Ninguno. | Igual que 15 |
| 17 | `Correlacion` → `AD_Correlacion.C` | No existe función R. Hay `P.Correlacion`; en R la matriz de correlación sale de `AD_ACP.C` TipoOutput 1. | Ninguno. | **Borrar**. Opcional: implementar `R.Correlacion` en la categoría Análisis de datos. |
| 18 | `Cor` → `AD_Correlacion.C` | Igual que 17. | Ninguno. | **Borrar** |
| 19 | `Histograma` → `GR_Histograma.C` | No existe `GR_Histograma.C`. Existe `GR_Histograma.Studio` (solo Studio, sin sidecar). En Excel, `GR_QuickPlot(X, Y, TipoGrafico=4)` dibuja histogramas. | Ninguno. Redirigir a `GR_QuickPlot` cambiaría la firma sin avisar. | **Borrar** |
| 20 | `Hist` → `GR_Histograma.C` | Igual que 19. | Ninguno. | **Borrar** |
| 21 | `BoxPlot` → `GR_BoxPlot.C` | No existe función Excel. `GR_BoxPlot.Studio` solo Studio. `GR_Graficos.D` dibuja boxplot. | Ninguno. | **Borrar** |
| 22 | `Box` → `GR_BoxPlot.C` | Igual que 21. | Ninguno. | **Borrar** |
| 23 | `Scatter` → `GR_Scatter.C` | No existe. `GR_Scatter.Studio` solo Studio. `GR_QuickPlot` TipoGrafico 3. | Ninguno. | **Borrar** |
| 24 | `Dispersion` → `GR_Scatter.C` | Igual que 23. | Ninguno. | **Borrar** |
| 25 | `Correlaciones` → `GR_Correlaciones.C` | No existe. `GR_Correlaciones.Studio` solo Studio. `AD_ACP.C` TipoOutput 3 dibuja `chart.Correlation`. | Ninguno. | **Borrar** |
| 26 | `CorrPlot` → `GR_Correlaciones.C` | Igual que 25. | Ninguno. | **Borrar** |
| 27 | `Barras` → `GR_Barras.C` | No existe. `GR_Barras.Studio` solo Studio. `GR_QuickPlot` TipoGrafico 1. Es el único destino ausente de la tabla `.neven_aliases` pero presente en `aliases.json`: aparece solo en `aliases.json` (1 archivo) y no en `R4XCL-0-NevenX.R`. | Ninguno. | **Borrar** |
| 28 | `BarChart` → `GR_Barras.C` | Igual que 27. | Ninguno. | **Borrar** |

Dónde habría que tocar para borrar (si el autor lo aprueba): `src/Install/functions/aliases.json` (alias directos e inversos), tabla `.neven_aliases` de `R4XCL-0-NevenX.R` (ontología P2 INV-NX-01/02), `docs/agent-context/ALIASES.md`, `Diccionario_Funciones.md`, `functions_catalog.json`, `kg_function_map.json`, y las referencias de la skill `.agents/skills/econometria`. Hallazgo menor: el fila 27 indica que `GR_Barras.C` figura solo en `aliases.json`; el resto de destinos figuran también en `R4XCL-0-NevenX.R`.

Escaneo de libros: 0 fórmulas de los 36 elementos (8 sidecars + 28 aliases) en R. Las únicas coincidencias de nombres son `J.Clustering` (Julia, otra función) y menciones en texto de la skill y de `CHAT_ARCHIVO_2026.md`.

---

## B2. ACP: comparación y migración (F1-2 resuelta: `R.ACP()` = `AD_ACP.C`)

Decisión del autor: `R.ACP()` corresponde a `AD_ACP.C`; `AD_ACP.C` sigue como alias. Esta sección describe la comparación y propone qué hacer con la `ACP` de `R4XCL-RG-ML-Avanzado.R` (que hoy responde a `=R.ACP`).

### B2.a. Ficha comparativa

| Aspecto | `ACP` (ML-Avanzado, hoy `=R.ACP`) | `AD_ACP.C` (`R4XCL-AD-ACP.R`) |
|---|---|---|
| Firma | `ACP(SetDatosX, n_componentes = 2, TipoOutput = 0)` | `AD_ACP.C(SetDatosX, Escala = 0, Filtro = NULL, TipoOutput = 0, SetDatosPredecir = NULL)` |
| Posición de `TipoOutput` | 3 | 4 |
| Posición 2 | `n_componentes` (número de componentes) | `Escala` (0/1) |
| Encabezado en la primera fila | No: espera una matriz numérica. Con encabezado falla: `'x' must be numeric or complex`. | Sí: espera encabezado (`R4XCL_INT_DATOS`). Sin encabezado falla: `undefined columns selected`. |
| Algoritmo | `prcomp(X, center=TRUE, scale.=TRUE, rank.=nc)`; siempre estandariza | `princomp(DT, cor=TRUE)`; usa la matriz de correlación, de modo que `Escala` no cambia ningún resultado (comprobado: 0 y 1 dan los mismos valores propios) |
| Filtro de filas | No | Sí (`Filtro`, rango con encabezado). Comprobado con 5 filas excluidas: los valores propios cambian como se espera. |
| Datos nuevos (predicción) | No | `SetDatosPredecir`, solo en `TipoOutput 11` (con error, ver abajo) |
| Componentes devueltos | Los primeros `nc` | Todos los de la matriz (4 de 4 en la prueba) |
| Dependencias | Solo R base. `.ml_html_report` para `TipoOutput 5`. | `R4XCL_INT_DATOS` y `R4XCL_INT_PROCEDIMIENTOS` (archivos `Interno`), `svDialogs` (la ruta de texto de `R4XCL_INT_DATOS_TEXTO` hace `require(svDialogs)`; no está instalado en este Rscript), `PerformanceAnalytics` (salida 3), `BERT.graphics.device` (salidas 3 y 12), `ggplot2` (salida 99), `Extraer_outputs` (salida 13) |
| Sidecar | Ninguno | `R4XCL-AD-ACP.json` (`function_name_xll` = `AD_ACP.C`; Studio usa `AD_ACP.Studio`) |
| Alias | Ninguno | `ACP` y `PCA` en `aliases.json` y `.neven_aliases` |
| Libros del repositorio | 0 fórmulas `=R.ACP` | `R4XL-ACP.xlsx` (`=R.AD_ACP.C(DATOS!C1:F51, B3, DATOS!G1:G51, B2)`); `report.md` cuenta 2 usos de `R.AD_ACP.C` en libros |
| Otros consumidores | `neven_ai_service.py` cita `R.AD_ACP` | `datalab.js` (`id === 'AD_ACP'`), `functions_catalog.json`, `Diccionario_Funciones.md`, `Manual_de_mantenimiento.md` |

### B2.b. Salidas (`TipoOutput`)

| Salida | `ACP` (ML-Avanzado) | `AD_ACP.C` |
|---|---|---|
| 0 | Lista de salidas (texto, 7 líneas) | Lista de procedimientos (13 entradas) |
| 1 | Varianza explicada por componente (texto, p. ej. `PC1: 58.13% (acum: 58.13%)`) | Matriz de correlaciones |
| 2 | Cargas (texto: `PC1: 0.6318, 0.584, ...`) | Matriz de covarianzas |
| 3 | Coordenadas (matriz `n × nc`) | Gráfico de correlaciones (`PerformanceAnalytics`, abre un dispositivo gráfico) |
| 4 | Valores propios (texto: `L1: 2.3251`) | Cargas (`p × p`) más fila de valores propios |
| 5 | Informe HTML en el Viewer | Coordenadas de individuos (`n × p`) |
| 6 | No existe | cos² de individuos |
| 7 | No existe | Contribución de individuos |
| 8 | No existe | Tabla `valores propios | aporte a la varianza | aporte acumulado` |
| 9 | No existe | cos² de variables |
| 10 | No existe | Contribución de variables |
| 11 | No existe | "Predicción fuera de muestra" |
| 12 | No existe | Biplot (`BERT.graphics.device`) |
| 13 | No existe | `Extraer_outputs(res.pca, "AD_ACP")` (tabla completa) |
| 99 | No existe | Biplot embebido (PNG) |

La descripción del atributo de `AD_ACP.C` (al final del archivo) lista 10 salidas con otra numeración y tiene caracteres corruptos (`Contribuci?n`); no coincide con el código.

### B2.c. Resultados con datos sintéticos

Datos: 50 filas × 4 variables (`set.seed(42)`, dos factores latentes, variables a escalas de 0,1 a 100). Resultados completos en `acp_compare.out.txt`.

| Magnitud | `ACP` (prcomp) | `AD_ACP.C` (princomp) | Diferencia |
|---|---|---|---|
| Valores propios | 2,3251; 1,0929; 0,5607; 0,0213 | 2,3251; 1,0929; 0,5607; 0,0213 | 0 (4 decimales) |
| Varianza explicada PC1, PC2 | 58,13 %; 27,32 % | 58,13 %; 27,32 % | 0 |
| Cargas PC1 | 0,6318; 0,584; −0,149; 0,4874 | 0,6318; 0,5840; −0,1490; 0,7011 (en `Comp.1`: a, b, c iguales) | Diferencia absoluta máxima 4,2e-16 en las 2 primeras componentes (mismo signo) |
| Coordenada fila 1 PC1 | 1,4757 | 1,4907 | `AD` = `ACP` × 1,01015 = √(n/(n−1)) con n = 50 (princomp divide entre n, prcomp entre n−1). La correlación entre ambas columnas es 1,000000. |
| Desviación típica de PC1 | 1,5248 | 1,5403 | 1,0 % |
| `Escala` 0 frente a 1 | no aplica | idénticos | `Escala` no tiene efecto en ACP |
| Dato faltante | `infinite or missing values in 'x'` | `'x' must contain finite values only` | Ambas fallan |
| `TipoOutput 11` con `SetDatosPredecir` | no existe | `'list' object cannot be coerced to type 'double'` | Error. El código usa `p`, `nombresX` e `ind.sup`, que no están definidos en la función. Además `missing(SetDatosPredecir)` es falso cuando el despachador pasa el argumento, así que la rama sin predecir tampoco es fiable. |
| `Filtro = NULL` con rango con encabezado | no aplica | `'x' must contain finite values only` en el banco | En el banco de pruebas (data.frame con listas por columna) `R4XCL_INT_DATOS` entra por la ruta de texto, que usa `nrow` con el encabezado incluido y añade una fila `NA`. No lo he reproducido en Excel. Hay que comprobarlo con el libro antes de migrar, porque afecta a todo usuario que deje `Filtro` vacío (D4). |

Conclusión numérica: ambas implementaciones calculan el mismo modelo. Cambian el formato de las salidas, el escalado de las coordenadas (1,0 % para n = 50, menor cuanto mayor es n) y los requisitos de entrada.

### B2.d. `J.ACP` y `P.ACP` (solo descripción)

| | `J.ACP` | `P.ACP` |
|---|---|---|
| Archivo | `J4XCL-ML-Avanzado.jl` (copia antigua en `NEVEN-SIM/libreria/JULIA`) | `ml_regression.py` |
| Firma | `ACP(SetDatosX, n_componentes=2, TipoOutput=1)` | `ACP(datos, n_componentes=2, TipoOutput=1)` |
| Salidas | 0 lista; 1 varianza; 2 cargas; 3 coordenadas; 4 valores propios; 5 resumen (J) / informe visual (P) | 0 a 5, mismo esquema que la `ACP` de R de ML-Avanzado |
| Motor numérico | Julia (sin biblioteca externa) | `scikit-learn` (`StandardScaler` + `PCA`) |
| Encabezado, filtro, escala | No | No |

Las tres `ACP` actuales (R de ML-Avanzado, J y P) comparten el esquema `X, n_componentes, TipoOutput` con salidas 0-5; `AD_ACP.C` es la única con el esquema de 5 argumentos. Si `R.ACP` pasa a ser `AD_ACP.C`, `J.ACP` y `P.ACP` deben adoptar la firma del contrato: `(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, NComponentes)`. Hoy la línea base marca `J:ACP` con 6 incidencias de firma (posición 2 es `n_componentes`, `TipoOutput` en posición 3, faltan `Categorica`, `Filtro`, `TipoOutput` en 6 y `SetDatosPredecir`) y `P:ACP` igual. Aquí solo se describe; no se cambió.

### B2.e. Qué hacer con la `ACP` de ML-Avanzado y cómo migrar

Propuesta:

1. `R.ACP` pasa a ser `AD_ACP.C`. El nombre `AD_ACP.C` queda como alias (D6). Sin cambio de resultados para los libros que ya llaman `R.AD_ACP.C` (`R4XL-ACP.xlsx`) ni para `=NevenX.R("ACP", ...)`, que ya apuntaba a `AD_ACP.C` por alias.
2. La implementación de ML-Avanzado conserva su código, pero con otro nombre corto: **`ACPResumen`** (propuesta). Un libro de usuario con `=R.ACP(X, 2, 1)` que quiera los mismos resultados cambia el nombre a `=R.ACPResumen(X, 2, 1)`. Alternativa: retirarla y absorber sus dos aportes únicos en `AD_ACP.C` (el número de componentes como parámetro 8 `NComponentes`, y el informe en Viewer como una salida nueva). Retirar es más limpio; `ACPResumen` evita una migración forzada.
3. Los usuarios de `=R.ACP(...)` de ML-Avanzado notarán, si no cambian la fórmula:
   - El segundo argumento deja de ser el número de componentes y pasa a ser `Escala`; `=R.ACP(X,2,1)` lee `Escala=2, Filtro=1`, sin aviso y con resultados distintos.
   - Hace falta encabezado en la primera fila (hoy no).
   - `TipoOutput` cambia de significado: ML 1 (varianza en texto) → AD 8 (columna `Aporte a la Varianza`); ML 2 (cargas en texto) → AD 4; ML 3 (coordenadas de `nc` columnas) → AD 5 (todas las columnas, ×1,0 % en la escala); ML 4 (valores propios en texto) → AD 8, primera columna; ML 5 (informe en Viewer) → no tiene equivalente; ML 0 → AD 0 (otra lista).
   - Devuelve todas las componentes, no solo las `nc`.
4. Antes de la Fase 2 hay que unificar el `TipoOutput` entre motores (hoy 0-5 en J y P frente a 0-13 en `AD_ACP.C`). Es una decisión de contrato, no de esta fase.
5. Arreglos que `AD_ACP.C` necesita antes de ser la oficial (no hechos): la salida 11 usa variables inexistentes; la descripción del atributo no coincide con el código; hay que confirmar en Excel el caso `Filtro` vacío (arriba). Además la copia de producción tiene un bloque `DEBUG TEMPORAL` para `TipoOutput 98` que la del repositorio ya no tiene (B3 #3).

---

## B3. Las 6 funciones cuyo archivo del repositorio difiere de producción (F1-4)

Identificadas desde `fase0.md` §1, `linea-base.json` e `inventario-produccion.json`: `functions.jl`, `R4XCL-0-UT-InstalaPaqueterias.R`, `R4XCL-AD-ACP.R`, `R4XCL-FX-Aleatorios.R`, `R4XCL-RG-Binaria.R`, `R4XCL-RG-2SLS.R`. Se compararon byte a byte y ignorando los finales de línea. Los seis archivos tienen la misma única versión en git (`3762ec4`, "reorganizar estructura", 11-10-2026). Las diferencias coinciden con las anotaciones `CM-BAJ-0xx v2.3` de `docs/Depuracion/ElementosMejorados03AGO2026.md`: el repositorio contiene una limpieza de agosto que nunca se desplegó, y producción recibió después cambios que el repositorio no tiene.

| # | Archivo | Diff resumido | Qué cambia en el comportamiento | Recomendación |
|---|---|---|---|---|
| 1 | `JULIA/functions.jl` (17 líneas) | El repositorio quita `TestAdd` y `EigenValues` (funciones de prueba). Además cambia `KNN(a...) = JML_KNN(a...)` y `Regresion(a...) = JML_Regresion(a...)` por `JML_Clasificacion(a...)`, con un comentario que dice que `JML_KNN` y `JML_Regresion` no existen. Eso es falso: ambas están definidas en el mismo archivo (líneas 510 y 568, en producción y en el repositorio). | Quitar las dos funciones de prueba no afecta a ningún libro (0 usos en libros). El cambio de `Regresion` hace que `J.Regresion` (documentada en `Diccionario_Funciones.md`) llame a la función de clasificación en vez de a la regresión: resultados distintos. `KNN` además lo redefine `J4XCL-ML-Avanzado.jl`, que carga después (orden alfabético) y gana en ambos casos; allí el cambio de `functions.jl` no se nota. | **Conservar producción** para `KNN` y `Regresion`. Aplicar sobre producción solo el borrado de `TestAdd` y `EigenValues` (opcional). Resolver `KNN` doble en la limpieza de colisiones CF-01. |
| 2 | `R/R4XCL-0-UT-InstalaPaqueterias.R` (306 líneas; producción 407, repositorio 229) | El repositorio reescribe `UT_INSTALACION_LOCAL`: en vez de instalar `.tar.gz` locales de 2017-2018, instala desde CRAN por grupos 1-17. En `UT_INSTALACION_WEB` añade `AER`, `sampleSelection`, `vars`, `urca`, `lmtest`, `sandwich` y cambia el repositorio de un snapshot fijo de 2018 a `cloud.r-project.org`. | `R.instalar` y las instalaciones del asistente descargarían versiones actuales (compatibles con R 4.6.1) en lugar de versiones de 2017-2018 que no compilan. Las dependencias nuevas son las que necesitan las 7 funciones econométricas de B1. Riesgo: depende de red y de CRAN en cada instalación; no se probó. | **Conservar el repositorio**, previa prueba de `R.instalar` (grupos 1, 5 y 11) y de `UT_INSTALACION_WEB` en un equipo con red. Producción hoy usa una versión obsoleta. |
| 3 | `R/R4XCL-AD-ACP.R` (11 líneas) | Producción tiene un bloque `# DEBUG TEMPORAL` al inicio de `AD_ACP.C` que, con `TipoOutput == 98`, devuelve clase y dimensiones de los argumentos. El repositorio no lo tiene. | Solo cambia el valor 98, que no usa ningún archivo del frontend ni del servidor (búsqueda en `TaskPane/*.js` y `startup/*.py`). Ninguna otra salida cambia. | **Conservar el repositorio** (sin el bloque de depuración). Producción mantiene la copia con depuración hasta que se despliegue. |
| 4 | `R/R4XCL-FX-Aleatorios.R` (8 líneas) | Producción ejecuta `source("~/BERT2/functions/INTERNO/R4XCL-INTERNO.R")` dentro de `FX_Distancias`; el repositorio elimina esa línea (`CM-BAJ-004`). | El archivo `~/BERT2/functions/INTERNO/R4XCL-INTERNO.R` no existe en este equipo. En producción esa rama falla con error de archivo; en el repositorio sigue sin `source` y usa las funciones internas ya cargadas. | **Conservar el repositorio**: corrige un error real. |
| 5 | `R/R4XCL-RG-Binaria.R` (3 líneas) | Producción llama a `A <- R4XCL_INT_DESCRIPCION()` en `TipoOutput == 8` (línea 134); el repositorio la elimina (`CM-BAJ-003`). | `R4XCL_INT_DESCRIPCION` no está definida en ningún `.R` de producción (búsqueda en `C:\NEVEN\functions`). `MR_Binario.C` con `TipoOutput 8` falla en producción con `could not find function`. El repositorio lo arregla. El resultado de `A` no se usaba. | **Conservar el repositorio**. |
| 6 | `R/R4XCL-RG-2SLS.R` | Contenido idéntico. Solo cambia el final de línea (el árbol de trabajo tiene CRLF; producción LF). | Ninguno. | Indiferente. Conservar el repositorio y fijar los finales de línea con `.gitattributes`. |

Resumen de B3: conservar el repositorio en los archivos 2 a 6 (con prueba previa en el 2) y producción en las líneas de `KNN`/`Regresion` de `functions.jl`. Esto no cambia comportamiento hasta que el autor decida desplegar; el despliegue (copia a `C:\NEVEN`) no se hizo.

---

## B4. D7: prefijos de familia fuera del nombre, categoría como metadato

Criterio (decisión del autor, D7 y aclaración): el nombre público no lleva ningún prefijo de familia (`AD_`, `MR_`, `ST_`, `MM_`, `JM_`, `JML_`, `JC_`, `JO_`, `PM_`, `GR_`, `FX_`, `DB_`, `DS_`, `TM_`, `UT_`, `MP_`, `NEVEN.`), y una función que existe en varios motores usa el mismo nombre en `R`, `J` y `P` (p. ej. `R.Cholesky`, `J.Cholesky`, `P.Cholesky`). El prefijo solo aparece en la columna "Nombre actual"; la familia pasa a la columna "Categoría". Los nombres largos actuales quedan como alias de compatibilidad (D6).

Mapeo de prefijo a categoría. El autor confirmó `AD`, `MR` y `ST`. `MM` se divide por campo y cada función se clasifica por su contenido, no por el prefijo. Las categorías nuevas son propuesta mía:

| Prefijo actual | Categoría(s) propuesta(s) | Observación |
|---|---|---|
| `AD_` | Análisis de datos; `AD_ArbolDeDecision.C` pasa a Aprendizaje automático | Confirmado por el autor |
| `MR_` | Regresión; `MR_SVM` pasa a Aprendizaje automático | Confirmado por el autor; `MR_SVM` por contenido |
| `ST_` | Series de tiempo | Confirmado por el autor |
| `MM_`, `JM_`, `PM_` | Álgebra lineal (`Algebra`, `Cholesky`); Cálculo numérico (`Calculo`); Ecuaciones diferenciales (`EDO`) | Dividido por campo (instrucción del autor) |
| `JO_` | Optimización | Una sola función visible (`Optimizar`: gradiente, momentum, Newton, sección áurea, símplex, NNLS, programación cuadrática) |
| `JML_`, ML sin prefijo | Aprendizaje automático (clasificación, redes neuronales, evaluación); `JML_Clustering` y `JML_Estadistica` van a Análisis de datos; `JML_Regresion` a Regresión | Categoría nueva |
| `JC_`, `DB_`, `DS_`, `UT_Computo_Vars` | Manejo de datos | Categoría nueva |
| `GR_`, `MP_`, `D3`, `Dashboard`, `Esquisse`, `Map` | Gráficos y mapas | Categoría nueva |
| `FX_` | Probabilidad y simulación (`AleatorioNormal`, `AleatorioUniforme`, `Muestreo`); `FX_Distancias` a Análisis de datos | Categoría nueva |
| `TM_` | Minería de texto | Categoría nueva |
| `NEVEN.`, `instalar`/`paquetes`/`verificar`, `quarto_*`, `ai_*` | Sistema y utilidades | Categoría nueva |
| `IMC`, `InteresCompuesto`, `AD_prueba` | Ejemplos | `AD_prueba` se propone retirar |

Cómo se contó: las 108 funciones visibles de `linea-base.json` más `P.PM_Cholesky`, que existe en código (`MT_Cholesky_Python.json`) pero no está registrada para Excel, de modo que `=P.Cholesky` hoy no existe. Total 109 filas (52 R, 23 J, 34 P). La fila de la `ACP` de ML-Avanzado está contada en R y en Análisis de datos; su nombre corto depende de B2. No incluye las funciones `.Studio` ni las internas (27 R, 23 J).

Colisiones y puntos que requieren decisión:

- Dentro de un mismo motor solo hay una colisión: en Julia, `JML_KNN` y `KNN` reclaman `J.KNN` (ya existen las dos hoy; ver B3 #1).
- `R.ACP` (de ML-Avanzado) y `R.ACP` (de `AD_ACP.C`): resuelta por F1-2; el nombre de la primera depende de B2.
- Nombres cortos que ya hacen otra cosa o suenan igual a una función de Excel: `VAR` (Excel tiene `VAR`; con el prefijo de motor `R.VAR` no colisiona), `Union`, `Mapa`, `Filtro` (se evitó: `FiltroSerie`, porque `Filtro` es parámetro estándar de la posición 5).
- `2SLS` no sirve como nombre (empieza con un dígito); se propone `IV`, alias actual.
- `P.Red` se renombra `Grafo` para no confundirse con `RedNeuronal`.
- Nombres en inglés de Python (`KMeans`, `DecisionTree`, `LogisticRegression`, `NeuralNetwork`, `RegresionLineal`) pasan a su nombre español para alinearse con R y J. Los nombres en inglés actuales quedan como alias.
- Aprendizaje automático y Regresión se solapan en `SVM` y en las variantes `GradientBoostingReg` y `RandomForestReg`. Propongo `SVM` en Aprendizaje automático y los modelos econométricos (`Lineal`, `Binario`, `Poisson`, `Tobit`, `IV`, `Panel`, `ROC`) en Regresión.
- Funciones con contenido por confirmar: `AD_NonParRolCor` (`CorNoParam`) y `JC_Utilidades` (mezcla fecha, secuencia, aleatorios y reemplazo; candidata a dividirse; 73 usos en libros).
- Asignación de las categorías al asistente de Excel: el XLL ya pasa una categoría a `xlfRegister` (`excel_api_functions.cc`, hoy fija `NEVEN`). Usar la categoría de cada función es trabajo de la Fase 3 (C++); aquí solo se documenta. En esta fase la categoría se declara en el metadato (`categoria` en el sidecar o `attr(f, "categoria")`), cosa que hoy solo 58 de 124 funciones tienen (CF-04).

#### Tabla de funciones visibles (108 de la linea base + P.PM_Cholesky, que existe en codigo pero no esta registrada): nombre actual, nombre corto propuesto, categoría


**Motor R** (52 funciones)

| Nombre actual | Nombre corto propuesto | Categoría | Subcategoría | Nota |
|---|---|---|---|---|
| `R.ACP (ML-Avanzado)` | `(sin nombre corto; ver B2)` | Análisis de datos | Reducción de dimensión | Cede R.ACP a AD_ACP.C; ver B2 |
| `R.AD_ACP.C` | `ACP` | Análisis de datos | Reducción de dimensión | Nombre oficial por F1-2 |
| `R.AD_ArbolDeDecision.C` | `ArbolDecision` | Aprendizaje automático | Clasificación y regresión | Alias actuales: Arbol, DecisionTree, CART |
| `R.AD_KMedias.C` | `KMedias` | Análisis de datos | Agrupamiento | Alias actuales: KMeans, KMedias |
| `R.AD_KmediasClasificar` | `KMediasClasificar` | Análisis de datos | Agrupamiento |  |
| `R.AD_NonParRolCor` | `CorNoParam` | Análisis de datos | Estadística descriptiva | Contenido por verificar (correlación no paramétrica) |
| `R.AD_prueba` | `(retirar)` | Ejemplos | Pruebas internas | Función de prueba; propuesta: retirar |
| `R.D3` | `D3` | Gráficos y mapas | Paneles interactivos |  |
| `R.DB_Pivote` | `Pivote` | Manejo de datos | Transformación |  |
| `R.DB_Recodificar` | `Recodificar` | Manejo de datos | Transformación |  |
| `R.DB_Unicos` | `Unicos` | Manejo de datos | Transformación |  |
| `R.DB_Union` | `Union` | Manejo de datos | Transformación | Choca en sentido con la función UNIR de Excel; solo cualificada R.Union |
| `R.DS_ObtenerDatos` | `ObtenerDatos` | Manejo de datos | Importación |  |
| `R.DS_Wooldridge` | `Wooldridge` | Manejo de datos | Datos de ejemplo |  |
| `R.Dashboard` | `Dashboard` | Gráficos y mapas | Paneles interactivos | Igual en P |
| `R.Esquisse` | `Esquisse` | Gráficos y mapas | Paneles interactivos |  |
| `R.FX_AleatorioNormal` | `AleatorioNormal` | Probabilidad y simulación | Números aleatorios | Más corto posible sin ambigüedad con la densidad Normal |
| `R.FX_AleatorioUniforme` | `AleatorioUniforme` | Probabilidad y simulación | Números aleatorios |  |
| `R.FX_Distancias` | `Distancias` | Análisis de datos | Distancias | Igual a P.distancia |
| `R.FX_Muestreo` | `Muestreo` | Probabilidad y simulación | Muestreo |  |
| `R.GR_GraficoInteractivo` | `GraficoInteractivo` | Gráficos y mapas | Gráficos |  |
| `R.GR_Graficos.D` | `Graficos` | Gráficos y mapas | Gráficos | Y primero hoy (D2) |
| `R.GR_PlotlyView` | `Plotly` | Gráficos y mapas | Gráficos |  |
| `R.GR_QuickPlot` | `GraficoRapido` | Gráficos y mapas | Gráficos | Cubre barras, dispersión e histograma |
| `R.GradientBoosting` | `GradientBoosting` | Aprendizaje automático | Clasificación y regresión | Ya es corto; igual en J y P |
| `R.IMC` | `IMC` | Ejemplos | Ejemplos | Ejemplo didáctico |
| `R.KNN` | `KNN` | Aprendizaje automático | Clasificación y regresión | Igual en J y P |
| `R.MM_Algebra.C` | `Algebra` | Álgebra lineal | Descomposiciones y sistemas | Igual a J.Algebra |
| `R.MM_Cholesky` | `Cholesky` | Álgebra lineal | Descomposiciones y sistemas | CONGELADA (despliegue actual) |
| `R.MP_MapaISO03` | `MapaISO` | Gráficos y mapas | Mapas |  |
| `R.MR_2SLS` | `IV` | Regresión | Variables instrumentales | No se puede llamar 2SLS (empieza con dígito); alias actuales IV, 2SLS, Instrumentales |
| `R.MR_Binario.C` | `Binario` | Regresión | Respuesta binaria y de conteo | Alias actuales Logistica, Logit |
| `R.MR_Lineal` | `Lineal` | Regresión | Modelos lineales | Alias actuales Lineal, LM, OLS |
| `R.MR_PanelData.C` | `Panel` | Regresión | Datos de panel |  |
| `R.MR_Poisson.C` | `Poisson` | Regresión | Respuesta binaria y de conteo |  |
| `R.MR_ROC` | `ROC` | Regresión | Evaluación de modelos | CONGELADA (despliegue actual) |
| `R.MR_SVM` | `SVM` | Aprendizaje automático | Clasificación y regresión | Por contenido pasa de Regresión a Aprendizaje automático (decide el autor) |
| `R.MR_Tobit.C` | `Tobit` | Regresión | Respuesta limitada |  |
| `R.Map` | `Mapa` | Gráficos y mapas | Mapas |  |
| `R.NEVEN.pluto_list` | `PlutoLista` | Sistema y utilidades | Notebooks Pluto |  |
| `R.NEVEN.pluto_read` | `PlutoLeer` | Sistema y utilidades | Notebooks Pluto |  |
| `R.Pivot` | `Pivot` | Manejo de datos | Tablas dinámicas | Interfaz interactiva; no confundir con DB_Pivote |
| `R.RandomForest` | `RandomForest` | Aprendizaje automático | Clasificación y regresión | Ya es corto; igual en J y P |
| `R.RedNeuronal` | `RedNeuronal` | Aprendizaje automático | Redes neuronales | Igual en J |
| `R.ST_Autoregresivos` | `Autoregresivos` | Series de tiempo | Modelos ARIMA |  |
| `R.ST_Filtro` | `FiltroSerie` | Series de tiempo | Filtros y tendencia | Se evita 'Filtro' porque es el nombre de un parámetro estándar |
| `R.ST_SeriesTemporales` | `Serie` | Series de tiempo | Diagnóstico (raíz unitaria, cointegración) |  |
| `R.TM_TextMining` | `Texto` | Minería de texto | Minería de texto |  |
| `R.UT_Computo_Vars` | `Dummies` | Manejo de datos | Transformación | Crea variables dummy |
| `R.instalar` | `Instalar` | Sistema y utilidades | Paquetes | Igual en J y P |
| `R.paquetes` | `Paquetes` | Sistema y utilidades | Paquetes | Igual en J y P |
| `R.verificar` | `Verificar` | Sistema y utilidades | Paquetes | Igual en J y P |

**Motor J** (23 funciones)

| Nombre actual | Nombre corto propuesto | Categoría | Subcategoría | Nota |
|---|---|---|---|---|
| `J.ACP` | `ACP` | Análisis de datos | Reducción de dimensión | Misma firma que R.ACP (ver B2) |
| `J.ArbolDecision` | `ArbolDecision` | Aprendizaje automático | Clasificación y regresión |  |
| `J.GradientBoosting` | `GradientBoosting` | Aprendizaje automático | Clasificación y regresión |  |
| `J.Instalar` | `Instalar` | Sistema y utilidades | Paquetes |  |
| `J.InteresCompuesto` | `InteresCompuesto` | Ejemplos | Ejemplos | Ejemplo didáctico (Ejemplo_J.jl); si se quiere categoría 'Financieras' hay que decidirla |
| `J.JC_Archivos` | `Archivos` | Manejo de datos | Archivos |  |
| `J.JC_Transformar` | `Transformar` | Manejo de datos | Transformación |  |
| `J.JC_Utilidades` | `Utilidades` | Manejo de datos | Utilidades | Mezcla fecha, secuencia, aleatorios y reemplazo; candidata a dividirse (usada 73 veces en libros) |
| `J.JML_Clasificacion` | `Clasificacion` | Aprendizaje automático | Clasificación y regresión |  |
| `J.JML_Clustering` | `KMedias` | Análisis de datos | Agrupamiento | Alias actual Clustering (67 usos en libros); conservar como alias |
| `J.JML_Estadistica` | `Estadistica` | Análisis de datos | Estadística descriptiva | Alias actual Estadistica (91 usos en libros) |
| `J.JML_KNN` | `KNN` | Aprendizaje automático | Clasificación y regresión | COLISIÓN con J.KNN (ML-Avanzado) |
| `J.JML_Regresion` | `Lineal` | Regresión | Modelos lineales | Alias actual Regresion; hoy comparte nombre con otros |
| `J.JM_Algebra` | `Algebra` | Álgebra lineal | Descomposiciones y sistemas | 157 usos en libros |
| `J.JM_Calculo` | `Calculo` | Cálculo numérico | Derivación, integración, raíces, interpolación | 73 usos en libros |
| `J.JM_Cholesky` | `Cholesky` | Álgebra lineal | Descomposiciones y sistemas | CONGELADA (despliegue actual) |
| `J.JM_EDO` | `EDO` | Ecuaciones diferenciales | Métodos de Euler y Runge-Kutta |  |
| `J.JO_Optimizar` | `Optimizar` | Optimización | Gradiente, simplex, NNLS, programación cuadrática | 74 usos en libros |
| `J.KNN` | `KNN` | Aprendizaje automático | Clasificación y regresión | COLISIÓN con JML_KNN |
| `J.Paquetes` | `Paquetes` | Sistema y utilidades | Paquetes |  |
| `J.RandomForest` | `RandomForest` | Aprendizaje automático | Clasificación y regresión |  |
| `J.RedNeuronal` | `RedNeuronal` | Aprendizaje automático | Redes neuronales |  |
| `J.Verificar` | `Verificar` | Sistema y utilidades | Paquetes |  |

**Motor P** (34 funciones)

| Nombre actual | Nombre corto propuesto | Categoría | Subcategoría | Nota |
|---|---|---|---|---|
| `P.ACP` | `ACP` | Análisis de datos | Reducción de dimensión | Misma firma que R.ACP (ver B2) |
| `P.PM_Cholesky` | `Cholesky` | Álgebra lineal | Descomposiciones y sistemas | CONGELADA. Hoy sin register_function: =P.PM_Cholesky no existe como funcion de Excel |
| `P.Correlacion` | `Correlacion` | Análisis de datos | Estadística descriptiva | Sin equivalente en R (alias fantasma R Correlacion) |
| `P.Dashboard` | `Dashboard` | Gráficos y mapas | Paneles interactivos |  |
| `P.DataSQL` | `SQL` | Manejo de datos | Bases de datos |  |
| `P.DataStudio` | `DataStudio` | Manejo de datos | Exploración |  |
| `P.DecisionTree` | `ArbolDecision` | Aprendizaje automático | Clasificación y regresión | Pasa a español (D6) |
| `P.Descriptiva` | `Descriptiva` | Análisis de datos | Estadística descriptiva |  |
| `P.Geodata` | `Geodatos` | Gráficos y mapas | Mapas |  |
| `P.GradientBoosting` | `GradientBoosting` | Aprendizaje automático | Clasificación y regresión |  |
| `P.GradientBoostingReg` | `GradientBoostingReg` | Aprendizaje automático | Clasificación y regresión | Variante de regresión; en R y J es la misma función |
| `P.KMeans` | `KMedias` | Análisis de datos | Agrupamiento | Pasa a español (D6) |
| `P.KNN` | `KNN` | Aprendizaje automático | Clasificación y regresión |  |
| `P.LogisticRegression` | `Binario` | Regresión | Respuesta binaria y de conteo | Pasa a español; alineada con R.Binario |
| `P.Metricas` | `Metricas` | Aprendizaje automático | Evaluación de modelos |  |
| `P.NeuralNetwork` | `RedNeuronal` | Aprendizaje automático | Redes neuronales | Pasa a español (D6) |
| `P.Normalizar` | `Normalizar` | Manejo de datos | Transformación |  |
| `P.RandomForest` | `RandomForest` | Aprendizaje automático | Clasificación y regresión |  |
| `P.RandomForestReg` | `RandomForestReg` | Aprendizaje automático | Clasificación y regresión | Variante de regresión |
| `P.Red` | `Grafo` | Gráficos y mapas | Redes y grafos | 'Red' se confunde con RedNeuronal; es un grafo de red |
| `P.RegresionLineal` | `Lineal` | Regresión | Modelos lineales | Alineada con R.Lineal |
| `P.SVM` | `SVM` | Aprendizaje automático | Clasificación y regresión |  |
| `P.Timeline` | `LineaTiempo` | Gráficos y mapas | Gráficos |  |
| `P.ai_apply_template` | `PlantillaIA` | Sistema y utilidades | Inteligencia artificial |  |
| `P.ai_batch_call` | `LoteIA` | Sistema y utilidades | Inteligencia artificial |  |
| `P.ai_get_config` | `ConfigIA` | Sistema y utilidades | Inteligencia artificial |  |
| `P.distancia` | `Distancias` | Análisis de datos | Distancias | Igual a R.FX_Distancias |
| `P.instalar` | `Instalar` | Sistema y utilidades | Paquetes |  |
| `P.paquetes` | `Paquetes` | Sistema y utilidades | Paquetes |  |
| `P.quarto_check` | `QuartoVerificar` | Sistema y utilidades | Quarto |  |
| `P.quarto_preview` | `QuartoVista` | Sistema y utilidades | Quarto |  |
| `P.quarto_render` | `QuartoRender` | Sistema y utilidades | Quarto | 17 usos en libros |
| `P.quarto_render_inline` | `QuartoInline` | Sistema y utilidades | Quarto |  |
| `P.verificar` | `Verificar` | Sistema y utilidades | Paquetes |  |

#### Conteo por categoría y subcategoría

| Categoría | Funciones | R | J | P | Subcategorías (n) |
|---|---|---|---|---|---|
| Análisis de datos | 14 | 6 | 3 | 5 | Reducción de dimensión (4); Agrupamiento (4); Estadística descriptiva (4); Distancias (2) |
| Aprendizaje automático | 22 | 6 | 7 | 9 | Clasificación y regresión (18); Redes neuronales (3); Evaluación de modelos (1) |
| Ejemplos | 3 | 2 | 1 | 0 | Pruebas internas (1); Ejemplos (2) |
| Gráficos y mapas | 13 | 9 | 0 | 4 | Paneles interactivos (4); Gráficos (5); Mapas (3); Redes y grafos (1) |
| Manejo de datos | 14 | 8 | 3 | 3 | Transformación (7); Importación (1); Datos de ejemplo (1); Tablas dinámicas (1); Archivos (1); Utilidades (1); Bases de datos (1); Exploración (1) |
| Probabilidad y simulación | 3 | 3 | 0 | 0 | Números aleatorios (2); Muestreo (1) |
| Álgebra lineal | 5 | 2 | 2 | 1 | Descomposiciones y sistemas (5) |
| Regresión | 10 | 7 | 1 | 2 | Variables instrumentales (1); Respuesta binaria y de conteo (3); Modelos lineales (3); Datos de panel (1); Evaluación de modelos (1); Respuesta limitada (1) |
| Sistema y utilidades | 18 | 5 | 3 | 10 | Notebooks Pluto (2); Paquetes (9); Inteligencia artificial (3); Quarto (4) |
| Series de tiempo | 3 | 3 | 0 | 0 | Modelos ARIMA (1); Filtros y tendencia (1); Diagnóstico (raíz unitaria, cointegración) (1) |
| Minería de texto | 1 | 1 | 0 | 0 | Minería de texto (1) |
| Cálculo numérico | 1 | 0 | 1 | 0 | Derivación, integración, raíces, interpolación (1) |
| Ecuaciones diferenciales | 1 | 0 | 1 | 0 | Métodos de Euler y Runge-Kutta (1) |
| Optimización | 1 | 0 | 1 | 0 | Gradiente, simplex, NNLS, programación cuadrática (1) |
| **Total** | **109** | 52 | 23 | 34 | |

#### Colisiones de nombre corto dentro de un mismo motor

| Motor | Nombre corto | Funciones actuales que lo reclaman |
|---|---|---|
| J | `knn` | `JML_KNN`, `KNN` |

---

## Decisiones que necesito del autor (PAUSA 1)

1. **B1, 8 sidecars:** ¿implementar los 8 envoltorios (`Jerarquico`, `DavidsonMacKinnon`, `FGLS`, `Heckit`, `NeweyWest`, `RESET`, `ECM`, `VAR`), implementar algunos, o quitar `function_name_xll` de los que no? Contestar por elemento (1-8).
2. **B1, 28 aliases:** ¿acepta la recomendación (borrar los 14 de gráficos y correlación más `Clustering`; los demás siguen la decisión del sidecar)? Contestar por alias o por grupo.
3. **B2:** ¿la `ACP` de ML-Avanzado se llama `ACPResumen` o se retira? ¿Se exige que `J.ACP` y `P.ACP` adopten la firma del contrato en Fase 2? ¿Se corrige antes la salida 11 y el caso `Filtro` vacío?
4. **B3:** ¿conservar el repositorio en los archivos 2 a 6 y producción en `KNN`/`Regresion` de `functions.jl` (el archivo 1)? ¿Se despliega después?
5. **B4:** ¿aprueba las categorías, los nombres cortos propuestos y la asignación de `SVM` a Aprendizaje automático? Indicar nombres a cambiar.