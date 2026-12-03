# Diagnóstico: defecto 2 (J.* da #VALOR! al abrir Excel) y clientes del puerto 5555 (defecto 1)

Worktree: `f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia` (HEAD 5fac7fd). No se modificó código, no hay commits y no se copió nada a `C:\NEVEN\`.

## 1. Causa raíz del defecto 2

### Mecanismo (VERIFICADO por lectura de código y por el log de producción)

1. ControlJulia.exe arranca en `xlAutoOpen` y termina unos segundos después de que el XLL acaba de inicializarse.
2. La siguiente llamada a Julia pasa por `LanguageService::Call`, que detecta la tubería caída y **relanza el proceso solo con `Connect()` + `Initialize()`**, es decir, solo con `startup.jl`:
   - `src/Core/src/language_service.cc:587-592` (`!connected_`)
   - `src/Core/src/language_service.cc:601-607` (fallo en WriteFile)
   - `src/Core/src/language_service.cc:615-621` (fallo en GetOverlappedResult)
   - `src/Core/src/language_service.cc:676-682` (fallo en la lectura)
3. Los ficheros de funciones del usuario (`C:\NEVEN\functions\*.jl`, entre ellos `J4XCL-ML-Avanzado.jl`, que define `ACP`) **solo se cargan en estos sitios**:
   - `RJ2XCL_Engine::Init`: `src/Core/src/rj2xcl.cc:478-497`, y otra vez en `FileWatchService::WatchDirectory(..., true)` en `rj2xcl.cc:508-510`.
   - `NEVEN_IniciarJulia` (`=NEVEN.Julia.Start()`): `src/Core/src/basic_functions.cc:1125` y siguientes. Esta función sale antes en `basic_functions.cc:1100-1104` ("Julia ya esta activa") porque `connected_` ya es true tras la reconexión automática, así que nunca llega a recargar.
4. El proceso Julia relanzado tiene el entorno de `startup.jl` pero no tiene `ACP`. Excel sigue teniendo `J.ACP` registrada desde `xlAutoOpen`.
5. `JuliaCall` no encuentra la función y retorna **sin escribir ni `result` ni `err`**: `src/ControlJulia/src/julia_interface.cc:1054-1055` (`if (!function_pointer || jl_is_nothing(function_pointer)) return;`).
6. Con una respuesta vacía, el XLL cae en la rama por defecto y devuelve `#VALOR!`: `src/Core/src/basic_functions.cc:252-255`.

Esto explica cada hecho que midió el usuario:

| Observación | Explicación |
|---|---|
| ControlJulia no está en marcha al abrir Excel y "arranca bajo demanda" después | Arrancó en xlAutoOpen y murió en segundos. El "arranque bajo demanda" es la reconexión de `Call` (punto 2). |
| `=NEVEN.Julia.Start()` → "Julia ya esta activa" | `connected_` es true tras la reconexión (`basic_functions.cc:1100`). |
| `=NEVEN.j("1+1")` → 2 | Es código suelto (JuliaExec) y no depende de los ficheros de funciones. |
| Recalcular J.ACP sigue en #VALOR! | `ACP` sigue sin definir en el proceso relanzado. |
| Recargar el XLL lo arregla | `Init` vuelve a cargar `functions\*.jl` (`rj2xcl.cc:478-510`). |

### Evidencia del log (`C:\NEVEN\neven.log`, VERIFICADO)

Sesión de las 11:21:03, la que coincide con el informe ("abrir Excel con el XLL nuevo"):

```
11:21:04 Pipe connected OK! Language: Julia, Pipe: \\.\pipe\RJ2XCL2-PIPE-J-79460
11:21:05 Callback thread started for Julia
11:21:07 RegisterBasicFunctions started      (36 funciones J.* registradas, J.ACP = 1097)
11:21:08 NEVEN: Init complete
11:21:09 [ERROR] ERR in GORE: 109 / Callback pipe broken   <- ControlJulia desaparece (109 = ERROR_BROKEN_PIPE)
11:21:23 StartChildProcess for Julia ... Callback thread started for Julia   <- reconexión desde Call(): no hay ningún read-source-file
```

Sesión de las 11:23:49 (recarga del XLL): ControlJulia no muere, y `%TEMP%\controlcontroljulia.log` (copia en `controlcontroljulia.1123.log`) muestra dos pasadas de `read source: C:\NEVEN\functions\*.jl`. Esa es la sesión en la que J.ACP funciona.

El mismo patrón (muerte en 1-5 s tras `Init complete`, luego una reconexión sin carga de ficheros) aparece en las sesiones de las 10:46:35 (reconexión a las 10:46:53) y de las 10:52:57 (reconexión a las 11:02:27). También aparece en la sesión de las **10:21:34, que usaba el XLL VIEJO** (NEVEN64.xll del 21/10/2026, hoy en `C:\NEVEN_backup_20261126-1045`): muerte a las 10:21:42, y relanzamiento a las 10:29:17 dentro de `Shutdown`, porque en esa sesión no se llamó a Julia.

### La hipótesis del brief queda refutada (VERIFICADO)

- `git diff 7b207f4 5fac7fd` no toca el camino de arranque de Julia. `ConnectLanguages`, `InitializeConnectedLanguages`, `LanguageService::Connect/Initialize/Call/ReadSourceFile`, la carga de ficheros en `RJ2XCL_Engine::Init` y `FileWatchService` son idénticos. Los cambios en Core se limitan a esto:
  - `config_state_` y `unavailable_languages_` (solo informativos);
  - `CallLanguageByName` / `RJ_Call_ByName` para NevenX.R/J/P, NEVEN.Chart.* y NEVEN.Pluto.Data;
  - mensajes de `NEVEN.Status` y `NEVEN.Julia.Start`;
  - `DiscoveryService`, que valida que el `home` exista (Julia home existe: el log dice "Discovered Julia version Override at ...juliaup\julia-1.12.6...");
  - `RJ_TaskPaneOpen` por http, y la cabecera de token en `RJ_IA_Contexto`.
- Las funciones J.* siguen yendo por `RJ_Call_Generic`, la ruta numérica sin cambios. Tras recargar, J.ACP funciona con el mismo binario, lo que confirma que el despacho es correcto.
- No existe en el código ningún "arranque bajo demanda" introducido por e64cce0 y siguientes. El único relanzamiento es la reconexión de `Call`, que es anterior a 7b207f4.
- La plantilla `Install/neven-config.template.json` pasó a `"Julia": {"enabled": false}`, pero el `neven-config.json` de producción tiene `"enabled": true`, así que esto no influye.

El hueco de la reconexión ya existía antes del trabajo de motores opcionales. "Con el XLL viejo funcionaba" se explica porque la muerte temprana de ControlJulia no ocurre en todas las sesiones (no ocurrió a las 10:07:22 ni a las 11:11:30), y cuando no ocurre, J.* funciona.

### Lo que sigue siendo HIPÓTESIS: por qué termina ControlJulia

No está confirmado qué mata a ControlJulia 1-5 s después de `Init complete`:

- `%TEMP%\controlcontroljulia.log` se trunca en cada arranque de ControlJulia. La reconexión de `Call` sobrescribió el log del proceso que murió.
- El Visor de eventos no registra ningún fallo (APPCRASH) de ControlJulia en esos minutos. Solo hay AppHangXProcB1 de Excel esperando a ControlJulia/ControlPython al cerrar (10:52:48, 11:41:48).
- Candidatos:
  - (a) La sonda de NEVEN Studio, que abre y cierra la tubería del XLL `RJ2XCL2-PIPE-J-<pid>` (`src/startup/neven_http_server.py:226-262` `_probe_pipe`, y `308-320` en `_discover_pipe`) en cada `GET /api/engines`. La Ribbon y el TaskPane llaman a ese endpoint. El bucle de `control_julia.cc:236-312` trata la conexión fantasma.
  - (b) Una excepción no capturada en la primera ejecución de `startup.jl`, que se envía con `wait=false` (`language_service.cc:182-183`).
- Hubo una sesión con Python desactivado (10:07:22) sin muerte, y otra con Python activo (11:11:30) también sin muerte. La correlación no es concluyente.
- Intenté reproducirlo con un ControlJulia privado (`repro_probe.py`, `repro_julia_startup.py`). El cliente Python se quedó bloqueado en el primer `read-source-file`. El arnés no es fiel al protocolo del XLL, así que el intento no es concluyente y **no** prueba nada.
- Cómo confirmarlo la próxima vez: justo después de abrir Excel, y antes de tocar ninguna celda J.*, copiar `%TEMP%\controlcontroljulia.log`.

Para el defecto 2 esto es secundario. Aunque se encuentre y elimine la causa de la muerte, cualquier caída futura de ControlJulia volverá a dejar J.* en #VALOR! mientras la reconexión no recargue las funciones.

## 2. Arreglo propuesto

**Arreglo principal, en Core:** que la reconexión automática deje Julia (y cualquier motor) en el mismo estado que `Init`.

1. Extraer el bucle de `rj2xcl.cc:479-497` ("Load user function files for connected engines") a un método reutilizable, por ejemplo `LanguageService::LoadFunctionFiles(const std::string& functions_directory)`. La alternativa es un helper en `LanguageManager` que lea `NEVEN.functionsDirectory` desde `ConfigService` y lo expanda con `EnvService::ExpandEnvStrings`, igual que `Init`.
2. Llamarlo en `LanguageService::Call` después de cada `Connect()` + `Initialize()` de reconexión (las 4 ramas de `language_service.cc:587-682`), solo si `connected_` quedó en true.
   - Proteger con un miembro `reloading_` para que un `ReadSourceFile` anidado (que también llama a `Call`) no provoque una reconexión recursiva.
   - Hacer la recarga **antes** del `goto retry`, para que la llamada original (J.ACP) ya encuentre la función.
3. Usar el mismo helper en `NEVEN_IniciarJulia` (`basic_functions.cc:1125+`) para no duplicar el bucle.
4. No volver a registrar funciones en Excel. Las J.* ya se registraron en `xlAutoOpen`, y solo falta su definición en el proceso Julia. Esto respeta **INV-CORE-01** (`neven-ontology-p1.yaml:67`, `MapFunctions` y `RegisterFunctions` solo en `xlAutoOpen`).
5. Política de motores opcionales: `Call` solo existe para servicios en `language_services_`, es decir, motores configurados y `enabled`. Si Julia está desactivada (`NEVEN.Julia.enabled=false`), no se crea su servicio y la reconexión nunca la arranca. INV-CJ-01/02 (sysimage) no se tocan.
6. Test: en `src/tests` se puede usar `MockExcelBridge` y una tubería simulada. Hay que comprobar que tras forzar `connected_=false` y llamar a `Call`, se emite un `read-source-file` por cada fichero válido del directorio de funciones. Esto da cobertura sin Excel.

**Arreglo complementario, en ControlJulia (decisión del usuario, cambia lo que se ve en la celda):** en `julia_interface.cc:1055`, poner `response.set_err("function not found: <nombre>")` en vez de retornar vacío. Así la celda mostraría un texto en lugar de `#VALOR!`. **c5175ca no cubre este caso**: solo cambia `JuliaExec` (líneas 1256-1330), no `JuliaCall`. Recompilar ControlJulia con c5175ca no habría hecho visible el error de J.ACP, y por eso no se usó para el diagnóstico.

## 3. ¿Se puede compilar ControlJulia en esta máquina? SÍ (VERIFICADO)

- Configuración: `cmake -S <wt>\src -B <wt>\build-fix -A x64` → rc 0 (`ControlJulia: Using JULIA_HOME = C:\Users\Minor Bonilla G\AppData\Local/Programs/Julia-1.12.6`).
- El primer `cmake --build ... --target ControlJulia` falló con `LNK1181: libjulia.lib`. `src/ControlJulia/lib/libjulia.lib` está en `.gitignore` (`src/.gitignore:126`) y no existe en un worktree nuevo.
- Se generó a partir del `libjulia.def` versionado, sin regenerar el `.def`: `lib.exe /machine:X64 /def:libjulia.def /out:libjulia.lib` (MSVC 14.44.35207) → rc 0. El fichero generado es ignorado por git, y `git status` queda limpio salvo `build-fix/`.
- `cmake --build <wt>\build-fix --config Release --target ControlJulia --parallel` → rc 0.
- Binario: `build-fix\ControlJulia\Release\ControlJulia.exe`, 1 337 856 bytes, SHA256 `AA80B02D285176DAAAF467B665EAEEA7F10D43EF47634EB850421A520D5BECDE`. Incluye c5175ca. No se desplegó.
- Scripts: `build_controljulia.ps1` y `build_controljulia2.ps1`. Logs en `build-fix\build-fix-*.log`.
- Nota para el despliegue: los headers vienen de `AppData\Local\Programs\Julia-1.12.6` y el runtime de producción es juliaup 1.12.6. Son la misma versión, lo que cumple la condición de INV-CJ-01 para `neven_julia.version`.

## 4. Clientes C++ del puerto 5555 (defecto 1)

Ningún cliente C++ usa `WINHTTP_FLAG_SECURE`: todos `WinHttpOpenRequest(..., 0)` o URL `http://`. El servidor de producción arrancó en HTTPS desde el despliegue: `C:\NEVEN\neven_http.log` dice "10:45:51 HTTPS enabled (cert: C:\NEVEN\certs\localhost.crt)" y "10:47:57 HTTPS enabled". Antes, a las 10:04:55, decía "No cert configured — running HTTP". Por eso todos los clientes de abajo creen que el servidor está caído aunque esté escuchando. Esto explica los mensajes "No se pudo iniciar el servidor HTTP ... puerto 5555" y "NEVEN Studio no responde (localhost:5555)".

| # | Fichero:línea | Función / botón | Petición |
|---|---|---|---|
| 1 | `src/Ribbon/ribbon_connect.h:916` | `OnAIAssistantCommand` (lambda `_studio_alive`, l.905) | GET `/api/engines` sin token, http |
| 2 | `src/Ribbon/ribbon_connect.h:941-960` | `OnAIAssistantCommand` | si (1) falla, lanza `start_studio.py --no-browser` y sondea (1) 30 veces |
| 3 | `src/Ribbon/ribbon_connect.h:972` | `OnAIAssistantCommand` | POST `/api/show-taskpane` con `SessionTokenHeader()`, http |
| 4 | `src/Ribbon/ribbon_connect.h:1295` | `OnStartServerCommand` (lambda `_studio_alive`, l.1284) | GET `/api/engines`, http. Si falla lanza `start_studio.py` (l.1329-1348) → "no haya otro proceso usando el puerto 5555" (l.1363) |
| 5 | `src/Ribbon/ribbon_connect.h:1385` | `OnStopServerCommand` (`_studio_alive`, l.1374) | GET `/api/engines`, http |
| 6 | `src/Ribbon/ribbon_connect.h:1423` | `OnStopServerCommand` | POST `/api/shutdown` con token, http |
| 7 | `src/Core/src/basic_functions.cc:1529-1530` | `RJ_TaskPaneOpen` (l.1516) | WebView2 `CreateViewerFromUrl("http://localhost:5555/taskpane.html")` + `SetAdvancedMode(true, 5555)` |
| 8 | `src/Core/src/basic_functions.cc:1576` | `RJ_AgenteIA` (l.1545) | GET `/api/engines`, http |
| 9 | `src/Core/src/basic_functions.cc:1627-1629` | `RJ_AgenteIA` | WebView2 `http://localhost:5555/taskpane.html` + `SetAdvancedMode(true, 5555)` |
| 10 | `src/Core/src/basic_functions.cc:1677-1680, 1729-1734` | `RJ_IA_Contexto` (l.1651) | WebView2 `http://localhost:5555/taskpane.html` (`ai_url`), `SetAdvancedMode(true, 5555)` |
| 11 | `src/Core/src/basic_functions.cc:1741-1796` | `RJ_IA_Contexto` | comprobación GET `/api/engines` (o `/health` si hay URL de servicio) en `check_port`, http → "NEVEN Studio no responde (localhost:5555)" (l.1813) |
| 12 | `src/Core/src/basic_functions.cc:1913, 1972-1976` | `RJ_IA_Contexto` | POST `/api/ai/context` en `post_port` (5555 por defecto) con token, http → mensaje l.2015 |

Fuera del 5555, en el mismo patrón de cliente http: `src/Common/PlutoManager.cc:143,193,253,288` (Pluto en el puerto 1234, http, sin relación con el defecto 1). `src/Common/ViewerWindow.cc:613-615` solo permite navegar a `http://localhost:<puerto>` en Advanced Mode. Si el TaskPane pasa a https, ese prefijo también tiene que cambiar.

## 5. Ficheros de esta tarea

- `diagnosis.md` (este documento).
- `controlcontroljulia.1123.log`: log hijo de la sesión 11:23 (recarga; dos pasadas de carga).
- `repro_julia_startup.py`, `repro_probe.py`, `repro*.out/err/childlog`: intento de reproducción no concluyente (ver §1).
- `build_controljulia.ps1`, `build_controljulia2.ps1`: compilación de ControlJulia en `build-fix`.
