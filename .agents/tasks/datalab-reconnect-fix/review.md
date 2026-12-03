# Reconexion de pipe de DataLab: error 6 como pipe roto

DataLab y el servidor HTTP ahora tratan el error 6 (ERROR_INVALID_HANDLE) igual que 109, 232 y 233, y reconectan al ControlR vivo del XLL. Los tests reproducen el caso con una factory que devuelve siempre el mismo cliente muerto y con el `PipeClient` real sobre un `win32file` simulado.

Watch for: (1) `/api/{lang}` solo se cubre por el clasificador compartido, sin test de extremo a extremo (confirmed). (2) Tras un `KeyError` de reconexion la factory conserva el cliente cerrado, y la recuperacion depende de reconocer el 6 (confirmed, cubierto por el test real).

**Verdict**: APPROVED

## High-level view

La causa es que `_is_broken_pipe` (servidor) y `_is_broken_pipe_error` (DataLab) solo reconocian 232, 109 y 233. `pywintypes.error` no es `OSError`, asi que `(6, 'WriteFile', ...)` salia como error normal y nunca llamaba a `get_pipe_client(..., reconnect=True)`. El 6 aparece porque `PipeClient.close()` deja `_handle = None` y `WriteFile(None, ...)` lanza 6. Esto sucede cuando una primera reconexion cierra el cliente cacheado y no encuentra pipe vivo (KeyError), de modo que la factory de `start_studio.py` sigue devolviendo ese cliente cerrado.

El arreglo anade el 6 a ambos clasificadores, con el mismo criterio por codigo y por texto `Win32 error N` con limite de palabra (64 no coincide con 6). Se elige el ControlR del XLL via `_discover_pipe` en lugar de relanzar el motor propio: el lanzamiento vive en `start_studio.py` y el taskkill del XLL (intacto) lo volveria a matar. La decision esta justificada en cause.md.

Los tests cubren los cuatro codigos con la factory muerta fija, el clasificador (incluido el rechazo del 64) y la secuencia real 232, reconexion sin pipe, 6 con cliente cerrado, reconexion al XLL con slots. Las confirmaciones de fallo sin el arreglo constan en los mensajes de commit (fallan `[6]`, `classifiers_accept_code[6]` y el test real). No se tocaron el taskkill, CHAT.md ni C:\NEVEN: el diff solo contiene dos fuentes Python y un test.

<details>
<summary>Issues (3)</summary>

1. **/api/{lang} sin test propio** (likely, no bloqueante) — la cobertura es por el clasificador `_is_broken_pipe` compartido; anadir un test del endpoint si se quiere blindar.
2. **Cliente cerrado persistente en la factory** (confirmed, no bloqueante) — tras KeyError la factory sigue con el cliente cerrado hasta que reconecta; funciona gracias al 6, pero un fallo con otro codigo no reconocido lo dejaria atascado. Considerar invalidarlo.
3. **Codigo muerto y estilo en el test** (confirmed, menor) — en `_Client.send_code` la rama `closed and error` duplica la siguiente, y el archivo no termina en salto de linea.

</details>

<details>
<summary>Details</summary>

## Estado cerrado que produce el 6

`_get_pipe_client(reconnect=True)` cierra primero el cliente cacheado y despues redescubre. Si `_discover_pipe` no encuentra nada (Excel nuevo aun arrancando) lanza KeyError antes de reemplazar la factory, que queda con un cliente de `_handle = None`. El test real reproduce ese estado con el `PipeClient` real y verifica que la segunda peticion termina con slots y que la factory pasa a apuntar a `RJ2XCL2-PIPE-R-167564`. La explicacion es inferencia desde codigo y log, no reproduccion con el motor real, y cause.md lo declara.

## Texto localizado

"Controlador no valido" no se reconoce por texto, solo por codigo. Es correcto: el texto cambia con el idioma de Windows.

## Resultados de suites

Registrados por el coder: 20 tests OK en test_datalab_reconnect_fix y test_b08; suite completa con 571 pasados, 14 esperado-fallo y solo 4 `test_start_studio_4_4` fuera de linea base por el servidor de produccion en marcha. No se reejecutaron.

</details>

<details>
<summary>File map</summary>

- src/ControlPython/startup/datalab_handler.py: clasificador acepta 6 con regex de limite de palabra.
- src/startup/neven_http_server.py: constante de codigos y regex compartidos, incluye 6.
- src/tests/test_datalab_reconnect_fix.py: nuevo, parametrizado por 6/109/232/233 y secuencia real.

Diff completo: `git diff 9d44a80...HEAD` en .worktrees\datalab-reconnect-fix.

</details>
