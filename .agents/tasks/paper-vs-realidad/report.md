# NEVEN: ¿entrega hoy lo que afirma su paper?

Investigación de solo lectura. Base: `master` = `origin/master` = `c29b351` (28-11-2026). Paper: `src\docs\Paper\main.pdf` (33 páginas, compilado el 22-11-2026), fuente `main.tex` + `sections\*.tex`. Producción (`C:\NEVEN\`) solo leída. No se escribió CHAT.md, no se tocó el worktree `controljulia-crash` ni ningún servicio.

## 1. Respuesta corta

**Estamos cerca en la sustancia y lejos en el texto.** La plataforma que describe el paper existe y funciona: R, Julia y Python desde celdas de Excel, procesos aislados por pipes, visor WebView2, Studio de nueve pestañas, 325 plantillas de gráficos, Quarto, Pluto, motores opcionales. Los defectos graves de seguridad y de operación de las últimas semanas están cerrados y desplegados. Lo que impide publicar hoy no es que falte el producto, sino que **el paper contiene cifras, fórmulas, rutas y casos de estudio que ya no coinciden con el repositorio, y dos validaciones centrales (Wooldridge y factorizaciones de Julia) no existen como pruebas reproducibles.**

Resumen (ver recuento exacto en §2.1, 94 afirmaciones evaluadas, sin contar el trabajo futuro declarado):

| Estado | Afirmaciones | % |
|---|---:|---:|
| CUMPLIDA | 28 | 30 % |
| PARCIAL | 30 | 32 % |
| NO CUMPLIDA | 10 | 11 % |
| DESACTUALIZADA | 12 | 13 % |
| NO VERIFICABLE | 14 | 15 % |

Dicho de otro modo: unas 3 de cada 10 afirmaciones se cumplen tal cual, otras 3 se cumplen con matices, y 4 de cada 10 son falsas, caducas o no se pueden comprobar con lo que hay en el repositorio.

Lectura práctica:

- **Bloqueantes para publicar (6):** las tablas de validación numérica de Wooldridge y de Julia no son reproducibles (workbooks CAP08..CAP19 vacíos, fórmulas del paper con firma equivocada, Cholesky no implementado, cero pruebas); el caso de crédito promete ROC/AUC que no existe en ninguna función; la cifra de tests (369) y otras cifras duras están desactualizadas; la cifra "70 procedimientos Julia" no se sostiene; la tabla de Ribbon y de módulos de Studio describe otra interfaz; y la afirmación de seguridad "todos los binarios con `/guard:cf`" es falsa para el XLL.
- **Casi todo se arregla cambiando el texto**, no el código. Solo tres huecos piden código o pruebas nuevas: una suite de regresión numérica (Wooldridge + Julia), `/guard:cf` en el XLL (A-06) y, si se quiere mantener la afirmación, ROC/AUC en `MR_Binario.C`.
- **Defectos abiertos que no hay que esconder en el texto** (limitaciones a declarar): sandbox que no cubre la vía HTTP a los motores y cuyas excepciones de contexto son satisfacibles (A-10), integridad de scripts abierta con 0 `.sha256` en producción (A-04), Zombie cleanup por nombre de imagen (A-15), caída de ControlJulia tras Init (arreglo en curso), instalador sin prueba en máquina limpia (B-11) y dependencia de CDN sin red (B-12).

Estimación de esfuerzo para dejar el paper publicable: texto 3 a 5 días (corregir cifras, fórmulas, rutas, tablas, limitaciones); código/pruebas 4 a 8 días (suite numérica Wooldridge/Julia con valores publicados, A-06, medición de latencia y de arranque de Julia). Estimación mía, no medida.

## 2. Método y fuentes

- Paper: leí `main.tex` y las seis secciones con numeración de línea (`sections\00_abstract.tex` … `06_conclusion.tex`). Las referencias `sección:línea` de este informe son de esos ficheros.
- **PDF frente a fuentes:** `pdftotext` del PDF contiene las mismas cifras que `sections\` (369 tests, 133 pruebas de sandbox, 325 plantillas, "approximately 1 GB" en §2 y "≈ 415 MB" en §5, "cinque"). Coinciden. La copia `arxiv-submission\sections\` **no** coincide: sus `00_abstract`, `01_introduction`, `05_discussion` y `06_conclusion` son la versión anterior (342 tests, 17 pruebas rapidcheck, 96 pruebas de núcleo) y su `main.tex` tiene otros correos (`buklo.dev`). `neven-arxiv-submission.zip` (05-11) y `arxiv-submission\` están por tanto desfasados respecto del PDF oficial. `sections_old\` no se usó.
- Código y producción: lectura directa con cita de archivo y línea; `ctest -N`; apertura de los libros `CAP*.xlsm` con `openpyxl`; lectura de cabeceras PE de los binarios de `C:\NEVEN\`; consulta pública de la API de GitHub Actions para el estado del CI.
- Historial: `.kiro\contexto\CHAT.md` entrada [19] con sus Delta, `git log --since=2026-11-21` (85 commits), `.agents\tasks\auditoria-neven\{informe-auditoria,plan-de-trabajo}.md`, `.agents\tasks\controljulia-crash\diagnosis.md`.
- Límites: no se ejecutó Excel, ni R, ni Julia, ni se llamó al servidor de producción. Las afirmaciones que exigen medir en una sesión real (latencia, arranque de Julia, número de funciones registradas en el asistente) quedan como NO VERIFICABLE y se indica cómo medirlas.

Estados: **CUMPLIDA** (código y evidencia coinciden y no hay defecto abierto que la contradiga), **PARCIAL**, **NO CUMPLIDA**, **DESACTUALIZADA** (la cifra, el nombre o la ruta cambió), **NO VERIFICABLE**.

## 2.1 Tabla de afirmaciones

Referencias: `AB`=00_abstract, `IN`=01_introduction, `AR`=02_architecture, `VW`=03_viewer_extensibility, `CS`=04_case_studies, `DI`=05_discussion, `CO`=06_conclusion. `inf` = informe-auditoria.md. `CHAT` = `.kiro\contexto\CHAT.md` [19].

| # | Ref. (.tex:línea) | Afirmación | Estado | Evidencia |
|---|---|---|---|---|
| 1 | AB:3, IN:9 | 750 M usuarios de Excel; 88 % de hojas con errores | NO VERIFICABLE | Cita externa. `inf` COD-46: el DOI de `Panko2016` apunta a otro artículo (requiere confirmación del autor). |
| 2 | AB:5, IN:24 | Embebe R, Julia, Python, Quarto y JS en Excel con fórmulas nativas | CUMPLIDA | `excel_api_functions.cc:147-163` registra `NEVEN.<prefijo>` y `.Call` por lenguaje; `basic_functions.cc:390-426` Quarto. CHAT: el usuario verificó `R/J/P.ACP` en Excel real. |
| 3 | AB:5, IN:24 | Ejemplos `=R.MR_Lineal(...)`, `=J.Optimize(...)`, `=P.ai_call(...)` | PARCIAL | `J.Optimize` no existe: la función es `Optimizar` / `JO_Optimizar` (`functions.jl`, `J4XCL-OP-Optimizacion.jl`). `P.ai_call` existe (`startup.py:182`) con firma `(prompt, context)`. |
| 4 | AB:5, VW:119, CO:11 | "Más de 70 procedimientos R" | PARCIAL | 93 definiciones brutas en 63 `.R` (inf §2.2), 92 en producción (mi recuento); 67 sin `.Studio`; 42 de usuario. Se sostiene solo con la base bruta y declarándola (plan B-15). Lo que Excel registra exige sesión real de R. |
| 5 | AB:5, IN:24, VW:119, CO:11 | "70 procedimientos Julia de alto nivel" | NO CUMPLIDA | inf COD-48 midió 60 definiciones; en `C:\NEVEN\functions\*.jl` cuento 47 definiciones en 11 ficheros, y unas 26 funciones distintas más alias cortos (`Algebra`, `Calculo`, `EDO`…). |
| 6 | AB:5, AR:132 | "Más de 200 funciones matemáticas" detrás de Julia | NO VERIFICABLE | Ninguna fuente define el 200. `JM_Algebra` ofrece 12 salidas, `JM_Calculo` 7 (`functions.jl:50-90`). inf COD-48. |
| 7 | AB:5 | Integración completa de Python 3 | CUMPLIDA | `ControlPython.exe` en producción, unas 50 definiciones en `C:\NEVEN\functions\*.py`; CHAT: `P.ACP` OK. Menor: Python/Julia reutilizados por Studio sin supervisar (CHAT Delta 28-11). |
| 8 | AB:7, IN:28, AR:20 | Un fallo fatal en R/Julia/Python termina solo el proceso hijo, Excel sigue | CUMPLIDA | Arquitectura de procesos separados (`language_service.cc:135` crea el pipe por PID). Observado: ControlJulia muere y Excel solo muestra `#VALOR!` (CHAT causas raíz). |
| 9 | AR:20 | El host "restablece automáticamente la conexión" en la llamada siguiente | PARCIAL | Reconexión en `language_service.cc:587-682`; antes de `8a8bc81` no recargaba `functions\*.jl`. Caída de ControlJulia 1-5 s tras Init: causa en `ribbon_connect.cc:119-132` + `julia_interface.cc:564-580` (módulo NULL), arreglo en curso. |
| 10 | AB:7, AR:137, DI:70 | 25-30 patrones restringidos por lenguaje | PARCIAL | `SandboxVerifier.cc`: R 28 (líneas 82-123), Julia 24 (125-159), Python 29 (161-215), por mi conteo de entradas `{"…"}`. Julia queda por debajo de 25. |
| 11 | AB:7, IN:28, AR:163-170 | Cinco mecanismos anti-evasión | PARCIAL | Existen normalización y detección de concatenación (`SandboxVerifier.cc:48, 348-423`). Pero inf SEC-02/SEC-23/A-10: lista de subcadenas sin conciencia de lenguaje, excepciones de contexto satisfacibles con un comentario, la vía HTTP→pipe no pasa por él. El propio paper (DI:104) ya admite que no es frontera. |
| 12 | AB:7, IN:28, DI:58 | 133 pruebas de seguridad | CUMPLIDA | `ctest -N`: `SandboxTest` = 133; `sandbox_tests.cc` 133 `TEST`. La red de sandbox completa son 158 (inf A-10). |
| 13 | AB:9, IN:26, VW:14 | WebView2 muestra Plotly, D3, Leaflet, pivot, LaTeX, PDF, Pluto con `=NEVEN.v()` | PARCIAL | Código de `ContentPipeline.cc` (pdf 226, docx 240, Pandoc 310) y `ViewerManager`. CHAT: gráficos, tablas y chat verificados tras A-08. Sin prueba por formato (inf §9). |
| 14 | AB:9, IN:34, VW:143 | Studio con nueve módulos | PARCIAL | Hay nueve pestañas (`taskpane.html:364-377`) pero distintas: Data Studio, Data Lab, Data IA, Econometría, Presentaciones, Run Script, Audiolibros, Configuración, Ayuda. La pestaña Excel está comentada (371-375). |
| 15 | AB:9, VW:146 | 325 plantillas en la Chart Gallery | CUMPLIDA | `C:\NEVEN\external\anyplot\plots` = 325 directorios con `specification.yaml`; `chart-gallery.js:4`. |
| 16 | AB:9, VW:168 | Consola SQL DuckDB en memoria | CUMPLIDA | `taskpane.html:395,617`; `neven_http_server.py`. Abierto: inf SEC-05/06 (barrera por prefijo, `/api/groupby`). |
| 17 | AB:9, VW:170 | Asistente de IA con RAG | CUMPLIDA | `startup\rag_engine.py` (64 KB); CHAT: chat Data IA verificado. |
| 18 | VW:170, AR:27 | Proveedores OpenAI, Azure, Ollama y LM Studio | NO VERIFICABLE | Hay referencias a los cuatro en `startup\` y `AgentService`; solo hay un perfil Azure configurado (`neven-config.json`). Ollama y LM Studio no se probaron. |
| 19 | AB:9, VW:149 | Localización completa EN/ES con `en.js`/`es.js` | PARCIAL | `TaskPane\lang\en.js` 705 líneas y `es.js` 577; unas 527 y 443 claves. Cobertura real sin medir (inf PROD-15). Documentación solo en español. |
| 20 | AB:9, IN:36 | Salidas econométricas = Wooldridge a cuatro decimales | NO VERIFICABLE | No hay prueba automatizada (plan C-04 abierto). Ver filas 71-76. |
| 21 | AB:9, CS:96 | Descomposiciones Julia con error relativo < 1e-14 | NO CUMPLIDA | Ninguna prueba ni script (`grep` en `src\tests`). `JM_Algebra` recibe `TipoOutput` entero (1=LU, 2=QR, 3=SVD, 4=autovalores…), no `"lu"`, y **no implementa Cholesky** (sin coincidencias en `C:\NEVEN\functions\*.jl`). Las fórmulas de la tabla (CS:104-108) fallarían (`Int("lu")`). |
| 22 | AB:9, IN:38, CO:31 | GPL v3 | CUMPLIDA | `src\LICENSE`: "either version 3 of the License". |
| 23 | AB:9, IN:38, DI:27,48,57 | 369 pruebas automatizadas | DESACTUALIZADA | Hoy 438: `ctest` 100 % pasadas de 438 (commits `12aa43d`, `a8d562d`, `5256fce`). El `src\Build` local está obsoleto y lista 369. Además 623 pruebas Python pasan y 14 son esperado-fallo declarado (no cuentan en el paper). |
| 24 | IN:24, DI:41, CO:9 | R 4.4.1, Julia 1.12.6, Python 3.13 | PARCIAL | Julia 1.12.6 en `neven-config.json`; el sysimage exige esa versión. Pero la configuración acepta R ≥ 3.5, Julia ≥ 1.6 y Python ≥ 3.10, y CO:38 pide "R 4.4.1+, Julia 1.12.6+, Python 3.13+". |
| 25 | IN:17 | No existe otra plataforma open source multilenguaje en Excel | NO VERIFICABLE | Afirmación de revisión bibliográfica, fuera del repositorio. |
| 26 | IN:26, VW:42 | Visor: Word vía Pandoc, Markdown, PDF, Pluto | CUMPLIDA | `ContentPipeline.cc:240, 310`; fix `c68c1fb` (comprueba el fichero antes de buscar Pandoc). |
| 27 | IN:30, AR:60, VW:66-71,116 | Funciones de usuario en `Documents\NEVEN\functions\`, sin privilegios, visibles en el asistente | DESACTUALIZADA | `neven-config.json`: `functionsDirectory = C:\NEVEN\functions` (inf PROD-24, abierto). Tras A-05 la escritura depende de la ACL del instalador (CHAT: un solo usuario por máquina). Asistente: solo 30 descripciones efectivas (inf PROD-08). |
| 28 | IN:32, VW:130 | `=NEVEN.q()` compila Quarto con hijo saneado | CUMPLIDA | `basic_functions.cc:390-430` (usa `InputSanitizer::ValidatePath`); inf SEC-20 "descartada" como vulnerabilidad; `quarto.exe` presente. |
| 29 | IN:38 | Linaje R4XCL, publicación como plataforma comunitaria | CUMPLIDA | Repositorio público `github.com/minorbonillagomez/NEVEN`. |
| 30 | AR:6 | Arquitectura de cuatro capas | CUMPLIDA | Ontología P1 a P4 (`docs\ontologia\neven-core`). |
| 31 | AR:21, AR:126 | Todo intercambio por Protobuf con `MessageValidator` y prefijo de 4 bytes | CUMPLIDA | `language_service.cc:270,280` `SafeUnframe`; `MessageValidator.h:37`. |
| 32 | AR:22 | Verificación estática y saneado de rutas antes de ejecutar | PARCIAL | Cierto en celdas. `POST /api/{r,python,julia}` llega al pipe sin sandbox (inf SEC-02). Desde SEC-01 exige token, pero el sandbox no corre ahí. |
| 33 | AR:30 | "Aproximadamente 200" procedimientos registrados con `xlfRegister` | NO VERIFICABLE | Depende de `globalenv()` en sesión real (inf §9). |
| 34 | AR:37-55 | Secuencia de arranque con `ZombieProcessKiller` | PARCIAL | `rj2xcl.cc:443-451`: `taskkill /F /IM ControlR.exe /T` (y Julia) mata por nombre de imagen, incluidos los motores de Studio (causa del 232 y del `Controlador no válido`, CHAT). Plan A-15 abierto; mitigado con `EngineSupervisor` en `c29b351`. |
| 35 | AR:64-65 | Rutas `RJ_FunctionCall` y `RJ_Exec_Generic` con `SandboxVerifier` | CUMPLIDA | `basic_functions.cc:55,139`. |
| 36 | AR:68 | Ribbon con 13 controles en 5 grupos (consolas, visor, Pluto, Quarto, configuración) | NO CUMPLIDA | `Ribbon\ribbon_ui.xml`: 4 grupos y 8 botones (NEVEN, Análisis, Servidor, Notebooks): Activar, Recargar, Estado de motores, Análisis de texto, Simulación, Iniciar/Detener servidor, Pluto. Sin Quarto ni consolas. |
| 37 | AR:73 | `ConfigService` rechaza `..` y metacaracteres y acota números | CUMPLIDA | `ConfigService.cc:82-87`; `ConfigPathValidation` y `ConfigTimeoutTest` en ctest. |
| 38 | AR:76 | `DiscoveryService` por registro, directorios y PATH con límites de versión | CUMPLIDA | `DiscoveryServiceTest`; suite de 8 combinaciones de motores (`engine_matrix_tests.cc`, 11 pruebas, `e9a8602`). |
| 39 | AR:79 | `CreateProcessA` por motor y pipe `RJ2XCL2-PIPE-{LANG}-{PID}` | CUMPLIDA | `language_service.cc:135`. |
| 40 | AR:79 | Monitor de salud en segundo plano cada 5 s con `GetExitCodeProcess` | NO CUMPLIDA | No hay hilo ni temporizador de 5 s. `GetExitCodeProcess` se usa bajo demanda (`language_service.cc:390,418,573`); el único temporizador es una telemetría de 5 minutos (`rj2xcl.cc:531,554`). |
| 41 | AR:79 | Errores como texto diagnóstico y no `#VALUE!` | PARCIAL | Mensajes estructurados existen (`ErrorMessageTest`); CHAT documenta `#VALOR!` real en `J.ACP` al abrir Excel (ControlJulia caído). |
| 42 | AR:82 | Cuatro riesgos de estabilidad de Python resueltos | CUMPLIDA | `python_interface.cc:112` (`PyErr_Clear` en reintento), `python_interface.h:31`, `control_python.cc:466-469` (`__try/__except`). |
| 43 | AR:129 | Pipe en modo byte, búfer de 65 536 bytes | DESACTUALIZADA | `pipe.cc:218-226`: `PIPE_TYPE_MESSAGE \| PIPE_READMODE_MESSAGE`; `Constants.h:48` `kPipeBufferSize = 8 KB`; `kMaxPipeCount = 4`. |
| 44 | AR:129, DI:98, CO:24 | 2 a 5 ms de latencia en i7-12700K | NO VERIFICABLE | Existen `libreria\EJEMPLOS\Benchmarks\benchmark_latencia.{R,py,jl}` pero no hay resultados guardados; sus instrucciones dicen "~1-5 ms" sin medida. |
| 45 | AR:129 | Segmentación automática de cargas de más de 100 000 celdas | NO VERIFICABLE | No hay umbral de 100 000 en el código; solo un comentario de lectura de mensajes largos en `pipe.cc:196`. |
| 46 | AR:132 | Sysimage de ~1 GB, 10 módulos, primera llamada < 1 s (antes 30-60 s) | PARCIAL | `C:\NEVEN\neven_julia.dll` = 1 070 MB; se usa si existe (`julia_interface.cc:472-477`). Hay 8 módulos `J4XCL-*` más `functions.jl`, no 10 (inf COD-33: ninguno es un `module`). Menos de 1 s sin medir; un comentario del código dice ~2 s (`basic_functions.cc:1276`). |
| 47 | AR:172 | Las funciones locales preregistradas se confían como scripts del administrador | PARCIAL | Cierto, pero la verificación de integridad es *fail-open* y hay 0 `.sha256` para 92 scripts en producción (inf SEC-08, A-04 abierto; verificado hoy: 0 en `functions` y 0 en `startup`). |
| 48 | AR:176 | `ViewerManager` en hilo STA, hasta ocho ventanas | CUMPLIDA | `ViewerManager.cc:77` (`max_viewers_(8)`); `neven-config.json` `maxViewers: 8`. |
| 49 | AR:178-186 | Cuatro frameworks y `PostMessageBridge` | CUMPLIDA | Residual: inf SEC-15 (mensajes del puente) y A-16 abiertos. |
| 50 | VW:18 | 11 formatos en `=NEVEN.v()` | NO VERIFICABLE | La tabla tiene 11 filas; el código no define una lista contable (inf §9). |
| 51 | VW:58 | Ajuste lado a lado con `SetWindowPos` | CUMPLIDA | `ViewerWindow.cc:86`. |
| 52 | VW:61 | Exportar HTML, PNG y PDF desde el visor | PARCIAL | Exportación PNG/SVG y CSV en DataLab existe; la prueba manual de PNG/SVG, CSV e informe HTML tras A-08 sigue pendiente (CHAT Delta). |
| 53 | VW:123 | `=NEVEN.pluto.data(rango, nombre)` vía TSV | CUMPLIDA | `basic_functions.h:57` registra `NEVEN.Pluto.Data`; `R4XCL-NEVEN-pluto-read.R`, `NEVEN-export-data.jl`. |
| 54 | VW:125 | 15 cuadernos Pluto preconfigurados | CUMPLIDA | `src\Install\Dist\examples\Notebooks` = 15; `C:\NEVEN\examples\Notebooks` presente. |
| 55 | VW:146 | La galería la mueve el paquete R `anyplot` (Plotly, ggplot2, D3) | DESACTUALIZADA | `anyplot` es un catálogo de 325 especificaciones con 2 596 implementaciones (js, julia, python, R) que sirve `chart_handlers.py`; no es un paquete R ni una gramática unificada. |
| 56 | VW:152 | Complemento de Office con `manifest.xml`, servicio local en 5555, despliegue centralizado | PARCIAL | Manifiesto y https en 127.0.0.1:5555 con secreto de sesión (CHAT SEC-01 y fe7d7f7/be74bd3). El panel se carga por sideload `HKCU\...\WEF\Developer`, no por catálogo; despliegue por M365 no probado. |
| 57 | VW:164-180 | Tabla de módulos (Files, DuckSQL, Slides, Variables…) | DESACTUALIZADA | Ver fila 14: los módulos reales difieren. |
| 58 | CS:11-16 | Todo procedimiento acepta `TipoOutput` (0 catálogo, N tabla, extracción universal) | PARCIAL | En R sí (`MR_Lineal`: `TipoOutput<=0` catálogo, 13 → `Extraer_outputs`, `RG-Lineal.R:158`). En Julia el parámetro es entero con otro significado y `Parametro` cambia de sentido por rama (inf COD-34, A-23). |
| 59 | CS:15 | `MR_Lineal` TipoOutput 1 coeficientes, 2 ajustados y residuos, 3 pronóstico, 4 efectos | PARCIAL | 1 devuelve texto de `stargazer`; 2 solo ajustados; 3 pronóstico; 4 márgenes (`RG-Lineal.R:66-110`). |
| 60 | CS:20-24 | `=R.MR_Lineal(Y, X, FILTRO, 0, 0, , 1, 1)` | PARCIAL | Firma real: `(Y, X, Categorica, Escala, Filtro, Predecir, Constante, TipoOutput)`; `FILTRO` va en 5.ª posición, no en la 3.ª. Los libros usan `=_xll.R.MR_Lineal(B1:B527,C1:E527,,,F1:F527,,,$H$2)`. El filtro exige fila de encabezado (`Interno-1.R:338-341`). |
| 61 | CS:27 | `=P.ai_call(data_range, "prompt")` | PARCIAL | `ai_call(prompt, context=None)` (`startup.py:182`): orden y semántica distintos. |
| 62 | CS:30,37,123, CO:36 | Libros en `Ejemplos/Excel/` (`WOOLDRIDGE`, `BONILLA`) | DESACTUALIZADA | Rutas reales: `src\libreria\EJEMPLOS\Excel\…` y `C:\NEVEN\examples\Excel`. El libro de crédito se llama `NEvEN-GermanCredit.xlsx`, no `R4XL-GermanCredit.xlsx`. |
| 63 | CS:35-39 | Réplica de los capítulos 3 a 12 con `CAP03` a `CAP12.xlsm` | NO CUMPLIDA | Solo CAP03 a CAP07b tienen datos y fórmulas `MR_Lineal`. **CAP08 a CAP19 son libros de una hoja 1×1 vacía** (p. ej. `CAP13.xlsm` 8 KB, 13-01-2025). Ningún libro contiene la comparación contra el libro de texto ni contra R directo. |
| 64 | CS:42-66 | OLS wage1 en `CAP06.xlsm`, Ejemplo 6.1, n = 526 | DESACTUALIZADA | `CAP06` hoja 6.1 usa HPRICE2 (precios de vivienda). La ecuación de `wage1` está en `CAP03` hoja 3.2 (`WAGE1`, 527 filas), es decir capítulo 3. Los números de la tabla no están respaldados por una prueba. |
| 65 | CS:69 | Probit de participación laboral en `CAP17`, con Hosmer-Lemeshow y tablas | NO CUMPLIDA | `CAP17.xlsm` está vacío. `MR_Binario.C` sí calcula Hosmer-Lemeshow (TipoOutput 4). |
| 66 | CS:72-88 | Panel `crime2` (46 ciudades × 7 periodos) en `CAP13`, Hausman | NO CUMPLIDA | `CAP13.xlsm` vacío. `MR_PanelData.C(Y,X,Variable_i,Variable_t,Filtro,TipoOutput)` tiene Hausman en TipoOutput 4 y extracción en 16 (`DatosPanel.R:116-194`), pero la fórmula del paper omite `Filtro` y colocaría `TipoOutput` en su lugar. Además `crime2` de Wooldridge es 46 ciudades × 2 años; un panel de 7 periodos corresponde a otro conjunto (a verificar por el autor, dato externo al repo). |
| 67 | CS:93 | Series de tiempo: ADF, ARIMA, GARCH, descomposición, Ljung-Box; paquete `forecast`; `CAP11` | PARCIAL | `ST_SeriesTemporales` ofrece ARMA/ARIMA/SARIMA/GARCH/E-GARCH y ADF por `tseries` (`SeriesTiempo.R:43,106,145`); usa `stats::arima`, no `forecast`. `CAP11.xlsm` vacío. |
| 68 | CS:96-113 | Tabla de precisión de cinco factorizaciones de Julia | NO CUMPLIDA | Ver fila 21. Sin script ni resultado guardado; Cholesky inexistente. |
| 69 | CS:116 | La distribución incluye `hl20_reentry.jl` enlazado con `=NEVEN.pluto.data(A1:C1,"hl20_params")` | PARCIAL | El fichero solo está en `src\docs\ejemplos-dev\hl20_reentry.jl`; no está entre los 15 cuadernos ni en `C:\NEVEN\examples`. |
| 70 | CS:121-130 | Flujo German Credit con `NEVEN.r(...)`, `DB_Unicos`, `DB_Recodificar`, `FX_AleatorioUniforme` | CUMPLIDA | `NEvEN-GermanCredit.xlsx`, hoja `calculos` B1:B4 contiene esas fórmulas. |
| 71 | CS:133 | Codificación automática de factores categóricos | NO VERIFICABLE | `R4XCL_INT_DATOS` recibe `Categorica`; no se vio detección automática. |
| 72 | CS:138-140 | `MR_Binario.C`: TipoOutput 1 log-odds, 3 efectos marginales, 5 ROC y AUC | NO CUMPLIDA | Real: 3 = predicción fuera de muestra, 4 = Hosmer-Lemeshow, 5 = efectos marginales (`RG-Binaria.R:63-137`). **No existe ROC ni AUC** en ninguna función de `C:\NEVEN\functions`. |
| 73 | CS:140 | `R.Dashboard` con seis pestañas; `NEVEN.q("credit_risk_report.qmd")` genera informe Basilea | PARCIAL | `R4XCL-AD-Dashboard.R` genera HTML multi-pestaña (pivot, explorador, D3). `credit_risk_report.qmd` no se distribuye (solo 5 `.qmd` de ejemplo). |
| 74 | CS:149-159 | Tabla de flujo tradicional frente a NEVEN (0 traspasos manuales, etc.) | NO VERIFICABLE | Comparación cualitativa sin medida. |
| 75 | DI:19-29 | Comparación con BERT, PyXLL, xlwings, RExcel, Python in Excel | NO VERIFICABLE | Terceros. La columna NEVEN: tests 369 (fila 23), "Offline" ver fila 87. |
| 76 | DI:48 | Pruebas en CI headless (GitHub Actions) con `MockExcelBridge` | CUMPLIDA | Run 46212007501 sobre `c29b351`: `success` (API de GitHub). Alcance: solo `ctest` del núcleo (`-DSKIP_LANGUAGE_TARGETS=ON`); las 623 pruebas Python y los puentes ControlR/Julia/Python no corren en CI. |
| 77 | DI:57-64 | Desglose de tests: 133 / 34 / 32 / 16 / 14 / 41 / 99 = 369 | DESACTUALIZADA | Sandbox 133, visor 34, fiabilidad 32 y sanitizador 16 siguen; higiene ya son 20 en el código (`repo_hygiene_tests.cc`) y hay suites nuevas (`engine_matrix` 11, `studio_endpoint` 8…). El total es 438. El desglose se debe regenerar con `ctest -N` sobre un build limpio. |
| 78 | DI:66-68 | C++17, CMake ≥ 3.15, GitHub Actions | CUMPLIDA | `CMakeLists.txt`, `.github\workflows\build-and-test.yml`. |
| 79 | DI:72-73 | Saneado por lista blanca en todas las `CreateProcess`; validación de prefijo en todos los mensajes | PARCIAL | `InputSanitizer` (16 pruebas) y `SafeUnframe` cubren los caminos principales; `taskkill` de `rj2xcl.cc:450` es literal; inf A-18 (controles que aparentan existir) abierto. |
| 80 | DI:75 | 26 capítulos de manual en inglés y español | PARCIAL | `src\docs\Docusaurus` tiene 26 `.md` (23 capítulos numerados 00 a 22 más tres), **solo en español**. `Releases\README.md` habla de 15 y `metricas-proyecto.md` de 16. |
| 81 | DI:76 | 29 familias documentadas por sidecar JSON | PARCIAL | 28 sidecars de función + `aliases.json` = 29 ficheros `.json` (producción y `src\Install\functions` tiene 28). |
| 82 | DI:84 | Auditoría previa: 36 vulnerabilidades (8/7/5/14/2), todas corregidas | NO VERIFICABLE | Suma 36. No reproducible desde el repositorio. La auditoría de noviembre (116 hallazgos) encontró críticas nuevas (SEC-01, SEC-03; cerradas) y altas aún abiertas (SEC-02, SEC-08). |
| 83 | DI:86,88,89 | Saneador de comandos, validador de tramas y `SafePipeHandle` | CUMPLIDA | `InputSanitizerTests` 16; `MessageValidator`; `SafePipeHandle.cc`. |
| 84 | DI:87 | Sandbox uniforme en celdas, REPL y AutoLoader | NO CUMPLIDA | inf SEC-02: el AutoLoader, único camino que valida contenido, no tiene invocadores; la vía HTTP no valida. |
| 85 | DI:90 | Todos los binarios con `/GS /guard:cf /DYNAMICBASE /NXCOMPAT /CETCOMPAT` | PARCIAL | `NEVEN64.xll` en producción y en el repo tiene `DllCharacteristics = 0x0160` (sin Control Flow Guard, bit 0x4000); `ControlR/Julia/Python.exe` 0xC160 y `NEVENRibbon.dll` 0x4160 sí. `/CETCOMPAT` no verificable. inf SEC-11 / A-06 abierto. |
| 86 | DI:91 | Retirar Electron elimina 50 CVE | NO VERIFICABLE | Cifra externa. |
| 87 | DI:29, DI:93 | "Ejecución local sin conexión" y 17 pruebas rapidcheck | PARCIAL | Siete dependencias de CDN sin copia local: sin red el TaskPane pierde gráficos, mapas y fórmulas (inf COD-45, B-12 abierto). Pruebas rapidcheck: 21 en el código; el paper dice 17 en el texto y 41 en la tabla (inconsistente). |
| 88 | DI:101 | Sysimage ≈ 415 MB; se puede omitir | DESACTUALIZADA | 1 070 MB (1,04 GB; inf B-10). Omitirlo es posible: motores opcionales (CHAT). |
| 89 | DI:104 | Sandbox estático no sustituye a contención del SO | CUMPLIDA | Declaración honesta, coincide con inf (sandbox "no-frontera"). |
| 90 | DI:109 | Seis limitaciones operativas | PARCIAL | Ciertas, pero faltan las verificadas: servidor local en 5555/5557, supuesto de un usuario por máquina (`SECURITY.md`), integridad de scripts abierta, CDN, instalador sin prueba limpia. "Degrada con elegancia con un subconjunto de lenguajes" sí es cierto (8 combinaciones, `e9a8602`, `1c00254`). |
| 91 | DI:48 | Métricas de "NEVEN v2.0" | DESACTUALIZADA | El producto se publica como v3.2 (`Releases\README.md`, `inicio-rapido.md`). |
| 92 | CO:34 | Documentación en `docs/` del repositorio | DESACTUALIZADA | Está en `src\docs\Docusaurus`. |
| 93 | CO:35 | Instalador `Install-NEVEN.exe` con detección automática de runtimes | PARCIAL | `src\Install\Install-NEVEN.exe` (29-09) y `NEVEN-Setup.exe` (22-10) son anteriores a la detección de motores (`77f359c`) y a las ACL de noviembre. La release v3.2 es de agosto. Prueba en máquina limpia pendiente (B-11). |
| 94 | CO:38 | Requisitos: Excel 2013 o posterior | DESACTUALIZADA | `Releases\README.md` exige Excel 2016+; `inicio-rapido.md` 2016, 2019 o 365. |

Fuera del recuento: CO:17-27 (cuatro direcciones de trabajo futuro) se declaran como futuras. Son coherentes con el plan (A-10, A-19). No prometen funcionalidad actual.

## 3. Cruce con la auditoría (116 hallazgos, 55 ítems)

**Cerrados, con commit:**

| Ítem | Qué afecta en el paper | Evidencia |
|---|---|---|
| Fase 0: B-01, C-10, B-02, B-21 | "CI en GitHub Actions" (DI:48) | `46bed31`; run 162 de `build-and-test.yml` en `c29b351` = success. `f2f9916` congela NEVEN-SIM. `f045280` runner único Python. `e41a1fb` recuento de 27 specs. |
| A-01 en lo crítico: SEC-01, SEC-03 | Superficie local protegida, `save_script` acotado | `e6dd1e1`..`5fac7fd`, desplegado y verificado (CHAT). SEC-04 citado en `a40c449`. |
| A-02 con PROD-01 y SEC-16 | Audiolibros en 127.0.0.1:5557 con autenticación | `faf5be0`..`12aa43d`. |
| A-03 | Descarga de audiolibros | `5a53520`..`f23ef76`; el usuario verificó. |
| A-05 | ACL de `$INSTDIR` | `159e22f`..`2824ab3`; se declara un solo usuario por máquina (`db8dde1`). |
| A-08 (SEC-07) | HTML de motores en `srcdoc` aislado | `5e4e4c8`..`5256fce`, desplegado; usuario verificó gráfico rápido, tablas y chat. Falta probar aislamiento en WebView2 real y PNG/SVG, CSV e informe HTML de DataLab. |
| B-08 | Una sola copia de `neven_http_server.py` | `9d44a80` (más reconexión de DataLab: `587a5f8`, `43935b7`, `a5f9110`; relanzamiento de motores: `c29b351`, empujado y verificado con Excel real). |
| LAY-06 | Contraseña literal del PFX | `c5dc700`. |
| Motores opcionales (no es ítem de la auditoría) | "Degrada con elegancia" (DI:109) | `e64cce0`..`dac6156`; `engine_matrix_tests.cc`. |
| https coherente | Panel y clientes C++ por https | `fe7d7f7`, `be74bd3`. |

**Abiertos que afectan afirmaciones del paper (sin commit con su identificador):**

| Ítem | Hallazgo | Filas del paper |
|---|---|---|
| A-04 | Integridad *fail-open*; 0 `.sha256` en producción (verificado hoy) | 47 |
| A-06 | `NEVEN64.xll` sin CFG (`0x0160`, verificado hoy) | 85 |
| A-10 | Sandbox sin conciencia de lenguaje, excepciones de contexto, HTTP→pipe sin control (SEC-02, SEC-23) | 11, 32, 84 |
| A-15 | Zombie cleanup por nombre de imagen | 34 |
| A-19 | Pipes sin primera instancia ni DACL propia | 8, 39 |
| A-07, A-14, A-16, A-18 | Excepciones en exports del XLL, `TerminateThread`, puente del visor, controles aparentes | 49, 79 |
| A-11 | Contrato de configuración y puertos | 56 |
| A-12, B-11 | WebView2 en preflight y prueba en máquina limpia | 93 |
| A-13, A-23 | Librería R y Julia: precondiciones, semántica de parámetros | 58 |
| A-20, B-10 | Documentación y cifras con una sola fuente | 4, 23, 46, 80, 88 |
| B-12 | Offline real (CDN) | 87 |
| B-15 | El paper como entregable (cifras, base de conteo, DOI de Panko2016) | casi toda la §2.1 |
| C-04 | Suite Wooldridge como regresión numérica | 20, 63-66 |
| B-05, B-06, B-07, B-09 | Cobertura de 10 subsistemas, avisos del compilador, build reproducible, observabilidad | 77 (conteos) |

**Trabajo en curso y menores conocidos:**
- Caída de ControlJulia 1-5 s tras Init (`diagnosis.md`): `SetPointers` del Ribbon envía `install-application-pointer`, `ResolveFunction` desreferencia un módulo NULL. Arreglo solo en ControlJulia, en revisión. Afecta la fila 9. Sin él, `J.*` puede mostrar `#VALOR!` hasta la primera reconexión.
- El TaskPane no detecta el reinicio de Studio (hay que reabrir el panel).
- Python y Julia reutilizados de un Studio anterior no se supervisan (`EngineSupervisor` solo relanza el motor propio).
- `studio.pid` no se actualiza al relanzar (hoy contiene `{"launcher": 110608, "r": 115672}` y el ControlR vivo es el 140892).
- Pruebas manuales de A-08 pendientes: PNG/SVG, CSV, informe HTML de DataLab.
- El postcheck consulta `/health` por http (falso FAIL).

## 4. Brechas ordenadas para poder publicar

Resolución: **T** = cambiar el texto, **C** = cambiar código o añadir pruebas, **T+C** = ambos.

### Bloqueantes

| # | Brecha | Filas | Resolución |
|---|---|---|---|
| B1 | Validación Wooldridge sin respaldo: CAP08..CAP19 vacíos, caso OLS atribuido al capítulo 6 con datos del 3, fórmulas con firma errónea, sin comparación registrada. Es la tercera contribución central ("benchmark validation"). | 20, 60, 62-67 | **C+T**: crear la suite de regresión (plan C-04) con valores publicados de CAP03 a CAP07 y reducir el texto a lo que se reproduce; o rellenar los libros. Corregir rutas, capítulo, firmas y dimensiones de `crime2`. |
| B2 | Tabla de factorizaciones de Julia: sin prueba, Cholesky inexistente, sintaxis de fórmula inválida. | 21, 68 | **C+T**: script de 5 factorizaciones sobre `JM_Algebra` (LU, QR, SVD, autovalores, más Cholesky solo si se implementa) y medir; reescribir la tabla con `TipoOutput` enteros. |
| B3 | Caso de crédito con salidas inexistentes (ROC/AUC, TipoOutput 3/5 cambiados) e informe `.qmd` no distribuido. | 72, 73 | **T** (lo barato: describir TipoOutput 3, 4, 5 reales) o **C** (añadir ROC/AUC y publicar el `.qmd`). |
| B4 | Cifras duras desactualizadas: 369 tests (hoy 438 más 623 Python), desglose por categoría, 415 MB (1 070 MB), 70 procedimientos Julia (≈ 26 funciones distintas, 47 a 60 definiciones), ≈ 200 funciones matemáticas, versión v2.0. | 5, 6, 23, 46, 77, 88, 91 | **T**. Regenerar con un script único (plan B-10) y declarar la base de conteo (B-15). |
| B5 | Descripción de interfaz errónea: Ribbon (13 controles/5 grupos frente a 8 botones/4 grupos), nueve módulos de Studio con otros nombres, `anyplot` descrito como paquete R. | 14, 36, 55, 57 | **T**. |
| B6 | Afirmaciones de seguridad falsas o exageradas: "todos los binarios con `/guard:cf`", sandbox "uniforme" en celdas/REPL/AutoLoader, monitor de salud cada 5 s, pipe en modo byte de 64 KB. | 40, 43, 84, 85 | **T** (corregir) y, para `/guard:cf`, **C** (A-06, 2 a 4 horas más redespliegue con Excel cerrado). |

### Importantes

| # | Brecha | Filas | Resolución |
|---|---|---|---|
| I1 | Latencia 2-5 ms, 100 000 celdas, arranque de Julia < 1 s: sin medida guardada. Ejecutar los benchmarks existentes y anotar equipo y versión. | 44, 45, 46 | **C** (medir) + **T**. |
| I2 | Ruta de funciones de usuario `Documents\NEVEN\functions` frente a `C:\NEVEN\functions`, y ausencia de verificación de integridad. | 27, 47 | **T** (o código: PROD-24, A-04). |
| I3 | Limitaciones por declarar: servidor local, un usuario por máquina, sandbox fuera de la vía HTTP, integridad abierta, CDN, instalador sin prueba limpia, CI solo del núcleo. | 32, 47, 76, 87, 90 | **T**. |
| I4 | Documentación y artefactos de entrega: manual solo en español, instaladores anteriores a noviembre, requisitos de Excel y versiones mínimas. | 24, 80, 93, 94 | **T** y reconstruir instalador (B-11). |
| I5 | `arxiv-submission\` y el zip están desfasados (342 tests, otros correos). Riesgo de subir la copia equivocada. | §2 | **T** (regenerar desde `sections\`). |
| I6 | Caída de ControlJulia y relanzamiento de motores: cerrar el arreglo en curso y verificar con Excel real antes de afirmar recuperación automática. | 8, 9 | **C** (en curso). |
| I7 | Comprobación del DOI de `Panko2016` y de la cita principal de motivación. | 1 | **T** (autor). |

### Menores

- Pruebas manuales de A-08 (PNG/SVG, CSV, informe HTML) y aislamiento en WebView2 real.
- Frase "Python 3.13+" frente a mínimo 3.10 de la configuración.
- Bilingüismo real de la interfaz (480 claves menos en `es.js`) y de los manuales.
- `P.ai_call(prompt, context)`, `J.Optimize` y nombre del libro `NEvEN-GermanCredit.xlsx`.
- `hl20_reentry.jl` copiarlo a los ejemplos distribuidos.
- `studio.pid`, panel que no detecta reinicio, Python/Julia sin supervisar.

## 5. Cifras a actualizar (valor actual medido)

| Cifra del paper | Valor actual | Fuente de la medida |
|---|---|---|
| 369 tests (AB:9, IN:38, DI:27,48,57, CO:11) | **438** C++ (`ctest` 100 % de 438); además **623 Python** pasados, 14 esperado-fallo, 4 `start_studio_4_4` que fallan solo si hay servidor de producción en marcha | commits `12aa43d`, `a8d562d`, `5256fce`; `src\Build` local obsoleto lista 369 |
| 133 pruebas de sandbox | 133 (`SandboxTest`); red completa 158 | `ctest -N`; inf A-10 |
| Desglose 34 / 32 / 16 / 14 / 41 / 99 | 34 / 32 / 16 / **20** / 21 propiedades rapidcheck en código / resto por regenerar; suites nuevas `engine_matrix` 11, `studio_endpoint` 8 | `src\tests\*.cc` (macros `TEST*` = 396, que `ctest` expande a 438) |
| 17 y 41 pruebas rapidcheck | 21 `RC_GTEST_PROP`/`rc::check` en código | `src\tests` |
| 70 procedimientos Julia | 47 definiciones en producción (11 ficheros), 60 en repo (inf), ≈ 26 funciones distintas | `C:\NEVEN\functions\*.jl`; inf COD-48 |
| 200+ funciones matemáticas | no medible; `JM_Algebra` 12 salidas, `JM_Calculo` 7 | `functions.jl:50-90` |
| "Más de 70" procedimientos R | **93** (bruta, 63 `.R`), 67 sin `.Studio`, 42 de usuario; producción 92 | inf §2.2; recuento propio |
| ≈ 200 procedimientos registrados | sin medir (exige sesión real) | inf §9 |
| Sysimage ≈ 1 GB (AR) y ≈ 415 MB (DI) | **1 070 MB** (1,04 GB) | `C:\NEVEN\neven_julia.dll` |
| 10 módulos Julia | 8 `J4XCL-*` + `functions.jl` (+ `Ejemplo_J.jl`) | `C:\NEVEN\functions` |
| Ribbon 13 controles, 5 grupos | **8 botones, 4 grupos** | `ribbon_ui.xml` |
| Studio nueve módulos (nombres) | nueve pestañas con otros nombres (§2.1 fila 14) | `taskpane.html:364-377` |
| 325 plantillas | 325 (correcto) | `external\anyplot\plots` |
| 15 cuadernos Pluto | 15 (correcto) | `Install\Dist\examples\Notebooks` |
| 26 capítulos | 26 `.md` (23 capítulos + 3), solo español | `src\docs\Docusaurus` |
| 29 familias con sidecar | 28 sidecars + `aliases.json` | `C:\NEVEN\functions` |
| 25-30 patrones por lenguaje | R 28, Julia 24, Python 29 | `SandboxVerifier.cc` |
| Búfer de pipe 65 536 bytes, modo byte | **8 KB**, modo mensaje, 4 instancias máx. | `Constants.h:48`, `pipe.cc:218-226` |
| Monitor cada 5 s | no existe; telemetría cada 5 min | `rj2xcl.cc:531` |
| Excel 2013 o posterior | 2016 o posterior (release v3.2) | `Releases\README.md` |
| "NEVEN v2.0" | v3.2 | `Releases\README.md` |
| 342 tests (versión arXiv) | `arxiv-submission\` desfasado | §2 |

## 6. Problemas de forma del manuscrito (sin corregir)

Revisión contra `.kiro\steering\ai-artifact-prevention`:

| Control | Resultado |
|---|---|
| Campos `note` en `references.bib` | 0 de 41 entradas. Cumple. |
| `\paragraph{...}` con punto interior | 0. Cumple. |
| Em-dashes de prosa (`---` o U+2014) | 0 en `sections\*.tex`; los 16 `---` de `main.tex` son comentarios `%% ---`. El PDF tiene 3 U+2014 (por revisar si vienen de la bibliografía). Cumple el máximo de 15. |
| Antítesis arquetípica ("estudiante … ingeniero") | 0 con personajes. CS:20 usa "a researcher or student", no es el patrón. |
| Tricolon "no X, no Y, no Z" | 0 con esa forma literal. |
| Conteos de frase frente a listas | Coinciden: ocho contribuciones (IN:21 y 8 ítems), cuatro direcciones, cinco mecanismos, cuatro riesgos de Python, cuatro etapas, siete subcategorías de tests que suman 369 (133+34+32+16+14+41+99), tabla de 11 formatos, nueve módulos, seis limitaciones, 36 = 8+7+5+14+2. |
| Contradicciones internas | Sysimage "≈ 1 GB" (AR:132) frente a "≈ 415 MB" (DI:101). Pruebas rapidcheck: 17 (DI:93) frente a 41 (tabla DI:63). "Ejecución local sin conexión" (DI:29) frente a la dependencia de CDN. |
| Referencias cruzadas rotas | **El PDF contiene 5 apariciones de "Table ??"**: `tab:viewer_formats` (AR/VW:18), `tab:studio_tabs` (VW:143), `tab:ols_results` y `tab:panel_results` (CS:46, CS:72) y `tab:comparison` (DI:8). Causa: en esas tablas `\label` va antes de `\caption` (VW:24/54, VW:159/183, CS:50/65, CS:76/88, DI:13/34). Las que tienen `\caption` y luego `\label` (`tab:sandbox`, `tab:julia_validation`, `tab:quality`, `tab:enterprise_comparison`) salen bien. |
| Errata | `cinque` (CS:96, en el PDF) en lugar de "five". Extensiones `.Jl` y `.Py` (AR:60, VW:71) frente a `.jl` y `.py`. |
| Plantilla | `00_main_preamble_guide.tex` y `.log` residuales en `sections\`; `sections_old\` y `arxiv-submission\` duplican el árbol (inf COD-50). |
| Referencias | 8 entradas del `.bib` sin citar (inf COD-49); DOI de `Panko2016` dudoso (COD-46). |
| Estilo (inf §10, skill `unslop`) | Puntuación de eslop: abstract 6,0 y discussion 1,6 (resto 0,0), según la auditoría. |

## 7. Conclusiones y recomendaciones

1. **Respuesta a "¿estamos cerca?"**: sí en producto, no todavía en manuscrito. Los últimos arreglos (relanzamiento de motores, reconexión de DataLab, A-08, B-08, SEC-01/03, PROD-01, motores opcionales) acercan el sistema a lo que el paper describe. Sin ellos, la afirmación de tolerancia a fallos y de multilenguaje con Studio no se sostenía en uso real.
2. **Orden recomendado:** (a) terminar y verificar ControlJulia; (b) generar las cifras con un script único y rehacer las tablas (B4, B5, B6 en texto); (c) construir la suite numérica de Wooldridge y Julia, o recortar esas dos secciones a lo que se reproduce (B1, B2); (d) decidir ROC/AUC y el `.qmd` de crédito (B3); (e) A-06 y limitaciones declaradas; (f) medir latencia, arranque de Julia y 100 000 celdas (I1); (g) regenerar `arxiv-submission\` desde `sections\` (I5).
3. **Regla de publicación sugerida:** cada cifra del paper debe poder producirse con un comando. Hoy lo cumplen 325 plantillas, 15 cuadernos, 133 pruebas de sandbox y el estado del CI; no lo cumplen los tests totales, las funciones, la latencia ni la validación numérica.
4. **No hice cambios.** Este informe es el único fichero escrito, junto con scripts y salidas temporales en la misma carpeta (`probe*.ps1`, `*.out`, `pdf.txt`, `n_*.txt`, `ctest_N.txt`).

## 6. Actualización del 28-11-2026 (decisiones del autor y cambios posteriores al informe)

Esta sección no vuelve a medir nada. Registra decisiones y cambios que alteran el estado de algunas brechas. Una nueva evaluación completa queda pendiente para cuando se desplieguen el arreglo de ControlJulia y las funciones ROC/AUC y Cholesky.

| Brecha | Estado anterior | Estado actual | Motivo |
|---|---|---|---|
| B1 Validación Wooldridge | Bloqueante (C+T) | **T** (solo texto) | El autor revisó a mano, caso por caso, todos los resultados frente al libro y los da por válidos. El material reproducible es `src/libreria/EJEMPLOS/Excel/BONILLA/R4XL-Wooldridge.xlsx`, rastreado en git: quien no tenga el libro puede abrirlo y repetir la validación. Los libros `CAP*.xlsm` no se distribuyen por derechos de autor. Queda corregir en el texto la atribución al capítulo 6 con datos del 3, las firmas de las fórmulas, las dimensiones de `crime2` y citar `R4XL-Wooldridge.xlsx`. |
| B2 Tabla de factorizaciones de Julia | Bloqueante (C+T) | **En curso (C)** | Se agrega Cholesky en R (`MM_Cholesky`), Julia (`JM_Cholesky`) y Python (`PM_Cholesky`), con tests contra valores de referencia (workflow `wf_599ee9028b9ecc3b`). Hallazgo: R ya calculaba Cholesky dentro de `MM_Algebra.C` TipoOutput=1 (triangular superior, sin sidecar). Falta reescribir la tabla del paper con la sintaxis real. |
| B3 Caso de crédito ROC/AUC | Bloqueante (T o C) | **En curso (C)** | Se crea `MR_ROC` en R (aliases `ROC`, `AUC`, `CurvaROC`; curva, AUC, resumen con Gini, umbral de Youden), en lugar de modificar `MR_Binario.C`. Falta revisar el texto del caso (TipoOutput reales y el `.qmd`). |
| I6 Caída de ControlJulia | Importante (C) | **En curso (C)** | Causa reproducida: el segundo SetPointers del Ribbon envía install-application-pointer y `ResolveFunction` desreferencia un módulo NULL (`RJ2XCL` no existe en `startup.jl`); exit 1 sin WER. Arreglo en ControlJulia (workflow `wf_cd3421acbedbe427`). |
| Fila 9 Reconexión automática | PARCIAL | Mejorada, por re-verificar | Desplegado y verificado con Excel real: Studio relanza su motor propio tras el Zombie cleanup y DataLab muestra "Reiniciando motor R"; al reintentar funciona (`c29b351`). |
| Referencias "Table ??" (5) | Forma | Sin cambios | Se corrigen al final, junto con el texto del paper (decisión del autor). |

Otros cambios relevantes:

- **Derechos de autor en el repositorio público:** `b3f2bca` y `b5db558` (en `origin/master`) sacan del índice 97 archivos (11 PDFs de libros, la carpeta `WOOLDRIDGE/`, 66 metadatos de libros) sin borrarlos del disco, y vuelven a ignorar `ontologia-fuentes/LIBROS*/` y `ontologia-fuentes/ALGEBRA/`. Siguen en el historial de git. `src/Install/data/rag_index.duckdb` se mantiene rastreado por decisión del autor (lo usa el Agente IA), aunque contiene unos 3 690 fragmentos de texto literal de 9 libros: si el paper describe el corpus del RAG, conviene declararlo.
- **Cifras:** siguen siendo las de §5 hasta la nueva medición; la cifra de tests aumentará con los tests de `MR_ROC` y Cholesky.