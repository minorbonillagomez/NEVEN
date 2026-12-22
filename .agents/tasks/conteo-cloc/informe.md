# Conteo de líneas de NEVEN con cloc (lo que se distribuye)

- Commit: `329747f7e475f9a606589127a803a0390759830d` (master local). Ningún fichero del conjunto contado tiene cambios sin commit respecto de HEAD (T15).
- Fecha: 2026-12-22.
- Herramienta: cloc 2.12 (`C:\Users\Minor Bonilla G\AppData\Local\Microsoft\WinGet\Packages\AlDanial.Cloc_Microsoft.Winget.Source_8wekyb3d8bbwe\cloc.exe`).
- Decisión del autor (22-12): se cuenta todo lo que NEVEN distribuye.
- Regenerar: `powershell -NoProfile -ExecutionPolicy Bypass -File .agents\tasks\conteo-cloc\Contar-NEVEN.ps1` (reescribe `tablas.md`, `grupos.csv`, `listas\`, `cloc\` y `dist_sin_equivalente_en_repo.txt`).

## 0. Resultado en una tabla

Fuente: T0 más abajo. "Código" es la columna `code` de cloc (sin blancos ni comentarios). "Solo programación" excluye Markdown, YAML, JSON, XML y CSV.

| Conjunto | Código, todos los lenguajes | Código, solo programación | Comentarios | Blancos |
|---|--:|--:|--:|--:|
| **A. Propio distribuido (A1 + A2)** | **185.185** | **94.064** | 24.612 | 21.395 |
| A1. Distribuido como fuente (scripts, JS/HTML, R/Julia/Python, docs, ontologías) | 153.130 | 64.366 | 14.975 | 15.037 |
| A2. Fuente C++ y build de los 5 binarios distribuidos | 32.055 | 29.698 | 9.637 | 6.358 |
| T. Pruebas (no se distribuyen) | 27.361 | 24.499 | 3.969 | 5.209 |
| C. Terceros y generado (distribuido o compilado dentro de binarios) | 63.222 | 17.840 | 1.937 | 2.093 |
| E. Resto de `src` (no lo distribuye ningún instalador) | 56.520 | 24.466 | 6.838 | 14.729 |

Lectura:

- Los 185.185 de A incluyen 65.871 líneas de "JSON" que son datos: los `graph.jsonl` de las ontologías (cloc cuenta `.jsonl` como JSON) y los sidecars de funciones. Con los datos y la documentación aparte, el código propio distribuido es 94.064 líneas (código) más 24.375 de comentarios.
- C (terceros y generado) está dominado por el catálogo del Chart Gallery (45.057 líneas YAML) y por `variable.pb.cc/.h` generado por protoc (15.970 líneas). Ninguno lo escribió el autor.
- Los ficheros que cloc no cuenta (binarios, PDF, `.tlh/.tli`, `.nsi`, `.rtf`) están en T3 y T8.

## 1. Qué distribuyen los instaladores (evidencia)

### 1.1 Cómo se arma el paquete

El instalador NSIS (`src\Install\NEVEN-Setup.nsi`) empaqueta solo lo que hay en `src\Install\Dist\` y la carpeta del propio instalador. `Dist\` está en `src\.gitignore` (línea 7, `Dist/`; 0 ficheros versionados) y se llena con dos scripts que no coinciden entre sí:

| Script | Origen | Qué copia a Dist |
|---|---|---|
| `Sync-Dist.ps1` | `C:\NEVEN` (instalación de desarrollo) | Ficheros: `NEVEN64.xll`, `NEVENRibbon.dll`, `ControlR.exe`, `ControlJulia.exe`, `ControlPython.exe`, `neven-config.json`, `neven-languages.json`, `packages-manifest.json`, `NEVEN Studio.vbs`, `NEVEN_studio.ico`. Carpetas completas: `functions`, `startup`, `TaskPane`, `examples`, `docs`, `ontology`, `prompts`, `libreria`. Excluye `*.log`, `*.tmp`, `*.bak*`, `__pycache__`, `.hypothesis`, `neven_julia.dll`, `temp`, `workspace`, `certs`, `*.pid`. El `manifest.xml` sale de `src\TaskPane\manifest.xml`. |
| `Build-Setup.ps1` | El repo (`src\`) | `TaskPane\*.py,*.txt` a `startup`; `startup\neven_http_server.py`; `TaskPane\taskpane.html,*.js,*.css` a `taskpane`; `TaskPane\manifest.xml`; `docs\RAG_GUIDE.md`, `docs\neven-docs.html`, `docs\Docusaurus\*.md`, `docs\ontologia\**`; `Install\functions\**` a `functions`; `libreria\R`, `JULIA`, `Python` y `DOCUMENTACION\R` (PDF) a `libreria`. Después comprime Dist en `NEVEN-v2.0-Setup.zip` (nombre por defecto; el ZIP local es `NEVEN-v3.2-Setup.zip`, 474 entradas). |

Consecuencias que condicionan el conteo:

1. El conjunto exacto distribuido es el contenido de `Dist\` el día que se empaqueta. Ese directorio no está versionado, así que el conjunto definitivo se define aquí por reglas sobre el repo (sección 1.3) y se contrasta con `Dist\` (T14).
2. `Build-Setup.ps1` no copia el catálogo del Chart Gallery (`docs\ontologia\graficos`, 326 YAML); `Dist\docs\ontologia` sí lo trae (368 ficheros, vía `Sync-Dist.ps1` desde `C:\NEVEN\docs`).
3. `Dist\` local está desfasado: sus 5 binarios no coinciden con los de `C:\NEVEN` (SHA-256 distintos; fechas de octubre en Dist y de noviembre a diciembre en `C:\NEVEN`). Las tallas de T9 son por tanto orientativas.

### 1.2 Lo que lleva el instalador NSIS al árbol `C:\NEVEN`

Del `.nsi` (sección "NEVEN Core"):

- Binarios: `NEVEN64.xll`, `NEVENRibbon.dll`, `ControlR.exe`, `ControlJulia.exe`, `ControlPython.exe`.
- Configuración y recursos: `neven-config.json`, `neven-languages.json`, `packages-manifest.json`, `NEVEN_studio.ico`, `NEVEN Studio.vbs`, `manifest.xml`.
- Scripts del instalador: `Install-NEVEN.ps1`, `Set-InstallPermissions.ps1`, `Repair-NEVENTaskPane.ps1` (los dos primeros también se ejecutan desde `$PLUGINSDIR`).
- Carpetas (`File /r`): `functions`, `startup`, `TaskPane`, `docs`, `examples`, `ontology`, `prompts`, `libreria`.
- Interfaz del instalador (no se instala): `license.rtf`, `Dist\NEVEN_studio.ico`, `Dist\header.bmp`, `Dist\wizard.bmp`.
- Directorios vacíos que crea: `graphics`, `notebooks`, `logs`, `temp`.

`Install-NEVEN.ps1` (ruta alternativa, ZIP o `Install-NEVEN.exe`) copia desde Dist: los 5 binarios y las dos configuraciones; `startup\*`; `docs`; `data` (sin `.duckdb`/`.wal`); `examples`; 4 ficheros de `taskpane` más `taskpane\presentaciones`; `manifest.xml`. Luego, desde la carpeta del instalador, copia `libreria\R\*.R`, `JULIA\*.jl`, `PYTHON\*.py` a `functions\`, los PDF de `libreria\DOCUMENTACION\R`, `ejemplos`, `startup` y `prompts\*.txt`.

### 1.3 Reglas del conjunto (Contar-NEVEN.ps1, tabla `$Rules`, primer acierto gana)

Categoría A, propio distribuido:

| Grupo | Rutas del repo |
|---|---|
| A2. C++ y build de los binarios | `src\Core`, `Common` (menos `json11`), `ControlR`, `ControlJulia`, `ControlPython` (menos `startup`), `PB` (menos `variable.pb.*`), `Ribbon`, `Addin`, `CMakeLists.txt` raíz. Es el fuente de `NEVEN64.xll`, `NEVENRibbon.dll` y los tres `Control*.exe`. |
| startup | `src\startup\**`, `src\ControlPython\startup\**` (menos `test_*`), `src\scripts\ontology\ontology\chart_ontology.py` |
| TaskPane | `src\TaskPane\**` (menos `tests\` y `deprecated\`) |
| Presentaciones | `src\CreadorPresentaciones\**` |
| Librería de funciones | `src\libreria\R`, `JULIA`, `PYTHON` |
| Sidecars y guías | `src\Install\functions\**` |
| Ejemplos | `src\libreria\EJEMPLOS\**` |
| Docs | `src\docs\RAG_GUIDE.md`, `neven-docs.html`, `Docusaurus\`, `agent-context\`, `ontologia\` |
| Ontologías y datos | `src\Install\ontology`, `src\Install\data\ontology`, `docs\ontologia\algebra_lineal`, `excel`, `neven` (raíz del repo) |
| Prompts | `src\Install\prompts\**` |
| Instaladores y configuración | `Install-NEVEN.ps1/.cmd`, `Uninstall-NEVEN.ps1/.cmd`, `Set-InstallPermissions.ps1`, `Repair-NEVENTaskPane.ps1`, `NEVEN-Setup.nsi`, `neven-languages.json`, `packages-manifest.json`, `neven-config.template.json`, `license.txt/.rtf` |

La asignación de rutas a carpetas instaladas se comprobó una vez contra `C:\NEVEN` (solo lectura) comparando el hash git de cada fichero con los blobs del repo. Esa comprobación no está en el script porque depende de la máquina. Coincidencias con algún blob del repo: `functions` 150 de 159; `startup` 34 de 50; `docs` 336 de 377; `examples` 67 de 82; `prompts` 11 de 15; `libreria` 21 de 22; `ontology` 15 de 35; `taskpane` 31 de 91 (entre los que no coinciden hay unos 45 ficheros del `.git` propio de `presentaciones`, que no son del repo). Orígenes confirmados: `startup\` recibe `src\startup`, `src\ControlPython\startup` y un fichero de `src\scripts\ontology\ontology`; `taskpane\` recibe `src\TaskPane` y `src\CreadorPresentaciones`; `examples\` es `src\libreria\EJEMPLOS`; `prompts\` es `src\Install\prompts`; `docs\ontologia\graficos` es `docs\ontologia\graficos` de la raíz del repo.

Categoría C, terceros y generado:

| Grupo | Origen |
|---|---|
| Chart Gallery, catálogo (`docs\ontologia\graficos`, 325 gráficos en 326 YAML) | Derivado del repositorio **anyplot**: `external\anyplot` es un gitlink al commit `832777745ba9a58c95c5b3c14373cd6895b6d892`, sin `.gitmodules` y vacío en esta máquina. El script `src\scripts\ontology\ontology\convert_anyplot.py` lo convierte a YAML. No hay licencia de anyplot en el repo: queda por verificar. Se distribuye como fichero. |
| `src\ontology\graficos\graph.jsonl` | Mismo origen; se instala en `ontology\graficos`. |
| PDF de referencias de paquetes R (`src\libreria\DOCUMENTACION\R`, 21) | Manuales de paquetes CRAN; autoría de terceros. Se distribuyen como PDF. |
| `src\Common\json11` | json11 (Dropbox, licencia MIT). Compilado dentro de los binarios; no se instala como fuente. |
| `src\PB\variable.pb.cc/.h` | Generado por protoc desde `variable.proto`. Compilado en los binarios. |
| `src\OfficeTypes\*.tlh/.tli` | Generados por `#import` de MSVC (Excel y Office). Solo compilación. |
| `src\Include` | Cabeceras de compilación para R, Julia y Excel (`Rinternals.h`, `R_ext`, `julia.h`, `XLCALL.h`) y stubs (`XLCALL.cpp` y `graphapp.h` tienen 9 y 3 líneas). El origen exacto de cada cabecera no se verificó. Solo compilación. |

Categoría T (pruebas, no se distribuyen): `src\tests`, `src\conftest.py`, `src\pytest.ini`, `src\NEVEN-SIM\tests`, `src\TaskPane\tests`, `src\ControlPython\startup\test_*`.

Categoría E (resto de `src`, no lo distribuye ningún instalador, referencia): skills, NEVEN-SIM, AgentService, Audiobook, `src\scripts` y `src\tools`, scripts de empaquetado (`Build-*`, `Sync-Dist`, `Check-NSISSyntax`, `Deploy-UserDocs`), `src\docs` no listadas, `TaskPane\deprecated`, `ControlR\legacy` y `ControlJulia\legacy` (no están en CMake), `src\Install\scripts` (copias idénticas de `src\startup`) y el resto. Lo que está fuera de `src` (android, `.agents`, `.kiro`, ontologías de fuentes) no se cuenta (categoría X, solo número de ficheros en T15).

Puntos a decidir por el autor:

- **Skills.** `C:\NEVEN\skills` existe (44 ficheros), pero ni `Sync-Dist.ps1`, ni `Build-Setup.ps1`, ni el `.nsi`, ni `Install-NEVEN.ps1` lo copian. Con el código actual no se distribuye, por eso está en E (31 ficheros versionados, 4.536 líneas de código; ver T11). Si se decide distribuirlo, hay que sumarlo a A.
- **NEVEN-SIM.xll** está en `C:\NEVEN` pero ningún instalador lo empaqueta. Su fuente está en E (30 ficheros, 3.528 líneas de código).
- **`neven-config.json`, `NEVEN Studio.vbs` y `NEVEN_studio.ico`** se distribuyen pero no están versionados (solo `neven-config.template.json`). No entran en el conteo.
- **Julia sysimage** (`neven_julia.dll`): excluida de forma explícita en `Sync-Dist.ps1`; no se distribuye.

## 2. Cómo se contó

- Lista de ficheros: `git ls-files` (árbol de trabajo en HEAD), clasificados con las reglas de 1.3. Cada fichero cae en una sola categoría y un solo grupo. Las copias idénticas (por ejemplo `src\Install\scripts\*` frente a `src\startup\*`, o `skills\...\vendor\*` frente a `src\scripts\*`) se cuentan una vez, en el original distribuido; la copia queda en E.
- Para cada categoría: `cloc --list-file=<lista> --skip-uniqueness --quiet [--by-file] --csv --out=<salida>`. `--skip-uniqueness` evita que cloc descarte por contenido ficheros idénticos con distinta ruta, que es lo que se quiere al contar por rutas. Las tablas por grupo salen del CSV `--by-file` cruzado con `grupos.csv`.
- HTML con JavaScript embebido: cloc cuenta todas las líneas de un `.html` como HTML. Por eso `neven-docs.html` y las páginas del TaskPane aparecen en HTML y no en JavaScript. No se separó el JS embebido.
- `.jsonl` se cuenta como JSON; `.def` como "Windows Module Definition" (5.975 líneas de código en A2, listas de exportación); `.txt` como Text; `.nsi` y `.rtf` no los reconoce cloc (se listan en T3 con las líneas no vacías que calculó el script).
- Los ficheros binarios o de datos que cloc no reconoce (`.xlsx`, `.xlsm`, `.png`, `.pdf`, `.tlb`, `.qmd`, `.gitignore`...) se listan en T3 y T8 con número y tamaño.

## 3. Tablas generadas por el script

<!-- Generado por Contar-NEVEN.ps1 | commit 329747f7e475f9a606589127a803a0390759830d | 2026-12-22 16:35:39 -06:00 | 2.12 -->

## T0. Resumen (blancos / comentarios / codigo segun cloc)

| Conjunto | Ficheros | Blancos | Comentarios | Codigo (todos los lenguajes) | Codigo (solo programacion) |
|---|--:|--:|--:|--:|--:|
| A1. Propio distribuido como fuente (scripts, JS/HTML, R/Julia/Python, docs, datos) | 351 | 15.037 | 14.975 | 153.130 | 64.366 |
| A2. Fuente C++/build de los binarios distribuidos | 233 | 6.358 | 9.637 | 32.055 | 29.698 |
| **A. Propio distribuido (A1 + A2)** | 584 | 21.395 | 24.612 | 185.185 | 94.064 |
| T. Pruebas (no distribuidas) | 312 | 5.209 | 3.969 | 27.361 | 24.499 |
| C. Terceros y generado (distribuido o compilado en binarios) | 361 | 2.093 | 1.937 | 63.222 | 17.840 |
| E. Resto de src (no distribuido por los instaladores) | 292 | 14.729 | 6.838 | 56.520 | 24.466 |

## T1. Propio distribuido (categoria A), por lenguaje

| Lenguaje | Ficheros | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|
| JSON | 60 | 39 | 0 | 65.871 |
| Python | 58 | 4.699 | 7.955 | 20.526 |
| C++ | 84 | 4.004 | 3.445 | 17.988 |
| YAML | 11 | 946 | 217 | 13.565 |
| JavaScript | 19 | 1.901 | 1.876 | 13.244 |
| HTML | 12 | 1.236 | 264 | 11.165 |
| R | 84 | 2.053 | 2.643 | 10.765 |
| Markdown | 47 | 2.906 | 9 | 8.377 |
| Windows Module Definition | 6 | 32 | 64 | 5.975 |
| C/C++ Header | 109 | 1.903 | 5.700 | 4.636 |
| Julia | 39 | 563 | 1.280 | 4.032 |
| PowerShell | 8 | 434 | 699 | 3.639 |
| Text | 17 | 261 | 0 | 1.744 |
| XML | 11 | 29 | 11 | 1.564 |
| CSS | 2 | 93 | 61 | 1.076 |
| CMake | 9 | 111 | 151 | 570 |
| Protocol Buffers | 1 | 82 | 133 | 189 |
| Windows Resource File | 3 | 88 | 97 | 185 |
| DOS Batch | 2 | 9 | 7 | 47 |
| IDL | 1 | 3 | 0 | 23 |
| Bourne Shell | 1 | 3 | 0 | 4 |
| **Total (todos los lenguajes cloc)** | 584 | 21.395 | 24.612 | 185.185 |
| **Solo lenguajes de programacion/marcado de UI** (sin Markdown, YAML, JSON, XML, CSV) | 438 | 17.214 | 24.375 | 94.064 |

## T1b. A1: propio distribuido como fuente, por lenguaje

| Lenguaje | Ficheros | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|
| JSON | 60 | 39 | 0 | 65.871 |
| Python | 57 | 4.677 | 7.940 | 20.467 |
| YAML | 11 | 946 | 217 | 13.565 |
| JavaScript | 19 | 1.901 | 1.876 | 13.244 |
| HTML | 12 | 1.236 | 264 | 11.165 |
| R | 84 | 2.053 | 2.643 | 10.765 |
| Markdown | 42 | 2.855 | 9 | 8.230 |
| Julia | 39 | 563 | 1.280 | 4.032 |
| PowerShell | 6 | 402 | 675 | 3.570 |
| CSS | 2 | 93 | 61 | 1.076 |
| Text | 16 | 252 | 0 | 997 |
| XML | 1 | 11 | 3 | 101 |
| DOS Batch | 2 | 9 | 7 | 47 |
| **Total (todos los lenguajes cloc)** | 351 | 15.037 | 14.975 | 153.130 |
| **Solo lenguajes de programacion/marcado de UI** (sin Markdown, YAML, JSON, XML, CSV) | 221 | 10.934 | 14.746 | 64.366 |

## T1c. A2: fuente C++/build de los binarios, por lenguaje

| Lenguaje | Ficheros | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|
| C++ | 84 | 4.004 | 3.445 | 17.988 |
| Windows Module Definition | 6 | 32 | 64 | 5.975 |
| C/C++ Header | 109 | 1.903 | 5.700 | 4.636 |
| XML | 10 | 18 | 8 | 1.463 |
| Text | 1 | 9 | 0 | 747 |
| CMake | 9 | 111 | 151 | 570 |
| Protocol Buffers | 1 | 82 | 133 | 189 |
| Windows Resource File | 3 | 88 | 97 | 185 |
| Markdown | 5 | 51 | 0 | 147 |
| PowerShell | 2 | 32 | 24 | 69 |
| Python | 1 | 22 | 15 | 59 |
| IDL | 1 | 3 | 0 | 23 |
| Bourne Shell | 1 | 3 | 0 | 4 |
| **Total (todos los lenguajes cloc)** | 233 | 6.358 | 9.637 | 32.055 |
| **Solo lenguajes de programacion/marcado de UI** (sin Markdown, YAML, JSON, XML, CSV) | 217 | 6.280 | 9.629 | 29.698 |

## T2. Propio distribuido (A), por grupo

| Grupo | Ficheros en lista | Ficheros contados | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|--:|
| C++ y build de los binarios (Core, Common, ControlR/Julia/Python, PB, Ribbon, Addin) | 250 | 233 | 6.358 | 9.637 | 32.055 |
| CreadorPresentaciones (taskpane/presentaciones) | 9 | 8 | 299 | 185 | 2.962 |
| docs distribuidas (RAG_GUIDE, neven-docs, Docusaurus, agent-context, ontologia) | 50 | 50 | 3.586 | 561 | 22.830 |
| ejemplos (libreria/EJEMPLOS) | 79 | 32 | 512 | 811 | 1.515 |
| instaladores y configuracion (ps1, nsi, json, licencia) | 12 | 10 | 516 | 658 | 4.405 |
| libreria de funciones R/Julia/Python | 119 | 119 | 2.917 | 4.136 | 16.810 |
| ontologias y datos de ontologia | 13 | 13 | 105 | 39 | 60.632 |
| prompts de IA | 10 | 10 | 93 | 0 | 314 |
| sidecars y guias de funciones (Install/functions) | 46 | 46 | 33 | 0 | 4.310 |
| startup (Python/R/Julia de arranque y servidor) | 36 | 34 | 3.495 | 5.471 | 16.181 |
| TaskPane (NEVEN Studio) | 31 | 29 | 3.481 | 3.114 | 23.171 |

## T3. Propio distribuido (A): ficheros que cloc no cuenta

| Extension | Ficheros | Bytes | Lineas no vacias (si es texto) |
|---|--:|--:|--:|
| .xlsx | 24 | 10.928.082 | - |
| .xlsm | 18 | 7.682.887 | - |
| .png | 14 | 7.281 | - |
| .qmd | 5 | 4.564 | 151 |
| .gitignore | 3 | 288 | 23 |
| .sha256 | 2 | 128 | 2 |
| .gitattributes | 1 | 66 | 2 |
| .tlb | 1 | 1.500 | - |
| .nsi | 1 | 21.086 | 339 |
| .rgs | 1 | 1.088 | 51 |
| .rtf | 1 | 39.964 | 712 |
| **Total no contado por cloc** | 71 | 18.686.934 | 1.280 (solo texto reconocido) |

## T4. Pruebas, no distribuidas (categoria T), por lenguaje

| Lenguaje | Ficheros | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|
| Python | 76 | 3.341 | 1.856 | 12.850 |
| C++ | 49 | 1.520 | 1.717 | 6.472 |
| CSV | 140 | 0 | 0 | 2.542 |
| R | 22 | 228 | 257 | 2.315 |
| JavaScript | 6 | 74 | 43 | 1.717 |
| Julia | 10 | 17 | 82 | 913 |
| JSON | 2 | 0 | 0 | 304 |
| CMake | 2 | 15 | 8 | 142 |
| C/C++ Header | 2 | 14 | 6 | 83 |
| Text | 2 | 0 | 0 | 16 |
| INI | 1 | 0 | 0 | 7 |
| **Total (todos los lenguajes cloc)** | 312 | 5.209 | 3.969 | 27.361 |
| **Solo lenguajes de programacion/marcado de UI** (sin Markdown, YAML, JSON, XML, CSV) | 168 | 5.209 | 3.969 | 24.499 |

## T5. Pruebas (T), por grupo

| Grupo | Ficheros en lista | Ficheros contados | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|--:|
| tests: ControlPython/startup | 1 | 1 | 39 | 17 | 155 |
| tests: NEVEN-SIM | 7 | 7 | 186 | 118 | 736 |
| tests: src/tests | 286 | 286 | 3.829 | 2.819 | 22.905 |
| tests: TaskPane | 18 | 18 | 1.155 | 1.015 | 3.565 |

## T6. Terceros y generado (categoria C), por lenguaje

| Lenguaje | Ficheros | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|
| YAML | 326 | 0 | 0 | 45.057 |
| C/C++ Header | 31 | 1.254 | 1.185 | 9.840 |
| C++ | 3 | 839 | 752 | 8.000 |
| JSON | 1 | 0 | 0 | 325 |
| **Total (todos los lenguajes cloc)** | 361 | 2.093 | 1.937 | 63.222 |
| **Solo lenguajes de programacion/marcado de UI** (sin Markdown, YAML, JSON, XML, CSV) | 34 | 2.093 | 1.937 | 17.840 |

## T7. Terceros y generado (C), por grupo

| Grupo | Ficheros en lista | Ficheros contados | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|--:|
| Chart Gallery: catalogo anyplot (docs/ontologia/graficos) | 326 | 326 | 0 | 0 | 45.057 |
| Chart Gallery: graph.jsonl derivado de anyplot | 1 | 1 | 0 | 0 | 325 |
| Include (cabeceras mock R/Julia/Excel, solo compilacion) | 30 | 30 | 367 | 263 | 1.186 |
| json11 (Dropbox, MIT) compilado en binarios | 2 | 2 | 137 | 199 | 684 |
| OfficeTypes (.tlh/.tli generados por #import) | 8 | 0 | 0 | 0 | 0 |
| PDF referencias de paquetes R (CRAN) | 21 | 0 | 0 | 0 | 0 |
| protobuf generado (variable.pb.*) | 2 | 2 | 1.589 | 1.475 | 15.970 |

## T8. Terceros y generado (C): ficheros que cloc no cuenta

| Extension | Ficheros | Bytes | Lineas no vacias (si es texto) |
|---|--:|--:|--:|
| .pdf | 21 | 5.158.331 | - |
| .tlh | 6 | 10.851.918 | 240.221 |
| .tli | 2 | 6.208.084 | 143.073 |
| **Total no contado por cloc** | 29 | 22.218.333 | 383.294 (solo texto reconocido) |

## T9. Binarios construidos e instaladores (src\Install\Dist, no versionado)

| Fichero | Bytes | SHA-256 (8 primeros) | Modificado |
|---|--:|---|---|
| NEVEN64.xll | 2.547.712 | 34255CDA | 2026-10-21 18:32 |
| NEVENRibbon.dll | 315.392 | 19086798 | 2026-10-21 22:25 |
| ControlR.exe | 1.561.088 | BA75CD11 | 2026-10-20 10:28 |
| ControlJulia.exe | 1.336.832 | BA869B9B | 2026-10-21 15:11 |
| ControlPython.exe | 1.275.392 | CF1C8E1C | 2026-10-08 09:57 |
| **Total binarios construidos** | 7.036.416 (5 ficheros) | | |
| (instalador) NEVEN-Setup.exe | 24.842.950 | | 2026-10-22 18:12 |
| (instalador) NEVEN-v3.2-Setup.zip | 23.227.703 | | 2026-10-09 08:45 |
| (instalador) Install-NEVEN.exe | 124.416 | | 2026-09-29 16:07 |
| (instalador) Uninstall-NEVEN.exe | 33.792 | | 2026-09-29 16:07 |

## T10. Repo src no distribuido por los instaladores (categoria E), por lenguaje

| Lenguaje | Ficheros | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|
| Markdown | 105 | 9.677 | 5 | 29.700 |
| Python | 70 | 3.377 | 4.783 | 14.910 |
| R | 24 | 242 | 472 | 2.131 |
| JSON | 24 | 5 | 0 | 1.967 |
| HTML | 6 | 213 | 21 | 1.900 |
| C++ | 12 | 410 | 339 | 1.752 |
| Julia | 10 | 169 | 405 | 1.137 |
| PowerShell | 14 | 213 | 325 | 1.069 |
| TeX | 3 | 215 | 38 | 834 |
| C/C++ Header | 10 | 132 | 371 | 411 |
| Text | 2 | 3 | 0 | 259 |
| JavaScript | 2 | 14 | 10 | 196 |
| XML | 2 | 29 | 36 | 123 |
| DOS Batch | 4 | 10 | 8 | 45 |
| CMake | 1 | 12 | 11 | 36 |
| Windows Resource File | 1 | 2 | 2 | 29 |
| Windows Module Definition | 1 | 6 | 12 | 16 |
| SVG | 1 | 0 | 0 | 5 |
| **Total (todos los lenguajes cloc)** | 292 | 14.729 | 6.838 | 56.520 |
| **Solo lenguajes de programacion/marcado de UI** (sin Markdown, YAML, JSON, XML, CSV) | 158 | 5.015 | 6.797 | 24.466 |

## T11. No distribuido (E), por grupo

| Grupo | Ficheros en lista | Ficheros contados | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|--:|
| AgentService | 8 | 8 | 347 | 480 | 1.902 |
| Audiobook | 31 | 31 | 1.334 | 1.628 | 4.561 |
| Install/scripts (copias de src/startup) | 11 | 11 | 583 | 708 | 3.144 |
| legacy no compilado (ControlR/Julia) | 2 | 2 | 41 | 59 | 108 |
| NEVEN-SIM (XLL aparte, no esta en NSIS ni Sync-Dist) | 30 | 30 | 673 | 756 | 3.528 |
| scripts de empaquetado (Build-*, Sync-Dist, Check-NSIS, Deploy-UserDocs) | 8 | 6 | 115 | 128 | 535 |
| skills (no los copia ningun instalador) | 31 | 31 | 580 | 760 | 4.536 |
| src/docs no distribuidas | 100 | 100 | 9.464 | 212 | 29.414 |
| src/scripts y src/tools (desarrollo) | 35 | 35 | 1.088 | 1.666 | 5.027 |
| src: libreria resto, functions, ontology, otros | 28 | 19 | 326 | 111 | 1.665 |
| TaskPane/deprecated | 19 | 19 | 178 | 330 | 2.100 |

## T12. Metodo anterior (lineas no vacias, git ls-files src con exclusiones)

| Lenguaje | Producto (no vacias) | Pruebas (no vacias) |
|---|--:|--:|
| Python | 45.091 | 14.986 |
| C++ | 35.177 | 8.278 |
| R | 15.352 | 2.572 |
| JavaScript | 13.351 | 1.760 |
| HTML | 11.489 | 0 |
| PowerShell | 5.731 | 0 |
| Julia | 5.663 | 995 |
| CSS | 1.137 | 0 |
| CMake | 768 | 150 |
| NSIS | 339 | 0 |
| Protobuf | 322 | 0 |
| **Total** | 134.420 | 28.741 |

## T12b. Conciliacion: metodo anterior (producto) frente a cloc (A + E de src, codigo + comentarios)

| Lenguaje (metodo anterior) | Metodo anterior, producto (no vacias) | cloc A + E (codigo + comentarios) | cloc A + E (solo codigo) | Diferencia (cloc codigo+comentarios menos anterior) |
|---|--:|--:|--:|--:|
| Python | 45.091 | 48.174 | 35.436 | 3.083 |
| C++ | 35.177 | 34.642 | 24.787 | -535 |
| R | 15.352 | 16.011 | 12.896 | 659 |
| JavaScript | 13.351 | 15.326 | 13.440 | 1.975 |
| HTML | 11.489 | 13.350 | 13.065 | 1.861 |
| PowerShell | 5.731 | 5.732 | 4.708 | 1 |
| Julia | 5.663 | 6.854 | 5.169 | 1.191 |
| CSS | 1.137 | 1.137 | 1.076 | 0 |
| CMake | 768 | 768 | 606 | 0 |
| Protobuf | 322 | 322 | 189 | 0 |

## T13. Duplicacion skills/vendor

| Copia en skills/.../vendor | Mismo contenido en otra ruta del repo |
|---|---|
| src/skills/neven-crear-funcion/scripts/vendor/LEEME.md | (sin duplicado identico) |
| src/skills/neven-crear-funcion/scripts/vendor/excel_visibility.h | src/Core/include/excel_visibility.h |
| src/skills/neven-crear-funcion/scripts/vendor/listar_funciones_excel.py | src/scripts/listar_funciones_excel.py |
| src/skills/neven-crear-funcion/scripts/vendor/neven_lint.py | src/scripts/neven_lint.py |
| src/skills/neven-crear-funcion/scripts/vendor/neven_lint_allowlist.json | src/scripts/neven_lint_allowlist.json |
| src/skills/neven-crear-funcion/scripts/vendor/ortografia_ayuda.py | src/scripts/ortografia_ayuda.py |
| src/skills/neven-crear-funcion/scripts/vendor/registro_reglas.json | src/tests/data/registro_reglas.json |
| src/skills/neven-crear-funcion/scripts/vendor/simular_registro.py | src/scripts/simular_registro.py |

## T14. Verificacion de las reglas contra src\Install\Dist

| Ficheros de Dist\<subcarpeta> (excluye raiz, .git, caches, .bak/.log) | Cantidad |
|---|--:|
| Total en subcarpetas | 699 |
| Mismo contenido que un fichero de la categoria A (propio distribuido) | 171 |
| Mismo contenido que un fichero de C (terceros/generado) | 327 |
| Coincide solo con T (pruebas) | 0 |
| Coincide solo con E (repo, no clasificado como distribuido) | 1 |
| Coincide solo con ficheros fuera de src (X) | 8 |
| Sin equivalente identico en el repo (contenido local o distinta version) | 192 |

Sin equivalente en el repo, por subcarpeta de Dist:
- functions: 89
- docs: 39
- TaskPane: 24
- startup: 21
- examples: 12
- prompts: 4
- ontology: 2
- libreria: 1

Lineas de esos ficheros de Dist sin equivalente en el repo (cloc):

| Lenguaje | Ficheros | Blancos | Comentarios | Codigo |
|---|--:|--:|--:|--:|
| JSON | 62 | 36 | 0 | 30.417 |
| Python | 33 | 2.786 | 5.227 | 10.200 |
| JavaScript | 6 | 1.429 | 1.328 | 9.636 |
| HTML | 5 | 945 | 234 | 8.176 |
| R | 45 | 1.587 | 1.466 | 5.500 |
| Markdown | 9 | 1.670 | 0 | 4.433 |
| Julia | 21 | 586 | 848 | 3.946 |
| Text | 3 | 31 | 0 | 98 |
| XML | 1 | 7 | 1 | 33 |
| **Total (todos los lenguajes cloc)** | 185 | 9.077 | 9.104 | 72.439 |
| **Solo lenguajes de programacion/marcado de UI** (sin Markdown, YAML, JSON, XML, CSV) | 110 | 7.333 | 9.103 | 37.458 |


## T15. Ficheros del repo por categoria

| Categoria | Ficheros |
|---|--:|
| A | 655 |
| C | 390 |
| E | 303 |
| T | 312 |
| X | 2.092 |

Ficheros del conjunto (A, C, T, E) con cambios locales sin commit respecto de HEAD: 0

## 4. Lectura de las tablas

### 4.1 Binarios distribuidos (d)

cloc no cuenta binarios. Los 5 construidos y los instaladores están en T9. Estado en `C:\NEVEN` (los más recientes, solo lectura): `NEVEN64.xll` 2.635.264 bytes, `NEVENRibbon.dll` 397.312, `ControlR.exe` 1.570.304, `ControlJulia.exe` 1.341.952, `ControlPython.exe` 1.277.440; suman 7.222.272 bytes. Los de `Dist\` suman 7.036.416 bytes y son de otra compilación.

Otros ficheros distribuidos que cloc no cuenta: T3 (propio: 24 `.xlsx` y 18 `.xlsm` de ejemplos, 14 `.png`, 1 `.tlb`; en total 71 ficheros y 18.686.934 bytes) y T8 (terceros: 21 PDF de referencias de R, 5.158.331 bytes).

### 4.2 Pruebas (b)

T4 y T5. En lenguajes de programación son 24.499 líneas de código; los CSV de datos de prueba añaden 2.542 más (27.361 en total). No se distribuyen. Ojo: `src\startup\test_rag_queries.py` está en `startup` y sí se instala (lo trae `C:\NEVEN\startup`); se contó dentro de A porque se distribuye.

### 4.3 Terceros (c)

T6 y T7. Todo lo que está en C tiene origen externo o generado, con el detalle de 1.3. Solo el catálogo y los PDF se instalan como ficheros; json11, protobuf, `Include` y `OfficeTypes` van dentro de los binarios (o solo ayudan a compilar).

### 4.4 Duplicación skills/vendor

T13. Ocho ficheros de `skills\neven-crear-funcion\scripts\vendor` repiten originales: seis están en `src\scripts` (más `excel_visibility.h` en `src\Core\include` y `registro_reglas.json` en `src\tests\data`); `LEEME.md` no tiene copia. Los originales de `src\scripts` están en E (no se distribuyen) y `excel_visibility.h` está en A2. La copia de `skills` está en E; no se suma dos veces.

### 4.5 Distribuido sin equivalente en el repo (T14)

Contra `Dist\`: de 699 ficheros en subcarpetas, 171 son idénticos a un fichero de A, 327 a uno de C (el catálogo), 192 no tienen equivalente idéntico en el repo. De esos 192, cloc cuenta 185 con 72.439 líneas de código (37.458 en lenguajes de programación). Lista completa: `dist_sin_equivalente_en_repo.txt`. Corresponde a versiones locales de `C:\NEVEN` que no están versionadas o difieren del repo (89 en `functions`, 39 en `docs`, 24 en `TaskPane`, 21 en `startup`). No se suman a A: el repo no los contiene y habría que versionarlos para que el conteo del repo y el de lo distribuido coincidan.

### 4.6 Método anterior frente a cloc (e)

El conteo del 22-12 era "líneas no vacías de `git ls-files src`, con comentarios, sin external, vendor, Include, OfficeTypes, PB generados, docs, ejemplos, galería ni min.js": producto aprox. 131.800 y pruebas aprox. 28.600 (cifras del CHAT.md). El script reproduce ese método en T12 (con un mapeo de extensiones aproximado): 134.420 de producto y 28.741 de pruebas. La diferencia con las 131.800 originales (2.620) viene del mapeo de extensiones y de exclusiones que no se pueden reconstruir exactamente; no se intentó ajustarla.

La tabla T12b compara, por lenguaje, ese método con cloc sobre A + E (los mismos ficheros de `src` sin pruebas ni terceros, sumando código y comentarios). PowerShell, CSS, CMake y Protobuf coinciden al número (la diferencia es 0 o 1). Las diferencias restantes tienen causas identificadas:

- Python +3.083, JavaScript +1.975, HTML +1.861, Julia +1.191 y R +659: el signo coincide con ficheros que el método anterior excluía y que A + E incluye (libreria\EJEMPLOS, 
even-docs.html y otros de src\docs, TaskPane\deprecated, copias de skills\...\vendor). No se verificó fichero a fichero.
- C++ −535: src\Common\json11 (883 líneas de código y comentarios) está en C y no en A + E; el método anterior lo contaba. El resto de la diferencia no se desglosó. Los .def (5.975 líneas) y .rc aparecen en cloc como lenguajes aparte y no entran en esta fila.
- Diferencia de definición: el método anterior suma líneas no vacías (código más comentarios); cloc distingue código, comentarios y blancos. La cifra comparable con "no vacías" es código + comentarios.
- Diferencia de alcance: el método anterior era "producto en src". Aquí A es solo lo que distribuyen los instaladores, y E es lo demás.

Cifras equivalentes con cloc: lo distribuido, en lenguajes de programación, son 94.064 líneas de código más 24.375 de comentarios, es decir 118.439 líneas no vacías. Al incluir datos y documentación el código llega a 185.185.

## 5. Ficheros de esta carpeta

| Fichero | Contenido |
|---|---|
| `Contar-NEVEN.ps1` | Genera listas, llama a cloc, agrega y escribe `tablas.md` |
| `informe.md` | Este informe |
| `tablas.md` | Tablas T0 a T15 (salida del script) |
| `grupos.csv` | Fichero, categoría y grupo (todo `git ls-files`) |
| `listas\*.txt` | Entrada de `cloc --list-file` por categoría (`A_`, `C_`, `T_`, `E_`, `D_`) |
| `cloc\*.txt`, `cloc\*.csv`, `cloc\*_por-fichero.csv` | Salidas crudas de cloc por categoría |
| `dist_sin_equivalente_en_repo.txt` | Ficheros de `Dist\` sin equivalente idéntico en el repo |

## 6. Comandos exactos

```powershell
# Regenerar todo (desde cualquier carpeta; usa el cloc de winget si no esta en PATH)
powershell -NoProfile -ExecutionPolicy Bypass -File F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\conteo-cloc\Contar-NEVEN.ps1

# Lo que ejecuta por categoria A, C, T y E (rutas relativas a la raiz del repo)
cloc.exe --list-file=<lista> --skip-uniqueness --quiet --out=<salida>.txt
cloc.exe --list-file=<lista> --skip-uniqueness --quiet --csv --out=<salida>.csv
cloc.exe --list-file=<lista> --skip-uniqueness --quiet --by-file --csv --out=<salida>_por-fichero.csv
```

El script no modifica el código ni toca `C:\NEVEN`, Excel, Studio ni procesos `Control*`. Solo lee `git ls-files`, los ficheros del repo y (si existe) `src\Install\Dist`.
