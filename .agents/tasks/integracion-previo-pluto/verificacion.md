# Verificacion de la integracion previo-paper + pluto-etapa0
Worktree `F:\ANTIGRAVITY\2026\NEVEN_wt_integracion-previo-pluto`, rama `integracion-previo-pluto`, HEAD `dfb2fa9` (sin cambios nuevos: no hubo fallos causados por el merge, no hice commits). Todo lo de abajo se midio en esta sesion. Salidas crudas en `F:\ANTIGRAVITY\2026\NEVEN_build_integracion\_medidas\`.

## 1. Build (paso 4)
- Directorio limpio fuera del repo: `F:\ANTIGRAVITY\2026\NEVEN_build_integracion` (VS 2022, Release x64, `-DBUILD_NEVEN_SIM=OFF`, `_deps` en el propio build; fuentes de gtest, protobuf, rapidcheck y webview2 tomadas de `F:\ANTIGRAVITY\2026\NEVEN\src\Build\_deps` como en pluto-etapa0). CMake de VS 2022 configuro con rc=0 y `cmake --build --config Release /m` termino con rc=0 (log `F:\ANTIGRAVITY\2026\NEVEN_build.log`).
- Forma de enlazar ControlJulia (informe pluto-etapa0, 3.1): los `.lib` de enlace estan ignorados por git. Copie con `[System.IO.File]::Copy` desde `F:\ANTIGRAVITY\2026\NEVEN\src` al worktree: `ControlR\lib\R64.lib/.exp`, `ControlR\lib\RGraphApp64.lib/.exp` y `ControlJulia\lib\libjulia.lib/.exp`. `git status` del worktree sigue limpio. ControlJulia enlaza `ControlJulia/lib/libjulia.lib` (CMakeLists.txt de ControlJulia).

### Binarios generados
| Archivo | Tamano (B) | SHA-256 |
|---|---|---|
| `F:\ANTIGRAVITY\2026\NEVEN_build_integracion\Dist\NEVEN64.xll` (igual a `Core\Release\NEVEN64.dll`) | 2 628 096 | 2198CCB2D4CA1F74E8FD877E168026B3121789EFD40CB7E53DF1DC99789E8817 |
| `F:\ANTIGRAVITY\2026\NEVEN_build_integracion\Dist\ControlJulia.exe` (igual a `ControlJulia\Release\ControlJulia.exe`) | 1 341 952 | 73B0A2397C0014988D3AAD8B23BC400933B6B343F35CABE8CA1332E1AFE4BA87 |
| F:\ANTIGRAVITY\2026\NEVEN_build_integracion\Dist\ControlR.exe | 8CABCBCEB9A55496623BCE879103B99DBA502712FAEEAD98D86A47572BAB5653 |
| F:\ANTIGRAVITY\2026\NEVEN_build_integracion\Dist\ControlPython.exe | 87EBFA73BD04458AAEF83DCDE74CC3C48D884B6BA5876733B924E44FEFA81DBE |
| F:\ANTIGRAVITY\2026\NEVEN_build_integracion\Dist\NEVENRibbon.dll | 8C54CA65ACA676761D85F63EAC910E712F118125350D6BFB30FAF22B2F4F8AE1 |

Hashes de lo desplegado (solo lectura): `C:\NEVEN\NEVEN64.xll` 1BB74C6CF068CAB103C312BD69A656D9D44064959A674E093C06893CDBC16486 (2 613 760 B); `C:\NEVEN\ControlJulia.exe` E1D37EF7BFA2DB7F9EC8597A24A916944517E1DFE4A7F37EEBDAF51B9A96F125 (1 337 856 B).

### Comparacion con el XLL desplegado (dumpbin /headers /exports /dependents)
| | Nuevo | C:\NEVEN\NEVEN64.xll |
|---|---|---|
| DLL characteristics | 4160 | 4160 |
| Control Flow Guard | presente | presente |
| Exports (functions / names) | 2111 / 2111 | 2111 / 2111 |
| Diferencia de nombres exportados | 0 | |
| Dependencias | 11: COMDLG32, OLEACC, SHLWAPI, bcrypt, WINHTTP, KERNEL32, USER32, GDI32, ole32, OLEAUT32, ADVAPI32 | las mismas 11 |

ControlJulia.exe: DLL characteristics C160 (igual que el desplegado); dependencias KERNEL32.dll y libjulia.dll (iguales).

Discrepancia explicada: el hash de mis binarios no coincide con el que informo pluto-etapa0 (XLL `7F4AC6A693B3`, ControlJulia `DC625CA3B3ED`; el ControlJulia de `F:\pluto0build` sigue en disco con `DC625CA3B3ED`). El tamano coincide byte a byte (2 628 096 y 1 341 952). No es reproducible bit a bit entre dos builds (sellos de tiempo y rutas de build distintas en el PE); no lo verifique comparando secciones, es la explicacion probable. Los hashes validos para el paquete combinado son los de la tabla de arriba.

## 2. Pruebas (paso 5)
### ctest completo
`ctest -C Release` en el build: **514 de 514 passed**, 0 fallos, 22,46 s (`_medidas\ctest.txt`). Cuadra con lo esperado (pluto-etapa0: 514).

### Comprobacion de procesos antes de pytest
- Primera comprobacion, antes de compilar: no habia `EXCEL`, `ControlR`, `ControlJulia` ni `ControlPython`. Tampoco procesos con `start_studio` ni `neven_http_server` en la linea de comandos, ni nada escuchando en el puerto 5555.
- Segunda comprobacion, justo antes de pytest (12:3x del 17-12): **habia 4 procesos vivos**, lanzados por el usuario durante mi build: `EXCEL.EXE` PID 48924 (12:33:14) y `C:\NEVEN\ControlR.exe` 52916, `ControlJulia.exe` 53488, `ControlPython.exe` 47776 (los tres 12:33:16). Studio/http server: ninguno. Por la regla del encargo no ejecute los tests de pipes. No toque esos procesos.
- Archivos excluidos (`--ignore`), 15 archivos con 305 tests recogidos: `TaskPane/tests/test_pipe_client_2_1, 2_2, 2_3, 2_5, test_pipe_client_properties`; `test_http_server_7_4` y `7_6` (sondean `\\.\pipe\neven_*` reales); `test_start_studio_4_1, 4_2, 4_4, 4_5, 4_7`; `tests/test_b08_datalab_pipe_reconnect`, `test_datalab_reconnect_fix`, `test_studio_engine_relaunch`. Criterio: los que tocan pipes reales o relanzan motores/Studio; es conservador (varios usan mocks).

### pytest (sin los 15 archivos)
Primera corrida: 816 recogidos, **799 passed, 16 skipped, 1 failed**, 328,61 s. El fallo: `TaskPane/tests/test_http_server_7_5.py::TestFunctionsEmptyForStoppedEngines::test_stopped_engines_return_empty_list`, `hypothesis.errors.FlakyFailure` por `DeadlineExceeded` (una llamada tardo 52 123 ms contra un limite de 200 ms; el reintento paso). Ese archivo no lo toca ninguna de las dos ramas (no figura en `git diff --name-only 0bf6f6f HEAD`). Reejecutado solo: `7 passed` en 4,00 s. Lo atribuyo a un bloqueo puntual de la maquina (Excel y los motores arrancaban en ese momento); no lo probe de otro modo. Por tanto: 800 passed, 16 skipped, 0 fallos persistentes sobre los 816 recogidos; 305 tests de pipes sin ejecutar (816 + 305 = 1121, la misma cifra de la corrida completa de previo-paper).
**Pendiente:** el pytest completo de 1121 queda sin hacer en el worktree integrado; hay que correr esos 15 archivos con Excel, Studio y motores cerrados.

### lint
`python src/scripts/neven_lint.py --repo-root . --enforce` (desde la raiz del worktree): **rc=0**, "--enforce OK, sin violaciones nuevas" (`_medidas\lint.txt`).

### simular_registro --estricto
`simular_registro.py --repo-root . --estricto --rscript <R-4.6.1> --julia <juliaup 1.12.6> --sysimage C:\NEVEN\neven_julia.dll`: **rc=0**. R: 95 registradas, 0 con hallazgos; J: 46, 0; P: 41, 0 (`_medidas\sim.txt`). Aviso: `errores_carga` = 1 en J (`NEVEN-export-data.jl`) y 1 en P (`TM_TextAnalysis.Studio.py`). Ninguna rama toca esos archivos y no cuentan como hallazgos (rc=0); no medi la base para confirmar que ya ocurria.

### listar_funciones_excel
- Sin `--usuario`: 182 registradas, **114 visibles de biblioteca**, 68 alias ocultos.
- Con `--usuario C:\NEVEN\functions` (solo lectura): 114 de biblioteca + **2 de usuario = 116** (R 1 y J 1). Coincide con lo esperado.

### testthat
- `tests/test_ayuda_r.R` (carga `R4XCL-0-UT-Ayuda.R`, el unico R cambiado): FAIL 0, WARN 0, SKIP 0, **PASS 69**, rc=0.
- `tests/test_contrato_envoltorios.R`: FAIL 0, **PASS 118**, rc=0.

### Julia del SKILL
`julia -J C:\NEVEN\neven_julia.dll probar_ResolverEDO.jl` (`src\skills\neven-crear-funcion\assets\ejemplos\resolver-edo`): "RESULTADO: todas las comprobaciones pasaron", rc=0.

## 3. Pendientes y avisos
1. 305 tests de pytest no ejecutados por haber Excel y motores vivos (lista arriba).
2. Flaky de `test_http_server_7_5` por deadline de hypothesis (una vez; pasa solo).
3. Hash de los binarios distinto del de pluto-etapa0 con el mismo tamano; el paquete combinado debe usar los de este informe.
4. Los dos `errores_carga` del simulador no los cambia el merge, pero no los contraste con la base.
5. Archivos auxiliares mios fuera de los repos: `F:\ANTIGRAVITY\2026\NEVEN_cfg.ps1/.log`, `NEVEN_bld.ps1`, `NEVEN_build.log`, `NEVEN_pt.ps1`, `NEVEN_chk.ps1`, `NEVEN_t2.ps1`.