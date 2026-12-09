# Informe jp-acp-07-12 — causa raíz (parte de diagnóstico)

Fecha de la evidencia: 07-12-2026. Solo lectura sobre `C:\NEVEN`; experimentos en `.agents\tasks\jp-acp-07-12\scratch\` (copia del log `neven.log.copy`, scripts `q*.ps1`, `run*.ps1`, `jl_exp.jl`).

## FALLO 1 — J.ACP devuelve #¿NOMBRE?

### Causa raíz (mecanismo, demostrado por log y código)
Excel solo registra funciones durante `xlAutoOpen`. En ese momento `LanguageService::MapLanguageFunctions` (`src/Core/src/language_service.cc:789-797`) hace `if (!connected_) return {};`. Si ControlJulia.exe muere en el primer arranque, Julia queda sin conectar, no se le pide `list-functions`, y no se registra ninguna `J.*`. El relanzamiento posterior (lo dispara el vigilante de archivos al llamar `ReadSourceFile` → `Call` → `Connect`, líneas 617-622) llega después de `RegisterFunctions`, y `UpdateFunctions` no se vuelve a ejecutar en esa sesión (`rj2xcl.cc:538-551` lo documenta). Julia queda viva y cargada, pero Excel no conoce `J.*`, de ahí `#¿NOMBRE?`.

### Evidencia (neven.log)
- Registros `J.*` por fecha: 03-12 = 70, 04-12 = 0, 07-12 = 0 (`R=88 P=39` en 04 y 07). Resumen por sesión (script `q3.ps1`): todas las sesiones del 26-11 al 03-12 09:34 tienen `JuliaOK` + `Jreg`; las dos únicas sesiones con fallo son:
  - `2026-12-04 10:30:54`: `10:31:03 [ERROR] Child process exited prematurely! Exit code: 1, Pipe: ...PIPE-J-1161864, Retries: 3`; relanzamiento `10:31:12`, `Pipe connected OK! Language: Julia ... Retries: 9`, `Callback thread started for Julia` 10:31:13.
  - `2026-12-07 17:24:16`: `17:24:26 StartChildProcess for Julia` → `17:24:27 [ERROR] Child process exited prematurely! Exit code: 1 ... Retries: 7`; `17:24:34 RegisterBasicFunctions started`, se registran R (88) y P (39); luego `17:24:34 StartChildProcess for Julia` → `Pipe connected OK! Language: Julia ... Retries: 3` → `Callback thread started for Julia`; a las 17:24:42-43 el vigilante carga los `.jl` (`File watch: matched ...J4XCL-AD-ACP.jl to Julia`). Cero líneas `Registered function ...: J.`.
- Sesión buena de referencia (03-12 08:35:48): Julia conecta en el primer intento (`Retries: 10`), `Callback thread started for Julia` 08:36:02, y `08:36:09` registra `J.ACP` (7 args), etc.
- Con Excel abierto ahora: `ControlJulia.exe` PID 2142580 (inicio 17:24:34, 1042 MB de memoria, sysimage cargada) vivo. Es el proceso del relanzamiento.

### No es el XLL con /guard:cf (A-06)
El fallo existe desde 04-12 10:30 con el XLL anterior (el XLL actual se desplegó el 07-12 08:01:12) y es idéntico en la sesión del 07-12 17:24 con el XLL nuevo. Ninguna sesión del 26-11 al 03-12 lo tiene.

### Qué se descartó (experimentos reales)
1. Contenido de los `.jl` de producción: `scratch\jl_exp.jl` con `julia.exe -J C:\NEVEN\neven_julia.dll` carga `startup.jl` y los 14 `.jl` (copias en `scratch\prod_copy`). Salida real: los 14 archivos `ok=true`, `ListFunctions devuelve 35 funciones`, incluye `ACP`, sin excepción (solo 4 WARNING de método sobrescrito en `functions.jl` y `J4XCL-MT-Matematicas.jl`). Por tanto `ListFunctions` no lanza ni vacía la lista; no hay falta de JSON3 (sysimage sin JSON3, `J4XCL-Visor.jl` ya no lo usa).
2. Arranque de ControlJulia con sysimage: copia de `ControlJulia.exe` ejecutada con `RJ2XCL_HOME=C:\NEVEN\`, con `JULIA_BINDIR` apuntando a `Programs\Julia-1.12.6\bin` (valor de entorno de usuario) y sin él: el proceso arranca, crea la pipe y queda vivo (log `Sysimage version OK (1.12.6)`, `Loading Julia sysimage`; 964 MB, 2 s de CPU). 8 lanzamientos seguidos con `CreateNoWindow` y PATH con Julia y R antepuestos: los 8 crearon la pipe en 59-128 ms y siguieron vivos.
3. No hay volcados de fallo ni eventos de Windows Error Reporting / Defender asociados a ControlJulia en 04-12 10:31 ni 07-12 17:24. `ControlJulia.exe` (28-11), `neven_julia.dll` y `neven_julia.version` (21-10, `1.12.6`), `neven-config.json` (26-11) y `neven-languages.json` (30-11) no cambiaron entre el 03-12 y el 04-12.

### Por qué sale con código 1: INCONCLUSO
No se pudo reproducir. Lo que sí está acotado:
- El código de salida 1 no sale de ninguna ruta del código de ControlJulia (`PROCESS_ERROR_*` son 100 y 101; no hay `exit(1)`). `taskkill /F` y `TerminateProcess(...,1)` producen código 1, pero el único `taskkill` del XLL corre antes del lanzamiento (`rj2xcl.cc:448-465`).
- El proceso muere antes de crear la pipe (7 y 3 sondeos con error 2 y luego código de salida), es decir en menos de ~1 s.
- Lo que cambió entre la última sesión buena (03-12 09:34) y la primera mala (04-12 10:30): despliegue de `J4XCL-AD-ACP.jl`, `J4XCL-ML-Avanzado.jl`, `J4XCL-Visor.jl` (mtime 03-12 10:14-10:20; se cargan después de conectar, no pueden matar el arranque), `juliaup.json` (03-12 10:15:47, `LastVersionDbUpdate`), recompilación de cachés `.ji` de stdlib en `Programs\Julia-1.12.6` y `.julia\compiled` (03-12 10:16-10:24, de ejecuciones de Julia durante las pruebas), reinicio de Studio (03-12 14:24). Ninguno tiene un vínculo demostrado con el exit 1.
- Observación de entorno: la variable de usuario `JULIA_BINDIR` apunta a `C:\Users\Minor Bonilla G\AppData\Local\Programs\Julia-1.12.6\bin` (instalación de abril), mientras el XLL antepone al PATH el Julia de juliaup (junio). `julia_interface.cc:531-541` pasa `JULIA_BINDIR` a `jl_init_with_image`. Con esa combinación ControlJulia funciona (experimento 2), así que es riesgo, no causa demostrada. Además `julia_home` (línea 532) no se inicializa antes de `GetEnvironmentVariableA`: si `JULIA_BINDIR` no existe, `strlen` lee basura (latente).
- El log hijo `%TEMP%\controlcontroljulia.log` mide 0 bytes (el del proceso vivo) y el del primer intento fue sobrescrito por el relanzamiento, así que no hay stderr del intento que falló.
- Hipótesis no probada: carrera de arranque (Julia se lanza justo después de la conexión de R, `ControlR` aún cargando). Para confirmarla hay que capturar el primer arranque (p. ej. activar el log del hijo con nombre único por intento).

### Cambio mínimo propuesto (corrige el síntoma sea cual sea la causa del exit 1)
Archivo `src/Core/src/LanguageManager.cc`, función `LanguageManager::ConnectLanguages` (líneas 35-41): tras `service->Connect(job_handle)`, si el servicio no quedó `connected()`, reintentar hasta 2 veces con `Sleep(500)` antes de pasar al siguiente (se llama antes de `InitializeConnectedLanguages`, carga de archivos y `MapFunctions` en `rj2xcl.cc:475-503`, así que el reintento se aplica antes del registro). Hace falta restablecer `health_status_` a `Healthy` si el reintento conecta (ya lo hace `Connect`). Test GTest con un `LanguageService` falso que falla el primer `Connect`. Requiere recompilar `NEVEN64.xll` y desplegarlo (Excel cerrado).

Cambios opcionales, fuera del mínimo: inicializar `julia_home` en `julia_interface.cc:532`; que `ControlJulia` use el `bin` de Julia del PATH antepuesto en vez de `JULIA_BINDIR` del usuario; un log del hijo por intento.

### Qué puede hacer el usuario hoy sin recompilar
Cerrar Excel por completo y abrirlo de nuevo no garantiza nada (el fallo se vio en 2 de 2 aperturas desde el 04-12). `=NEVEN.UpdateFunctions()` re-registra, pero el código fuente advierte que fuera de `xlAutoOpen` puede fallar (`rj2xcl.cc:545-551`). No se probó en este paso.

### Fuera de los archivos
No se requiere reinstalar paquetes de Julia ni regenerar la sysimage para este fallo (experimento 1 y 2).

## FALLO 2 — P.ACP «SetDatosX debe incluir el encabezado (D4)»

- El mensaje sale de `src/libreria/PYTHON/neven_contrato.py:63-64` (`_matriz_con_encabezado`), cuando todas las celdas de la primera fila son numéricas; es la regla D4 de `CONTRATO_FUNCIONES.md:33`. Python (`ad_acp.py`) y J (`J4XCL-0-Contrato.jl:57-60`) aplican la misma regla; ControlPython convierte las celdas fielmente (`python_interface.cc:43-94`).
- Fórmulas de la copia del libro (`R4XL-ACP.xlsx`, hash idéntico a la copia del repo, `ACP!A5/G5/M5`): `=R.ACP(DATOS!C1:F51,,B3,,DATOS!G1:G51,B2)`, igual para `J.ACP` y `P.ACP`. Esa copia sí incluye el encabezado (fila 1 = Murder, Assault, UrbanPop, Rape) y trae resultados guardados de P.ACP el 03-12.
- Aviso del usuario (notificación del 07-12): la fórmula que falló no tenía encabezados y ya está resuelto. **No se cambia código de Python.** El rechazo es el comportamiento correcto del contrato.

## Cambio implementado (rama `jp-acp-07-12`, worktree `.worktrees/jp-acp-07-12`)
- Commit `a1d1d98`: `LanguageManager::ConnectLanguages(job_handle, max_retries = 2, retry_delay_ms = 500)` (`src/Core/src/LanguageManager.cc`, `src/Core/include/LanguageManager.h`). Tras `Connect`, si el motor no quedo conectado, reintenta hasta 2 veces con pausa de 500 ms, salvo que el hijo siga vivo (`ProcessExitCode` = STILL_ACTIVE; caso de timeout de pipe, donde un segundo hijo chocaria en la misma pipe). Corre antes de `InitializeConnectedLanguages` y de `MapFunctions`, de modo que `J.*` se registra en el mismo `xlAutoOpen`. Se anadio `AddServiceForTesting` (solo para tests).
- Commit `e39c075`: cherry-pick de `74d5f08` (A-06, `/guard:cf`). Sin el, el XLL construido desde esta rama (DllCharacteristics 0x0160) quitaria el CFG que ya tiene el XLL de produccion (0x4160). El paquete lo rechaza si el origen pierde GUARD_CF.
- Limite: el cambio corrige el sintoma (J.* sin registrar) pero no la causa del exit 1 del primer arranque, que sigue sin demostrarse (ver arriba). Si el segundo arranque tambien muriera, no se registraria J.*; en la evidencia el relanzamiento conecto siempre al primer intento.
- Fallo 2: sin cambios de codigo (la formula del usuario no tenia encabezado).

## Tests
Build Release en `.agents/tasks/jp-acp-07-12/scratch/build` (cmake + MSBuild, VS 2022; ControlJulia no se compila en el worktree por falta de `libjulia.lib`, no se necesita).
- 3 tests nuevos en `src/tests/language_service_tests.cc`: `ConnectLanguages_RetriesWhenFirstConnectFails` (2 llamadas, conectado), `ConnectLanguages_GivesUpAfterMaxRetries` (3 llamadas), `ConnectLanguages_ConnectedFirstTimeIsNotRetried` (1 llamada). `LanguageServiceTest.*` + `*GuardCf*`: 8 pasan.
- Suite completa `rj2xcl_tests.exe`: 465 PASSED, rc=0 (antes del cherry-pick 464 sin el test de A-06). Log: `scratch/full_tests2.log`.
- No probado: arranque real en Excel con un hijo que muera (no hay forma de forzar el exit 1; requiere la prueba manual de abajo).

## Despliegue (no ejecutado)
Paquete `deploy/`: `Deploy-NEVEN.ps1`, `manifest.json`, `files/NEVEN64.xll` (+`SHA256SUMS.txt`). Solo se verifico con `-DryRun` y `-Rollback -DryRun`; no se ejecuto contra `C:\NEVEN` (Excel esta abierto y el orquestador despliega tras "Cerrado Excel").
- XLL nuevo sha256 `039458d6d3e939ab081b53338558d1668dc37cd784f45e54d807327cdce0523c`, DllCharacteristics 0x4160. XLL actual en `C:\NEVEN`: `1b664de6538b8a7c673645f651bd954b363e6c56c1b80ab7d0bd396bb5c08467`.
- Salvaguardas: exige `-Aprobado`, rechaza si corre EXCEL.EXE, backup `C:\NEVEN_backup_<fecha>` con `SHA256SUMS.txt`, copia con `[System.IO.File]::Copy`, verifica el hash destino, comprueba UTF-8 sin BOM (y ASCII en `.R`) si el manifest incluyera esos tipos, `-Rollback` restaura el ultimo backup o `-BackupDir`.
- Pasos: 1) usuario cierra Excel. 2) `.\Deploy-NEVEN.ps1 -DryRun`. 3) `.\Deploy-NEVEN.ps1 -Aprobado`. 4) abrir Excel y revisar `neven.log`: tras un eventual `Child process exited prematurely` debe aparecer `Pipe connected OK! Language: Julia` seguido de `Registered function N: J.`. 5) Rollback: `.\Deploy-NEVEN.ps1 -Rollback -Aprobado`.

## Fuera de los archivos (descrito, no ejecutado)
- Capturar la causa del exit 1: activar un log del hijo con nombre unico por intento y comprobar en la siguiente apertura de Excel con el fallo. Opcional: alinear `JULIA_BINDIR` del usuario (instalacion de abril) con el Julia de juliaup, e inicializar `julia_home` en `julia_interface.cc:532` (requiere recompilar ControlJulia, que no se puede construir en este worktree).
- No hace falta reinstalar paquetes de Julia ni regenerar la sysimage.