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
