# Descarga de audiolibros por nombre exacto, fetch+Blob en el TaskPane y .m4b unico

La rama `a03-descarga` (12aa43d...b18e4df) cambia `/api/download` para servir solo el nombre exacto (sin `unquote`, sin fallback por prefijo, contencion con `commonpath`), codifica el `href` de `/download`, unifica la escritura en `.m4b` aceptando `.m4a` heredados, y hace que `downloadM4B` descargue con `abFetch` + `Blob` en lugar de navegar al origen `:5557`. Aisla ademas los logs de la suite con `NEVEN_LOG_DIR` temporal en `src\conftest.py`. El token de un solo uso del QR no se implementa y queda declarado en `SECURITY.md`.

Watch for: (1) el fin del parpadeo solo se ha probado con un DOM simulado en Node; falta confirmarlo en el panel real (possible, lo declara el coder); (2) la parte de A-03 "pasar las URLs a rutas relativas" se recorta a audiolibros, y los `localhost:5555` de `taskpane.html`, `taskpane.js`, `chart-gallery.js` y `ontology-graph.html` siguen igual (confirmed, declarado y justificado); (3) las dos pasadas de la suite Python dejan 7 fallos marcados como nuevos, atribuidos al Studio de produccion en marcha y a hypothesis (likely entorno, no el cambio).

**Verdict**: APPROVED

## High-level view

El endpoint deja de adivinar: pide `Miguel` y recibe 404, no otro libro. La contencion por `commonpath` sobre rutas reales cierra el caso del directorio hermano `output_x`. La exencion de token del `GET /api/download/*` no se toca, y `/api/*` sigue exigiendo `X-NEVEN-Token` en 127.0.0.1:5557, con Origin y Host locales.

El parpadeo se atribuye a una navegacion cruzada de origen (https :5555 a http :5557) que descarta el atributo `download`. El arreglo reutiliza el patron `downloadMarkdown`. Cada fallo llega al usuario por toast con motivo y codigo HTTP, que es la politica fija. El coste es que el fichero entero pasa por memoria del panel.

La extension se unifica en una constante y los listados aceptan ambas. El `.m4b` actual del usuario no se rompe.

El aislamiento del log se arregla en la raiz (orden de import del logger global `NEVEN.HTTP`) y el log de produccion no cambio (447932 bytes, 11:41:56, misma ultima linea, segun el commit b18e4df). No se edita ninguna de las tres copias del servidor principal porque este cambio no las necesita, asi que INV-SB-01..06 no se ven afectadas. INV-AB-01..04 se conservan (puerto, bind, token, exenciones) y se anade INV-AB-05.

El token de un solo uso para el QR con `lan=true` no lo cubre A-03: el plan de trabajo lo describe en A-02, y el usuario acoto A-02 en PROD-01. Se declara como riesgo residual en `src\SECURITY.md`, como pedia la tarea.

<details>
<summary>Issues (6)</summary>

1. **Parpadeo sin confirmar en el panel real** (possible) - la prueba usa un DOM simulado con `fetch` falso; pedir al usuario DESCARGAR en Studio tras desplegar y anotar el resultado.
2. **Descarga entera en memoria** (confirmed, aceptado en el plan) - `response.blob()` carga todo el libro en el panel; un audiolibro de cientos de MB puede agotar memoria. Si ocurre, el `catch` lo muestra por toast; valorar descarga por flujo en un item aparte.
3. **Rutas relativas solo en audiolibros** (confirmed) - los `localhost:5555` fuera de `audiobook.js` quedan sin convertir; abrir item propio si SEC-17 sigue vigente para otros tabs.
4. **Fallos marcados nuevos en la suite Python** (likely entorno) - `test_start_studio_4_4` (mutex del Studio de produccion) y `test_property_*` (hypothesis DeadlineExceeded, tambien con el conftest de 12aa43d), mas un flaky `test_http_server_7_4`. Repetir la suite con el Studio parado para dejar 0 nuevos antes del merge.
5. **Registro de los seis pasos en CHAT.md pendiente** (confirmed) - el plan de trabajo lo asigna a A-03; no se escribio por restriccion del encargo. Lo anota el usuario o una sesion posterior con `verification.md`.
6. **Token de un solo uso del QR sin implementar** (confirmed) - A-03 no lo cubre; riesgo residual declarado en `SECURITY.md`. Abrir item propio e incluir ahi una lista blanca de extensiones en `/api/download`.

</details>

<details>
<summary>Details</summary>

## Endpoint /api/download: nombre exacto y contencion

Los tests contra el servidor real (23 casos) fallan 9 veces contra el servidor de 12aa43d y pasan con el cambio: se demuestra que cubren el fallback, la doble decodificacion, el hermano `out_x` y el `href` sin codificar.

Queda una condicion heredada, fuera del alcance: el endpoint sigue exento de token y sirve cualquier fichero regular de la carpeta de salida, no solo `.m4b`/`.m4a`. Con `lan=false` (por defecto) solo es alcanzable desde el equipo, bajo Host y Origin locales. Con `lan=true` forma parte del riesgo residual ya declarado. El plan decidio no anadir lista blanca de extensiones porque el plan de trabajo no la pide; es una mejora barata que conviene meter en el item del token de QR.

## Descarga con Blob en lugar de navegar al :5557

El `fetch` cruzado a `http://localhost:5557` depende del CORS que `neven_local_auth` pone en `after_request` y del preflight por `X-NEVEN-Token`. Es el mismo camino que ya usan `status` y `generate`, que el usuario ejercito, por lo que no es un riesgo nuevo. La prueba de Node cubre exito, 404 con motivo, error de red y ausencia de resultado, y comprueba que no hay escritura en `location`. No sustituye la prueba en el panel.

## .m4b unico y compatibilidad con .m4a

`DEFAULT_AUDIOBOOK_EXTENSION` pasa a `.m4b` y `AUDIOBOOK_EXTENSIONS` agrupa las dos para `/api/books`, `/api/serve`, `/download` y `/download/file`. El motivo anterior de `.m4a` (autos) se anota como no medido, sin afirmarlo ni descartarlo. El test con ffmpeg real confirma contenedor mp4 con AAC y capitulos.

## Log de la suite fuera de C:\NEVEN

Limite real, ya declarado: un test lanzado como script suelto no pasa por conftest. `test_log_isolation_a03.py` falla sin el arreglo. El log de produccion queda intacto tras ctest y dos pasadas de Python.

## Verificacion y despliegue preparado

ctest 438/438 (solo `rj2xcl_tests`, porque el build completo falla por `libjulia.lib` sin versionar en el worktree; sin cambios C++). El despliegue solo se ensayo en seco. Tres destinos difieren por fin de linea (CRLF de git frente a LF desplegado), declarado. Los `.py` revisados no llevan BOM.

</details>

<details>
<summary>File map</summary>

- `src/Audiobook/neven_audiobook_server.py`: `/api/download` exacto con commonpath, `href` codificado, listados con ambas extensiones
- `src/Audiobook/api/routes.py`: escritura con la constante y filtros con `AUDIOBOOK_EXTENSIONS`
- `src/Audiobook/muxer/ffmpeg_muxer.py`: `.m4b` por defecto y `AUDIOBOOK_EXTENSIONS`
- `src/Audiobook/pipeline.py`: textos M4B
- `src/TaskPane/audiobook.js`: `downloadM4B` con fetch+Blob y toasts con motivo
- `src/conftest.py`: `NEVEN_LOG_DIR` temporal
- `src/SECURITY.md`: riesgo residual del token de QR
- `src/docs/ontologia/neven-core/neven-ontology-p3.yaml`: INV-AB-05
- `src/tests/test_audiobook_download_a03.py`, `src/tests/test_log_isolation_a03.py`, `src/tests/js/audiobook_download_check.js`: pruebas nuevas
- `.agents/tasks/a03-descarga/`: verificacion, logs y scripts de despliegue en seco

Diff completo: `git -C f:\ANTIGRAVITY\2026\NEVEN\.worktrees\a03-descarga diff 12aa43d...HEAD`

</details>


