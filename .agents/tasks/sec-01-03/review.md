# Secreto de sesion, CORS local y save_script acotado en el servidor 5555 (SEC-01 / SEC-03)

El servidor genera un secreto aleatorio por arranque (`X-NEVEN-Token`, comparacion con `hmac.compare_digest`). Lo exige en todo POST (401) y rechaza con 403 las peticiones con Host u Origin no locales o sin Host. Elimina el CORS comodin y restringe `save_script` con `realpath`/`commonpath`. El TaskPane recibe el secreto como `<meta>` inyectada en el HTML y lo envia un wrapper de `fetch` que muestra `showToast` en 401/403. Core y Ribbon lo leen de `%LOCALAPPDATA%\NEVEN\session.token`, igual que `add_book.py`. Hay 71 tests contra el servidor real en puerto libre, por cada una de las tres copias.

Watch for: (1) el servidor entrega el secreto a cualquier pagina con Origin `localhost` de cualquier puerto, no solo al origen propio (confirmed); (2) las tres copias de `neven_http_server.py` no son identicas (confirmed); (3) `RJ_TaskPaneOpen` ahora carga el TaskPane por http y no se probo en Excel (likely).

**Verdict**: NEEDS_CHANGES

## High-level view

El control central es correcto en su forma: secreto por arranque, comparacion en tiempo constante, guardia de Host/Origin antes del token, y el cuerpo se lee antes de rechazar para no resetear la conexion. Cubre todo POST, no solo los cuatro endpoints minimos. `save_script` queda limitado a `functions`, `viewersDir`, `~/Documents/NEVEN/graphics` y `C:\NEVEN\graphics`, que coincide con el patron existente.

La debilidad esta en la definicion de "local". `_origin_is_local` ignora el puerto, el CORS refleja cualquier origen local y el HTML se sirve con el secreto a cualquier peticion same-site. Un servicio o pagina en otro puerto de localhost (por ejemplo agent.html en 5556, que tiene CORS abierto) puede leer `taskpane.html` y extraer el secreto. Eso anula el secreto para el atacante que el cambio quiere frenar.

La condicion de copias identicas no se cumple. El commit dice que ya divergian en master y que el usuario eligio parchear las tres sin sincronizar, pero esa decision no figura en los mensajes originales del usuario que recibio esta revision.

Los clientes revisados (TaskPane, datalab.js, audiobook.js, chart-gallery.js, laboratorio, Core, Ribbon, add_book.py) envian el secreto. No hay clientes R ni Julia que hagan POST al 5555.

<details>
<summary>Issues (4)</summary>

1. **Secreto entregable a otros origenes locales** (confirmed) — Limitar `_origin_is_local`, el eco de CORS y la inyeccion de `<meta>` al origen propio exacto (esquema, host y el puerto del servidor, 5555), y rechazar con 403 cualquier otro puerto. Agregar un test con Origin `http://localhost:5556`.
2. **Copias del servidor no identicas** (confirmed) — La condicion pide tres copias identicas. Sincronizarlas o registrar la divergencia como decision abierta del usuario, con su aprobacion explicita en esta tarea.
3. **Host sin puerto** (likely) — `_host_is_local` acepta cualquier puerto. Compararlo con el puerto real del servidor junto con el arreglo del punto 1.
4. **TaskPane por http sin prueba manual** (likely) — `RJ_TaskPaneOpen` pasa de `file://C:/NEVEN/taskpane` a `http://localhost:5555` con `SetAdvancedMode(true, 5555)`. Si el servidor no esta arriba, el panel queda en blanco. Probar en Excel o documentarlo como no verificado.

</details>

<details>
<summary>Details</summary>

## El secreto se entrega a cualquier puerto de localhost

`_origin_is_local` solo comprueba esquema y hostname. `_add_cors_headers` refleja cualquier Origin que pase esa prueba, y la rama de servir `.html` inyecta el secreto salvo que `Sec-Fetch-Site` sea `cross-site`. Para un puerto distinto de localhost el navegador envia `same-site`, no `cross-site`, asi que la inyeccion ocurre. El resultado es que una pagina en `http://localhost:5556` (agent.html tiene CORS abierto, riesgo SEC-04 que SECURITY.md y INV-SB-06 reconocen solo como residual) puede hacer `fetch('http://localhost:5555/taskpane.html')`, leer el `<meta>` y llamar a `/api/r` con el secreto. La tarea pide responder solo al origen propio del TaskPane. El riesgo se documento como residual, pero se puede cerrar acotando el origen, y el cierre no depende de SEC-04.

## Copias del servidor

El mismo parche esta en `src/startup`, `src/TaskPane` y `src/ControlPython/startup`, y los SHA256 reportados son distintos. Con el mismo parche aplicado a bases distintas, los tests de las tres pasan, pero la condicion de identidad no se cumple y la sincronizacion queda diferida a B-08.

## Cambio de carga del TaskPane

`RJ_TaskPaneOpen` ahora abre `http://localhost:5555/taskpane.html`. Es necesario para que reciba el secreto, porque `file://` envia Origin `null`. El commit declara que no se probo en Excel.

## Cobertura de tests

Los tests arrancan el servidor real y cubren: secreto distinto por arranque, rechazo sin token y con token erroneo sin ejecutar, todos los POST de una lista, ausencia de comodin, Host/Origin ajenos o ausentes, `showToast` ante rechazo, meta inyectada, rutas validas, absolutas y traversal de `save_script`. Sin cobertura: Origin local de otro puerto, y los clientes C++ (solo compilan).

</details>

<details>
<summary>File map</summary>

Servidor (3 copias): token, guardias, CORS, save_script. `TaskPane/neven-auth.js`: wrapper de fetch. `taskpane.html`, `laboratorio-econometria.html`: cargan el wrapper. `Common/SessionToken.h`, `Core/basic_functions.cc`, `Ribbon/ribbon_connect.h`: cabecera nativa. `add_book.py`, `start_http_server.py`, `neven_studio_server.py`: cliente y arranque. `agent.html`, `SECURITY.md`, `neven-ontology-p2.yaml`: aviso y documentacion. `tests/test_sec_01_03_http_security.py`: 71 tests. Diff completo: `git diff master...HEAD` en `.worktrees\sec-01-03`.

</details>
