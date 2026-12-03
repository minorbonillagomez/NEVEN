# Politica unica de srcdoc con sandbox para el HTML de los motores (A-08, SEC-07)

Un modulo nuevo, `html-sandbox.js`, concentra la politica: iframe con `sandbox="allow-scripts allow-downloads"`, sin `allow-same-origin`, fijado antes de `srcdoc`. `datalab.js`, `chart-gallery.js` y `taskpane.js` (y los bloques de `taskpane.html`) lo usan. Los fallos se informan con su motivo.

Watch for: el aislamiento real en WebView2 solo lo comprobaron con pruebas estaticas y de node. El coder deja pendiente la prueba manual de que el iframe no lee la meta `neven-token` (posible, no bloqueante).

**Verdict**: APPROVED

## High-level view

Antes, cuatro sitios concedian `allow-same-origin` o escribian con `doc.write` en iframes del mismo origen, de modo que el HTML de un motor o de la IA podia leer `<meta name="neven-token">` y llamar a 5555 con el token. Ahora todos pasan por `NEVENHtmlSandbox`, y el documento queda en origen opaco. `neven-auth.js` solo parchea el fetch de la pagina padre, asi que los fetch del iframe salen sin token.

Los informes ACP y Plotly interactivo siguen funcionando por `allow-scripts`. Las descargas CSV de los informes siguen por `allow-downloads`. El PNG/SVG de un grafico dentro del iframe ya no puede leer `contentDocument`; se hace por `postMessage` con un puente al final del srcdoc que llama a `Plotly.toImage` dentro del aislamiento. Los fallos (HTML vacio, popup bloqueado, grafico no exportable, timeout de 8 s) llegan al usuario por `showToast` con el motivo.

`buildSlotElement` y `_renderPlotlyJSON` se reutilizan: solo cambia la rama de HTML generico. La rama `<neven-plotly>`, las tablas y la descarga CSV no se tocan.

<details>
<summary>Issues (3)</summary>

1. **Aislamiento no probado en WebView2** (possible, no bloqueante) — hacer la prueba manual que el coder deja pendiente: desde un informe, `document.querySelector('meta[name=neven-token]')` y `parent.document` deben fallar.
2. **Exportaciones de chat con HTML de IA en ventana del mismo origen** (confirmed, fuera de alcance) — `taskpane.html` ~6782 y `laboratorio-econometria.html` ~912 hacen `win.document.write(html)` con mensajes del chat. No son HTML de motores en datalab/chart-gallery/taskpane.js; abrir una tarea aparte si se quiere cerrarlos.
3. **postMessage con destino `'*'`** (confirmed, bajo riesgo) — el padre envia solo `{neven:'export', id, format}` y el iframe responde tras comprobar `e.source`. No hay secretos, pero puede acotarse.

</details>

<details>
<summary>Details</summary>

### Politica en un solo punto y orden de atributos

`applyTo` fija `sandbox` antes de `srcdoc`, de modo que el documento nunca carga sin aislamiento, y agrega `referrerpolicy=no-referrer`. El iframe estatico `script-iframe` de `taskpane.html` recibe el mismo sandbox. Una busqueda en `src/TaskPane` no encuentra otra asignacion de `srcdoc`, `allow-same-origin`, `contentDocument` ni `.sandbox =` fuera del modulo. Las ventanas nuevas (`openInWindow`) escriben solo un iframe aislado con el HTML escapado en el atributo.

### Exportacion PNG/SVG por puente

El puente responde solo si `e.source === window.parent`, y el padre solo acepta mensajes con su `id` desde el `contentWindow` del iframe. Es la sustitucion correcta de `html2canvas(iframe.contentDocument)`, que con origen opaco dejaria de funcionar en silencio. Un limite: solo exporta contenido con `.js-plotly-plot`; para otro HTML informa el motivo. El boton de SVG existe en el modulo (`format`), pero `_exportChartAsPng` solo cablea PNG; el SVG de Plotly sigue por `_renderPlotlyJSON` en el padre, sin cambios.

### Alcance, invariantes y pruebas

El diff toca solo los tres JS, `taskpane.html`, el modulo nuevo, tests y la ontologia P3 (INV-TF-05 nueva, sin modificar INV-TF-01..04). No hay cambios en el servidor Python (P2 studio_backend), ni en otros SEC-*, B-08 o A-09. Ningun archivo de `.agents/tasks/` aparece en el diff. Se subio el `?v=` de los scripts modificados.

Las pruebas demuestran la politica unica: `test_ningun_sitio_concede_allow_same_origin`, `test_la_politica_es_unica_y_sin_same_origin`, `test_los_sitios_no_asignan_srcdoc_ni_escriben_en_iframes_a_mano` (parametrizado por archivo) y `test_el_modulo_no_lee_el_token_ni_hace_peticiones`, mas un script node que ejercita el modulo (orden sandbox/srcdoc, HTML vacio, popup bloqueado, exportacion exito/fallo). Resultados registrados por el coder: ctest 438/438, pytest test_html_sandbox_a08 14 OK, node OK, run_python_tests 623 pasados con 4 fallos `start_studio_4_4` por el mutex del servidor de produccion y un flaky aislado que no depende del cambio. No se reejecutaron.

Not tested: aislamiento real en WebView2 y la exportacion PNG con un Plotly cargado desde CDN dentro del iframe.

</details>

<details>
<summary>File map</summary>

- `src/TaskPane/html-sandbox.js`: modulo nuevo con la politica, ventana aislada y puente de exportacion
- `src/TaskPane/datalab.js`, `chart-gallery.js`, `taskpane.js`: usan el modulo; PNG por postMessage
- `src/TaskPane/taskpane.html`: carga del modulo, sandbox en iframe estatico, ventanas del chat, cache bust
- `docs/ontologia/neven-core/neven-ontology-p3.yaml`: INV-TF-05
- `src/tests/js/html_sandbox_check.js`, `src/tests/test_html_sandbox_a08.py`: pruebas

Diff completo: `git diff f23ef76...HEAD` en `.worktrees/a08-srcdoc`.

</details>
