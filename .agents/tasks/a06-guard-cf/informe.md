# A-06: /guard:cf en el enlazado de NEVEN64.xll

Rama `a06-guard-cf` (worktree `.worktrees/a06-guard-cf`), commit `74d5f08`. No se tocó `C:\NEVEN`. Sin push.

## Cambio
- `src/CMakeLists.txt`: `add_link_options(/DYNAMICBASE /NXCOMPAT /CETCOMPAT /guard:cf)` (más un comentario). No se quitó ningún flag; `/MT` intacta (INV-BLD-01); `/GS /guard:cf` de compilación siguen (INV-BLD-02).
- `src/tests/build_verification_tests.cc` + `src/tests/CMakeLists.txt`: test nuevo `BuiltBinaryVerification.XllDllCharacteristicsHasGuardCfDynamicBaseNxCompat`. Lee los 2 bytes de DllCharacteristics (optional header, offset 70) del `NEVEN64` construido (`$<TARGET_FILE:NEVEN_Core>`, `add_dependencies` a `NEVEN_Core`), exige 0x0040, 0x0100 y 0x4000; se omite (GTEST_SKIP) si el binario no existe. Los tests de presencia de flag en CMakeLists (INV-TEST-01) siguen y pasan.

## Medición (valores leídos, no supuestos)
Construcción: Release x64, VS2022 (MSVC 14.44.35207), directorio `F:\a06build` (fuera del repo), dependencias FetchContent reutilizadas de `src\Build\_deps`. `Dist\NEVEN64.xll` es la copia del `NEVEN64.dll` de `NEVEN_Core` (hash idéntico).

| Dato | `C:\NEVEN\NEVEN64.xll` (antes) | Construido (después) |
|---|---|---|
| sha256 | 3419923f03b5390fc284201a0340a6c528e2a6ebb04c7faf4e0830b86f4d7c94 | 1b664de6538b8a7c673645f651bd954b363e6c56c1b80ab7d0bd396bb5c08467 |
| Tamaño | 2 572 288 | 2 590 208 (+17 920, tablas CFG) |
| DllCharacteristics | 0x0160 (Dynamic base, NX) | **0x4160** (+ Control Flow Guard) |
| Extended DLL characteristics | 0x1 (CET compatible) | 0x1 (CET compatible), **sin cambio** |
| Guard CF function table / count | 0 / 0 | presente / 0xD5F (3423) |
| Guard Flags | 0x00000100 | 0x10017500 |
| Time date stamp | 2026-11-26 12:43:31 | 2026-12-07 08:01:12 |

CETCOMPAT no se rompió: `dumpbin /headers` sigue mostrando "CET compatible" (extended DLL characteristics 0x1) en ambos.

## Exports y dependents (dumpbin, mismos criterios en ambos)
- Exports: 2111 nombres en cada binario, diferencia vacía. `xlAutoOpen`, `xlAutoClose`, `xlAutoFree12` y `xlAddInManagerInfo12` presentes en ambos.
- Dependents: 11 DLL en cada uno (advapi32, bcrypt, comdlg32, gdi32, kernel32, ole32, oleacc, oleaut32, shlwapi, user32, winhttp), diferencia vacía.
- Carga: `LoadLibraryW` en un proceso PowerShell aparte, de ambos binarios: handle válido y los 4 exports resueltos (`work\loadtest.ps1`). Es una prueba de carga en proceso, no dentro de Excel.

## ctest (sin Excel), `ctest -C Release --timeout 60` sobre el árbol completo (ALL_BUILD)
474/474 pasaron (27,3 s), incluido el test nuevo (#305) y los 4 `BuildVerificationTests`. Los tests conocidos como fallidos o colgados en la línea base (start_studio 4_4, http_server 6_5, 6_1/7_5/7_6, datalab_handler) aquí no fallaron ni se colgaron (probablemente por el entorno de ese momento); no se interpretan como regresión ni como mejora. El test nuevo no se ejecutó contra el binario antiguo, así que no se demostró que falle sin el flag; la lectura del PE sí se contrastó con dumpbin (0x4160 en el nuevo, 0x0160 en el antiguo).

## Alcance del XLL
El repo no versiona ningún XLL (`git ls-files` sin .xll/.dll), por lo que el paquete solo reemplaza `C:\NEVEN\NEVEN64.xll`. Las copias `src\Build\Dist`, `src\Install\Dist` citadas en la auditoría no están en git y no se tocan; `src\Build\Dist` se regenerará en la próxima construcción local.
Nota de procedencia: el XLL actual se construyó el 2026-11-26; el nuevo sale del HEAD del repo (7de83ed + este cambio). Los exports y dependents son idénticos, pero la diferencia de binario incluye también el código fuente posterior a esa fecha, no solo el flag. No se construyó un binario de referencia con el mismo HEAD sin el flag.

## Paquete de despliegue
`.agents\tasks\a06-guard-cf\deploy`: `Deploy-NEVEN.ps1` (`-DryRun`, `-Aprobado`, `-Rollback`, `-BackupDir`), `manifest.json`, `files\NEVEN64.xll`.
- Rechaza el despliegue y el rollback reales si `EXCEL.EXE` corre; exige `-Aprobado`.
- Comprueba el hash de origen y que el origen tenga GUARD_CF; copia con `[System.IO.File]::Copy`; backup en `C:\NEVEN_backup_<fecha>` con `SHA256SUMS.txt`; postcheck de hash y GUARD_CF en destino.
- Dry-run real contra `C:\NEVEN`: "cambiaria (0x0160 -> 0x4160)".
- Despliegue y rollback ejecutados solo en una copia de prueba (`F:\a06test`, script con rutas cambiadas): hash del destino pasa de 3419923f... a 1b664de6... y el rollback restituye 3419923f.... El despliegue real a `C:\NEVEN` NO se ha ejecutado.

## Riesgos
- Cargar con CFG dentro de Excel no está probado (sin Excel en este entorno). Con CFG, una llamada indirecta a una dirección no registrada termina el proceso (Excel). La carga en proceso aparte funcionó y NEVENRibbon.dll y NEVEN-SIM.xll ya llevan CFG; el riesgo residual son llamadas indirectas a código generado en tiempo de ejecución o a trampolines de terceros. Prueba mínima tras desplegar: abrir Excel, ver que el complemento carga, ejecutar `=R.ACP(...)`, `=J.ACP(...)` y abrir Studio/Visor.
- Excel debe estar cerrado (fichero en uso). Rollback: `.\Deploy-NEVEN.ps1 -Rollback -Aprobado`.

