# Causa: DataLab no reconectaba con el error 6

## Causa exacta
`_is_broken_pipe` (src/startup/neven_http_server.py) y `_is_broken_pipe_error` (src/ControlPython/startup/datalab_handler.py) solo trataban como pipe roto los codigos 232, 109 y 233 (o cualquier `OSError`). `pywintypes.error` no es `OSError`; su `args[0]` es el codigo Win32. El error `(6, 'WriteFile', 'Controlador no valido.')` es ERROR_INVALID_HANDLE y no estaba en la lista, asi que `handle_run` lo devolvio como `R_ERROR` sin llamar a `get_pipe_client(..., reconnect=True)`.

Por que aparece el 6 y no el 232: el cliente cacheado en la factory de `start_studio.py` (`pipe_factory[lang] = lambda: client`, siempre el mismo objeto) quedo con el handle cerrado. `PipeClient.close()` pone `_handle = None` (tambien lo hace `_read_exact` al vencer el timeout) y `win32file.WriteFile(None, ...)` lanza el 6. En `_get_pipe_client(reconnect=True)`, el primer fallo (232/109) cierra el cliente cacheado antes de redescubrir. Si en ese momento no hay pipe vivo (ControlR del Excel nuevo aun arrancando) se lanza `KeyError` y la factory conserva el cliente ya cerrado. Todas las peticiones siguientes fallan con 6, que no activaba la reconexion. Es una inferencia a partir del codigo y del log (no se reprodujo con el motor real: no se tocan servicios de produccion); el test reproduce el mismo estado.

Descartado: `_discover_pipe` no devuelve `neven_r` obsoleto (verifica con `_probe_pipe` y borra la cache si el pipe no existe); la factory solo se reemplaza cuando la reconexion tiene exito.

## Arreglo
Codigos tratados como pipe roto: 6, 109, 232, 233 (excepcion con `winerror`/`args[0]`, y texto `Win32 error N` con limite de palabra para no confundir 64 con 6). Mismos criterios en servidor y handler. `/api/{lang}` comparte `_is_broken_pipe`, por lo que queda cubierto.

## Decision: ControlR del XLL o relanzar el propio
Se usa el ControlR vivo del XLL (`RJ2XCL2-PIPE-R-<pid>`) mediante `_discover_pipe`, que ya busca `neven_<lang>` y luego el patron del XLL. Relanzar el propio motor desde el servidor HTTP no es posible (el lanzamiento vive en `start_studio.py`) y el Zombie cleanup del XLL (`taskkill /IM ControlR.exe` al arrancar Excel, invariante P1, intacto) lo volveria a matar. Si no hay ningun motor vivo, la peticion devuelve error y la siguiente reconecta cuando exista uno.

## ssl.SSLEOFError
No es relevante. En `studio-start.err` aparece justo despues de `Rejected POST without a valid session token`: el cliente cerro la conexion TLS mientras `_send_json` escribia la respuesta 401. Es ruido de un cliente que se desconecta, no afecta al pipe ni a DataLab.

## Verificacion
`tests/test_datalab_reconnect_fix.py` (cliente cuyo WriteFile lanza 6/109/232/233 como `pywintypes.error` y `OSError`, factory que siempre devuelve el mismo cliente muerto, `NEVENHandler._get_pipe_client` real, DataLab termina con slots). Sin el arreglo fallan `[win32-6]` y `classifiers_accept_code[6]`; con el arreglo pasan los 20 tests de este archivo y de B-08. Suite completa: solo los 4 `test_start_studio_4_4` (servidor de produccion en marcha) fuera de la linea base.
## Ronda extra (cierre de hallazgos de la revision)
- Test de la secuencia real: `test_real_pipeclient_232_then_failed_reconnect_then_6_recovers` usa el `PipeClient` real (`src/TaskPane/pipe_client.py`) con `win32file` simulado (handle muerto da 232, handle `None` da 6, CreateFile falla si no hay motor vivo) y `NEVENHandler._get_pipe_client` real. Secuencia: motor propio muere, 1a peticion 232 y reconexion sin pipe (KeyError, cliente queda cerrado en la factory), 2a peticion 6 con el cliente cerrado, aparece el ControlR del XLL y reconecta con slots. Sin el arreglo del 6 falla; confirma que el estado descrito en "Por que aparece el 6" ocurre con el cliente real.
- Defecto adicional: ninguno. Tras el KeyError la factory conserva el cliente cerrado, pero con el 6 reconocido la siguiente peticion reconecta; no hizo falta invalidarla.
- Caso `oserror-6` eliminado: `OSError` ya se trataba como pipe roto, no discriminaba. La cobertura del 6 queda en `[win32-6]`, `classifiers_accept_code[6]` y el test real.
- Texto localizado ("Controlador no valido"): no se reconoce por texto, solo por codigo numerico (`winerror`/`args[0]`, o "Win32 error N"). Los textos varian por idioma de Windows; el codigo es estable. Documentado, sin cambio.

## Ronda final: invalidar la factory tras un fallo de reconexion
- Defecto: tras `KeyError` en `_get_pipe_client(lang, reconnect=True)` (sin pipe vivo o fallo al conectar) la factory conservaba el cliente ya cerrado. La siguiente peticion dependia de que el error fuera uno reconocido (6, 109, 232, 233).
- Arreglo (src/startup/neven_http_server.py): en esos dos caminos de fallo se hace `factory.pop(lang)` y se anota el idioma en `_invalidated_pipe_langs`. La siguiente peticion entra por el descubrimiento dinamico (sin factory) y, al conectar, vuelve a cachear el cliente nuevo en la factory. Funciona con el dict compartido `pipe_factory` de start_studio.py.
- Efecto en `/api/{lang}`: tras el 503 por fallo de reconexion, la siguiente peticion ya no reutiliza el cliente cerrado.
- Tests (src/tests/test_datalab_reconnect_fix.py): `test_failed_reconnect_drops_dead_client_from_factory` (la 2a peticion usaria un codigo no listado), `test_api_lang_endpoint_reconnects_on_broken_pipe[6,109,232,233]`, `test_api_lang_failed_reconnect_returns_503_and_drops_dead_client`; el test del PipeClient real ahora espera la entrada invalidada. Sin el arreglo fallan 3 (real, drops_dead_client, api_lang 503).
- Menores: eliminada la rama redundante de `_Client.send_code`; el archivo termina en salto de linea.