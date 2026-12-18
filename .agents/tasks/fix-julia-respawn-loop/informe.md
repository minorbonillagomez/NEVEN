# fix-julia-respawn-loop: informe

Rama: worktree `NEVEN_wt\fix-julia-respawn-loop` (base master bcd4ef9). No se desplegó nada, no se copió a C:\NEVEN, no se tocó Excel, Studio ni los procesos Control*.

## Causa raíz

Todo el relanzamiento vive en `LanguageService` (`src/Core/src/language_service.cc`). Hay cuatro defectos que se combinan.

1. **El guard de reintento es local a cada `Call()`.** `Call()` declaraba `bool reconnected = reloading_;` y, ante `ERROR_BROKEN_PIPE`/`ERROR_NO_DATA` (109), hacía `Connect()` (lanza un hijo nuevo), `Initialize()` y `goto retry`. `Initialize()` envía `startup.jl` a través de `Call()`, y esa llamada anidada arranca con su propio `reconnected = false`. Cada nivel puede lanzar otro hijo, y nada cuenta cuántos se lanzaron. El único tope, `maxRetries`, solo limita las iteraciones de un mismo `Call()`.
2. **El `WriteFile` del script de arranque bloquea hasta que el hijo muere.** `startup.jl` pesa unos 13.6 KB y el buffer del pipe es de 8 KB (`kPipeBufferSize`). `ControlJulia.exe` crea los pipes y espera la primera conexión antes de `JuliaInit()`, así que `Connect()` tiene éxito de inmediato. Mientras Julia carga `neven_julia.dll` (cache fría) o falla (depot vacío), nadie lee el pipe y `GetOverlappedResult(..., TRUE)` espera sin límite. Cuando el hijo muere, el pipe se rompe (109) y se vuelve al punto 1. Eso explica el ritmo de ~1 lanzamiento por segundo (346 entre 09:12 y 09:19 del 18-12; 93 en 2 minutos con `JULIA_DEPOT_PATH=F:\temp\depot_vacio`). Con el depot vacío el hijo muere antes de que Julia escriba en el depot, por eso `F:\temp\depot_vacio` nunca se crea.
3. **Un hilo de callback nuevo por cada `Initialize()`.** `Initialize()` lanzaba siempre `_beginthreadex(CallbackThreadFunction)`. Todos abren el mismo pipe `<pipe>-CB`. El hilo anterior, al romperse el pipe, espera 500 ms y reabre el pipe del hijo nuevo, y el hilo nuevo intenta lo mismo. El segundo `CreateFile` recibe `ERROR_PIPE_BUSY` (231) y el hilo termina con "Callback pipe reconnect failed: 231". Los 109 ("ERR in GORE: 109") son los hilos viejos al morir cada hijo. Por tanto 231 y 109 son síntomas del bucle, no su origen.
4. **`Connect()` no comprobaba si había un hijo vivo.** Cualquier llamada directa (`ConnectLanguages`, `NevenBackgroundConnector`, `NEVEN_IniciarJulia`) lanzaba otro hijo aunque el anterior siguiera arrancando, con lo que dos hijos competían por los mismos nombres de pipe.

La hipótesis del CHAT.md ("carrera por carga lenta de neven_julia.dll") queda confirmada como disparador, pero lo que convierte un arranque lento o fallido en bucle infinito son los puntos 1 y 2.

## Cambios

| Archivo | Cambio |
|---|---|
| `src/Common/respawn_budget.h` (nuevo) | `RespawnBudget`: lógica pura de presupuesto y backoff, sin Win32. |
| `src/Common/Constants.h` | `kRespawnMaxLaunches`, `kRespawnBackoffBaseMs`, `kRespawnBackoffCapMs`, `kChildStartupWatchdogMs`. |
| `src/Core/include/language_service.h` y `src/Core/src/language_service.cc` | Presupuesto por servicio, `ReconnectChild()`, `ChildStillRunning()`, `ReleaseChild()`, `MarkUnavailable()`, un solo hilo de callback, límite de espera en la escritura del script de arranque. |
| `src/Core/src/basic_functions.cc` | `NEVEN_IniciarJulia` reinicia el presupuesto: es una acción explícita del usuario. |
| `src/tests/respawn_loop_tests.cc` (nuevo) y `src/tests/CMakeLists.txt` | 10 tests GTest. |

Comportamiento nuevo:

- `Connect()` es el único punto donde se lanza un hijo. Consulta el presupuesto, registra el lanzamiento y, si ya no quedan, marca el motor `Unavailable` y no lanza nada.
- `Call()` ya no tiene tres copias del bloque `Connect/Initialize/goto`: llama a `ReconnectChild()`. Una llamada anidada dentro de `Initialize()` (o de `LoadFunctionFiles`) nunca reconecta (`reconnected = reloading_ || reconnecting_`). Eso elimina la recursión.
- `ReconnectChild()` no lanza un segundo hijo mientras el primero esté vivo y dentro de la ventana de arranque (responde "<motor> is still starting"). Pasada la ventana lo termina y lo cuenta como lanzamiento fallido. Antes de cada relanzamiento espera el backoff.
- Al agotar el presupuesto: `health_status_ = Unavailable`, `connected_ = false`. `MapLanguageFunctions` devuelve lista vacía (no se registran las `J.*`), `LanguageManager::CallLanguage*` ya respondía "X is currently unavailable." para ese estado, y `NEVEN.Status` muestra "NO DISPONIBLE". R, Python y Excel siguen funcionando porque cada motor tiene su propio presupuesto.
- Una respuesta real de una llamada con `wait=true` que no sea el script de arranque devuelve el presupuesto a cero (`RecordHealthy`). Un hijo que murió horas después de funcionar tiene un presupuesto nuevo.

## Límites elegidos

| Parámetro | Valor | Justificación |
|---|---|---|
| Lanzamientos por motor | 4 (arranque + 3 relanzamientos) | `ConnectLanguages` ya hace 1 + 2 reintentos (3) y el reconectar de `Call` suma 1. Con 4 se cubre un fallo transitorio sin que un fallo permanente cueste más de 4 arranques de Julia. |
| Backoff antes del lanzamiento 2, 3, 4 | 1 s, 2 s, 4 s (tope 8 s) | Exponencial corto. El peor caso bloquea Excel unos 7 s de espera más el tiempo de cada intento. Antes eran 0 s de espera y sin tope. |
| Ventana de arranque (watchdog) | 180 s | El arranque sano más lento medido (depot vacío recompilando) es 80 a 86 s. 180 s es más del doble. Dentro de esa ventana el hijo no se reemplaza ni se mata. Un test fija que el watchdog sea al menos `2 x 86 s`. |
| Espera de escritura del script de arranque | 180 s (solo llamadas de arranque) | Evita el bloqueo indefinido del punto 2. Las llamadas normales no tienen este límite: un hijo ocupado calculando no debe matarse. |

Los límites son constantes en `Constants.h`. No se agregaron claves a `neven-config.json` (no se pidió).

## ControlR y ControlPython

Comparten la misma ruta. Solo existe un lugar que lanza hijos de lenguaje: `LanguageService::LaunchProcess` vía `StartChildProcess` desde `Connect()` (las demás llamadas a `CreateProcess` del repo son Quarto, Pluto, netstat y taskkill). R, Julia y Python son instancias de `LanguageService`, así que el presupuesto, el watchdog y `ReconnectChild` se aplican a los tres sin código específico. Diferencias:

- **ControlPython** no arranca el hilo de callback (el código ya lo omite), así que no sufre el defecto 3, pero sí los 1, 2 y 4.
- **ControlR** envía el script de arranque con `wait=true` y lee la respuesta, así que un R que muere durante el arranque llega por el bloque de lectura de `Call()` (el tercer sitio reemplazado). El tope de 4 lanzamientos lo cubre igual.

Los tests usan la clase real con un hijo simulado (servidor de Named Pipe), no están ligados a Julia. No hay un test por motor porque el código no distingue motor en esta ruta.

## Tests

`src/tests/respawn_loop_tests.cc`, 10 tests sin Excel ni Julia:

- `RespawnBudgetTest` (4): backoff 0/1/2/4 s con tope, 4 lanzamientos por defecto, `RecordHealthy` y `Reset`, y que el watchdog supere el arranque en frío.
- `RespawnLoopReproduction.LegacyLocalGuardRelaunchesUntilSomethingElseStopsIt`: modelo del flujo anterior (guard local, `Initialize` llama a `Call`). Solo termina por el tope artificial de 1000. El código anterior no se puede compilar junto al nuevo, por eso es un modelo y no una ejecución.
- `RespawnLoopTest` (5), con la clase real y un hijo simulado que muere con el cliente escribiendo el script de arranque (14 KB sobre un buffer de 4 KB), igual que `ControlJulia.exe` con depot vacío:
  - `ChildThatDiesAtStartupIsRelaunchedAtMostFourTimesThenUnavailable`: arranque más 25 llamadas posteriores dan exactamente 4 lanzamientos, backoffs `{1000, 2000, 4000}`, motor `Unavailable` y error "unavailable".
  - `NestedCallInsideInitializeNeverLaunchesAnotherChild`.
  - `ConnectItselfRefusesToLaunchOnceTheBudgetIsSpent`.
  - `ExplicitUserActivationStartsWithAFreshBudget`.
  - `SlowButAliveChildIsNeverReplacedInsideTheStartupWindow`: hijo vivo a 1, 60, 86 y 179 s no se reemplaza; pasados 180 s sí.

No hay test del hilo de callback único: depende de tiempos de hilo reales y se cubre con la prueba manual (buscar "reconnect failed: 231" en el log).

Resultado: `ctest -C Release` 524/524 (514 previos + 10 nuevos).

## Pruebas manuales en Excel (para el autor)

Requiere desplegar la DLL construida; eso lo hace el orquestador, no esta rama.

**A. Arranque normal**

1. Cerrar Excel y confirmar que no queda `ControlJulia.exe`, `ControlR.exe` ni `ControlPython.exe` en el Administrador de tareas.
2. Rotar o anotar el tamaño de `C:\NEVEN\neven.log` y abrir Excel.
3. El complemento debe cargar sin quedarse en ABRIENDO. En `neven.log`:
   - `Connect: Julia launch 1 of 4` aparece una sola vez (y lo mismo para R y Python).
   - No aparece `child lost, relaunch`, `Callback pipe reconnect failed: 231` ni `ERR in GORE: 109`.
   - `Callback thread started for Julia` aparece una vez.
4. `=J.ACP(` abre el autocompletado y `=NEVEN.J("Sys.BINDIR")` devuelve el `bin` de juliaup.
5. `=NEVEN.Status()` muestra los tres motores en OK.

**B. Depot vacío (reproduce el bucle de 6.3)**

1. Cerrar Excel y los procesos Control*.
2. Abrir una consola nueva y ejecutar: `$env:JULIA_DEPOT_PATH='F:\temp\depot_vacio'; & 'C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE'`.
3. Esperado: Excel abre y deja de estar en ABRIENDO en menos de un par de minutos (hasta 4 arranques de Julia con 1, 2 y 4 s de espera).
4. En `neven.log`:
   - Como máximo 4 líneas `Connect: Julia launch N of 4` y los backoffs 1000, 2000, 4000 ms (`relaunch 2 of 4 after 1000 ms`, etc.).
   - Una línea `Julia engine unavailable: launch budget exhausted`.
   - 0 líneas más de `StartChildProcess` para Julia después de esa (antes eran 93 en 2 minutos).
5. `=NEVEN.Status()` muestra Julia como NO DISPONIBLE y R y Python en OK. Una fórmula `=R(...)` o una de Python calcula con normalidad. Las `J.*` no aparecen registradas.
6. En la cinta, pulsar "Iniciar Pluto": debe mostrar el mensaje "Pluto ausente" (depot vacío, sin Pluto en `@pluto`) y no colgarse.
7. Cerrar Excel, borrar la variable `JULIA_DEPOT_PATH` de esa consola y repetir A. Si Julia debe volver a intentarse sin reiniciar Excel, usar `=NEVEN.iniciar.J()`: reinicia el presupuesto y permite hasta 4 intentos nuevos.

**C. Arranque lento sano (opcional)**: con el depot vacío pero con red y permisos de escritura (Julia recompila unos 80 a 86 s), Excel debe esperar sin relanzar nada. En el log, ningún `child lost`, y `still starting` solo si alguna llamada llega antes de que termine.

## Pendientes y riesgos

- No se probó contra un Julia real: la verificación es con hijo simulado y ctest. Las pruebas A y B de arriba son la comprobación real.
- La compilación completa (`ALL_BUILD`) falla en este worktree por falta de `ControlR\lib\R64.lib` y `ControlJulia\lib\libjulia.lib` (librerías de importación no versionadas). Solo se construyeron `rj2xcl_tests`, `controlpython_convert_tests` y `mock_engine_backend`. La DLL (`NEVEN64.dll`) sí compiló.
- Si la espera de 180 s para el script de arranque de Julia resulta corta en algún equipo, el valor se cambia en una sola constante.
- Ontología: no se violó ninguna invariante de P1/P3/P4. `INV-CR-02` (30 intentos x 100 ms para el pipe) sigue igual. Conviene que el autor decida si agrega una invariante nueva sobre el presupuesto de lanzamientos (no se editó la ontología).

## Paquete de despliegue

Carpeta: `.agents/tasks/fix-julia-respawn-loop/deploy` (`Deploy-NEVEN.ps1` con `-DryRun`, `-Aprobado`, `-Rollback`; `New-Manifest.ps1`; `manifest.json`). Solo se despliega `NEVEN64.xll`. `ControlJulia.exe` no cambia (ningun archivo de `src/ControlJulia` esta en el commit 930c848) y el script solo comprueba que el de produccion siga con el hash esperado.

| Archivo | Hash SHA-256 (12) en produccion hoy | Hash nuevo (12) |
|---|---|---|
| `NEVEN64.xll` | `2198CCB2D4CA` | `AB0CE4AA2D1F` |
| `ControlJulia.exe` | `73B0A2397C00` | sin cambio |

Origen del XLL nuevo: `src/Build/Core/Release/NEVEN64.dll` (`cmake --build --config Release --target NEVEN_Core`, ya actualizado respecto al commit 930c848), copiado byte a byte a `deploy/files/NEVEN64.xll`. Siguiendo la convencion de `integracion-previo-pluto`, el binario no se versiona (`*.xll` esta en `.gitignore`); `New-Manifest.ps1` lo regenera desde la DLL compilada.

Comprobaciones del script antes de copiar: `EXCEL.EXE` vivo (se niega en real), backup `C:\NEVEN_backup_respawn_<fecha>` verificado por hash, hashes de origen y destino iguales al manifiesto, archivo en uso, `DllCharacteristics` en PE+94 igual a `0x4160` y 2111 exports con nombre.

### Resultado de `Deploy-NEVEN.ps1 -DryRun` (rc=0, sin avisos)

```
== DRY RUN: no se modifica nada ==
[pe] NEVEN64.xll: DllCharacteristics 0x4160, 2111 exports: OK
[ok] ControlJulia.exe sin cambios, no se despliega (hash 73B0A2397C00)
[backup] C:\NEVEN\NEVEN64.xll -> C:\NEVEN_backup_respawn_20261218-1016\NEVEN64.xll
[copy] F:\ANTIGRAVITY\2026\NEVEN_wt\fix-julia-respawn-loop\.agents\tasks\fix-julia-respawn-loop\deploy\files\NEVEN64.xll -> C:\NEVEN\NEVEN64.xll  hash previo 2198CCB2D4CA  hash nuevo AB0CE4AA2D1F
DRY RUN completado: sin errores.
```

No se ejecuto `-Aprobado` ni se copio nada a `C:\NEVEN`. Falta la aprobacion del autor con Excel cerrado.