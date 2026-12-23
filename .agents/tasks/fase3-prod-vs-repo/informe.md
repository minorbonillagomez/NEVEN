# Fase 3: producción frente a repositorio ("producción = repositorio")

- Fecha de la medición: 2026-12-22, 22:50 (hora local, -06:00).
- Repositorio: `F:\ANTIGRAVITY\2026\NEVEN`, rama `master`, medido sobre `e5764dc` (`chore: registro de verificacion del despliegue congelar-creador-skill-dist`). El encargo partía de `9fcd78c`; durante el trabajo el otro flujo (wf_387fe53bd4ef6f91) avanzó `master` dos commits (`f359197`, `e5764dc`), que aún no están en `origin/master` (sigue en `9fcd78c`). `f359197` cambia `Build-Setup.ps1`, `Sync-Dist.ps1`, `NEVEN-Setup.nsi` e `Install-NEVEN.ps1` para distribuir el SKILL `neven-crear-funcion` a `<home>\skills\`, y añade la clave `creadorFunciones` a la plantilla de configuración; el script usa las reglas de `e5764dc`. Ningún fichero de `src\` ni `docs\` tiene cambios sin commit, así que lo medido es exactamente el árbol de `e5764dc`.
- Producción: `C:\NEVEN`. Solo lectura. No se modificó nada en `C:\NEVEN`, no se tocó Excel, Studio ni procesos `Control*`, no se ejecutó R.
- Commit de este informe: el commit de `docs` que añade la carpeta `.agents\tasks\fase3-prod-vs-repo\` sobre `e5764dc` (ver `git log -1 -- .agents/tasks/fase3-prod-vs-repo`). No se hizo push.
- Aviso de estabilidad: la clase (d) depende de lo que el otro flujo despliegue a `C:\NEVEN`. El script se puede volver a ejecutar en cualquier momento.

## 1. Método

1. **Reglas de instalador (repo a producción).** El script traduce a una tabla de reglas lo que hacen `Build-Setup.ps1`, `Sync-Dist.ps1`, `NEVEN-Setup.nsi` e `Install-NEVEN.ps1` (resumido en `..\conteo-cloc\informe.md`, sección 1). Cada regla tiene una fuerza:
   - **fuerte**: la copia explícita `Build-Setup` (TaskPane html/js/css, `*.py` y `*.txt` de TaskPane a `startup`, `neven_http_server.py`, `docs\RAG_GUIDE.md`, `neven-docs.html`, `Docusaurus\*.md`, `docs\ontologia`, `Install\functions`, `libreria\R|JULIA|Python|DOCUMENTACION\R`), los `File` del NSI en la raíz, y `Install-NEVEN.ps1` (`libreria\R|JULIA|PYTHON` a `functions`, `prompts\*.txt`).
   - **débil**: solo la cubre `Sync-Dist.ps1`, que copia carpetas completas de `C:\NEVEN` a `Dist\` (startup, ontology, examples, resto de taskpane y docs, presentaciones). Para estas rutas el origen real del paquete es producción, no el repo.
   - **noinst**: existe fuente en el repo pero ningún instalador la copia (`AgentService`, `Audiobook`, `scripts`, `tools` y los `skills` que no son `neven-crear-funcion`). Desde `f359197` el SKILL `neven-crear-funcion` tiene regla fuerte (sin `tests`, `__pycache__`, `test_*`, `conftest.py`).
2. **Recorrido de producción** con poda de carpetas excluidas. Se excluyen (se cuentan en `salidas\excluidos.csv`, 56.493 ficheros): `tools\marker-venv` (44.618), `external` (clon de anyplot, 10.376), `webview2-data`, cachés de pruebas y de Python, `logs`, `crashes`, `certs`, `temp`, `workspace`, `uploads`, `output`, `projects`, `user-charts`, `models`, `backup`, `bridge`, `.git` anidado de presentaciones, `*.log|*.pid|*.pyc|*.tmp`, copias de seguridad (`.bak*`, `*.backup*`, `_backup`, `_OLD`, carpetas `backups`), bases `.duckdb|.wal`, `data\sim_results_*`, `neven_julia.version`, `packages-status-cache.json` y las funciones de usuario `usr_*`, `UC_*`, `probar_*` que no tienen regla de instalador (4 ficheros; las `UC_*` que sí tienen fuente en `Install\functions` se comparan).
3. **Comparación de contenido.** Por cada fichero: SHA-256 del contenido tal cual y del contenido con CRLF convertido a LF (solo si el fichero es texto, es decir, sin bytes NUL en los primeros 8.000). Mismo hash bruto: (a). Mismo hash solo tras normalizar: (b). El repo tiene `core.autocrlf=true`, así que el árbol de trabajo suele estar en CRLF.
4. **Clasificación de las diferencias** (reglas en el script, función por función):
   - Con regla instalable y contenido distinto: se calcula el SHA-1 de blob de git del contenido de producción (bruto y LF) y se busca en el historial de todas las ramas (`git log --all --raw -- src docs`, 307 commits con cambios). Si coincide con una versión anterior alcanzable desde `master`: **(d)**. Si solo coincide con una versión de una rama no integrada: **(e)** con la rama. Si no coincide pero algún `manifest.json` de despliegue (`.agents\tasks\*\deploy\`) registra ese SHA-256: **(e)** con el nombre de la tarea. Si no hay rastro: **(e)** con riesgo alto y la comparación de fechas (último commit del repo frente a fecha del fichero en producción).
   - `neven-config.json`: **(c)**, con comparación de claves frente a `src\Install\neven-config.template.json` (`salidas\config-esquema.txt`, sin valores).
   - `NEVEN Studio.vbs` y `NEVEN_studio.ico`: el NSI los instala desde `Dist\`, que no está versionado: **(e)** de riesgo medio.
   - Sin regla de instalador: **(g)**, con subtipo en `Detalle` (fuente en el repo pero sin regla, contenido idéntico en otra ruta del repo, solo en historial, artefacto del indexador de libros, sin equivalente).
   - Ficheros del repo con regla instalable cuyo destino no existe en producción: **(f)**. Se cuenta una vez por fichero del repo (si alguno de sus destinos existe, no se cuenta). Se ignoran los `~$*.xlsx` (bloqueos de Office).
5. **Binarios.** No se reconstruyen. Se informa hash, tamaño, fecha, versión de fichero, el último commit que toca su fuente C++ (`src\Core|Common|PB|CMakeLists`, más su carpeta propia) y los ficheros con el mismo SHA-256 que existan en `F:\ANTIGRAVITY\2026\NEVEN` y en `NEVEN_wt*` (los builds que dejaron las tareas de despliegue).

### Comandos exactos

```powershell
# generar todas las salidas (Windows PowerShell 5.1, unos 2 minutos)
cd F:\ANTIGRAVITY\2026\NEVEN
powershell -NoProfile -ExecutionPolicy Bypass -File .agents\tasks\fase3-prod-vs-repo\Comparar-Produccion.ps1
# parametros opcionales: -RepoRoot -ProdRoot C:\NEVEN -OutDir <carpeta> -RDir 'C:\Program Files\R\R-4.6.1'
```

Git que usa el script: `git ls-files`, `git status --porcelain -- src docs`, `git rev-list master`, `git log --all --no-renames --raw --no-abbrev --format='C%x09%H%x09%cI' -- src docs`, `git log -1 --format=%h|%cI -- <rutas fuente de cada binario>`, `git branch -a --contains <commit>`, `git diff --no-index --ignore-space-at-eol` (solo para `startup.r`, sobre copias temporales).
Consultas ad hoc para el informe: `git log --oneline -4`, `git merge-base --is-ancestor 480da01 master`, `git grep -l <nombre> -- src`, `Select-String` sobre `neven.log` y `library\base\DESCRIPTION` de R.

### Salidas crudas (`salidas\`)

| Fichero | Contenido |
|---|---|
| `comparacion.csv` | 958 filas: 901 ficheros de producción clasificados más 57 filas de clase f. Hashes, fuente, regla, fuerza, fechas, historial, manifest, riesgo |
| `binarios.csv` | Los 6 binarios |
| `excluidos.csv` | Lo excluido y por qué |
| `resumen.txt` | Conteos por clase, por carpeta y por riesgo, con ejemplos |
| `config-esquema.txt` | Claves de `neven-config.json` y `neven-sim-config.json` |
| `startup-r.txt`, `startup-r.diff` | Comparación de `startup.r` |
| `versiones.csv`, `metadatos-version.txt` | Menciones de v3.2 / 2.0 y metadatos de versión |
| `r-version.txt`, `r-menciones-441.csv` | R medido y menciones de 4.4.1 |
| `skills-neven-crear-funcion.csv` | `skills\neven-crear-funcion` frente a `src\skills` |

## 2. Resultado por clase

Producción: 911 ficheros fuera de lo excluido; 6 son binarios (aparte), 4 son funciones de usuario excluidas y 901 se clasifican. Más 57 ficheros del repo ausentes en producción.

| Clase | Significado | Ficheros | Riesgo |
|---|---|--:|---|
| a | idéntico | 654 | ninguno |
| b | solo fin de línea | 23 | ninguno |
| c | esperado (configuración por máquina) | 1 | bajo |
| d | retraso de despliegue (prod = versión anterior de `master`) | 23 | medio |
| e | solo en producción o sin rastro en el repo | 22 | 18 alto, 4 medio |
| f | en el repo, con regla, ausente en producción | 57 (52 regla fuerte, 5 débil) | 52 medio, 5 bajo |
| g | en producción sin regla de instalador | 178 | 29 alto, 96 medio, 53 bajo |

Fuente: `salidas\resumen.txt`.

### Por carpeta (primer nivel de `C:\NEVEN`)

| Carpeta | a | b | c | d | e | f | g |
|---|--:|--:|--:|--:|--:|--:|--:|
| (raíz) | 4 | 0 | 1 | 0 | 4 | 3 | 13 |
| AgentService | 0 | 0 | 0 | 0 | 0 | 0 | 7 |
| Audiobook | 0 | 0 | 0 | 0 | 0 | 0 | 31 |
| catalog | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| data | 0 | 0 | 0 | 0 | 0 | 2 | 3 |
| docs | 331 | 0 | 0 | 10 | 0 | 34 | 36 |
| examples | 67 | 0 | 0 | 6 | 3 | 0 | 6 |
| functions | 129 | 17 | 0 | 2 | 5 | 0 | 2 |
| libreria | 21 | 0 | 0 | 0 | 1 | 12 | 0 |
| ontology | 9 | 0 | 0 | 0 | 1 | 0 | 5 |
| prompts | 10 | 0 | 0 | 0 | 0 | 0 | 5 |
| scripts | 0 | 0 | 0 | 0 | 0 | 0 | 12 |
| skills | 31 | 0 | 0 | 0 | 0 | 1 | 13 |
| startup | 26 | 3 | 0 | 4 | 2 | 4 | 13 |
| taskpane | 26 | 3 | 0 | 1 | 6 | 1 | 8 |
| tools | 0 | 0 | 0 | 0 | 0 | 0 | 23 |

Lectura: lo que despliega el flujo normal (`functions`, `startup`, `taskpane`, `docs`, `prompts`) está casi todo idéntico a `master`. Las diferencias se concentran en cinco sitios: el lag de `docs\agent-context` y `docs\ontologia\neven-core`, los 23 ficheros de la clase d, los 22 de la clase e, la ausencia de `docs\Docusaurus` y de los scripts del instalador, y el grupo g de carpetas que ningún instalador copia (`Audiobook`, `AgentService`, `scripts`, `tools`, el resto de `skills`).

### (b) Solo fin de línea, 23 ficheros
`taskpane\html-sandbox.js`, `plotly-palette.js`, `visor.js`; `startup\buklo_manager.py`, `kg_function_map.json`, `ontology_engine.py`; en `functions`: 11 sidecars `MT_*.json`, `R4XCL-0-NevenX.jl`, `R4XCL-0-Visor.R`, `R4XCL-AD-ClusteringJerarquico.R`, `R4XCL-RG-Econometria.R`, `R4XCL-ST-Multivariadas.R`, `R4XCL-UT-Pivote.R`. Son ficheros que el repo guarda en CRLF y producción en LF, o al revés. No cambian el contenido.

### (c) Esperado, 1 fichero
`neven-config.json`. Frente a la plantilla `src\Install\neven-config.template.json` (58 claves) producción tiene 57 claves, 45 comunes. Solo en la plantilla: `AI.enabled`, `AI.provider`, `AI.apiKey`, `AI.model`, `AI.endpoint`, `AI.apiVersion`, `AI.maxTokens`, `AI.temperature`, `AI.timeout`, `AI.promptsDirectory`, `TaskPane.creadorFunciones` (nueva en `f359197`), `Audiobook.port`, `auto_load_xll`. Solo en producción: `version`, `active_ai_profile`, `active_db_connection`, `ai_profiles[]`, `db_connections[]`, `prompts.active_system`, `prompts.prompts_directory`, `prompts.custom_prompts[]`, `preferences.language`, `preferences.theme`, `preferences.log_level`, `preferences.auto_start_engines[]`. La plantilla describe un esquema anterior al que escribe hoy `config_manager.py` (perfiles AI/DB). `neven-sim-config.json` (NEVEN-SIM, 19 claves) no tiene plantilla; el repo tiene `src\NEVEN-SIM\neven-sim-config.json` idéntico y ningún instalador lo copia (clase g).

### (d) Retraso de despliegue, 23 ficheros
Producción coincide con una versión anterior de `master`:

| Fichero | Versión en prod (commit, fecha) |
|---|---|
| `taskpane\taskpane.html` | `be6aef1`, 2026-12-22 13:03 |
| `startup\neven_http_server.py` | `f80fa3c`, 2026-12-22 11:03 |
| `startup\catalog_loader.py` | `b0a108e`, 2026-12-18 22:23 |
| `startup\run-sysimage.jl`, `startup\start_studio.py` | `3762ec4`, 2026-10-11 |
| `functions\COMO_AGREGAR_FUNCIONES.md`, `functions\J4XCL-AD-Descriptiva.Studio.jl` | `3762ec4` |
| `examples\` (6 ficheros: `R\excel-scripting.r`, `Julia\excel-scripting.jl`, `Notebooks\excel_dashboard.jl`, `excel_data.jl`, `Benchmarks\benchmark_latencia.py`, `.R`) | `3762ec4` |
| `docs\COMO_AGREGAR_LIBROS.md` | `fd1e580`, 2026-10-13 |
| `docs\ontologia\neven-core\` (`graph_visualization.html`, `neven-ontology-p1.yaml`, `p2`, `p3`, `p4`) | `3762ec4`, `9d44a80`, `deb160a`, `bd082e1` |
| `docs\agent-context\` (`ALIASES.md`, `CHECKLIST_PRE_CAMBIOS.md`, `COMO_AGREGAR_FUNCIONES.md`, `INVARIANTES.md`) | `3762ec4` |

`taskpane.html`, `neven_http_server.py`, `catalog_loader.py` y `neven-ontology-p2.yaml`/`p4.yaml` cambiaron entre `9fcd78c` y `e5764dc` (`git diff --stat 9fcd78c e5764dc`): son el despliegue pendiente de `congelar-creador-skill-dist` del otro flujo.

### (e) Solo en producción o sin rastro, 22 ficheros
Riesgo alto (18), con la fecha de producción frente al último commit del repo:

| Fichero | Situación |
|---|---|
| `taskpane\presentaciones\index.html`, `script.js` | prod 2026-10-21, repo 2026-10-11. **Producción más nueva.** Producción tiene un `.git` propio dentro de `presentaciones\` (46 ficheros, excluido) que puede traer el historial |
| `ontology\econometria\graph.jsonl` | prod 2026-10-13 18:39, repo 2026-10-12. Producción más nueva. Es un grafo que el indexador de libros modifica en la máquina |
| `examples\Julia\JULIA.xlsx`, `examples\Excel\WOOLDRIDGE\CAP03.xlsm` | prod más nueva (2026-12-14 y 2026-12-16). Libros de Excel editados en la máquina |
| `examples\Excel\WOOLDRIDGE\CAP04.xlsm` | repo más nuevo (2026-12-08) |
| `taskpane\neven-studio-launcher.html`, `taskpane\rag_engine.py`, `taskpane\assets\icon-32.png`, `icon-64.png`, `startup\pipe_client.py` | repo más nuevo que prod; el contenido de prod no está en ningún commit |
| `libreria\PYTHON\geo_visualization.py`, `functions\R4XCL-0-UT-InstalaPaqueterias.R` (prod 2025-10-08), `Uninstall-NEVEN.ps1` (prod 2026-07-13) | repo más nuevo; prod es anterior al historial del repo |
| `functions\DS_Wooldridge_Benchmark.json`, `J4XCL-AD-Descriptiva.json`, `J4XCL-RG-Lineal.json`, `R4XCL-DS-Wooldridge.json` | prod 2026-09-23; repo más nuevo (reorganización del 2026-10-11) |

Riesgo medio (4): `startup\startup.r` (desplegado por la tarea `graficos-visor`, sin commit equivalente; ver sección 3.1), `neven-docs.html` de la raíz (solo existe en las ramas `origin/main` y `origin/archive/pre-reorg-2026-09-29`; `master` no lo tiene), `NEVEN Studio.vbs` y `NEVEN_studio.ico` (el NSI los toma de `Dist\`, no versionado).

Dentro de la clase e hay dos casos distintos: 5 con producción más reciente que el repo (presentaciones x2, graph.jsonl, dos libros de Excel), que son los que podrían perder trabajo si alguien copia el repo encima, y 13 con el repo más reciente y un contenido de producción que nadie puede reconstruir (probablemente versiones previas a la reorganización de octubre). La fecha del fichero en producción puede ser la de copia, no la de edición; no es prueba de edición manual.

### (f) En el repo, con regla, ausentes en producción, 57 ficheros

| Carpeta | Ficheros | Qué |
|---|--:|---|
| docs | 34 | `docs\Docusaurus\*.md` (26), `docs\RAG_GUIDE.md`, `docs\ontologia\econometrics\*` (6 ficheros) y `neven-core\generate_visualization.py`. Producción tiene `docs\ontologia\_archived_econometrics\` con el mismo contenido que `econometrics` (clase g, idéntico) |
| libreria | 12 | `libreria\R`, `JULIA`, `PYTHON` no existen en producción como carpetas (el NSI las instala; el despliegue de desarrollo solo las pone en `functions\`). Los ficheros afectados son los que tampoco están en `functions\`: nueve `GR_*.Studio.R`, `R4XCL-NEVEN-pluto-read.R` (en prod está en `startup\`), `JULIA\NEVEN-export-data.jl` (en prod en `startup\`), `PYTHON\README.md` |
| startup | 4 | `neven_studio_server.py`, `requirements.txt` (regla fuerte), `startup.jl.sha256`, `startup.r.sha256` |
| (raíz) | 3 | `Install-NEVEN.ps1`, `Set-InstallPermissions.ps1`, `Repair-NEVENTaskPane.ps1`. El NSI los instala en `$INSTDIR`; `C:\NEVEN` es una instalación de desarrollo, no la del instalador, por eso faltan |
| data | 2 | `data\ontology\domains.json`, `econometria\graph.jsonl` (regla débil) |
| taskpane | 1 | `Generate-Cert.ps1` (regla débil) |
| skills | 1 | `skills\neven-crear-funcion\COMO_USAR_CON_TU_AGENTE.md` (guía nueva de `f359197`; el SKILL de producción es el anterior) |

### (g) En producción sin regla de instalador, 178 ficheros

| Subtipo | Ficheros | Ejemplos |
|---|--:|---|
| Fuente en el repo, idéntica, ningún instalador la copia | 39 | `Audiobook\*` (30), `AgentService\*` (5), `tools\*` (4) |
| Fuente en el repo, distinta, sin regla | 3 | `AgentService\neven_ai_service.py`, `AgentService\static\agent.html`, `Audiobook\neven_local_auth.py` (solo fin de línea) |
| Contenido idéntico a otra ruta del repo | 13 | `startup\NEVEN-export-data.jl` y `startup\R4XCL-NEVEN-pluto-read.R` (en el repo están en `libreria`), `scripts\ontology\*` (4, en `src\scripts\ontology\ontology`), `ontology\_archived_econometrics\*` (2) y `docs\ontologia\_archived_econometrics\*` (2) (en el repo se llama `econometrics`), `ontology\domains.json`, `ontology\econometria\graph.jsonl.backup_20261013_124817`, `neven-sim-config.json` |
| Solo en el historial, ya no en `HEAD` | 6 | `startup\functions.jl`, `scripts\add_book.py`, `functions\AGENT_INSTRUCTIONS.md`, `functions\SIDECAR_FORMAT.md`, `docs\__combined.md`, un `.backup_` de `ontology\excel` |
| Artefactos del indexador de libros | 33 | `docs\ontologia\checkpoints\*` y `page_index\*` (`Sync-Dist` los copiaría al paquete) |
| Sin equivalente en el repo ni en el historial | 84 | ver abajo |

Los 84 sin equivalente: 13 de otras carpetas de `skills` (`citation-verification`, `econometria`, `excel-consultant`, `statistical-analysis`, `unslop-academic`; solo `neven-crear-funcion` está en `src\skills`), 19 en `tools\`, 12 en la raíz (`test_*.py`, `fix_dash.py`, `fix_encoding.py`, `build_out.txt`, `build_err.txt`, `manifest-ai.xml`), 12 en `scripts\`, y el resto dentro de carpetas que el instalador sí llena. Los de riesgo alto (29):
- `startup\`: `build-julia-sysimage.jl` (en el repo está en `src\scripts\`, otro contenido), `chart_handlers.py` (mismo nombre en `src\scripts\ontology\ontology\`, otro contenido, y `neven_http_server.py` lo referencia), `check_init.jl`, `precompile_julia.jl`, `precompile_julia_simple.jl`, `startup_sysimage.jl`, `ontology_wiki_enricher.py`, `process_wooldridge.py`, `process_wooldridge_incremental.py`, `variable_pb2.py` (generado por protoc; el `.proto` está en `src\PB\variable.proto`).
- `taskpane\`: `commands.html` (hay otro en `src\AgentService\static\`), `plot-light.png`, `variable_pb2.py`, `assets\icon-16.png`, `icon-80.png`, y 3 ficheros de `tests\`.
- `prompts\`: `default.txt`, `system.txt`, `ontology_extraction.txt`, `prompts_config.json` (referenciado en `neven_http_server.py`), `custom\comparar_modelos.txt`.
- `examples\`: 4 scripts `ejemplo_pca_cluster*` (Python y Julia), `WOOLDRIDGE.zip`, `Sharma-CreditScoring.pdf`.

### Otros hallazgos del repo
Existen 3 ficheros `~$R4XL-*.xlsx` (bloqueos de Office) versionados en `src\libreria\EJEMPLOS\Excel\BONILLA\`. Son basura de repo.

## 3. Comprobaciones pedidas por la agenda

### 3.1 `startup.r`: repo frente a producción (sin decidir cuál prevalece)
Salida completa: `salidas\startup-r.txt`, diff: `salidas\startup-r.diff`.

| | Repo `src\startup\startup.r` | Producción `C:\NEVEN\startup\startup.r` |
|---|---|---|
| Tamaño | 7.585 bytes | 6.025 bytes |
| Fecha | último commit 2026-12-15 10:28 (`2c01080`) | modificado 2026-12-02 19:29 |
| SHA-256 | `70B63327F1B8...` | `16E57F2C737C...` |
| Historial | HEAD | no coincide con ninguna versión de ninguna rama; coincide en SHA-256 con lo que desplegó la tarea `graficos-visor` (`.agents\tasks\graficos-visor\deploy\files\startup\startup.r` está versionada) |

Diferencias (ignorando fin de línea): 2 bloques, +15 líneas solo en producción, -48 solo en el repo.
1. Bloque 1 (líneas 13 a 70 del repo): producción comenta la precarga de librerías (`.neven_preload()` con ggplot2, ragg, dplyr, scales) y añade la línea `# DESHABILITADO: La pre-carga bloqueaba el startup`. El repo la mantiene activa. El repo además define `NEVEN$align.description` (alinea el atributo `description` con la firma), que producción no tiene.
2. Bloque 2 (`NEVEN$list.functions`): el repo llama a `NEVEN$align.description(attr(obj,"description"), names(fargs))`; producción usa `desc_attr` sin alinear y solo crea `entry$attributes` si hay descripción o categoría.

Es decir, producción es más antigua en funcionalidad (carece de `align.description`, que entró en el repo con `2c01080`, 2026-12-15) y a la vez contiene una edición propia (precarga deshabilitada) que el repo no tiene. Ninguna de las dos copias es un superconjunto de la otra. En producción también hay `startup.r.backup` (2026-08-03) y `startup.r.full_backup` (2026-08-06). El repo tiene además `startup.r.sha256`, que no está en producción. No se tomó ninguna decisión.

### 3.2 Cadenas de versión `v3.2` frente a `2.0`
Lista completa en `salidas\versiones.csv` (230 líneas: 108 con 3.2 y 122 con 2.0) y metadatos en `salidas\metadatos-version.txt`.

Metadatos del instalador y de los binarios (fichero:línea):

| Dónde | Valor |
|---|---|
| `src\Install\NEVEN-Setup.nsi:21` (`!define VERSION`, usado en `VIProductVersion`, `DisplayVersion`, registro) | **3.2.0** |
| `src\Install\Build-Installers.ps1:32,45` (`-version`) | **3.2.0.0** |
| `src\Install\Install-NEVEN.ps1:1016, 2411, 2610` (textos) | **v3.2** |
| `src\Install\README.md:3,156` | **v3.2** |
| ZIP local `src\Install\NEVEN-v3.2-Setup.zip` (no versionado, 2026-10-09) | **3.2** |
| `src\Install\Build-Setup.ps1:3,26` (`$ZipName` por defecto `NEVEN-v2.0-Setup.zip`) | **2.0** |
| `src\Install\Install-NEVEN.cmd:2`, `Uninstall-NEVEN.cmd:2` (títulos) | **v2.0** |
| `src\CMakeLists.txt:2` (`project(NEVEN VERSION 2.0.0)`) | **2.0.0** |
| `src\Core\src\basic_functions.cc:385` (la función devuelve `"NEVEN 2.0.0"`) y `:1028` (banner `NEVEN v2.0`) | **2.0** |
| `src\Core\src\basic_functions.cc:1469` (banner `v3.2`), `src\Ribbon\ribbon_connect.h:296` | **3.2** |
| `src\build.ps1:54,118` (`RJ2XCL Build Automation v2.0.0`), `Common\EnvService.h:26` | **2.0** |
| `src\TaskPane\manifest.xml:9` y `C:\NEVEN\manifest.xml` (`<Version>`) | **3.1.0.0** (una tercera versión) |
| `src\Ribbon\RJ2XCLRibbon.rc` / `NEVENRibbon.dll` | 1.0.0.1 |
| `src\NEVEN-SIM\NEVEN-SIM.rc` / `NEVEN-SIM.xll` | 1.0.0.0 |
| `NEVEN64.xll`, `ControlR.exe`, `ControlJulia.exe`, `ControlPython.exe` | sin recurso de versión (`FileVersion` vacío) |
| `src\ControlPython\startup\config_manager.py:42` (`CONFIG_VERSION = "2.0"`) | versión del esquema de configuración; no es la del producto |

Documentación (`repo:docs`, 169 líneas en 51 ficheros, 96 con v3.2 y 73 con 2.0): mezclan ambas, a menudo en el mismo fichero. Más mezclados: `src\docs\Docusaurus\22-evolucion-arquitectura.md` (3.2 x7, 2.0 x4), `Estado\Evolucion_de_Arquitectura.md` (5/3), `Contexto\Descripcion.md` (5/2), `Contexto\Metricas_de_proyecto.md` (4/3), `Estado\Estado_de_las_cosas.md` (3/3), `Estado\Estado_del_arte.md` (4/2). Solo 2.0: `Arquitectura\Dependencias_Instalacion.md` (5), `Evaluaciones\Evaluacion_doctoral.md` (4), `Evaluacion_objetiva.md` (3), `Mantenimiento\Reporte_UAT.md` (3), `src\CHANGELOG.md` (3), `docs\__combined.md` (4). Hay textos históricos legítimos ("NEVEN v2.0, Abr 2026" en tablas de evolución) que no son errores.

Producción: `C:\NEVEN\neven-docs.html` (raíz) dice **v2.0** y `C:\NEVEN\docs\neven-docs.html` dice **v3.2**; `docs\__combined.md` dice v2.0. La copia de la raíz es la clase e de riesgo medio de la sección 2.

### 3.3 Versión de R: documentada frente a medida
Medida (sin ejecutar R):
- `C:\Program Files\R\R-4.6.1\library\base\DESCRIPTION`: `Version: 4.6.1`, `Built: R 4.6.1; 2026-06-24`. `R.dll` FileVersion 4.6.1.
- También está instalado `C:\Program Files\R\R-4.4.1` (`R.dll` 4.4.1, 2024-06-14).
- `neven.log` (últimas 4 entradas, 2026-12-22 08:17 a 18:45): `Discovered R version 4.6.1 at C:\Program Files\R\R-4.6.1`.
- `neven-config.json`: `R.home` vacío (autodetección), `minMajor 3`, `minMinor 5`.

Menciones de `4.4.1` (`salidas\r-version.txt`, `r-menciones-441.csv`):

| Ámbito | Líneas | Ficheros |
|---|--:|--:|
| Documentación del repo (`*.md`, `*.html`, `*.tex`) | 154 | 54 |
| Código e instalador del repo | 23 | 18 |
| `.kiro` (reglas y bitácoras) | 89 | 17 |
| `.agents` (historial de tareas) | 32 | 21 |
| Producción (`C:\NEVEN\docs`, `startup`, `taskpane`, `functions`) | 14 | 6 |

Las que afectan al comportamiento (no solo a la documentación):
- `src\Install\Install-NEVEN.ps1:423,441`: mensajes `need >= 4.4.1` y `below 4.4.1`.
- `src\ControlPython\startup\datalab_handler.py:675` y `package_manager_service.py:225-226`: rutas fijas `R-4.4.1\bin\Rscript.exe`.
- `src\TaskPane\start_studio.py:528,548`: ruta por defecto `R-4.4.1`.
- `src\Ribbon\ribbon_connect.h:581`: ruta fija `R-4.4.1\bin\x64\Rgui.exe`.
- `src\ControlR\CMakeLists.txt:7`, `ControlR\include\loader\r_engine_loader.h:98,104`, `Include\R_ext\Complex.h`: comentarios y layout de `structRstart` tomados de R 4.4.1.
- `src\TaskPane\taskpane.html:1018`: etiqueta visible `R 4.4.1 | Julia 1.12.6 | Python 3.12` (`ControlPython` se compila con Python 3.13 según la tarea `deploy-prod-5fac7fd`).
- `README.md:29,130`, `src\README.md:31,91,111,243`, `src\CONTRIBUTING.md:21,28`, `src\Releases\README.md:10`, `src\docs\ANTES_DE_INICIAR.md:15` y las guías de `src\docs\Contexto\` y `Arquitectura\`: presentan R 4.4.1 como la versión del producto o la mínima.
- `.kiro` (regla `neven-project-context`): "R 4.4.1".
Las rutas de `start_studio.py` y `datalab_handler.py` son un riesgo funcional si R 4.4.1 se desinstala (hoy existe en la máquina, así que el fallback funciona).

### 3.4 `skills\neven-crear-funcion` en producción frente a `src\skills`
`salidas\skills-neven-crear-funcion.csv`: los 31 ficheros de `C:\NEVEN\skills\neven-crear-funcion` son **idénticos byte a byte** a 31 de los 32 ficheros de `src\skills\neven-crear-funcion`. Falta en producción `COMO_USAR_CON_TU_AGENTE.md` (clase f; lo añadió `f359197`). No hay ficheros solo en producción. Desde `f359197` los cuatro instaladores copian este SKILL (regla fuerte); antes de ese commit ninguno lo hacía y la identidad venía de despliegues manuales (`agente-skill-integracion` y `congelar-creador-skill-dist` tienen manifest con rutas de `skills`). Las otras cinco carpetas de `C:\NEVEN\skills` (`citation-verification`, `econometria`, `excel-consultant`, `statistical-analysis`, `unslop-academic`, 13 ficheros) no están en `src\skills` y ningún instalador las copia.

## 4. Binarios (`salidas\binarios.csv`)

| Binario | Bytes | Modificado | SHA-256 (12) | Build con el mismo hash | Fuente C++ |
|---|--:|---|---|---|---|
| `NEVEN64.xll` | 2.635.264 | 2026-12-18 15:36 | `1D338980FC4F` | sí, `deploy\files` de la tarea `fix-referencias-lint-pluto` (manifest, commit `8d989e6`; contenido en `master`, `8d989e6` es ancestro) | último commit de su fuente `8d989e6` (2026-12-18 16:16), 40 min posterior al binario: el binario salió del árbol previo al commit |
| `NEVENRibbon.dll` | 397.312 | 2026-11-26 12:36 | `C99F62501A8B` | **ninguno** | último commit que toca `Common` o `Ribbon`: `8d989e6` (2026-12-18); el último de `Ribbon` propio es `fe7d7f7` (2026-11-26 12:40) |
| `ControlR.exe` | 1.570.304 | 2026-12-02 12:11 | `A0A82FE7A427` | sí, tarea `sin-rownames` | `8d989e6` (por `Common`); `ControlR` propio `5289866` (2026-12-02 12:15) |
| `ControlJulia.exe` | 1.341.952 | 2026-12-17 12:31 | `73B0A2397C00` | sí, tarea `integracion-previo-pluto` | propio `2503aab` (2026-12-17 10:03) anterior al binario; `8d989e6` (cambió `Common\PlutoManager.cc` y `julia_env.h`) posterior |
| `ControlPython.exe` | 1.277.440 | 2026-11-29 17:18 | `84AD4742B115` | sí, tarea `controlpython-2d` | `8d989e6` (por `Common`) posterior al binario; `790d2a9` (2026-12-18) solo toca `ControlPython\startup\datalab_handler.py`, que va en `startup` y no en el exe |
| `NEVEN-SIM.xll` | 440.832 | 2026-07-16 14:50 | `4829FF3DC76B` | **ninguno** | `8d989e6` (por `Common`); su fuente propia cambió por última vez en `e88e551` (2026-11-29), posterior al binario |

Solo `NEVEN64.xll` corresponde a un commit de `master` con certeza. El script no puede probar que `NEVENRibbon.dll` y `NEVEN-SIM.xll` salgan del fuente actual: no hay otro build con ese hash. Los demás `Control*.exe` se compilaron antes del último cambio de `src\Common`; si ese cambio los afecta, deberían reconstruirse (no se verificó, no se reconstruyó nada).

## 5. Acciones propuestas, por prioridad (ninguna ejecutada)

Regla para todas las copias: `[System.IO.File]::Copy()` (nunca `Copy-Item`) y R sin BOM, según `neven-pre-cambios`; hacer antes una copia de seguridad como en `.agents\tasks\deploy-prod-5fac7fd\Deploy-NEVEN.ps1` y `Rollback-NEVEN.ps1`.

**P1. Decisiones del autor antes de copiar nada en ninguna dirección**
1. `startup\startup.r`: decidir si la precarga deshabilitada pasa al repo y si producción debe recibir `NEVEN$align.description`. Una copia ciega del repo a producción reactivaría la precarga que se deshabilitó por bloquear el arranque. Una copia ciega al revés pierde `align.description`. Si se mantiene la precarga deshabilitada, versionarla en `src\startup\startup.r` y actualizar `startup.r.sha256`.
2. Ficheros donde producción es más reciente que el repo (5): `taskpane\presentaciones\index.html` y `script.js` (revisar `C:\NEVEN\taskpane\presentaciones\.git`, que guarda su historial, y traer los cambios a `src\CreadorPresentaciones\`), `ontology\econometria\graph.jsonl` (decidir si es dato generado, y entonces sacarlo del conjunto versionado o fijar una regla, o fuente), `examples\Julia\JULIA.xlsx` y `examples\Excel\WOOLDRIDGE\CAP03.xlsm` (libros editados; revisar y versionar la versión buena o descartar).

**P2. Versionar lo que hoy solo existe en producción y el instalador necesita**
3. `NEVEN Studio.vbs` y `NEVEN_studio.ico`: añadirlos al repo (por ejemplo bajo `src\Install\`), y hacer que `Build-Setup.ps1` los copie. Hoy el NSI los toma de `Dist\` (ignorado por git) y `Sync-Dist.ps1` los toma de `C:\NEVEN`.
4. Binarios: guardar en un fichero versionado (por ejemplo `docs\` o `src\Install\binarios-prod.sha256`) el SHA-256, el commit de construcción y la fecha de los 6 binarios, y reconstruir `NEVENRibbon.dll`, `NEVEN-SIM.xll` y los `Control*.exe` anteriores a `8d989e6` cuando se decida redistribuir.
5. Ficheros sin equivalente que el servidor usa: `prompts\prompts_config.json`, `default.txt`, `system.txt`, `ontology_extraction.txt` y `custom\comparar_modelos.txt` (a `src\Install\prompts\`), `startup\variable_pb2.py` y `taskpane\variable_pb2.py` (decidir si se generan desde `src\PB\variable.proto` y se documenta el comando, o se versionan), `startup\chart_handlers.py` (reconciliar con `src\scripts\ontology\ontology\chart_handlers.py`, que tiene otro contenido), `startup\build-julia-sysimage.jl`, `precompile_julia*.jl`, `startup_sysimage.jl`, `check_init.jl` (reconciliar con `src\scripts\build-julia-sysimage.jl`), `taskpane\commands.html`, `plot-light.png`, `assets\icon-16.png`, `icon-80.png`, y los iconos 32 y 64 de la clase e.

**P3. Despliegue repo a producción (retraso, clase d y e con repo más nuevo)**
6. Los 23 ficheros de la clase d, tras comprobar que no son parte del despliegue pendiente de `congelar-creador-skill-dist` (`taskpane.html`, `neven_http_server.py`, `catalog_loader.py`). El resto (`docs\agent-context\*`, `docs\ontologia\neven-core\*`, `examples\`, `start_studio.py`, `run-sysimage.jl`, `COMO_AGREGAR_*`) es de bajo riesgo.
7. Los 13 ficheros de la clase e con repo más reciente: `Uninstall-NEVEN.ps1`, `taskpane\neven-studio-launcher.html`, `rag_engine.py`, `startup\pipe_client.py`, `libreria\PYTHON\geo_visualization.py`, `functions\R4XCL-0-UT-InstalaPaqueterias.R`, los 4 sidecars JSON de Wooldridge y Descriptiva, `CAP04.xlsm`, iconos 32 y 64. Hacer diff antes: no hay traza del contenido de producción.
8. Los 23 ficheros de la clase b no requieren acción; si se quiere uniformidad, normalizar con `.gitattributes`.

**P4. Estructura del repo y del instalador**
9. Cerrar el círculo `producción → Dist → paquete`: `Sync-Dist.ps1` copia carpetas completas desde `C:\NEVEN` y `Build-Setup.ps1` solo cubre una parte del repo (no copia `startup\*` salvo el servidor, `ontology`, `examples`, `prompts`, las carpetas de `ControlPython\startup`, `presentaciones`). Hasta que `Build-Setup.ps1` construya todo desde el repo, cada clase e/g de `startup`, `taskpane`, `ontology`, `prompts` entra en el paquete sin pasar por el repo.
10. Clase f: decidir qué debe estar en `C:\NEVEN` (¿`docs\Docusaurus\`? ¿`docs\RAG_GUIDE.md`?) y copiar `neven_studio_server.py` y `requirements.txt` si el servidor los necesita; reconciliar `docs\ontologia\_archived_econometrics` (producción) con `docs\ontologia\econometrics` (repo); decidir si los `GR_*.Studio.R` deben estar en `functions\`.
11. Borrar del repo los 3 `~$R4XL-*.xlsx` y añadir `~$*` a `.gitignore`.
12. Limpiar producción (previa copia) de lo que no es producto: `test_*.py`, `fix_dash.py`, `fix_encoding.py`, `build_out.txt`, `build_err.txt`, `taskpane\tests\`, `tools\` (salvo lo que el servidor usa), `neven-docs.html` de la raíz (v2.0, obsoleta frente a `docs\neven-docs.html`), `docs\__combined.md`, 33 artefactos de `docs\ontologia\checkpoints|page_index` si no deben distribuirse.
13. `Audiobook\`, `AgentService\`, `scripts\` y las cinco carpetas de `skills\` que no son `neven-crear-funcion` (13 ficheros solo en producción): decidir si el instalador debe copiarlas o si se retiran. `skills\neven-crear-funcion` ya tiene regla de instalador desde `f359197`; solo falta desplegar `COMO_USAR_CON_TU_AGENTE.md` (parte del despliegue pendiente del otro flujo).

**P5. Documentación y versiones**
14. Fijar una sola versión de producto y alinear: `CMakeLists.txt` (2.0.0), `basic_functions.cc:385,1028` (2.0), `Build-Setup.ps1` (nombre del ZIP v2.0), los `.cmd` (v2.0), `NEVEN-Setup.nsi` y `Build-Installers.ps1` (3.2.0), `manifest.xml` (3.1.0.0), recursos `.rc` (1.0.0.x) y la documentación (169 líneas mezcladas). Los binarios no llevan recurso de versión salvo Ribbon y NEVEN-SIM.
15. R: decidir si la versión mínima documentada sigue siendo 4.4.1 o es 4.6.1 (la medida y la que descubre `neven.log`), actualizar la documentación (154 líneas), `.kiro\steering` y `taskpane.html:1018`, y sustituir las rutas fijas `R-4.4.1` de `start_studio.py`, `datalab_handler.py`, `package_manager_service.py` y `ribbon_connect.h` por la detección de R ya existente.
16. Documentar en `neven-config.template.json` el esquema actual de `neven-config.json` (perfiles AI/DB, `preferences`, `version`) y crear una plantilla para `neven-sim-config.json` si debe instalarse.
17. Añadir `Comparar-Produccion.ps1` al proceso de despliegue como comprobación posterior (que no queden ficheros de clase e ni c inesperados) y repetirla tras cada despliegue.

## 6. Límites de esta medición

- La clase (d) se basa en que el contenido de producción exista como blob en el historial; si un fichero se desplegó desde un worktree y nunca se comitió, aparece como (e), no como (d).
- "Riesgo alto" de la clase (e) significa "no hay rastro del contenido", no "editado a mano": las fechas de producción pueden ser las de copia. Para 13 de los 18 el repo es más nuevo que producción.
- El conjunto de reglas débiles refleja `Sync-Dist.ps1` (copia de `C:\NEVEN`), no un origen en el repo. Ver acción 9.
- Los ficheros se leyeron con Excel y los motores en el estado en que estuvieran; no se arrancó ni se paró nada.
- La búsqueda de builds con el mismo hash se limitó a `F:\ANTIGRAVITY\2026\NEVEN` y `NEVEN_wt*`.
- Las menciones de versión se buscaron por patrón (`v3.2`, `2.0.0`, `version ... 2.0|3.2`); `versiones.csv` contiene falsos positivos (por ejemplo "R 4.2.0", `version_minima`).
