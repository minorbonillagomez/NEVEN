# Revision 2: DataLab reconecta con error 6 (cierre de hallazgos)

Los tres hallazgos pedidos quedan cerrados y la ronda extra (invalidar la factory) corrige un defecto real. Sin bloqueos.

**Verdict**: APPROVED

Watch for: `_invalidated_pipe_langs` es un set global sin lock (possible, menor); la seccion "Verificacion" de cause.md conserva la cifra antigua de 20 tests (confirmed, cosmetico).

## High-level view

El test de la secuencia real usa el `PipeClient` real de `src/TaskPane/pipe_client.py` con `win32file` simulado y `NEVENHandler._get_pipe_client` real. Recorre 232, reconexion sin pipe, cliente cerrado, 6 y recuperacion con slots. Segun el mensaje del commit 43935b7 falla con el codigo anterior (3 failed, 7 passed).

El caso `oserror-6` se elimino por redundante, porque `OSError` ya se trataba como pipe roto. El 6 queda cubierto por `[win32-6]`, `classifiers_accept_code[6]` y el test real. El texto localizado no se reconoce y la decision esta documentada en cause.md: los textos cambian con el idioma de Windows y el codigo numerico no.

Al escribir el test salio un defecto. Tras un `KeyError` de reconexion, la factory conservaba el cliente cerrado, y la siguiente peticion solo se recuperaba si su error era 6, 109, 232 o 233. El arreglo en `neven_http_server.py` hace `factory.pop(lang)` en los dos caminos de fallo y apunta el idioma en `_invalidated_pipe_langs`. La siguiente peticion redescubre el pipe y vuelve a cachear el cliente. Segun el commit a5f9110, sin el arreglo fallan 3 tests y con el pasan 32.

<details>
<summary>Issues (2)</summary>

1. **Set global sin lock** (possible) — `_invalidated_pipe_langs` se modifica desde hilos del servidor sin lock. `set.add` y `discard` son atomicos en CPython, asi que el riesgo es bajo. Proteger con `_discovered_pipes_lock` si se quiere.
2. **cause.md desactualizado en un punto** (confirmed) — la seccion "Verificacion" dice "20 tests" y las rondas posteriores llevan el total a 32. Es cosmetico.

</details>

<details>
<summary>Details</summary>

## Invalidacion de la factory tras fallo de reconexion

La factory de `start_studio.py` devuelve siempre el mismo cliente. La reconexion cierra ese cliente antes de redescubrir. Si no hay pipe vivo, el `KeyError` dejaba la factory apuntando a un cliente con `_handle = None`. El defecto era real y quedo demostrado con un error no listado (codigo 5) en la segunda peticion (`test_failed_reconnect_drops_dead_client_from_factory`).

La invalidacion cubre tanto "sin pipe" como "fallo al conectar". La rama de descubrimiento dinamico recachea el cliente nuevo solo si el idioma estaba invalidado, asi que no se modifica la factory en el resto de casos. `/api/{lang}` comparte `_get_pipe_client`, y ahora tiene tests propios: reconexion con los cuatro codigos y 503 con la factory limpia.

## Test con el PipeClient real

El test fija la secuencia observada en el log: el motor propio muere, la primera peticion da 232, la reconexion no encuentra pipe, la segunda peticion da 6 con el cliente cerrado y la tercera reconecta al ControlR del XLL. Comprueba el estado intermedio (`studio._handle is None`, `"r" not in factory`) y el pipe final. Simula solo `win32file`/`win32api`, un limite razonable. No se reprodujo con el motor real, y cause.md lo dice.

</details>

<details>
<summary>File map</summary>

- `src/startup/neven_http_server.py`: invalida la factory tras fallo de reconexion y la recachea al redescubrir.
- `src/tests/test_datalab_reconnect_fix.py`: test con PipeClient real, quitado `oserror-6`, tests de `/api/{lang}`.

Diff completo: `git diff 587a5f8...HEAD`.

</details>
