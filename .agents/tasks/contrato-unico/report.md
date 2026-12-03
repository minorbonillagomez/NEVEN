# Contrato único de funciones de NEVEN: informe de investigación (solo lectura)

Repositorio `F:\ANTIGRAVITY\2026\NEVEN`, master local `e88e551` (origin/master `84b0eb5`). Producción `C:\NEVEN\` solo leída. No se llamó a `/api/functions`, no se arrancó ni paró ningún servicio, no se editó código ni CHAT.md. Los scripts de medición están en `%TEMP%` (`cnt.ps1`, `cnt2.ps1`, `xl.ps1`, `xl2.ps1`, `sc.ps1`, `sig.ps1`, `al.ps1`) y no se tocó el repositorio.

Convención de etiquetas: **VERIFICADO** = leído en código o medido sobre ficheros. **INFERIDO** = se deduce del código pero no se ejecutó. **NO VERIFICADO** = hace falta una prueba en Excel.

---

## 0. Resumen ejecutivo

**Recomendación: la forma oficial es `Motor.Procedimiento(...)`, es decir `=R.ACP(...)`, `=J.ACP(...)`, `=P.ACP(...)`.** La preocupación del autor es válida y la evidencia la respalda por seis motivos medidos:

1. **Es la forma que ya usa el material real.** En los 41 libros de ejemplo (`src\libreria\EJEMPLOS`, idénticos a `src\Install\Dist\examples`) hay 1.182 fórmulas; 129 llaman a `R.`/`J.`/`P.` (26 libros) y **0** usan `NevenX` o `NEVEN.x`. El paper (`02_architecture.tex`, `03_viewer_extensibility.tex`, `04_case_studies.tex`) tiene 0 menciones de `NevenX` y presenta `=R.MiModelo(...)` como el mecanismo de extensión. El Docusaurus tiene 246 llamadas directas frente a 7 de `NevenX`.
2. **Es la única forma que muestra nombres reales de argumento en el asistente de Excel.** El XLL registra cada función con los nombres de `formals()` (R), de `method_argnames` (Julia) o de `register_function` (Python) (`excel_api_functions.cc:268`). `NevenX.R` muestra `Proceso,A1,…,A15` (`basic_functions.h:101`).
3. **No necesita despachador ni sidecar.** Soltar un `.R`/`.jl`/`.py` en `C:\NEVEN\functions\` y reiniciar Excel basta (excepción en Python: exige `register_function(...)`, ver §2.3). `NevenX` exige además sidecar con `nevenx_positions` para tener ayuda, y en Julia/Python ni siquiera lo lee.
4. **Una sola fuente de verdad.** En la forma directa la firma es la de la propia función. En `NevenX` hay tres fuentes que ya divergen: la función, el sidecar (`nevenx_positions`) y la tabla `.NEVENX_POS_LABELS` del despachador.
5. **`NevenX` y `NEVEN.x("Nombre", ...)` dan peor servicio.** `NevenX.J` corta en el primer argumento omitido, `NevenX.P` filtra los `None`, `NevenX.R` compacta, y la forma documentada `=NEVEN.p("ai_call", prompt)` **no existe** (el XLL registra `NEVEN.P` con un solo argumento `Code`; 39 apariciones en 13 ficheros de documentación).
6. **El contrato se puede imponer con un lint.** Ya existe un test de integridad de sidecars (`src\tests\test_sidecars_roc_cholesky.py`) y un patrón de tests de higiene (`repo_hygiene_tests.cc`); ampliarlo es barato.

**Hallazgos que cambian el diseño (no estaban en el encargo):**

- **La firma estándar que el autor describe no existe en el código.** `CentrarDatos` tiene **0** apariciones en `src\`, `docs\` y `.agents\`. El parámetro real es `Escala` (19 funciones R). `SetDatosX` aparece en 35 firmas R de `src\libreria\R`, `data_X` en 20 (las `.Studio`), y el orden Y/X difiere: 10 funciones R econométricas ponen Y primero (`MR_Lineal`, `MR_Binario.C`, `MR_ROC`…) y las de ML (`KNN`, `RandomForest`, `DB_Union`…) ponen X primero.
- **`R.ACP`, `J.ACP` y `P.ACP` (los que funcionan hoy) no son la misma función ni cumplen el mismo contrato:** `ACP(SetDatosX, n_componentes=2, TipoOutput=0)` en R, `ACP(SetDatosX, n_componentes=2, TipoOutput=1)` en Julia, `ACP(datos, n_componentes=2, TipoOutput=1)` en Python. Además `=NevenX.R("ACP", ...)` resuelve por alias a **otra** función (`AD_ACP.C`, que también tiene `R.AD_ACP.C`). Mismo nombre de usuario, tres algoritmos.
- **Esas funciones no están bajo control de versiones.** `R4XCL-RG-ML-Avanzado.R`, `ml_regression.py`, `ml_classification.py` y `J4XCL-ML-Avanzado.jl` están en producción y en `src\Install\Dist\functions\`, y `src\.gitignore:7` ignora `Dist/`. `git ls-files` no los lista (solo hay una copia de `J4XCL-ML-Avanzado.jl` en `src/NEVEN-SIM/libreria/JULIA/`).
- **53 de las 129 fórmulas directas de los libros de ejemplo tienen argumentos vacíos intermedios** (por ejemplo `=R.MR_Lineal(A1:A142,D1:D142,,,E1:E142,,,$G$2)`). Según el código de `RCallSEXP` (§1.5) ese patrón se compacta y desplaza `Filtro` y `TipoOutput`. Es **INFERIDO**, y contradice que esos libros funcionen: hace falta una prueba de una celda antes de la Fase 2 (propuesta en §6, Fase 0).
- **Fuga de cobertura en el catálogo:** 8 de los 25 sidecars con `function_name_xll` apuntan a funciones que no existen en `C:\NEVEN\functions` (`MR_FGLS`, `MR_RESET`, `MR_HECKIT`, `MR_Newey_West`, `MR_Davidson_MacKinnon`, `ST_VAR`, `ST_ECM`, `AD_ClusteringJerarquico.C`) y 28 de los 62 aliases de `aliases.json` apuntan a destinos inexistentes.

**Decisiones que necesita del autor** (detalle en §5.9): nombre del parámetro de centrado (`Escala` frente a `CentrarDatos`), orden X/Y (se propone X primero), posiciones fijas frente a subconjunto en orden, encabezado siempre, formato de error común.

---

## 1. Inventario de formas de llamada

### 1.1 Tabla resumen

| # | Forma | Cómo se registra | Qué ve el usuario en el asistente de Excel | Argumentos | Fuente |
|---|---|---|---|---|---|
| 1 | `R.<f>` / `J.<f>` / `P.<f>` | `RegisterFunctions()` recorre `engine->function_list_` (lo que devuelve cada motor) y llama a `xlfRegister` con nombre `prefijo + "." + (alias_ o name_)` | Nombres de argumento reales; descripción de `attr(f,"description")` (R), docstring (Julia), `register_function` (Python); si falta, "Exported Function" / "Argument" | Posicional; firma fija de **16 argumentos** `UQ`+16×`Q` sin importar la aridad real; omitidos intermedios: ver §1.5 | `excel_api_functions.cc:240-307` |
| 2a | `NEVEN.r` / `.j` / `.p` | `RegisterLanguageFunctions`: `RJ_ExecLanguage_100x`, firma `UQ`, un solo argumento `Code` | `Code`, "Code to execute" | Una cadena de código; pasa por `SandboxVerifier` | `excel_api_functions.cc:147-158` |
| 2b | `NEVEN.<p>.Call` | `RJ_CallLanguage_100x`, firma `UQ`+16×`Q` | `Function, Args...` | Nombre de función como texto y hasta 16 argumentos; pasa nombres solo si `named_arguments` | `excel_api_functions.cc:160-176` |
| 3 | `NevenX.R/J/P(Proceso, a0..)` | Estática en `basic_functions.h:101-103`; llama a `NEVEN$.nevenx_dispatch` (R), `NEVEN.nevenx_dispatch` (Julia), `nevenx_dispatch` (Python) | `Proceso,A1,A2,…,A15`; solo 5 descripciones (`DatosY`, `DatosX`, "Datos3", ...) | Posiciones fijas por convención del despachador R (`R4XCL-0-NevenX.R:3-17`), reasignables por sidecar | `basic_functions.cc:1989-2192` |
| 4 | `NEVEN.Chart.R/.P/.J` | Estática, `basic_functions.h:106-108`; sidecar `NEVEN_Chart.json` | `Datos, Tipo, Nombre, Ancho, Alto` | Datos con encabezado en la fila 1; `Tipo` 1 a 7 | `basic_functions.cc:2195-2271` |
| 5 | Otras | Estáticas en `basic_functions.h:39-94`: `NEVEN.View*`, `NEVEN.Pluto.*`, `NEVEN.Notebook.*`, `NEVEN.Slide.*`, `NEVEN.Quarto`, `NEVEN.Status`, `NEVEN.Agente.IA`, `NEVEN.IA.Contexto`, etc. | Cada una con su ayuda propia | No son procedimientos analíticos; quedan fuera del contrato | `basic_functions.h` |
| 6 | Familia con alias vararg (Julia) | En `functions.jl:630-644`: `Algebra(a...) = JM_Algebra(a...)`, `KNN(a...) = JML_Clasificacion(a...)`, etc. | Un solo argumento `a...` | Cualquiera | `functions.jl` |
| 7 | Studio / DataLab | `*.Studio.R` con `data_X`/`data_Y` y sidecar con `variable_roles`; invocado por HTTP `datalab_handler.py` | Catálogo del TaskPane (Tab Ayuda usa `nevenx_positions`, `ayuda.js:210-239`) | Roles, no posiciones; devuelve slots por `r_object_to_slots()` | `COMO_AGREGAR_FUNCIONES.md` |

Las funciones `*.Studio` también se registran como `R.<f>.Studio` en Excel (el filtro de `excel_api_functions.cc:~230-240` solo excluye `R4XCL_INT`, `Extraer_outputs`, `.neven_*` y nombres que empiezan por `_`). La auditoría cuenta 26 definiciones `.Studio` y 25 internas entre las 93 definiciones de `src\libreria\R` (`informe-auditoria.md:276`).

### 1.2 Qué funciones llegan por cada forma (VERIFICADO)

| Motor | Descubrimiento para la forma directa | Funciones en `C:\NEVEN\functions` | Accesibles directo `R./J./P.` | Accesibles por `NevenX` / `.Call` |
|---|---|---|---|---|
| R | **Automático**: `NEVEN$list.functions()` recorre `globalenv()` (`startup.r:51-77`), cualquier función | 84 definiciones de nivel superior (24 `.Studio`) | Todas menos las excluidas por el filtro de `excel_api_functions.cc` (internas) | Todas (`get(proceso)`) |
| Julia | **Automático**: `NEVEN.ListFunctions()` recorre `names(Main)` (`C:\NEVEN\functions\functions.jl:14-34`) y toma `methods(obj).ms[1]` para los nombres de argumento | 36 funciones públicas (sin `_`) | Todas. **INFERIDO:** con argumentos por defecto Julia genera varios métodos y el asistente muestra los de `ms[1]`, que no tiene por qué ser el de mayor aridad | Todas (`isdefined(Main, sym)`) |
| Python | **Manual**: `list_functions()` devuelve `_registered_functions` (`startup.py:44-50`), y solo se llena con `register_function(...)` | 50 `def` públicas en 19 ficheros; **33** llamadas a `register_function` en los ficheros de funciones | Solo las registradas. **`PM_Cholesky` (`neven_linalg_functions.py`) no se registra: no existe `=P.PM_Cholesky`** | Todas (`globals().get`) |

Consecuencia para la pregunta "qué funciones NO son accesibles por `Motor.Procedimiento` y por qué":

1. **Python sin `register_function`**: 17 de 50 definiciones (`PM_Cholesky`, las de `text_analysis.py`, `bridge_*.py`, `TM_TextAnalysis.Studio.py`, `z_geo_live.py`). Solo se llaman por `NevenX.P` o `NEVEN.P.Call`.
2. **Funciones que el filtro del XLL oculta**: `R4XCL_INT_*`, `.neven_*`, `_*`, `Extraer_outputs`, `NEVEN.last.plot`, `AD_plot_rolcor_estim_heatmap` (internas, correcto).
3. **Funciones cuyo motor no conectó al abrir Excel**: no se registran y no hay recuperación hasta reiniciar (`PROD-10`, `language_service.cc:749-757`).
4. **Funciones con nombre feo o largo** son accesibles pero poco amigables: `R.AD_ACP.C`, `R.MR_Binario.C`, `R.AD_ArbolDeDecision.C` (los alias de `NevenX` no se aplican aquí).
5. **8 sidecars con `function_name_xll` fantasma** (`MR_FGLS`, `MR_RESET`, `MR_HECKIT`, `MR_Newey_West`, `MR_Davidson_MacKinnon`, `ST_VAR`, `ST_ECM`, `AD_ClusteringJerarquico.C`): no hay código, de modo que no son accesibles por ninguna forma. Lo mismo ocurre con 28 de los 62 aliases (destinos `AD_Correlacion.C`, `GR_Histograma.C`, `GR_BoxPlot.C`, `GR_Scatter.C`, `GR_Correlaciones.C`, `GR_Barras.C`, y los ocho anteriores).

### 1.3 Reglas de argumentos por forma

| Regla | Directa `R./J./P.` | `NevenX.R` | `NevenX.J` | `NevenX.P` | `NEVEN.x.Call` |
|---|---|---|---|---|---|
| Orden | El de la firma de la función | Fijo por convención: pos2 `a0`=Y, pos3 `a1`=X, pos4 `a2`=TipoOutput, pos5 Escala, pos6 Filtro, pos7 Constante, pos8-10 libres, pos11-13 Param (`R4XCL-0-NevenX.R:3-17`); el sidecar renombra `a0/a1/a6/a7/a8` | El de la función (`fn(valid_args...)`), sin convención | El de la función | El de la función |
| Por nombre | No (sin `named_arguments` en `neven-languages.json`) | El despachador construye `args` con nombres y hace `do.call` (por nombre, tras filtrar a `formals`) | No | No | Solo si `named_arguments=true` (no lo está) |
| Omitidos | R: se descartan y los demás se compactan (§1.5). Julia: `nothing` en su sitio. Python: `None` en su sitio | `.nevenx_is_empty()` descarta; **excepciones ad hoc** para `a0` escalar (`:342-347`) y para sidecar con solo `a0` (`:389-399`) | **Se corta en el primer `nothing`/NaN** (`startup.jl:351-358`) | Filtra `None` y compacta (`startup.py:272`) | Ídem directa |
| Encabezado | Lo decide cada función (§3) | `INV-LR-01`: primera fila = encabezado | Sin encabezado en `JM_Cholesky` | Sin encabezado en `PM_Cholesky` | Ídem |
| TipoOutput | Un parámetro más, en la posición que ponga la función (pos 2 a pos 8) | **Siempre `a2`**, `INV-NX-03` | Donde esté en la función | Donde esté | Ídem |
| Filtro | Un parámetro más | `a4`; se recorta a `nrow(Y)` si es mayor (`:429-436`) | No existe | No existe | No |
| Ayuda `TipoOutput=0` | Depende de cada función (R: 26 de 32 funciones con `TipoOutput` tienen default 0, que suele ser la rama de ayuda) | **Central**: `.nevenx_ayuda()` lee el sidecar y devuelve dos tablas | Cada función | Cada función (`PM_Cholesky` lo implementa con `list(_CHOLESKY_OUTPUTS)`) | Cada función |
| Alias | No | Sí, tabla `.neven_aliases` (62 entradas, insensible a mayúsculas) | No (alias en el propio `functions.jl` con `a...`) | No | No |
| Gráfico embebido | No | `TipoOutput=99` → `NevenX_HandleEmbedChart` (`basic_functions.cc:2037`) | Ídem | Ídem | No |
| Máximo | 16 argumentos de Excel | 16 (a0 a a11 usados; `a12-a14` aceptados y no usados; `SIDECAR_FORMAT.md` dice a0 a a9) | 16 | 16 | 16 |

### 1.4 Conversión de salidas por motor (VERIFICADO salvo lo indicado)

| Tipo de salida | R (`ControlR`) | Julia (`ControlJulia`) | Python (`ControlPython`) |
|---|---|---|---|
| Escalar / vector | Vector atómico → rango | Escalar/`Array` | Escalar/lista |
| Tabla | `data.frame` con `colnames` y `rownames` (`rinterface_common.cc:620-665`) | `Array`/matriz | Lista de listas → matriz 2D (corregido en `e88e551`; antes no) |
| Gráfico | `TipoOutput=99` en `NevenX`, o ruta de imagen/HTML; `NEVEN.Chart.*` | Ídem vía visor | Ídem vía visor |
| Error | `data.frame(R4XCL_Error="...")` (`NevenX`: `"NevenX ['proc']: msg"`); error de ejecución directa: cadena | Cadena `"NevenX.J ['proc']: ..."` | Cadena `"NevenX.P ['proc']: Tipo: msg"` |
| NA / faltante | `NA_REAL`, `NA_INTEGER`, `NA_LOGICAL` para `kNil` y `kMissing` (`rinterface_common.cc:142-179`) | `jl_nothing` para valor no establecido (`julia_interface.cc:231`) | `None` |

### 1.5 La causa común del desplazamiento de argumentos (VERIFICADO en código; efecto en ejecución INFERIDO)

- `type_conversions.h:622-624`: `xltypeMissing` → `set_missing(true)`.
- `basic_functions.cc:98-106` (camino de `RJ_FunctionCall`) recorta solo los omitidos **finales** y pone nombre a los argumentos únicamente si `language_service->named_arguments()` (`:100`). `neven-languages.json` (producción y `src\Install`) **no define `named_arguments`**, y el defecto es `false` (`language_desc.h:57`, `language_desc.cc:41`).
- `RCallSEXP` (`rinterface_common.cc:326-396`): cuenta solo los argumentos no `kMissing` y los pasa con `do.call`. Sin nombres, el resultado es una lista posicional compactada.
- Julia: `julia_interface.cc:231` mapea el valor no establecido a `jl_nothing`, y el código que nombraría argumentos está comentado ("disabling to stop naming function arguments", `:242`). El `nothing` llega a la función en su posición.
- Python: `PyObject_CallObject(func, args)` con tupla; el omitido llega como `None` en su posición (`python_interface.cc:240, 426`).

Es decir, el defecto afecta a **todas las formas de R** que pasan por `RCallSEXP` sin nombres (la directa, `.Call` y `NevenX`), no solo a `NevenX`. Además, en Julia y Python una función con valor por defecto recibe `nothing`/`None` en vez de su valor por defecto.

---

## 2. Uso real (medido)

### 2.1 Llamadas en texto (ficheros `.md .mdx .tex .js .html .py .R .jl .qmd .txt .json .ps1 .yaml .cc .h`, sin `Build`, `_deps`, `.git`, `.worktrees`, `node_modules`, `.agents`)

| Área | Ficheros | `NevenX.R/J/P` | `NEVEN.x(...)` exec | `NEVEN.x.Call` | `NEVEN.Chart` | Directa `=R.`/`=J.`/`=P.` |
|---|---|---|---|---|---|---|
| `src\docs` (incluye Docusaurus y Paper) | 760 | 59 en 13 | 272 en 58 | 2 en 1 | 4 | **762 en 58** |
| `src\docs\Docusaurus` | 28 | 7 en 2 | 52 en 14 | 0 | 0 | **246 en 13** |
| `src\libreria` | 119 | 4 en 1 | 20 en 7 | 0 | 0 | **129 en 20** |
| `src\Install` | 723 | 87 en 22 | 70 en 22 | 0 | 8 | **488 en 51** |
| `src\TaskPane` | 62 | 0 | 5 en 2 | 0 | 0 | 11 en 1 |
| `src\startup` | 18 | 19 en 4 | 1 | 0 | 0 | 0 |
| `src\Core` | 48 | 5 en 2 | 6 en 2 | 0 | 6 | 4 |
| `src\tests` | 69 | 28 en 3 | 0 | 0 | 0 | 0 |

(El conteo de "directa" es un patrón `=\s*[RJP]\.Nombre(`; puede incluir algún falso positivo en prosa.)

- Las 146 funciones directas distintas más citadas: `J.Algebra` 157, `J.Estadistica` 91, `J.Optimizar` 74, `J.Utilidades` 73, `J.Calculo` 73, `J.Clustering` 67, `R.MR_Lineal` 44, `P.ai_call` 20, `R.Dashboard` 22, `R.Pivot` 19, `P.quarto_render` 17, `R.AD_ACP.C` 7, `P.PCA` 6.
- **Las apariciones de `NevenX` están sobre todo en el código y en la IA:** `neven_http_server.py:2493-2507` instruye al asistente para que enseñe `=NevenX.R("NombreFuncion", Y, X, TipoOutput)` y `:3190` sugiere `=NevenX.R("MR_…", Y, X, 1)` al crear una función desde Studio; los 28 usos de `src\tests` son pruebas del despachador.
- **El TaskPane no genera fórmulas de procedimiento.** Solo `chart-gallery.js:1822` genera `=NEVEN.r("<código>")`; `taskpane.js` documenta `=P.Send`/`=P.Receive`/`=P.GeoLive`.
- **Documentación incorrecta:** `=NEVEN.p("nombre_funcion", arg1, ...)` (`Docusaurus\16-python-ejemplos.md:19, 55, 93-97`), `COMO_AGREGAR_FUNCIONES.md` (3), `agent-context\ALIASES.md` (3), `AGENT_INSTRUCTIONS.md` (2), `21-office-addin.md` (2), `hallazgos_seguridad.md` (2), `R4XCL-0-NevenX.R` (2): 39 apariciones en 13 ficheros de la forma `NEVEN.x("Nombre", args…)`, que el XLL no acepta (la firma de `NEVEN.x` es de un argumento; la forma con nombre es `NEVEN.x.Call`).

### 2.2 Fórmulas en libros de ejemplo (leyendo `xl/worksheets/*.xml`)

| Directorio | Libros | Fórmulas totales | `NevenX` | `NEVEN.x` | Directa `R./J./P.` | Libros con directa | `NEVEN.Chart` |
|---|---|---|---|---|---|---|---|
| `src\libreria\EJEMPLOS` | 41 | 1.182 | **0** | **0** | **129** | 26 | 0 |
| `src\Install\Dist\examples` | 39 | 1.182 (mismos libros) | 0 | 0 | 129 | 26 | 0 |

Nombres directos en los libros: `R.MR_Lineal` 47 (más `R.MR_Lineal.C` 4), `J.Estadistica` 9, `J.Optimizar` 8, `J.Calculo` 8, `J.Clustering` 6, `J.Utilidades` 6, `J.KNN` 4, `R.ST_Autoregresivos` 3, `R.MR_Binario.C` 3, `R.AD_ACP.C` 2, otras 1-2. **53 de las 129 fórmulas llevan argumentos vacíos intermedios** (patrón `,,`).

### 2.3 Sidecars (producción: 33 `.json` = 32 sidecars + `aliases.json`)

| Medida | Valor |
|---|---|
| Sidecars con `function_name_xll` y `nevenx_positions` | 25 |
| Solo Studio/DataLab (sin XLL) | 7 (`DS_Wooldridge_Benchmark`, `J4XCL-AD-Descriptiva`, `J4XCL-RG-Lineal`, `R4XCL-DS-Wooldridge`, `UC_EjemploAvanzado`, `UC_EjemploBasico`, `UC_EjemploFactoMineR`) |
| Con `tipo_outputs` | 32 |
| Con `function_name_xll` cuya función **no existe** en `C:\NEVEN\functions` | 8 |
| Sidecars cuyo `languages` no es solo R | 6 (`MT_Cholesky_Julia`, `MT_Cholesky_Python`, `J4XCL-AD-Descriptiva`, `J4XCL-RG-Lineal`, `TM_TextAnalysis`, `NEVEN_Chart`) |
| Cobertura en R | 17 de 63 ficheros `.R` referenciados por sidecars (auditoría `PROD-11`); no se recontó la cifra por función |
| Funciones Julia con sidecar | 1 (`JM_Cholesky`) de 36 |
| Funciones Python con sidecar | 1 (`PM_Cholesky`) de 50 (más `TM_TextMining`) |

El sidecar solo es de uso real en R (ayuda central de `NevenX`) y en el catálogo de DataLab.

### 2.4 Parámetros estándar: variantes reales (medido sobre `C:\NEVEN\functions`)

| Parámetro | R | Julia | Python |
|---|---|---|---|
| Primer dato | `SetDatosX` 40, `data_X` 15, `data` 3 | `SetDatosX` 14, `Matriz` 5, `Datos` 3, `data` 2 | `datos` 9, `datos_X` 10, `matriz` 1 |
| Y | `SetDatosY` (10 con Y antes de X) | `SetDatosY` | `datos_Y` |
| TipoOutput (nombre) | `TipoOutput` 32 (más `TipoOutPut` en `ST_*`) | `TipoOutput` 28 | `TipoOutput` 13, `tipo_output` 1 |
| Default de TipoOutput | 0 en 26, 1 en 6 | 0 en 21, 1 en 7 | 0 en 0, **1 en 14** |
| Centrado | `Escala` 19; **`CentrarDatos` 0** | `Escala`/no estándar | no estándar |
| Filtro | 13 funciones R | no | no |
| Categorica | 6 | no | no |
| SetDatosPredecir | 6 | no | `nuevos_datos` |

---

## 3. Contradicciones entre motores y entre formas

| Regla | R | Julia | Python | Evidencia |
|---|---|---|---|---|
| Encabezado de datos | Primera fila = encabezado, los helpers aplican `[-1,]` (`INV-LR-01`); `MM_Cholesky` pide encabezado (`R4XCL-MT-Cholesky.R:14, 22`) | `JM_Cholesky` sin encabezado | `PM_Cholesky` sin encabezado | `MT_Cholesky_Julia.json`, `MT_Cholesky_Python.json` (la propia descripción lo declara); mismo procedimiento, tres reglas |
| Omitidos intermedios | Compacta y desplaza | `nothing` en su sitio; `NevenX.J` corta en el primero | `None` en su sitio; `NevenX.P` filtra y compacta | §1.5; `startup.jl:351-358`; `startup.py:272` |
| Valor por defecto con omitido | Aplica el default si se descartó el argumento | **No**: recibe `nothing` | **No**: recibe `None` | `julia_interface.cc:231`; `python_interface.cc:240` |
| Nombre del primer dato | `SetDatosX` | `SetDatosX`/`Matriz`/`Datos` | `datos`/`datos_X` | §2.4 |
| Orden Y/X | Y primero en 10 funciones econométricas; X primero en ML y `DB_*` | X primero | X primero | §2.4; análisis de firmas |
| TipoOutput por defecto | 0 (ayuda) | 0 (ayuda) | 1 (calcula) | `ACP`: R `TipoOutput=0`, J `=1`, P `=1` |
| Ayuda `TipoOutput=0` | Central por sidecar en `NevenX.R`; en la directa depende de la función | Cada función | Cada función | `.nevenx_ayuda`; `PM_Cholesky` |
| Aliases | `.neven_aliases` + `aliases.json` (62), solo `NevenX.R` | `functions.jl` con `a...` | Ninguno | `R4XCL-0-NevenX.R:205-275`; `functions.jl:630-644` |
| Alias que coincide con función real | `ACP` es alias de `AD_ACP.C` en `NevenX` y función propia en `ML-Avanzado` | Función propia | Función propia | `R.ACP` ≠ `NevenX.R("ACP")` |
| Duplicados en el mismo motor | — | `KNN` en `functions.jl:643` (alias de `JML_Clasificacion`) y en `J4XCL-ML-Avanzado.jl:107` (función propia) | — | El que cargue último gana |
| Formato de error | `data.frame(R4XCL_Error=...)` | Cadena `"NevenX.J ['x']: ..."` | Cadena `"NevenX.P ['x']: Tipo: ..."` | `NevenX.R:309, 336, 410, 473`; `startup.jl:370`; `startup.py:278` |
| Salida 2D | `data.frame` con encabezado | Matriz | Lista de listas (corregido `e88e551`) | §1.4 |
| Posición de TipoOutput | Directa: donde la función lo ponga; `NevenX.R`: siempre `a2` | Donde esté | Donde esté | `INV-NX-03` solo cubre la despachada |
| Nombres por defecto de Y/X | `data_Y`/`data_X` si el nombre cumple `\.Studio$|^RG_|^ST_|^AD_`, si no `SetDatosY`/`SetDatosX` | — | — | `R4XCL-0-NevenX.R:358-364`. Una regla basada en el prefijo del nombre |
| Documentación vs. código | `COMO_AGREGAR_FUNCIONES.md` cita `_function_aliases` (`neven_http_server.py`) y `=NEVEN.R("ACP", ...)`; el servidor ahora lee `aliases.json` (`neven_http_server.py:4291-4298`); `NEVEN.R` solo acepta un argumento | | | `src\docs\COMO_AGREGAR_FUNCIONES.md` |
| Máximo de argumentos | `SIDECAR_FORMAT.md`: a0 a a9; el despachador: a0 a a11 | | | `SIDECAR_FORMAT.md` (§nevenx_positions), `R4XCL-0-NevenX.R:116` |
| Rutas de despliegue | `SIDECAR_FORMAT.md` dice `C:\NEVEN\libreria\R\`; el paper dice `Documents\NEVEN\functions\`; real `C:\NEVEN\functions\` | | | `PROD-26`, `A-20` |
| Copias del manual | 4 copias de `COMO_AGREGAR_FUNCIONES.md` de 9.427 bytes más una de 5.373 en `Install\functions`; `SIDECAR_FORMAT.md` 10.861 frente a 10.474 | | | `Get-ChildItem` |
| Conteos del paper | "over 70 R procedures and 70 Julia procedures" (`03_viewer_extensibility.tex:~95`) | | | Medido: 84 definiciones R (50 sin `.Studio` ni internas), 36 Julia, 50 Python |

---

## 4. Qué necesita hoy un usuario para añadir su propia función

| Camino | Pasos reales | Reinicios | Dónde se rompe |
|---|---|---|---|
| **Directa R** (lo que promete el paper) | 1) Crear `MiFuncion.R` en `C:\NEVEN\functions\` con la función y, recomendado, `attr(f,"description")` y `attr(f,"category")`. 2) Reiniciar Excel (el registro ocurre solo en `xlAutoOpen`, `INV-CORE-01`; existe `RJ_UpdateFunctions` en `basic_functions.cc:370`, no documentado para el usuario) | Excel | `library()` de nivel superior mata el arranque (`INV-LR-02`, violada en 30 ficheros según la auditoría); sin `attr` el asistente muestra "Exported Function" (12 de 42); nombres con prefijo `_`/`.neven_` se ocultan; compactación de omitidos; el nombre debe ser único (no hay aviso de colisión) |
| **Directa Julia** | `MiFuncion.jl` en la misma carpeta; reinicio de Excel | Excel | Julia tarda en arrancar y el asistente usa `methods(obj).ms[1]`; con default-args el número de argumentos visibles es impredecible; no hay validación de dimensiones ni de tipos en los ficheros Julia de la librería (hallazgo de la auditoría sobre `J4XCL-*.jl`) |
| **Directa Python** | `MiFuncion.py` más **`register_function("MiFuncion", desc, categoria, [{"name":..}])`** a mano | Excel | Sin `register_function` no existe `=P.MiFuncion` (17 de 50 hoy); el autor de la función tiene que duplicar los nombres de argumento a mano (se desincronizan de la firma) |
| **NevenX.R** | Lo anterior más: sidecar JSON con `nevenx_positions` (a0.., sin hueco inesperado), `tipo_outputs` con `id 0`, `function_name_xll` **exacto**; opcionalmente alias en `.neven_aliases` (editar `R4XCL-0-NevenX.R`) y en `aliases.json`; reiniciar Excel | Excel (y servidor HTTP para ver alias en el TaskPane) | 8 sidecars apuntan a funciones inexistentes; el manual manda editar `_function_aliases` en `neven_http_server.py`, que ya no existe; editar el despachador exige ASCII sin BOM y llaves balanceadas (`INV-NX-01/02`); la compactación obliga a excepciones ad hoc (Cholesky) |
| **Studio / DataLab** | `MiFuncion.Studio.R` + sidecar con `variable_roles`; copiar y **reiniciar Studio**; o `POST /api/functions/create` (`neven_http_server.py:3122`) | Studio | El mensaje de ayuda sugiere `NevenX.R(...)` (`:3190`); `SIDECAR_FORMAT.md` y `COMO_AGREGAR_FUNCIONES.md` describen formatos distintos para lo mismo (`tipo_outputs`, tipos de parámetro) |
| **Copiar a repo** | La regla `neven-pre-cambios` exige copiar a `libreria\R` e `Install\functions`; la auditoría (`B-08`) documenta que `Install\functions` es un segundo directorio de librería y que `Dist/` está ignorado | — | Las funciones de `ML-Avanzado` solo existen en producción y en `Dist/` ignorado |

Comparación con los documentos:

- `COMO_AGREGAR_FUNCIONES.md` describe **solo** el camino Studio/DataLab (dos archivos) y los aliases de `NevenX.R`. No explica la forma directa, que es la que promete el paper ("no wrapper boilerplate").
- `SIDECAR_FORMAT.md` dice que el sidecar es opcional para DataLab y **requerido** para XLL; el código no lo exige para llamar (`get(proceso)`), solo para la ayuda. Su "Validación" (cinco reglas) no se ejecuta en ninguna parte (solo `test_sidecars_roc_cholesky.py` cubre unicidad de `id`/`xll`, y únicamente en cuatro sidecars nuevos).

---

## 5. Borrador de contrato único (para decisión del autor)

### 5.1 Forma oficial

```
=Motor.Procedimiento( SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, [extras...] )
```

- `Motor` ∈ {`R`, `J`, `P`}. Mismo `Procedimiento` en los tres motores con la misma firma y los mismos nombres (`R.ACP`, `J.ACP`, `P.ACP`).
- `Procedimiento` es un nombre corto en español, sin prefijo de familia ni sufijo `.C` (`Lineal`, `ACP`, `KMedias`, `Cholesky`). El prefijo de familia (`MR_`, `AD_`, `ST_`) deja de ser parte del nombre público y pasa a ser metadato (categoría).
- Las demás formas pasan a "avanzadas o compatibles" (§6.1).

### 5.2 Firma estándar y nombres

| Pos | Nombre | Tipo | Opcional | Regla |
|---|---|---|---|---|
| 1 | `SetDatosX` | rango, **con encabezado** | no (casi siempre) | Datos principales. Funciones sin Y (ACP, KMedias) solo usan esta |
| 2 | `SetDatosY` | rango, con encabezado | sí | Variable(s) dependiente(s) o segunda tabla |
| 3 | `Escala` | 0/1, default 0 | sí | 1 = centrar y escalar (z-score). **Decisión D1**: el autor escribió `CentrarDatos`; el código y los sidecars usan `Escala` en 19 funciones y cero `CentrarDatos` |
| 4 | `Categorica` | 0/1 o rango, default 0 | sí | Marca variables categóricas |
| 5 | `Filtro` | rango de una columna, default 0/vacío | sí | 0 = incluir, distinto de 0 = excluir (semántica actual de `NevenX`); se recorta o se rellena al nº de filas de `SetDatosX` |
| 6 | `TipoOutput` | entero, default **0** | no | **0 = ayuda** (devuelve las salidas disponibles y los parámetros); 1 en adelante = salida |
| 7 | `SetDatosPredecir` | rango, con encabezado | sí | Datos fuera de muestra |
| 8-16 | extras específicos | cualquiera | sí | Hasta 9 parámetros propios (límite de la firma actual de 16 argumentos) |

**Decisión D2 (orden X/Y):** se propone X primero porque una función sin Y (`ACP`, `KMedias`, `Cholesky`) no puede tener "Y primero" sin romper la regla "el primer argumento son los datos". Costo: las 10 funciones econométricas con Y primero (`MR_Lineal`, `MR_Binario.C`, `MR_2SLS`, `MR_PanelData.C`, `MR_Poisson.C`, `MR_Tobit.C`, `MR_SVM`, `MR_ROC`, `AD_ArbolDeDecision.C`, `GR_Graficos.D`) y las 47+4 fórmulas `R.MR_Lineal` de los libros. Se resuelve conservando esos nombres (`R.MR_Lineal` sigue igual) y publicando los nombres oficiales nuevos (`R.Lineal`) con el orden estándar.

**Decisión D3 (posiciones fijas o subconjunto):**

- **Opción A (recomendada):** las 7 posiciones están **reservadas siempre**; una función que no usa `Categorica` la ignora. Ventaja: `TipoOutput` está siempre en el 6, lo que el usuario aprende una vez (es lo que `INV-NX-03` ya perseguía con `a2`). Costo: el asistente de Excel muestra 7 nombres aunque la función solo use 3; se resuelve con descripción "No aplica".
- Opción B: cada función declara solo los parámetros estándar que usa, en el orden estándar. Menos ruido, pero la posición de `TipoOutput` varía por función (el problema actual).
- La opción A exige que el registro construya la firma de Excel a partir del contrato (no de `formals()` tal cual), y que la llamada se enlace **por nombre**. Es el cambio C++ más delicado (Fase 3).

### 5.3 Reglas de datos

1. **Encabezado siempre en la fila 1** de `SetDatosX/Y/Predecir` (la regla ya vigente en R, `INV-LR-01`). Las funciones que necesitan matriz pura (Cholesky) la reciben con encabezado y lo descartan, o declaran `datos_sin_encabezado = TRUE` en su metadato. **Decisión D4.** Opción alternativa: sin encabezado siempre, lo que rompe las 26 funciones R que lo usan para nombrar variables.
2. **Omitidos:** el motor entrega a la función los argumentos **por nombre** y descarta los omitidos para que el valor por defecto de la función se aplique. Mismo comportamiento en R, Julia y Python.
3. **Filtro:** 0 o vacío = incluir. Se recorta o se rellena al número de observaciones. Implementado una sola vez en el motor (hoy solo en `NevenX.R:429-436`).
4. **TipoOutput=0:** devuelve una tabla de dos bloques (parámetros: posición, nombre, descripción, tipo, default; salidas: id, descripción), generada desde el metadato de la función (§5.6), no desde un sidecar obligatorio.
5. **Valores faltantes:** celdas vacías o de texto vacío → `NA` (R), `missing` (Julia), `None`/`NaN` (Python). Documentado en una tabla.

### 5.4 Formato de salida común

| Tipo | Representación en Excel |
|---|---|
| Escalar | 1×1 |
| Vector | columna |
| Tabla | rango con **fila de encabezado** (data.frame en R, matriz con nombres en Julia, lista de listas con primera fila de nombres en Python) |
| Varias salidas | las elige `TipoOutput`; una llamada, una forma |
| Gráfico | `TipoOutput` que devuelve ruta/HTML y, si el procedimiento lo declara, `99` = gráfico embebido (hoy solo `NevenX`) |

### 5.5 Errores comunes

Propuesta (**Decisión D5**): una sola celda de texto `#NEVEN! <Motor>.<Procedimiento>: <mensaje>`. Hoy conviven `R4XCL_Error` (data.frame de 2 filas), `"NevenX.J ['x']: ..."` y `"NevenX.P ['x']: Tipo: ..."`. El prefijo `R4XCL_` se conserva como alias de lectura mientras existan libros y código que lo consulten. La excepción de red (pipe caído) ya tiene su canal propio (`PROD-10`).

### 5.6 Papel del sidecar

- **Opcional para llamar y para la ayuda.** Se elimina como requisito de `NevenX` (`INV-SJ-02/03` quedan para DataLab).
- **Metadato mínimo en el propio código**, igual en los tres motores:
  - R: `attr(f,"description")`, `attr(f,"category")`, `attr(f,"tipo_outputs")` (lista `id → etiqueta`), `attr(f,"alias")`.
  - Julia: `@doc` con un bloque estructurado, o una constante `NEVEN_META_<f>`.
  - Python: docstring con secciones más `register_function` generado automáticamente (hoy manual).
- **Sidecar generado**, no escrito a mano, solo para quien quiera DataLab/Studio. Una herramienta `scaffold` lo produce desde el metadato y la firma. `variable_roles` y `parameters` siguen siendo manuales (son de DataLab).
- **Precedencia:** el código manda, el sidecar rellena lo que falte (coherente con `C-09`).

### 5.7 Aliases

- **Una sola fuente:** `aliases.json`, leído por los tres motores (hoy solo `NevenX.R` y el servidor HTTP lo leen).
- **El XLL ya trae el gancho:** `excel_api_functions.cc:262` usa `entry->alias_` si existe, pero nada en el repositorio lo rellena (búsqueda en `src\` de `alias_ =` y `"alias"`: 0 resultados). Registrar un alias como nombre adicional de Excel que apunta al mismo índice de función es un cambio pequeño y es lo que convierte `R.ACP` en alias de `R.AD_ACP.C` sin duplicar código.
- **Reglas del lint:** un alias no puede coincidir con el nombre de otra función real (hoy `ACP`); un alias apunta a una función que existe (hoy 28 de 62 fallan); mayúsculas: Excel no distingue, el contrato tampoco.

### 5.8 Cómo lo cumplen R, Julia y Python

| Aspecto | R | Julia | Python |
|---|---|---|---|
| Descubrimiento | `globalenv()` (ya) | `names(Main)` (ya) | Auto: leer `globals()` de cada fichero cargado y registrar toda función pública, dejando `register_function` solo para anular descripción |
| Firma | Nombres estándar en `formals()` | Nombres estándar en el método con más argumentos (no `ms[1]`) | Nombres estándar en `inspect.signature` |
| Omitidos | `named_arguments=true` (config) o capa en `RCallSEXP` | Capa en `ControlJulia` que construya `kwargs`/rellene con el default | Capa en `ControlPython` que construya `kwargs` |
| Encabezado | Recibe `data.frame` | Adaptador `neven_table(x)` → `(nombres, matriz)` | Adaptador `neven_table(x)` |
| Ayuda `TipoOutput=0` | Helper común `neven_ayuda(f)` | Ídem | Ídem |
| Errores | Helper `neven_error(msg)` | Ídem | Ídem |

### 5.9 Validación automática (gobernanza)

Un lint de conformidad que **toda** función nueva debe pasar, ejecutado en `pytest` y en CI (ampliando `src\tests\test_sidecars_roc_cholesky.py` y la propuesta `B-04`/`B-17` de la auditoría). Reglas comprobables sobre ficheros, sin Excel ni motores (`INV-TEST-03`):

| Id | Regla | Hoy |
|---|---|---|
| CF-01 | Nombre público único por motor; sin colisión alias/función | `ACP` (alias y función); `KNN` doble en Julia |
| CF-02 | Parámetros estándar con el nombre y el orden del contrato | `data_X`, `datos_X`, `Matriz`, `TipoOutPut`, `tipo_output` |
| CF-03 | `TipoOutput` existe, default 0 | Python: 14 de 14 con default 1; R: 6 de 32; Julia: 7 de 28 |
| CF-04 | Metadato mínimo (descripción, categoría, `tipo_outputs`) | 12 de 42 sin ayuda efectiva (`PROD-08`) |
| CF-05 | Si hay sidecar: `function_name_xll` existe en código | 8 de 25 fallan |
| CF-06 | Si hay alias: el destino existe | 28 de 62 fallan |
| CF-07 | ASCII sin BOM en `.R` de librería; llaves balanceadas | `INV-NX-01/02` ya definidas |
| CF-08 | Sin `library()` de nivel superior | 30 ficheros violan `INV-LR-02` |
| CF-09 | Aridad ≤ 16 | Sin medir en el repositorio (`C-09` lo pide) |
| CF-10 | La función está **versionada** (en `src\libreria` o directorio declarado, no solo en `Dist/` o producción) | `ML-Avanzado` (R, J, P) no lo está |
| CF-11 | Un test dorado por función: `TipoOutput=0` devuelve tabla de ayuda; `TipoOutput=1` con datos de ejemplo devuelve tabla sin error | no existe |
| CF-12 | Documentos: ninguna fórmula `=NEVEN.x("Nombre", ...)`; ninguna cita a `_function_aliases` | 39 y 1 |

Un CLI `neven-lint functions\` ejecutable por cualquier colaborador antes de enviar la función (comunidad), con el mismo código que usa el CI.

### 5.10 Decisiones abiertas para el autor

| Id | Pregunta | Recomendación |
|---|---|---|
| D1 | `Escala` frente a `CentrarDatos` | Mantener `Escala` (19 funciones, sidecars, libros) y documentar "centra y escala". Si quiere `CentrarDatos`, se declara `Escala` como alias de parámetro |
| D2 | X antes de Y | Sí, X primero; `MR_*` se conservan como compatibles |
| D3 | Posiciones fijas (A) o subconjunto (B) | A, implementada en el registro (Fase 3) |
| D4 | Encabezado | Siempre con encabezado; excepción declarada en metadato para matrices puras |
| D5 | Error | `#NEVEN! Motor.Proc: mensaje` en una celda, con `R4XCL_Error` como compatibilidad |
| D6 | Nombres oficiales | Cortos en español sin prefijo de familia; los largos (`AD_ACP.C`) quedan como alias |

---

## 6. Migración

### 6.1 Qué queda y qué se depreca

| Forma | Estado propuesto | Motivo |
|---|---|---|
| `Motor.Procedimiento` (`R.`/`J.`/`P.`) | **Oficial** | §0 |
| `NEVEN.r/.j/.p("código")` | Oficial, otra categoría: ejecución de código, no procedimientos | Documentada en el paper (`02_architecture.tex:65`), con sandbox |
| `NEVEN.x.Call("Nombre", ...)` | Avanzada | Útil para llamar por nombre desde fórmulas generadas y para depurar |
| `NevenX.R/J/P` | **Compatible, congelada, con aviso** | 0 uso en libros y paper; reutilizar su lógica (ayuda, filtro, gráfico 99, alias) dentro del motor |
| `NEVEN.Chart.R/P/J` | Compatible; al migrar `TipoOutput=99`, queda como atajo | 8 apariciones |
| `NEVEN.x("Nombre", args)` (forma documentada inexistente) | **Retirar de la documentación** | No existe en el XLL |
| Funciones `*.Studio` registradas en Excel | Ocultar de Excel (ya propuesto en `C-09`/`B-08`) | Solo tienen sentido en DataLab |
| Nombres `MR_*`, `AD_*.C`, `ST_*` | Compatibles como alias | 129 fórmulas directas de libros usan `R.MR_Lineal` y similares |

### 6.2 Cómo no romper libros existentes

- **No se renombra nada que ya exista.** Los nombres actuales siguen registrados (alias → mismo índice). Los 26 libros de ejemplo con 129 fórmulas directas siguen funcionando sin edición.
- **Aviso, no error:** al llamar a una forma o un nombre obsoleto, el motor puede registrar una línea en el log (`neven.log`), y `TipoOutput=0` mostrar "Nombre oficial: …". Sin cambiar el resultado de la celda.
- **Colisión `ACP`:** hay que decidir si `R.ACP` (ML-Avanzado) o `AD_ACP.C` es el canónico; la salida de `NevenX.R("ACP")` cambiaría si se redirige el alias. Recomendación: `R.ACP` oficial apunta a una sola función; la otra queda con su nombre largo. Requiere confirmar con el autor qué salida usan sus libros de `NevenX`.
- **Compactación de omitidos:** el arreglo cambia el resultado de fórmulas que hoy "funcionan por casualidad" con huecos. Hay que medir antes con el ensayo de la Fase 0 y, si el arreglo cambia resultados, activarlo por motor con una opción en `neven-config.json`.
- **Paquete de despliegue por fase** con backup, como se hizo en `.agents\tasks\*\deploy\`.

### 6.3 Plan por fases (tamaños estimados, no medidos)

| Fase | Contenido | Tamaño | Riesgo | Dependencias |
|---|---|---|---|---|
| **0. Decidir y medir** | Decisiones D1-D6. Ensayo de una celda: `=R.MR_Lineal(Y,X,,,Filtro,,,1)` con y sin hueco, y `J.`/`P.` con un hueco, para confirmar §1.5. Lint en **modo informe** (CF-01 a CF-12 sin fallar) para fijar la línea base. Versionar `ML-Avanzado` (R, J, P) en `src\libreria` | S, 1-2 jornadas | Nulo | Excel abierto para el ensayo |
| **1. Documentación y lint** | Un único `CONTRATO_FUNCIONES.md` (sustituye a `COMO_AGREGAR_FUNCIONES.md` y la parte de `NevenX` de `SIDECAR_FORMAT.md`); corregir los 39 usos de `NEVEN.x("Nombre", …)` y la cita a `_function_aliases`; reducir las cuatro copias del manual a una; limpiar los 8 sidecars y los 28 aliases fantasma (borrar o implementar); `neven-lint` en modo fallo para funciones nuevas (CF-01, 02, 05, 06, 10, 12) con lista blanca de las existentes | M, 3-4 jornadas | Bajo | Fase 0 |
| **2. Motor: reglas comunes** | Omitidos por nombre y con default en R, Julia, Python; `NevenX.J/P` dejan de cortar/compactar; `TipoOutput=0` y error común en un helper compartido; Python descubre funciones sin `register_function`; Julia usa el método con más argumentos | M-L, 5-8 jornadas | Medio: cambia resultados de fórmulas con huecos; toca `ControlJulia`/`ControlPython` (`INV-CJ-01/02` si implica el sysimage) | Fase 0 (medición) |
| **3. Registro con firma estándar y alias** | Registro de las 7 posiciones reservadas y de alias como nombres adicionales (gancho `alias_`); ayuda del asistente generada desde el metadato (`C-09`); aridad acotada | L, 8-12 jornadas | Medio-alto: está en el camino crítico de `xlAutoOpen` (`INV-CORE-01`), un error deja todo en `#¿NOMBRE?` | Fases 1-2 |
| **4. Migrar funciones y material** | Publicar nombres oficiales (`R.Lineal`, `R.ACP` único, `J.`/`P.` equivalentes con la misma firma); `MR_*` como alias; `scaffold` de metadato y sidecar; actualizar `neven_http_server.py:2493-2507, 3190`, `ayuda.js`, libros de ejemplo nuevos, Docusaurus | M-L, 5-8 jornadas | Bajo-medio | Fases 1-3 |
| **5. Aviso y retirada** | `NevenX` con aviso en log y en `TipoOutput=0`; decidir fecha de retirada tras comprobar uso | S | Bajo | Fase 4 |

Orden recomendado: 0 → 1 → 2 → 4 (con 3 en paralelo si hay capacidad). La Fase 1 ya entrega el beneficio de gobernanza (el lint) sin tocar C++.

### 6.4 Impacto en el paper y la documentación

| Documento | Impacto |
|---|---|
| `src\docs\Paper\sections\03_viewer_extensibility.tex:66-110` | Es la sección que ya promete el contrato directo. Hay que alinear los listados `MiModelo(datos, parametro)` y `MonteCarlo(data, n_sims)` con los nombres estándar, corregir la ruta `Documents\NEVEN\functions` (real `C:\NEVEN\functions`) y la frase "no interface definition files" si el metadato pasa a ser obligatorio |
| `02_architecture.tex:60-65, 137` | Ya distingue procedimientos registrados y código ad hoc; añadir una línea sobre `NevenX` como compatibilidad |
| `04_case_studies.tex` (7 llamadas directas) | Comprobar que los nombres y el orden de argumentos coinciden con los oficiales |
| Conteos del paper ("over 70 R procedures and 70 Julia procedures") | No coinciden con lo medido (84 R, 36 Julia). Corregir con cifras verificadas; regla `ai-artifact-prevention` §2 |
| `src\docs\Paper\sections_old\`, `arxiv-submission\`, `Latex\NEVEN_Paper.tex` | Copias paralelas con las mismas citas (`arxiv-submission\sections\*` repite 6+1+7 llamadas; `sections_old` las repite). Decidir cuál es la fuente (`B-15`) antes de editar |
| `COMO_AGREGAR_FUNCIONES.md`, `SIDECAR_FORMAT.md`, `AGENT_INSTRUCTIONS.md`, `ALIASES.md`, `Diccionario_Funciones.md` | Se sustituyen por el documento único; la auditoría ya los marca (`PROD-07`, `PROD-12`, `PROD-26`, `A-20`) |
| Docusaurus `16-python-ejemplos.md` y otros | Cambiar `=NEVEN.p("f", …)` por `=P.f(…)` o `=NEVEN.P.Call("f", …)` |

---

## 7. Reutilizar lo existente

### 7.1 Ontología (`src\docs\ontologia\neven-core\neven-ontology-p2.yaml`)

| Invariante | Qué dice | Relación con el contrato |
|---|---|---|
| `INV-NX-01/02` (`:111-130`) | ASCII sin BOM y llaves balanceadas en `R4XCL-0-NevenX.R` | Se mantienen mientras exista el despachador. Se convierten en CF-07 |
| `INV-NX-03` (`:131-137`) | TipoOutput siempre en `a2`; "la excepción de compresión es la única" | El contrato generaliza la idea (posición fija) a todas las formas. La excepción real son tres (`a0` escalar, `a1` escalar, hueco en pos 6) |
| `INV-NX-04` (`:138-145`) | La función destino existe en `globalenv()` | Base de CF-05/CF-06 |
| `INV-SJ-01..05` (`:479-516`) | JSON válido; `function_name_xll` exacto; `tipo_outputs` con `id 0`; `file` basename; `id` único | El contrato las mantiene para DataLab y las convierte en lint. INV-SJ-02 se viola hoy en 8 sidecars (la auditoría ya lo cita) |
| `INV-LR-01` (`:689`) | Primera fila = encabezado en todos los rangos | Base de D4 |
| `INV-LR-02` | Sin `library()` de nivel superior | CF-08 |
| `INV-LR-03` | Retorno siempre `data.frame` con prefijo `R4XCL_` | Reescribir: el contrato define el formato de salida común (§5.4); hoy 34 de 63 ficheros R no tienen `tryCatch` que lo garantice (`COD-29`) |
| `INV-LR-04` | `attr(f, DialogosXCL$Descripcion)` en cada fichero | La auditoría ya indica reformularla (§5.1); encaja con el metadato mínimo |

Nota de la regla del proyecto: *un cambio que viola una invariante no debe implementarse*. El contrato **no viola** `INV-NX-*`, `INV-SJ-*` ni `INV-LR-*` en la Fase 1; en las Fases 2-3 hay que actualizar `INV-NX-03` e `INV-LR-03` antes de cambiar el código.

### 7.2 Auditoría (`.agents\tasks\auditoria-neven\`)

| Ítem | Qué trata | Cómo se reutiliza |
|---|---|---|
| `PROD-07`, `PROD-12`, `PROD-26`, `A-20` | Documentos que enseñan nombres o rutas inexistentes; `aliases.json` entre los sidecars | Fase 1 los absorbe |
| `PROD-08`, `A-13` | 12 de 42 funciones de usuario sin ayuda | CF-04 |
| `PROD-09`, `C-09` | Firma de 16 argumentos igual para todas; ayuda generada desde sidecars con precedencia "atributo manda"; medir aridad máxima | Base de Fase 3; el borrador de §5.6 respeta la precedencia que propone `C-09` |
| `PROD-10` | Un motor que no conecta no registra sus funciones | Riesgo transversal; fuera del contrato |
| `PROD-11` | Catálogo cubre 17 de 63 ficheros R; nueve `GR_*.Studio.R` sin sidecar ni despliegue | Decidir antes de generar sidecars (`A-20 (e)`) |
| `B-04` | Convertir las invariantes mecanizables en tests y reparar el hook | **Es el mismo mecanismo que el lint del contrato.** Hacer ambos en una sola entrega |
| `B-08` | Una sola fuente por artefacto desplegado; paridad producción/repositorio | Resuelve CF-10 (las funciones de `ML-Avanzado` solo existen en producción y en `Dist/` ignorado; la auditoría ya cuenta 21 artefactos sin origen, `informe-auditoria.md:892-900`) |
| `B-17` | Detector de API pública sin invocadores | Complemento de CF-01 |
| `B-15` | El paper como entregable de tesis | Decide qué copia del paper se edita |
| `COD-29`, `COD-30` | 34 ficheros R sin `tryCatch`; diagnósticos opcionales | Error común |

---

## 8. Límites de esta investigación

- **No se ejecutó nada en Excel.** El desplazamiento de argumentos en la forma directa (§1.5) se deduce del código y de la nota de CHAT.md (`Delta [19] (29-11)` sobre Cholesky). La contradicción con los 53 casos de huecos en libros de ejemplo queda abierta; la Fase 0 la resuelve con una celda.
- `methods(obj).ms[1]` en Julia: no se comprobó qué método queda primero con argumentos por defecto.
- No se midieron conteos de apariciones en libros `.xlsm` con macros embebidas distintas de las fórmulas de hoja.
- Los conteos de `NevenX` en `src\docs` incluyen documentos de auditoría y de contexto, no solo manuales de usuario.
- Tamaños de fase son estimaciones de esfuerzo, no medidas.
- No se tocaron los worktrees de `.worktrees\`, ni `C:\NEVEN\`, ni `CHAT.md`.
