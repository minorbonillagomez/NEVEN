# Informe: DataLab > Componentes principales, `Error en ControlR: (232, 'WriteFile', ...)`

Solo lectura. No se cambio codigo, no se reinicio nada, no se llamo al endpoint 5555.

## 1. Respuesta resumida

Causa mas probable (alta confianza, falta una prueba directa): el servidor Studio (start_studio.py, PID 156548, arrancado 17:23) lanzo sus PROPIOS motores en pipes fijos `neven_r/neven_python/neven_julia` y guardo un `PipeClient` unico y ya conectado por idioma en `pipe_factory`. El XLL, cada vez que Excel arranca, ejecuta `taskkill /F /IM ControlR.exe /T` (y Julia/Python) en `src/Core/src/rj2xcl.cc` ("Zombie cleanup", ~l.439-464). Eso mata tambien los motores del Studio. El cliente cacheado del Studio queda apuntando a un ControlR muerto y su `WriteFile` devuelve 232. Nada lo reconecta, y reiniciar Excel no lo arregla (cada arranque de Excel vuelve a ejecutar el taskkill).

Esto es coherente con el dato nuevo del usuario (el error persiste tras reabrir Excel): lo que esta obsoleto es la conexion del Studio, no la del XLL. R.ACP en Excel funciona porque usa el ControlR del XLL (`RJ2XCL2-PIPE-R-<pidExcel>`), que es otro proceso y otro pipe.

No es regresion de hoy (A-08, A-03, sonda de audiolibros). Es un defecto de diseno previo que aflora cuando coinciden Studio arrancado antes que Excel + arranque de Excel.

## 2. Camino de la peticion (pregunta 1)

1. TaskPane (`src/TaskPane/datalab.js`) hace POST al servidor Studio 5555 (HTTPS). Lo atiende `NEVENHandler` en `src/startup/neven_http_server.py` (inyecta `self._get_pipe_client` en l.~1504 al handler de DataLab).
2. `src/ControlPython/startup/datalab_handler.py`: ejecuta la funcion (`function_id`, lenguaje `r`), arma el script R (`_build_r_script`) y en el paso "7. Enviar a ControlR" (l.~277-308) llama `client = get_pipe_client("r")` y luego `client.send_code(r_lines, wait=True)`. Solo `DS_Wooldridge_Benchmark` crea un cliente fresco (`PipeClient(r"\\.\pipe\neven_r", 300000)`). Cualquier excepcion se envuelve como `Error en ControlR: {msg}`, que es el texto del usuario.
3. `NEVENHandler._get_pipe_client` (neven_http_server.py l.912): si `_config["pipe_client_factory"]` tiene la clave `r`, devuelve ese cliente tal cual (`factory[lang]()`). Solo si no hay factory descubre un pipe (`_discover_pipe`, que prueba `neven_r` y luego `RJ2XCL2-PIPE-R-<pid>`) y crea un cliente nuevo.
4. `src/TaskPane/start_studio.py` (`main`, l.~1060-1150): si el pipe `neven_<lang>` no esta activo, lanza su `Control*.exe` (`launch_control`). Un hilo `_connect_engines` hace `PipeClient(pipe_name, 120000).connect()` UNA vez y registra `pipe_factory[lang] = lambda: client`. Nunca vuelve a conectar.
5. Pipe: `\\.\pipe\neven_r` (motor propio del Studio). El XLL usa `RJ2XCL2-PIPE-R-<pidExcel>`. El lado servidor (`src/Common/IPC/pipe.cc`) crea una sola instancia de pipe por motor.

Evidencia de que Studio tiene motores propios: `C:\NEVEN\studio.pid` = `{"launcher":156548,"julia":159468,"python":39524,"r":160640}`.

## 3. Por que se cierra el pipe (pregunta 2)

Medido ahora:
- `Get-Process -Id 160640,159468,39524` no devuelve nada: los tres motores del Studio estan muertos.
- Procesos Control* vivos: solo ControlR 151156 y ControlPython 67884, lanzados por Excel 164580 a las 17:57:40 con pipes `RJ2XCL2-PIPE-*-164580`. No existe el pipe `neven_r` en `\\.\pipe\`.
- `C:\NEVEN\neven.log`: "Zombie cleanup: killed orphaned ControlR/Julia/Python processes" a las 17:00:36, 17:37:32 y 17:57:40. Cada una mata todo `ControlR.exe`, incluido el del Studio. El taskkill es por nombre de imagen, no por pipe ni por padre.
- El Studio (PID 156548, 17:23) sigue vivo y mantiene el cliente cacheado de `pipe_factory["r"]`. `WriteFile` sobre un handle cuyo servidor murio da 232 (ERROR_NO_DATA) o 109. El camino de DataLab (`datalab_handler.py`) no tiene reconexion. El endpoint generico `/api/{lang}` si tiene un reintento ante pipe roto (`neven_http_server.py` l.~4781-4800, `_is_broken_pipe`), pero `client.close(); client.connect()` apunta al mismo `neven_r` inexistente, asi que tampoco se recupera.

Hipotesis descartadas:
- Instancia unica ocupada por el XLL: no, el Studio usa otro pipe (`neven_r`).
- Mensaje invalido: no hay indicio; 232 aparece en `WriteFile`, antes de leer respuesta.
- Timeout: da "timed out" (ramas distintas en `datalab_handler.py`), no 232.
- Fallo del script R: el error ocurre al escribir, el R ni llega a ejecutarse.
- Carrera `_probe_pipe` + `connect`: solo afecta a la ruta sin factory (`_discover_pipe`); la sonda abre y cierra el pipe de una sola instancia y una conexion inmediata puede caer en una instancia aun no reiniciada. No es la causa aqui porque la factory `r` esta poblada. Queda como riesgo secundario si se pasa a esa ruta.

Limitacion: no se puede ver desde fuera la salida de stderr de start_studio.py (no hay log del Studio con fecha de hoy: `studio_*.log` son de agosto), ni se llamo al endpoint 5555. La confirmacion directa seria un POST a DataLab y ver el 232, o inspeccionar el handle. El estado de procesos, `studio.pid`, la ausencia de `neven_r` y el log de Zombie cleanup bastan para sostener la conclusion.

## 4. Regresion o previa (pregunta 3)

Previa. `datalab_handler.py` y `start_studio.py` no cambiaron hoy (ultimos commits 2026-11-23 y anteriores; A-08 toca datalab.js/html-sandbox.js/taskpane.*/chart-gallery.js, A-03 y el probe tocan `neven_http_server.py` solo en el probe de audiolibros). El zombie cleanup existe desde la reorganizacion del 2026-10-11. Hoy aflora porque el Studio se arranco con Excel cerrado y Excel se abrio despues (17:37 y 17:57). Esto tambien explica que antes funcionara: Studio arrancado despues de Excel reutiliza el pipe del XLL, o Studio y Excel no coincidian.

## 5. Arreglo minimo propuesto y verificacion (pregunta 4)

Para desbloquear hoy sin tocar codigo (accion del orquestador/usuario, no ejecutada): reiniciar el servidor Studio (con Excel ya abierto, para que reutilice o relance motores) y volver a probar DataLab. Esto confirma tambien el diagnostico: si tras el reinicio PCA funciona, la hipotesis queda probada.

Arreglo de codigo (minimo, fuera de este informe): hacer que la factory del Studio sea resiliente. Opciones, por orden de preferencia:
1. En `NEVENHandler._get_pipe_client` (o en `datalab_handler.py` paso 7), ante `OSError`/232/109/`PipeClientError` de broken pipe: descartar el cliente cacheado, volver a `_discover_pipe(lang)` (que prueba `neven_<lang>` y luego `RJ2XCL2-PIPE-<L>-<pid>`) y reintentar una vez. Reutiliza el mecanismo existente de Req 8.4 que hoy solo cubre `/api/{lang}`. Asi, tras morir el motor del Studio, usa el ControlR del XLL.
2. Complementario: que `_connect_engines` en `start_studio.py` vuelva a lanzar el motor si el pipe desaparece (el monitor `monitor_processes` ya ve la muerte del proceso).
3. No cambiar el taskkill del XLL salvo decision explicita: es un invariante de limpieza de zombis (ver P1); tocarlo exige actualizar la ontologia antes.

Verificacion sugerida:
- Test pytest en `src/tests` con un `PipeClient` falso cuyo `send_code` lance `OSError(232)` la primera vez y una factory/`_discover_pipe` que devuelva un cliente sano; comprobar que el endpoint de DataLab devuelve slots y no `R_ERROR`.
- Prueba manual: arrancar Studio con Excel cerrado, abrir Excel, ejecutar DataLab > Componentes principales; debe funcionar sin reiniciar el Studio. Repetir cerrando y reabriendo Excel.
- Antes de desplegar, consultar P1 (ControlR/zombie cleanup) y P2 `studio_backend` (INV-SB-01..05) y registrar en CHAT.md.
