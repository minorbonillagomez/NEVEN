# Diagnostico: caida de ControlJulia.exe al arrancar Excel

Worktree de lectura: `.worktrees/controljulia-crash` (rama `controljulia-crash`, `c29b351`). No se edito codigo, no se toco `C:\NEVEN` (solo lectura) ni los procesos de produccion. Todas las pruebas usaron el pipe `neven_julia_test` y un `ControlJulia.exe` propio que se cerro al terminar.

## Causa raiz

ControlJulia muere por un acceso a puntero nulo propio, no por el Zombie cleanup.

1. Al cargar el Ribbon, `OnConnection` (`src/Ribbon/ribbon_connect.cc` 119-132) llama a `SetPointers`; como el XLL aun no esta cargado hace `RegisterXLL` (xlAutoOpen completo) y despues vuelve a llamar a `SetPointers`. Eso ejecuta `RJ2XCL_Engine::SetPointers` (`src/Core/src/rj2xcl.cc` 117-131), que manda `install-application-pointer` a cada motor conectado (`language_service.cc` 211-220). Ocurre justo despues de `NEVEN: Init complete`.
2. ControlJulia traduce esa llamada de sistema a la funcion Julia `RJ2XCL.InstallApplicationPointer` (`src/ControlJulia/src/control_julia.cc` 152-158).
3. `startup.jl` define `module NEVEN` y el alias `const RJ = NEVEN` (lineas 1 y 386). No existe ningun `RJ2XCL` en `Main` (verificado en `C:\NEVEN\startup\startup.jl`, identico al del repo).
4. `ResolveFunction` (`src/ControlJulia/src/julia_interface.cc` 564-580) hace `jl_get_global(Main, :RJ2XCL)`, que devuelve `NULL`, y luego `jl_get_global((jl_module_t*)NULL, :InstallApplicationPointer)`: desreferencia un modulo nulo. La llamada esta fuera de `JL_TRY` (`JuliaCall`, linea 1054), asi que Julia termina el proceso con codigo 1, sin informe WER.
5. La reconexion de `LanguageService::Call` (`language_service.cc` 617-654) relanza ControlJulia pero no vuelve a enviar el puntero de aplicacion. Por eso el proceso relanzado sobrevive y el sintoma `#VALOR!` desaparecio tras 8a8bc81, aunque la caida inicial sigue ocurriendo en cada arranque de Excel.

## Reproduccion

Script: `repro_xll_sequence.py` (lanzador `run-repro.ps1`). Emula la secuencia del XLL: conecta el pipe principal y el `-CB`, envia `startup.jl` con `wait=false` y `code.startup=true`, hace `read-source-file(path, true)` de cada `C:\NEVEN\functions\*.jl` y `list-functions`, y con `--app-pointer` envia `install-application-pointer`. Tambien lee `<pipe>-STDOUT` y `<pipe>-STDERR`. Entorno: `PATH` con el bin de juliaup delante y `RJ2XCL_HOME=C:\NEVEN\`, como hace el XLL.

```powershell
$o='F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\controljulia-crash'
$env:OUTNAME='repro-run5-notify.txt';             powershell -NoProfile -File $o\run-repro.ps1 --watch 30 --notify
$env:OUTNAME='repro-run6-apppointer.txt';         powershell -NoProfile -File $o\run-repro.ps1 --watch 15 --notify --app-pointer
$env:OUTNAME='repro-run7-apppointer-stderr.txt';  powershell -NoProfile -File $o\run-repro.ps1 --watch 10 --notify --app-pointer
$env:OUTNAME='repro-run8-control-alias.txt';      powershell -NoProfile -File $o\run-repro.ps1 --watch 15 --notify --app-pointer --alias
```

| Ejecucion | Secuencia | Resultado |
|---|---|---|
| `repro-run1/2.txt` (`repro.ps1`) | solo conexion de pipes, 40 s | vivo a los 40 s |
| `repro-run4.txt`, `repro-run5-notify.txt` | startup + 11 `.jl` + `list-functions` | vivo a los 30 s (`array length 57`) |
| `repro-run6-apppointer.txt` | lo anterior + `install-application-pointer` | `t=3.31 install-application-pointer FAILED: (109, 'ReadFile', ...)`, `t=3.45 *** ControlJulia EXITED code=1 (0x1)` |
| `repro-run7-apppointer-stderr.txt` | igual, con lectura de STDOUT/STDERR | `t=3.53 EXITED code=1`; el STDERR de Julia no muestra nada antes de la salida |
| `repro-run8-control-alias.txt` (control) | igual, pero antes se ejecuta `const RJ2XCL = NEVEN` | `install-application-pointer FAILED: PipeClientError: julia exception` (excepcion Julia capturada, `* CATCH [JC]` en el log) y el proceso sigue vivo a los 15 s |

El control aisla la causa: con el mismo flujo, cambiar solo la existencia del modulo `RJ2XCL` convierte la muerte (codigo 1) en una excepcion capturada.

Ultimas lineas de `%TEMP%\controlcontroljulia.log` en la ejecucion que muere (run6): `[INFO] read source: ...functions.jl` y `[INFO] array length 57`; no hay entrada de error porque el proceso termina dentro de `ResolveFunction`.

Eventos de Windows: `Get-WinEvent` Application de los ultimos 30 dias no tiene ningun `Application Error`/APPCRASH de ControlJulia; solo `AppHangXProcB1` (Excel colgado esperando a ControlJulia al cerrar, 26-11 y 27-11) y un `RADAR_PRE_LEAK_64`. Las muertes reproducidas hoy tampoco generaron eventos. Esto encaja con una salida de Julia con codigo 1 y no con una excepcion no controlada del SO.

## Evidencia en produccion (`C:\NEVEN\neven.log`)

Extractos en `windows.txt`, `lifecycle-events.txt` y `neven-1934-1945.txt`. El mismo patron aparece en cada arranque de Excel del 26-11 al 28-11, por ejemplo el de 28-11 19:34:48:

```
19:34:48 xlAutoOpen called
19:34:48 Zombie cleanup: killed orphaned ControlR/Julia/Python processes
19:34:48 StartChildProcess: "C:\NEVEN\\ControlJulia.exe" -p RJ2XCL2-PIPE-J-133024
19:34:48 Pipe connected OK! Language: Julia ...
19:34:50 Callback thread started for Julia / Connected to callback pipe
19:34:53 NEVEN: Init complete - all functions registered during xlAutoOpen
19:34:53 WebView2 environment created successfully
19:34:53 ERR in GORE: 109
19:34:53 Callback pipe broken, attempting to reconnect...
19:34:54 Callback pipe reconnect failed: 2
```

`GORE 109` es `ERROR_BROKEN_PIPE` en el pipe de callback; `reconnect failed: 2` indica que el pipe `-CB` ya no existe, es decir, que el proceso desaparecio. Mas tarde, la primera llamada `J.` relanza ControlJulia con el mismo nombre de pipe (`12:16:04`, `17:40:50`, etc.). Los arranques de 27-11 17:57:39 y 28-11 12:20:16 muestran exactamente la misma secuencia. El registro de ControlJulia (`%TEMP%\controlcontroljulia.log`) se abre con `CREATE_ALWAYS` y lo sobrescribe cada relanzamiento, por lo que no conserva la instancia que murio.

## Como se distingue del Zombie cleanup

- El codigo de salida no sirve: `taskkill /F` tambien termina con codigo 1 (es el "exited with code 1" que vio Studio).
- Orden y tiempo: el Zombie cleanup (`rj2xcl.cc` 448-465) espera a cada `taskkill` y se registra ANTES de `StartChildProcess` en el mismo segundo; el ControlJulia nuevo arranca despues y conecta su pipe. La muerte llega 5-6 s mas tarde, coincidiendo con `Init complete` y el segundo `SetPointers` del Ribbon. Ningun otro codigo del repo mata ControlJulia por nombre (busqueda de `taskkill`/`TerminateProcess`: solo el Zombie cleanup, `Shutdown` y Pluto por PID de puerto).
- En la reproduccion no hay Excel, XLL ni `taskkill`, y el proceso muere 0,14 s despues de recibir `install-application-pointer`. Sin esa llamada vive indefinidamente, y con el alias `RJ2XCL` sobrevive.

## Descartado

- Sysimage `neven_julia.dll`: la version coincide (`1.12.6`), carga en todas las ejecuciones y el proceso funciona hasta recibir el puntero. No hay que reconstruirlo.
- `startup.jl` y `functions\*.jl`: se cargan sin error (solo avisos de metodos redefinidos en `J4XCL-MT-Matematicas.jl`).
- Zombie cleanup / taskkill del XLL: ver la seccion anterior. No hace falta tocarlo.
- Pipes `stdout`/`stderr` con nombre global compartido por ControlJulia y ControlPython (`control_julia.cc` 613/616, `control_python.cc` 540/543): es un riesgo de cruce, pero no interviene aqui (los dos procesos crean sus instancias en momentos distintos y la caida se reproduce con un solo proceso).

## Arreglo propuesto (solo `ControlJulia.exe`; sin sysimage ni XLL)

1. `src/ControlJulia/src/julia_interface.cc`, `ResolveFunction`: en el bucle de nombres con punto, devolver `jl_nothing` si un elemento intermedio es `NULL` o no es un modulo (`jl_is_module`), y si el resultado final es `NULL`. `JuliaCall` ya trata `jl_nothing` devolviendo sin resultado. Protege tambien las demas llamadas a `ResolveFunction` (linea 872 y cualquier `J.` con un nombre con punto cuyo modulo no exista).
2. No cambiar el nombre `RJ2XCL.InstallApplicationPointer` en este arreglo. Con el punto 1, `install-application-pointer` pasa a ser un no-op, que es lo que ya tiene hoy la instancia relanzada (la que el usuario usa con exito). Corregirlo a `NEVEN.InstallApplicationPointer` seria un cambio de comportamiento: el argumento llega como `com_pointer` (array Julia, `VariableToJlValue` linea 55), no como `UInt64`, asi que daria `MethodError`; y si llegara a crear `EXCEL` podria hacer callbacks COM desde el hilo de `SetPointers`. Queda como decision aparte.
3. Verificacion: compilar `ControlJulia` y ejecutar los tests existentes; despues repetir `run-repro.ps1 --notify --app-pointer` contra el `ControlJulia.exe` nuevo del build (no el de `C:\NEVEN`) y comprobar que sigue vivo. El despliegue en `C:\NEVEN` lo hace la sesion principal.
