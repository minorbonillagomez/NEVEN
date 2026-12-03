# Revision visor-quitar

Veredicto: APROBADO. Sin bloqueos.

Evidencia revisada (diff master...HEAD, commit 3dfe62f):
- Endpoint: `POST /api/visor/quitar` esta en la tabla de rutas de `do_POST` (neven_http_server.py ~1599), despues de `_guard_local` y `_guard_token` (Host/Origin local y X-NEVEN-Token), asi que el token y el CORS/Origin son los del resto de POST.
- Validacion: `_handle_visor_quitar` rechaza clave ausente, vacia o no string (400), y las que incumplen `_VISOR_CLAVE_RE` o contienen `..` (400). Despues usa `_visor_path_in` (realpath + commonpath) para el .json y para cada auxiliar en `files/`. Devuelve 404 si no existe el .json y `{"status":"ok"}` al borrar. Un fallo de `os.remove` da 500.
- Los tests cubren `../x`, `..\x`, vacia, `a/b`, `a\b`, `R..X`, longitud 121, None y entero. Tambien comprueban que no se borra un archivo fuera de bridge\visor, que otra clave se conserva y que sin token responde 401.
- visor.js: `quitar` usa `postJson` con `fetch`. El token lo agrega el wrapper de neven-auth.js, el mecanismo existente. La tarjeta se elimina solo tras respuesta ok. Si falla, se revierte `dismissed`, se muestra `showToast` (o el status como alternativa) y la tarjeta queda. `state.dismissed` se conserva como respaldo en memoria. Se limpian las entradas descartadas cuyas claves ya no estan en la lista.
- `?v=` de visor.js subido a `20261203quitar` en taskpane.html. Se agrego el boton "Limpiar todo" con `confirm`, que es opcional.
- Verificacion registrada por el coder en el mensaje del commit: pytest (visor_endpoints, sec_01_03, visor_taskpane, neven_lint, con --enforce) 83 passed. node visor_check (17), audiobook_download_check, html_sandbox_check y plotly_palette_check ok. neven_lint --enforce OK. No se reejecuto nada.
- Restricciones: el diff no toca .kiro, CHAT.md ni C:\NEVEN.
