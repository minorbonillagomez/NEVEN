# Gráficos al visor: diseño (D11)

Fecha: 02-12-2026. Rama `graficos-visor` (worktree `.worktrees/graficos-visor`, base `3082b98`).
Estado: **diseño con las respuestas del autor aplicadas (Q1 a Q7, 02-12-2026)**. No se ha modificado código.

## 0. Resumen

D11 pide dos cosas: eliminar `BERT.graphics.device` y que toda salida gráfica de una función se vea en el visor, actualizándose cuando cambian los datos de la hoja.

Propuesta en una frase: cada función publica su resultado visual (Plotly JSON, HTML, imagen, PDF o LaTeX) en un archivo de `C:\NEVEN\bridge\visor\`; una pestaña nueva **Visor** del TaskPane (office.js) lo muestra con `buildSlotElement`/`_renderPlotlyJSON` y lo reemplaza en el mismo lugar cada vez que la función se recalcula. La celda devuelve un texto corto (`Grafico en el visor: <titulo>`). Un helper único por motor encapsula todo. La Etapa 1 no requiere recompilar el XLL ni ControlR. La Etapa 2 (C++) hace que `NEVEN.View` publique en esa misma pestaña, de modo que el TaskPane sea el único visor.

## 0.1 Decisiones del autor (02-12-2026)

| # | Decisión | Efecto en el diseño |
|---|---|---|
| Q1 (enmendada) | El visor es una pestaña **Visor** dentro del TaskPane, todo en un solo lugar. `NEVEN.View` se hizo ventana aparte porque antes el TaskPane no convivía con la hoja; ahora sí. Se **embebe NEVEN.View en el TaskPane**: la pestaña maneja todo lo que hoy maneja `NEVEN.View` (Plotly JSON, HTML, PNG/SVG/JPG, PDF, D3, Leaflet, pivot, LaTeX, Markdown, TXT, DOCX), no solo Plotly | Apartado 11: un solo formato de envoltura con varios `tipo`, el pipeline de contenido de C++ se reutiliza y la ventana nativa pasa a compatibilidad |
| Q2 (enmendada) | Migrar de una vez las 7 funciones HTML (D3, Dashboard, Esquisse, Map, Pivot, PlotlyView, QuickPlot) al visor | Apartado 12: inventario de libros y compatibilidad |
| Q3 (enmendada) | `TipoOutput=99` de `R.ACP` sigue siendo **el mismo gráfico** (biplot ggplot2); cambia solo el destino: visor en lugar de Shape en la hoja | Apartado 5.3: el 99 conserva su ggplot (convertido a Plotly con `ggplotly`, o PNG como respaldo), ya no escribe en `C:/NEVEN/temp` ni devuelve el marcador |
| Q4 | Eliminar `BERT.graphics.device` y `NEVEN.last.plot` | Apartado 5.3 |
| Q5 | Mapa de color Plotly para la salida 3 de la ACP | Apartado 3 |
| Q6 | Clave automática sin dirección de celda | Apartado 2.3 |
| Q7 | `MP_MapaISO03` devuelve texto en lugar de `TRUE` | Apartado 4 |

Coordinación pedida: `acp-paridad` reescribe la firma de `R.ACP` en `R4XCL-AD-ACP.R`. Aquí solo se tocan las ramas 3, 12 y 99 y la llamada al helper; se rebasa sobre master antes del merge y los conflictos se resuelven conservando la firma nueva.

**Alcance y etapas.** Con Q1 y Q2 el trabajo crece (toca C++ de `NEVEN.View`). Se divide en dos etapas que se entregan y despliegan por separado:

- **Etapa 1 (sin C++):** pestaña Visor, endpoints, helpers R/Julia/Python, migración de los gráficos BERT, de ACP 3/12/99 y de las 7 funciones HTML, lint CF-14, retiro de BERT. Despliegue: solo archivos de script, servidor Studio y TaskPane.
- **Etapa 2 (C++, recompila `NEVEN64.xll`):** `NEVEN.View` publica en el visor del TaskPane en lugar de abrir la ventana nativa (apartado 11.4). Etapa independiente: la Etapa 1 funciona completa sin ella.
## 1. Inventario de salidas gráficas

Medido sobre `src/libreria`, `src/startup`, `src/Core` y 173 libros (`src/libreria/EJEMPLOS`, `C:\NEVEN\examples`, `F:\ordenar`).

### 1.1 R

| Origen | Mecanismo | Qué devuelve hoy la celda | Resultado visible |
|---|---|---|---|
| `R4XCL-AD-ACP.R` TipoOutput 3 (líneas 63-70) | `BERT.graphics.device` + `PerformanceAnalytics::chart.Correlation` + `dev.off()` | `"Grafico de Correlaciones Ejecutado"` | Ninguno: PNG en `Documents\NEVEN\graphics` |
| `R4XCL-AD-ACP.R` TipoOutput 12 (181-184) | `BERT.graphics.device` + `biplot()` | `"Biplot Ejecutado"` | Ninguno (lo que reportó el autor) |
| `R4XCL-AD-ACP.R` TipoOutput 99 (~211-300) | `ggsave`/`png` a `C:/NEVEN/temp/nevenx_*.png` y un `data.frame` con `NEVEN_EMBED_CHART` | La tabla marcadora; el C++ (`basic_functions.cc:2031-2190`) la detecta y crea un Shape con `RJ2XCLGraphics::UpdateGraphics` | Imagen estática en la hoja. Los PNG de `temp` no se borran nunca |
| `R4XCL-AD-ACP.R` TipoOutput 14 (`.ml_html_report`) | HTML autocontenido con Plotly por CDN | El HTML como texto | Se ve si el usuario lo envuelve en `=NEVEN.View(...)`. Referencia de cómo se muestra HTML hoy |
| `R4XCL-AD-NonParRolCor.R` `AD_NonParRolCor` (l.30-66) y `AD_plot_rolcor_estim_heatmap` (l.82-113, oculta) | `BERT.graphics.device`; en la segunda el `dev.off()` está comentado | `"Ver resultado"` | Ninguno |
| `R4XCL-AD-TextMining.R` `TM_TextMining` TipoOutput 1 (l.86-98) | `BERT.graphics.device` + `wordcloud` | `"Word Cloud"` | Ninguno |
| `R4XCL-AD-TextMining.R` TipoOutput 3 (l.105-114) | `barplot()` sin dispositivo | `"Word Cloud"` | Ninguno (dibuja en un dispositivo inexistente) |
| `R4XCL-GR-Graficacion.R` `GR_Graficos.D` (l.65-83) | `BERT.graphics.device` + `boxplot()`; las demás salidas son `"EN PROCESO"` | `"Ver Gráfico"` | Ninguno |
| `R4XCL-GR-Mapa.R` `MP_MapaISO03` (l.36-64) | `BERT.graphics.device` + `rworldmap::mapCountryData` | `TRUE` (invisible) | Ninguno |
| `R4XCL-GR-QuickPlot.R` | `png()` directo (TipoOutput <= 6) y ggplotly + `saveWidget` | Ruta del PNG/HTML | Solo si el usuario la abre; PNG en `webview2-data` |
| `R4XCL-GR-PlotlyView.R`, `R4XCL-AD-D3.R`, `-Dashboard.R`, `-Esquisse.R`, `-Map.R`, `-Pivot.R` | `saveWidget`/HTML propio | Ruta o HTML; la ayuda de cada una indica `=NEVEN.v(R.X(...))` | Visible en la ventana nativa si el usuario envuelve la fórmula |
| `GR_*.Studio.R`, `RG_*.Studio.R`, `UC_*.Studio.R`, `R4XCL-AD-ACP.Studio.R` | Plotly JSON como `<neven-plotly>base64</neven-plotly>` | No son funciones de Excel: devuelven slots a Data Lab | Se ven en Data Lab con `buildSlotElement`. **Es el formato que se reutiliza** |

Dispositivo y accesorios: `startup.r:35-48` (`BERT.graphics.device`, `NEVEN.last.plot`, variable `.neven.last.plot`), filtro de registro `excel_api_functions.cc:236-237`, lista interna del lint `neven_lint.py:64`. `NEVEN.last.plot` no tiene ningún llamador en el repo.

Total de llamadas a `BERT.graphics.device` en `src/libreria`: 7, en 5 archivos. Fuera de la librería: la definición y las dos entradas de filtro. Documentos que lo mencionan: 4.

### 1.2 Julia

`J4XCL-ML-Avanzado.jl` `_ml_html_report` (6 llamadas: KNN, Random Forest, Árbol, ACP, Gradient Boosting, Red Neuronal) devuelve HTML con Plotly por CDN como texto. No hay otro gráfico en `libreria/JULIA`. `NEVEN.Chart.J` genera un PNG con Plots.jl desde C++ (Shape). `J.ACP` hoy solo tiene salidas 0..5 (D10 lo lleva a 0..14, lo que incluye 3 y 12: necesita el helper).

### 1.3 Python

HTML con Plotly por CDN generado a mano como texto en `ml_classification.py`, `ml_regression.py`, `dashboard_builder.py`, `data_studio.py`, `geo_visualization.py`, `text_analysis.py`, `timeline_viewer.py` (el usuario los abre con `NEVEN.View`). `TM_TextAnalysis.Studio.py` produce `<neven-plotly>` para Data Lab. `startup.py:97-120` define `render_plot` (matplotlib a bytes) registrada como función. `NEVEN.Chart.P` (C++, matplotlib a Shape). `P.ACP` hoy solo tiene 0..5.

### 1.4 C++ (no se toca en esta tarea)

`NEVEN.Chart.R/P/J` (`basic_functions.cc` ~2195-2510) crean un Shape en la hoja a pedido explícito del usuario. Es una función distinta, no legado BERT. Se deja como está.

### 1.5 Uso real en libros

Fórmulas que llegan a estas salidas: `R4XL-Mapas.xlsx` (`R.MP_MapaISO03`, 3 fórmulas), `R4XL-SeriesDeTiempo.xlsx` (`R.GR_Graficos.D()`, 3), `R4XL-TextMining.xlsx` (`R.TM_TextMining`, 3), `PRUEBA JULIA 0.xlsm` (`R.GR_PlotlyView`). Ningún libro llama a `R.ACP` con TipoOutput 3, 12 o 99. Los libros de ejemplo (`R4XL-Mapas`, `R4XL-TextMining`, `R4XL-SeriesDeTiempo`) sirven como casos de prueba manual.

## 2. Cómo funciona el visor hoy y qué falta

### 2.1 Visor nativo (`NEVEN.View`)

- La función de Excel registrada es `NEVEN.View` (`basic_functions.h:48`, C++ `RJ_View`). El nombre `NEVEN.v` fue renombrado a `NEVEN.View` (histórico de agosto y auditoría PROD-07) y ya no está registrado en `Core/`, aunque las ayudas de las funciones R y la ayuda de Excel (`basic_functions.cc:1050`) siguen citándolo. Consecuencia: las 13 fórmulas con `NEVEN.v` de los libros (apartado 12) probablemente dan `#NOMBRE?` hoy; no hay ningún libro con `NEVEN.View` (por verificar en Excel).
- Entrada: texto o ruta. `ContentPipeline` decide: `IsHtmlFile`, `IsInlineHtml`, `IsMarkdown` (lo envuelve con marked.js), `IsPdfFile`, `IsTxtFile`, `IsDocxFile`/`IsDocFile` (Pandoc); si no, navega a la ruta o URL.
- Recálculo: `RJ_View` guarda en una variable estática el último visor (`last_view_viewer_id`). Si sigue vivo, calcula el hash del contenido nuevo contra el capturado; si es igual no hace nada, si cambió **navega el mismo visor** (`NavigateViewerToString`/`ToFile`). Es decir, un `=NEVEN.View(R.D3(...))` ya se refresca en sitio sin abrir ventanas nuevas.
- Límites: una sola ventana "última" compartida por todas las fórmulas (dos fórmulas se pisan), máximo 8 visores con expulsión FIFO, presión de memoria 512 MB, `NavigateToString` de WebView2 (tope de tamaño del propio WebView2 no medido aquí).
- Canal de datos hacia el visor: `NEVEN.View.Send` y `ViewerManager::SendToViewer` hacen `PostWebMessageAsJson`. Canal de vuelta: `PostMessageBridge` con las acciones `write-cell`, `notify`, `save-request`, `sim-command`. `ViewerManager.cc:256` lo invoca con `application_dispatch = nullptr`, por lo que `write-cell` desde la ventana nativa no llega a Excel (no verifiqué si `HandleWriteCell` lo resuelve por otra vía).
- No hay office.js en esa ventana: no puede leer la hoja ni escuchar cambios. Se entera de un cambio solo porque la fórmula se recalcula y reenvía contenido.

### 2.2 Visor del TaskPane (manifiesto + office.js)

- `src/TaskPane/manifest.xml`: aplicación de tipo TaskPaneApp, `https://localhost:5555/taskpane.html`, `ReadWriteDocument`, requisito `ExcelApi 1.1`.
- Pestañas actuales: Data Studio, Data Lab, Data IA, Econometría, Presentaciones, Run Script, Audiolibros, Ajustes, Ayuda. No existe pestaña de gráficos. `taskpane.js:1040-1060` (`loadViewerHTML`, `loadActiveViewerFromBridge`) es un resto antiguo que lee la clave `active_viewer` del bridge.
- Renderizado: `buildSlotElement(slot)` (`datalab.js:1528`) con `type: 'html'`: si el valor contiene `<neven-plotly>` llama a `_renderPlotlyJSON` (`datalab.js:1888`, decodifica base64, aplica tema oscuro, `Plotly.newPlot`, botones PNG, SVG y Enviar a Slide); si no, `NEVENHtmlSandbox.createFrame` (iframe con `sandbox="allow-scripts allow-downloads"`, sin `allow-same-origin`). Run Script ya reutiliza este camino (`taskpane.html:5365-5400`).
- office.js ya se usa: `Office.onReady`, `Excel.run`, y un objeto de "binding" (`taskpane.html:2440-2560`) que registra `sheet.onChanged` y `sheet.onCalculated` con antirrebote.
- Canal Excel a TaskPane existente: archivos JSON en `C:\NEVEN\bridge\<clave>.json`, leídos con `GET /api/bridge/pull?key=`. El directorio `bridge\` ya es un directorio de datos con escritura permitida (plan `harden-instdir-acl`, clase datos).
- Servidor `neven_http_server.py`: los POST exigen `X-NEVEN-Token`, todos los métodos pasan `_guard_local` (Host/Origin locales) y el limitador de 300 peticiones por 60 s. Un bug conocido (Delta 29-11) cuelga el servidor monohilo si la primera petición a un motor tarda.

### 2.3 Qué hace falta para que el gráfico se regenere al recalcular

Excel recalcula la celda cuando cambian sus precedentes; la función vuelve a correr. Entonces el helper debe:

1. Calcular el gráfico nuevo.
2. Compararlo (hash) con el último publicado bajo la misma **clave**; si es igual, no escribir nada.
3. Si cambió, escribirlo de forma atómica sobre el mismo archivo.

El visor detecta el cambio de versión y reemplaza el contenido de la tarjeta de esa clave. No se crea ventana ni pestaña nueva por recálculo.

**Identidad (clave).** Una UDF no recibe la dirección de su celda: no existe `xlfCaller` en el código (búsqueda en `Core`, `ControlR`, `Common`, `startup`: 0 resultados) ni argumento de contexto en el protocolo a ControlR. Clave propuesta:

`<Motor>.<Procedimiento>.<TipoOutput>.<h8>`, con `h8` = primeros 8 hex de md5 de los nombres de columna de `SetDatosX`/`SetDatosY`. Cambiar valores no cambia la clave (se actualiza el mismo panel). Cambiar las columnas sí crea un panel nuevo; los huérfanos se limpian (ver 6). Dos celdas con la misma función, salida y columnas comparten panel (acepto esa colisión: son el mismo gráfico). Si más adelante se quiere la dirección real de la celda: añadir `xlfCaller` en el XLL y pasarla a ControlR por una variable de entorno de llamada; son cambios en C++ (recompilar XLL y ControlR), por eso queda fuera (Q6). El parámetro `celda` del helper queda reservado y vacío.

**Cómo se entera el TaskPane.** Dos disparadores combinados:

- office.js: si `Office.context.requirements.isSetSupported('ExcelApi','1.9')`, `context.workbook.worksheets.onCalculated` (todas las hojas) dispara una consulta con antirrebote de 300 ms. Sin cambiar el manifiesto: detección en tiempo de ejecución, no se sube `MinVersion` (cambiarlo exige volver a cargar el complemento).
- Sondeo de respaldo: `GET /api/visor/list` cada 2 s con la pestaña visible y cada 10 s oculta. Cubre resultados que lleguen después del evento de cálculo y Excel sin soporte 1.9.

Con el sondeo basta para funcionar; office.js reduce la latencia y deja el sondeo lento. Un tercer uso de office.js, opcional y barato: botón "ir a la celda" no es posible sin dirección (Q6), se omite.

## 3. Formato recomendado

| Formato | Interactivo | Reutiliza | Peso típico | Cuándo |
|---|---|---|---|---|
| **Plotly JSON** (`<neven-plotly>base64</neven-plotly>`) | Sí (zoom, hover, PNG/SVG, Enviar a Slide) | `_renderPlotlyJSON` sin cambios; el mismo formato ya usan 20 funciones `.Studio` | 50-300 KB | Por defecto |
| HTML completo | Depende | `NEVENHtmlSandbox` | 0,2-5 MB | Mapas Leaflet, informes ML, dashboards ya existentes |
| PNG en `<img>` base64 dentro de HTML | No | `NEVENHtmlSandbox` | 50-400 KB | Último recurso: gráficos de base R/ggplot sin equivalente Plotly (nube de palabras) |
| Imagen (PNG/JPG/SVG en `<img>`), PDF, LaTeX | No (imagen, PDF) / sí (LaTeX con KaTeX) | casos nuevos de `buildSlotElement` | variable | Contenido que ya maneja `NEVEN.View` (apartado 11.1) |

Todo se almacena en una envoltura con el campo `tipo` y se convierte a slot de Data Lab. El renderer es el mismo `buildSlotElement`, con tres casos nuevos (`image`, `pdf`, `latex`; apartado 11.1), de modo que no hay renderer paralelo (INV-TF-01).

Por gráfico:

| Gráfico | Formato | Construcción |
|---|---|---|
| Biplot ACP (12) y 99 | Plotly | Dispersión de puntuaciones + flechas de cargas con etiquetas; reutiliza la lógica de `R4XCL-AD-ACP.Studio.R` (círculo y plano factorial, JSON manual) extraída a un constructor interno compartido. Sobre 2000 observaciones usa `scattergl` y redondea a 4 decimales |
| Correlaciones ACP (3) | Plotly | `heatmap` de `cor(DT)` con valores en las celdas (Q5) |
| NonParRolCor | Plotly | `heatmap` de `X_Y$matcor` (ya calculado) con ejes de ventanas; si falta algún dato, PNG |
| TextMining 1 (nube) | PNG | `wordcloud` no tiene equivalente Plotly fiable; se captura con el dispositivo interno del helper |
| TextMining 3 (barras) | Plotly | `bar` horizontal de las 10 palabras |
| `GR_Graficos.D` (boxplot) | Plotly | `box` por columna |
| `MP_MapaISO03` | Plotly | `choropleth` con `locationmode: 'ISO-3'`. Necesita el topojson que plotly.js baja de su CDN, igual que plotly.js mismo |
| Informes ML de Julia/Python/R (`_ml_html_report`) | HTML | Sin cambios de contenido |

Dependencias medidas en esta máquina (solo lectura):

- R 4.4.1 (`%LOCALAPPDATA%\R\win-library\4.4`): `plotly`, `jsonlite`, `htmlwidgets`, `ggplot2`, `base64enc`, `leaflet`, `FactoMineR`, `factoextra`, `httr`, `curl` instalados. No están en la biblioteca del sistema. `PerformanceAnalytics`, `wordcloud`, `rworldmap` no se comprobaron (siguen siendo opcionales con `requireNamespace`).
- Python (el del PATH): `plotly 7.1.0` instalado. No comprobé que sea el intérprete de ControlPython; hay que confirmarlo en la implementación.
- Julia (`~/.julia/packages`): `JSON3`, `JSON`, `Plots`. **No hay `PlotlyJS` ni `PlotlyBase`.** El helper de Julia construye el diccionario Plotly a mano y lo serializa con `JSON3`, igual que hacen las funciones R `.Studio` (JSON manual). No se agrega ningún paquete.
- Navegador del TaskPane: Plotly 2.32.0 viene por CDN (`taskpane.html:39`); sin internet no hay gráficos (limitación ya existente). Backlog: empaquetar `plotly.min.js` local.

## 4. Qué devuelve la celda (contrato y D5)

- Éxito: texto constante `Grafico en el visor: <titulo>`. Sin marca de hora: un texto que cambiara en cada recálculo propagaría recálculos a las celdas dependientes. Un UDF no puede devolver un hipervínculo; descartado.
- Error: el helper llama a `stop(mensaje)`. ControlR ya lo traduce a `#NEVEN! R.<Proc>: <mensaje>` (D5, commit `d6d2d91`). Julia y Python equivalentes con su excepción.
- Archivos fuente en ASCII (CF-07, INV-NX-01): sin tildes ni caracteres especiales en los textos nuevos.
- Cambios de valor visibles para el usuario: `MP_MapaISO03` pasa de `TRUE` a texto (Q7); ACP 3 y 12 cambian de `"... Ejecutado"` a `"Grafico en el visor: ..."`; `AD_NonParRolCor`/`GR_Graficos.D`/`TM_TextMining` cambian su texto (`"Ver resultado"`, `"Ver Gráfico"`, `"Word Cloud"`). Las 7 funciones HTML (apartado 12) pasan de devolver una ruta a devolver el mismo texto. Ningún libro depende del texto (son salidas finales de celda, no precedentes de otras fórmulas en los ejemplos revisados).

## 5. Helper único por motor y lint

### 5.1 Helpers

| Motor | Nombre | Archivo | Por qué ese nombre |
|---|---|---|---|
| R | `.neven_visor(grafico, nombre, titulo = nombre, huella = NULL, celda = NULL)` | `src/libreria/R/R4XCL-0-Visor.R` (nuevo) | El prefijo `.neven_` ya es el patrón de helpers internos (`.neven_webview_dir`) y `excel_api_functions.cc:239-241` los oculta del registro de Excel; `ls()` tampoco los lista |
| Julia | `_neven_visor(grafico; nombre, titulo, huella, celda)` | `src/libreria/JULIA/J4XCL-Visor.jl` (nuevo) | El prefijo `_` también se oculta (`fname[0] == '_'`) |
| Python | `neven_visor(...)` | `src/libreria/PYTHON/neven_visor.py` (nuevo, sin `register_function`) | En Python solo es visible lo registrado |

`grafico` acepta: una ruta a `.png`, `.jpg`, `.svg` o `.html` (se lee y se publica como `image` o `html`), lista `list(data=, layout=)` o equivalente (Plotly), objeto `plotly` (se pasa por `plotly_build`), objeto `ggplot` (`plotly::ggplotly`; si falla, PNG por dispositivo interno), texto HTML (empieza por `<`), o una función sin argumentos que dibuja con gráficos base (se captura a PNG en un dispositivo temporal que solo el helper abre). Devuelve el texto de la celda.

Es el **único lugar** donde se permite abrir un dispositivo gráfico (`png()`).

Contrato interno del helper (R; Julia y Python equivalentes):

| Entrada | Regla | Si falla |
|---|---|---|
| `nombre` | Obligatorio, texto 1-60 caracteres. Se normaliza a `[A-Za-z0-9_.-]`; otros caracteres pasan a `_` | `stop("nombre de grafico vacio")` (fatal, sin escritura) |
| `titulo` | Opcional, 1-120 caracteres, recortado | Usa `nombre` |
| `huella` | Opcional, vector de texto (nombres de columna) | Sin huella: clave sin sufijo |
| `grafico` | Uno de los tipos de arriba | `stop("tipo de grafico no soportado: <clase>")` |
| Tamaño del valor | Máximo 5 MB tras serializar | `stop("grafico de <n> MB supera el limite de 5 MB")` |
| `jsonlite` ausente | Necesario para Plotly | `stop("falta el paquete jsonlite: =R.instalar(\"jsonlite\")")` |
| Escritura | `bridge\visor\` se crea si falta; escritura a `<clave>.json.tmp` y `file.rename` (sustituye) | `stop("no se pudo escribir <ruta>: <causa>")`. Recuperable: el siguiente recálculo reintenta. Se registra en la consola del motor con `message()` |
| Hash igual al publicado | No escribe | No es error; devuelve el mismo texto |

Dónde se hace cumplir cada invariante:

- Normalización de nombre, límite de tamaño, escritura atómica y hash: **helper** (única escritura).
- Lista blanca del nombre de archivo y no salirse del directorio: **servidor HTTP** (nunca confía en el helper).
- Todo HTML se muestra en iframe aislado: **TaskPane** (`html-sandbox.js`). Plotly se parsea con `JSON.parse`, sin `eval`.

Envoltura en disco (`C:\NEVEN\bridge\visor\<clave>.json`, UTF-8 sin BOM):

```json
{"v":1,"clave":"R.ACP.12.a1b2c3d4","titulo":"Biplot ACP","motor":"R","proc":"ACP",
 "tipo":"plotly","hash":"<md5 del valor>","actualizado":"2026-12-02T12:41:07Z",
 "valor":"<html><body><neven-plotly>BASE64</neven-plotly></body></html>"}
```

### 5.2 Regla de lint

Nueva regla `CF-14` en `src/scripts/neven_lint.py`, modo `--enforce` sin lista blanca (como CF-13): en archivos de `src/libreria` (R, Julia, Python) queda prohibido `BERT.graphics.device`, `png(`, `jpeg(`, `svg(`, `bmp(`, `tiff(`, `pdf(`, `dev.new(`, `ggsave(`, `plt.savefig(`, `savefig(` (Julia `Plots`), `plt.show(`. Excepciones por archivo: `R4XCL-0-Visor.R`, `J4XCL-Visor.jl`, `neven_visor.py` y las funciones `.Studio` (no salen a Excel). `saveWidget` queda permitido solo dentro de `R.Pivot` (genera un HTML temporal que el helper lee y borra) y en el helper; las otras funciones migradas no lo usan. Pruebas: casos positivos y negativos en `tests/test_neven_lint.py`.

### 5.3 `TipoOutput=99` y `startup.r`

- 99 (Q3): sigue siendo **el mismo gráfico** que hoy (biplot ggplot2 con puntos y flechas de `R4XCL-AD-ACP.R` líneas ~223-272). Solo cambia el destino: se construye el mismo `ggplot` `p`, se pasa a `plotly::ggplotly(p)` y se publica con `.neven_visor` (tipo `plotly`); si `ggplotly` falla, se publica el PNG (tipo `image`). Ya no se escribe en `C:/NEVEN/temp/nevenx_*.png` ni se devuelve el `data.frame` con `NEVEN_EMBED_CHART`; la celda devuelve `Grafico en el visor: Biplot ACP`. 12 pasa a usar el mismo constructor, de modo que 12 y 99 muestran el mismo biplot. El código C++ de Shapes (`basic_functions.cc:2031-2190`) queda sin uso por la ACP pero se conserva porque `NEVEN.Chart.R/P/J` usa `RJ2XCLGraphics`; limpiar el detector del marcador se anota en backlog (recompila XLL).
- `startup.r`: eliminar `BERT.graphics.device` y `NEVEN.last.plot` (líneas 33-48). Quitar la entrada de `R_INTERNAL_NAMES` en el lint. El filtro de `excel_api_functions.cc:236-237` se deja (inofensivo; se retira en la próxima limpieza de C++). Alternativa descartada: shim que redirija al visor, porque `dev.off()` lo llama el código del usuario y no se puede enganchar sin sobrescribir una función base.

## 6. Cambios por archivo

### Etapa 1 (sin C++)

| Archivo (en `src/`) | Cambio |
|---|---|
| `startup/neven_http_server.py` | GET nuevos en `do_GET`: `api/visor/list` (metadatos de cada `*.json` en `bridge/visor`, sin `valor`, orden por `actualizado`), `api/visor/get?clave=` (el JSON completo) y `api/visor/file?clave=` (sirve el PDF o archivo binario asociado de esa clave con su `Content-Type`, solo desde `bridge/visor/files`). Validación: `clave` obligatoria, regex `^[A-Za-z0-9_.-]{1,120}$`, sin `..`, ruta resuelta dentro del directorio. Errores: 400 clave inválida, 404 inexistente, 500 JSON corrupto (WARNING en el log y se omite en `list`). Se ignoran `*.tmp`. Directorio como el de `bridge` (`dirname(staticDir)/bridge/visor`). Sin POST ni token nuevo |
| `TaskPane/visor.js` (nuevo, ES5/ES6 sin transpilar, INV-TF-04) | Estado por clave, sondeo, hook office.js, reemplazo de tarjeta, botón "Quitar" (oculta hasta nueva versión), aviso si el servidor responde 404 ("reinicie NEVEN Studio"). Usa `buildSlotElement`; no llama a `Plotly.newPlot` (INV-TF-01) |
| `TaskPane/datalab.js` | `buildSlotElement` gana tres casos, `image`, `pdf` y `latex` (apartado 11.1). Es el mismo renderer ampliado, no uno paralelo; INV-TF-01 se conserva. `node --check` |
| `TaskPane/taskpane.html` | Pestaña `data-tab="visor"`, su `tab-content` y `<script src="visor.js">` después de `datalab.js`. Al llegar una clave nueva, `Office.addin.showAsTaskpane()` si está disponible y se selecciona la pestaña (una vez por clave y sesión) |
| `libreria/R/R4XCL-0-Visor.R` (nuevo) | `.neven_visor` y constructores internos (`.neven_visor_biplot`, `.neven_visor_heatmap`) |
| `libreria/R/R4XCL-AD-ACP.R` | Solo las ramas 3, 12 y 99 y la llamada al helper; no se reformatea el archivo ni se toca la firma (la reescribe `acp-paridad`) |
| `libreria/R/R4XCL-AD-NonParRolCor.R`, `-TextMining.R`, `R4XCL-GR-Graficacion.R`, `R4XCL-GR-Mapa.R` | `BERT.graphics.device`/`dev.off` por `.neven_visor` |
| `libreria/R/R4XCL-AD-D3.R`, `-Dashboard.R`, `-Esquisse.R`, `-Map.R`, `-Pivot.R`, `R4XCL-GR-PlotlyView.R`, `-QuickPlot.R` | Migración de Q2 (apartado 12) |
| `libreria/JULIA/J4XCL-Visor.jl`, `libreria/PYTHON/neven_visor.py` (nuevos) | Helpers equivalentes (Plotly a mano en Julia; `plotly.graph_objects` en Python) |
| `startup/startup.r` | Retirar `BERT.graphics.device` y `NEVEN.last.plot` (líneas 33-48) |
| `scripts/neven_lint.py` (+ test) | CF-14; quitar `NEVEN.last.plot` de `R_INTERNAL_NAMES` |
| `docs/CONTRATO_FUNCIONES.md` | §5.4 y §9: los gráficos van al visor con el helper, `png()` prohibido; regla CF-14 |
| `android/ontologia/neven-core/neven-ontology-p1.yaml`, `-p2.yaml`, `-p3.yaml` | P1 `startup_r`: ya no define `BERT.graphics.device`. P2 `libreria_r`: invariante nueva, todo gráfico sale por `.neven_visor`. P3 `taskpane_frontend`: pestaña Visor, tipos admitidos y su contrato con `buildSlotElement` |

### Etapa 2 (C++; recompila `NEVEN64.xll`)

| Archivo | Cambio |
|---|---|
| `Common/VisorPublisher.h/.cc` (nuevo) | Escribe la envoltura JSON del visor (mismo esquema `v:1` que los helpers), con escritura atómica, hash y límites. Lo usan `RJ_View` y, más adelante, cualquier módulo C++ |
| `Core/src/basic_functions.cc` (`RJ_View`, `RJ_ViewerClose`, `RJ_ViewerList`) | `RJ_View` clasifica con `ContentPipeline` (sin cambios) y, según `WebView2.viewerTarget`, publica con `VisorPublisher` o abre la ventana nativa como hoy (apartado 11.4) |
| `Core/include/basic_functions.h` | `NEVEN.View` pasa de `UQ` a `UQQ`: segundo argumento opcional `Nombre` (clave estable). Compatible con las fórmulas existentes |
| `Common/CMakeLists.txt`, `tests/` | Archivo nuevo en `Common`, tests GTest de `VisorPublisher` (esquema, atómico, límites) con el mock de sistema de archivos existente |
| `Install/` (plantilla de `neven-config.json`) | Clave `WebView2.viewerTarget` (`"taskpane"` por defecto, `"native"`). INV-BLD-04 (empaquetado del template) revisado |

No se tocan en ninguna etapa: `ControlR`, `R4XCL-AD-KMedias.R` (otro workflow), `manifest.xml`, `NEVEN.Chart.*`, `PlutoManager`, `REPLManager`, `PresentationBuilder`.

## 7. Plan por etapas

**Etapa 1**

1. Servidor y pestaña Visor (sin motores). Prueba con archivos escritos a mano en `bridge/visor` para los tipos plotly, html, image, pdf, latex. Prototipo P1 (apartado 11.5): PDF dentro del TaskPane.
2. Helper R y su prueba (`tests/test_visor_r.R`).
3. Migrar ACP 3/12/99, NonParRolCor, TextMining, Graficación, Mapa.
4. Migrar las 7 funciones HTML (apartado 12).
5. Helpers Julia y Python; migrar los constructores HTML de Julia (`_ml_html_report`) y Python (`dashboard_builder`, `data_studio`, `geo_visualization`, `ml_*`, `text_analysis`, `timeline_viewer`) al helper, un cambio de una línea por función. Avisar a `acp-paridad`: `J.ACP`/`P.ACP` 3 y 12 usan estos helpers.
6. CF-14, retiro de `startup.r`, documentos y ontologías.
7. Paquete de despliegue sin ejecutarlo (`neven_http_server.py` pide reiniciar Studio; `visor.js`, `datalab.js`, `taskpane.html` no; los `.R` piden Excel cerrado), con hashes y respaldo.
8. Rebase sobre master (con `acp-paridad` y `sin-rownames` ya integrados si es posible).

**Etapa 2** (después de desplegar y probar la 1)

9. `VisorPublisher` y su test. 10. `RJ_View` con `viewerTarget`. 11. Argumento `Nombre`. 12. Pruebas en Excel de `NEVEN.View` con HTML, MD, TXT, DOCX, PDF, imagen. 13. Paquete de despliegue (XLL: requiere cierre de Excel).

Orden de merge sugerido: `sin-rownames`, esta tarea (Etapa 1), `acp-paridad`; Etapa 2 después.

## 8. Pruebas

Automáticas (los de motor se ejecutan a mano con `Rscript`, `julia`, `pytest`, como hoy; ctest no necesita Excel):

- R (`tests/test_visor_r.R`): publica una lista Plotly; el archivo existe, parsea y tiene `tipo:"plotly"`; una segunda llamada con el mismo contenido no cambia el `mtime`; contenido distinto sí y la clave no cambia; nombre con `..\` se normaliza; más de 5 MB da error; directorio sin permiso da error; `file.rename` sustituye un destino existente en Windows; `.neven_visor` acepta ruta `.png`/`.svg`/`.html` y produce `image`/`html`; `R.ACP(...,12)` y `99` escriben un Plotly con puntos y flechas; `R.ACP(...,3)` un `heatmap` P x P; ninguna llamada a `png()` fuera del helper.
- Funciones migradas (Q2): para cada una, llamar con datos de ejemplo y comprobar que el archivo del visor existe, el texto devuelto empieza por `Grafico en el visor:` y no se crea archivo nuevo en `webview2-data`.
- Servidor (`tests/test_visor_endpoints.py`): list vacío y con dos claves, get válido, get con `..`, `%2e%2e`, clave de 121 caracteres, `.tmp` ignorado, JSON corrupto omitido, `file` solo sirve desde `files/`, Host no local rechazado (403).
- JS (`tests/js/visor_check.js`, estilo `html_sandbox_check.js`): `node --check`; con DOM simulado, una versión nueva reemplaza la tarjeta sin duplicarla; sin cambio no redibuja; 404 muestra el aviso; cada `tipo` crea el elemento esperado.
- Lint: CF-14 detecta `png(` en un `.R` de prueba y acepta el helper.
- Etapa 2 (GTest): `VisorPublisher` escribe un esquema válido, es atómico, respeta límites; `RJ_View` con `viewerTarget=native` conserva el comportamiento de hoy.
- ctest existente (466 al cierre de Fase 1) debe seguir verde.

Manuales en Excel (el autor, con Excel abierto):

1. `R4XL-ACP.xlsx` con `=R.ACP(rango,...,12)`: aparece el biplot en la pestaña Visor.
2. Cambiar un valor del rango: el gráfico se actualiza en menos de 3 s, sin ventana nueva y en la misma tarjeta.
3. Cerrar el panel, recalcular y reabrir: muestra el último gráfico.
4. Dos fórmulas (ACP 3 y ACP 12): dos tarjetas. ACP 99 muestra el mismo biplot que 12.
5. `R4XL-Mapas.xlsx`, `R4XL-TextMining.xlsx`, `R4XL-SeriesDeTiempo.xlsx`.
6. `=R.Pivot`, `=R.Dashboard`, `=R.D3`, `=R.Esquisse`, `=R.Map`, `=R.GR_PlotlyView`, `=R.GR_QuickPlot`: cada una en el visor, sin ventana aparte.
7. Fórmula con error (rango sin encabezado): `#NEVEN! R.ACP: ...`.
8. Medición: tiempo del helper por recálculo (objetivo: menos de 150 ms sobre el cómputo con 500 filas) y tamaño del JSON del biplot con 5000 observaciones.
9. Etapa 2: `=NEVEN.View("C:/ruta/informe.html")`, `.md`, `.txt`, `.docx`, `.pdf`, `.png`; cambiar el archivo y recalcular: la misma tarjeta se actualiza.

## 9. Riesgos

| Riesgo | Efecto | Mitigación |
|---|---|---|
| Recálculos frecuentes (el usuario edita celda por celda) | La función corre en cada edición; el coste lo domina el cálculo del motor | Hash: sin cambio no se escribe; el TaskPane usa antirrebote de 300 ms y sondeo de 2 s (30 peticiones/min; el limitador permite 300) |
| Muchos gráficos | Pestaña lenta, archivos que crecen | Máximo 12 claves en `visor/`; al publicar se borran las más antiguas y las de más de 7 días. Tarjetas plegables |
| Clave huérfana al cambiar columnas | Panel viejo queda | Misma limpieza y botón Quitar |
| Excel sin visor abierto | Nadie ve el gráfico | El archivo persiste; al abrir la pestaña se carga el último. La primera publicación de una clave intenta `showAsTaskpane()`. El texto de la celda indica dónde mirar |
| Servidor Studio no reiniciado o caído | Pestaña sin datos | Aviso claro en el TaskPane; las funciones no dependen del servidor (escriben archivos). En Etapa 2, `NEVEN.View` cae a la ventana nativa si no puede publicar |
| Servidor monohilo colgado (bug abierto) | Pestaña congelada | Los endpoints solo leen archivos; el bug se corrige aparte |
| PDF en el TaskPane | Chromium no muestra PDF dentro de un iframe con `sandbox` | PDF en iframe sin sandbox y sin scripts (contenido no ejecutable) servido desde `api/visor/file`. Prototipo P1 antes de comprometerlo; si falla, el tipo `pdf` muestra un enlace "abrir en ventana nativa" |
| HTML con recursos locales relativos | `srcdoc` en origen opaco no los carga | Se admite solo HTML autocontenido (CDN o datos inline, como los de hoy). Un HTML con rutas locales relativas se detecta (busca `src="` o `href="` sin esquema) y, en Etapa 2, usa la ventana nativa |
| HTML pesado (plotly selfcontained de `saveWidget` ~3,5 MB) | Cerca del límite de 5 MB | `GR_PlotlyView` y la rama ggplotly de `GR_QuickPlot` publican Plotly JSON (decenas de KB) en lugar de `saveWidget` |
| Pérdida de zoom al reemplazar la tarjeta | Molesto al explorar | Primera entrega reemplaza; mejora posterior con `Plotly.react` y `uirevision` dentro de `_renderPlotlyJSON` |
| `NEVEN.View(...)` en un libro envolviendo una función ya migrada | Abre ventana nativa con el texto del visor | Etapa 1: 0 libros lo usan; Etapa 2: `RJ_View` reconoce el prefijo `Grafico en el visor:` y devuelve el texto sin abrir nada |
| Dos libros o instancias de Excel con la misma clave | Se pisan | Aceptado; resuelto con `xlfCaller` (Q6, fase posterior) |
| Escritura en un directorio con `Authenticated Users: Modify` | Otro proceso local podría dejar contenido | Plotly se parsea como JSON; HTML en iframe sin `allow-same-origin`; nombre validado en el servidor; mismo nivel de exposición que el resto de `bridge\` |
| Plotly, D3, Leaflet, marked, KaTeX por CDN | Sin internet no hay gráficos | Ya es así hoy; backlog: copias locales |
| Cambia el valor de celda de funciones que devolvían texto, `TRUE` o ruta | Libros que muestren ese valor | Medido: solo los 3 libros de ejemplo y las fórmulas de `NEVEN.v` (apartado 12); Q7 |
| `file.rename` sobre destino existente en Windows | Escritura fallida | Prueba explícita; respaldo `file.copy(overwrite=TRUE)` + `unlink` |
| Conflicto de merge en `R4XCL-AD-ACP.R` con `acp-paridad` | Retrabajo | Ver 0.1 y 7: rebase, conservando la firma nueva |
| `plotly` de Python no es el de ControlPython | Helper falla en P | Comprobar en el paso 5; si falta, `stop("falta el paquete plotly")` con el comando de instalación |
| Alcance de la Etapa 2 (C++) | XLL nuevo, riesgo de regresión de `NEVEN.View` | Etapa separada, `viewerTarget` reversible por configuración, GTest, sin tocar Pluto/REPL/Presentaciones |

## 10. Fuera de alcance

- `ControlR`, `manifest.xml`, `NEVEN.Chart.*` y el protocolo de pipes.
- Pluto, consola REPL, editor de presentaciones, NEVEN-SIM y `NEVEN.Quarto`: siguen en ventanas nativas (tienen puertos, bidireccionalidad `PostMessage` o ciclo propio). Migrar Quarto al visor es trivial una vez hecha la Etapa 2 y queda en backlog.
- Leer la dirección de la celda llamadora (Q6).
- Copias locales de Plotly, D3, Leaflet, marked y KaTeX.
- Refactor de las funciones `.Studio` para usar el constructor compartido del biplot.
- Limpieza del detector `NEVEN_EMBED_CHART` y del filtro `BERT.graphics.device` en `excel_api_functions.cc` (C++; se hace cuando se recompile por otra causa o en Etapa 2 si el autor lo pide).
- Despliegue en `C:\NEVEN`, reinicio de servicios y escritura de `CHAT.md` (los hace el orquestador).

## 11. Visor integrado: NEVEN.View dentro del TaskPane (Q1)

### 11.1 Tipos admitidos y cómo se muestran

Un solo formato de envoltura (apartado 5.1) con el campo `tipo`. El TaskPane convierte cada envoltura en un slot de Data Lab y llama a `buildSlotElement`.

| `tipo` | Origen típico | Valor guardado | Render |
|---|---|---|---|
| `plotly` | Helpers; ACP 3/12/99; `GR_PlotlyView`, `GR_QuickPlot` (ggplotly) | `<neven-plotly>base64</neven-plotly>` | `_renderPlotlyJSON` (sin cambios): zoom, PNG, SVG, Enviar a Slide |
| `html` | D3, Dashboard, Esquisse, Map (Leaflet), Pivot, informes ML, páginas Plotly completas, Markdown y TXT envueltos, DOCX convertido con Pandoc | HTML completo en texto | `NEVENHtmlSandbox.createFrame` (iframe `allow-scripts allow-downloads`, sin `allow-same-origin`). Los scripts por CDN de D3, Leaflet, Plotly y pivot cargan igual que hoy en la ventana nativa |
| `image` | `png`, `jpg`, `gif`, `svg` | URI `data:image/...;base64,...` (máximo 5 MB) | Caso nuevo en `buildSlotElement`: `<img>` (un SVG dentro de `<img>` no ejecuta scripts), ajustado al ancho, clic para ampliar, botón descargar |
| `pdf` | `.pdf` | Nombre del archivo copiado a `bridge/visor/files/<clave>.pdf` (máximo 20 MB) | Caso nuevo: `<iframe src="/api/visor/file?clave=...">` sin sandbox y sin scripts propios; ver prototipo P1 |
| `latex` | Texto LaTeX | Texto | Caso nuevo: `katex.render` en modo display. KaTeX ya está cargado en `taskpane.html:48-49`. Texto mixto con `$...$`: `renderMathInElement` (también cargado) |

Markdown, TXT y DOCX no necesitan tipo propio: se convierten a `html` con la lógica que ya existe en `ContentPipeline`.

### 11.2 Reutilización del pipeline de contenido

- La clasificación y conversión de formatos vive **solo** en `ContentPipeline` (C++): `IsHtmlFile`, `IsInlineHtml`, `IsMarkdown` + `WrapMarkdownAsHtml`, `IsPdfFile`, `IsTxtFile` + `WrapTxtAsHtml`, `IsDocxFile`/`IsDocFile` + `ConvertWithPandoc`, `ComputeContentHash`. No se reescribe en JS, R, Julia ni Python.
- En Etapa 2, `RJ_View` ejecuta la misma cadena de decisiones que hoy (`RJ_View` en `basic_functions.cc`, ramas de reutilización y de creación), pero en lugar de `ViewerManager::CreateViewer`/`NavigateViewerTo*` produce `(tipo, valor)` y llama a `VisorPublisher`. La detección de duplicado por hash (hoy `CaptureViewerContent`) pasa a comparar contra el `hash` guardado en la envoltura, sin tocar el visor.
- Los helpers R/Julia/Python no clasifican archivos: reciben el gráfico ya construido, o una ruta con extensión conocida (`.png`, `.jpg`, `.svg`, `.html`), que leen y publican. Quien tenga un `.pdf` o `.docx` usa `NEVEN.View`.
- En TaskPane no hay renderer nuevo: `buildSlotElement` se amplía (INV-TF-01 sigue valiendo; se actualiza su texto en P3).
- El esquema `v:1` es el único punto de acuerdo entre los cuatro escritores (C++, R, Julia, Python). Se documenta en `docs/CONTRATO_FUNCIONES.md` y los tests de cada escritor validan el mismo conjunto de campos.

### 11.3 Actualización de `NEVEN.View` en sitio

Hoy `NEVEN.View` reutiliza "el último visor". En el TaskPane: clave `View.<Nombre>` si se pasa el segundo argumento `Nombre`; si no, `View.ultimo` (una sola tarjeta compartida, mismo comportamiento que hoy y sin abrir ventanas). Con `Nombre`, varias fórmulas `NEVEN.View` coexisten, una tarjeta cada una. El hash evita republicar contenido idéntico.

### 11.4 Qué pasa con la ventana nativa (propuesta)

Se **conserva como compatibilidad**, no se retira en esta tarea:

- `NEVEN.View` publica en el TaskPane por defecto (`WebView2.viewerTarget = "taskpane"`). Con `"native"` se comporta como hoy. Se vuelve a la ventana nativa de forma automática cuando el contenido no puede viajar en la envoltura: HTML con recursos locales relativos, URL externa (`http`/`https`) y archivos mayores que los límites.
- `NEVEN.View.Close(id)` y `NEVEN.View.List()` en modo TaskPane operan sobre claves del visor; `NEVEN.View.Send` sigue siendo para ventanas nativas.
- `ViewerManager`, `ViewerWindow` y `PostMessageBridge` no cambian: los usan Pluto, la consola REPL, el editor de presentaciones y NEVEN-SIM, que necesitan puertos locales o comunicación bidireccional.
- Retiro como ruta por defecto de ventana nativa para contenido estático: después de una versión de uso sin incidencias (decisión del autor entonces).

### 11.5 Prototipo P1 (antes de la Etapa 1, paso 1)

Comprobar en el Excel del autor, con un archivo escrito a mano: (a) PDF dentro de la pestaña en el WebView2 de Office; (b) un HTML con D3 y otro con Leaflet por CDN en el iframe aislado; (c) la pestaña recibe `onCalculated` de `worksheets` (ExcelApi 1.9). Si (a) falla se usa el enlace a la ventana nativa; si (c) falla basta el sondeo.

## 12. Migración de las 7 funciones HTML (Q2)

### 12.1 Qué hacen hoy y qué harán

Las 7 funciones escriben un HTML en `webview2-data` y **devuelven la ruta** (`writeLines(html, ruta); return(ruta)`); el usuario la envuelve con `=NEVEN.View(...)` (citado como `NEVEN.v` en las ayudas). Tras migrar, cada una publica con `.neven_visor` y devuelve `Grafico en el visor: <titulo>`; ya no se crean archivos en `webview2-data`.

| Función | Hoy | Después | `tipo` |
|---|---|---|---|
| `R.D3` (`R4XCL-AD-D3.R`, TipoOutput 1-4) | HTML con D3 por CDN, devuelve ruta | `.neven_visor(html, nombre = "D3.<TipoOutput>")` | `html` |
| `R.Dashboard` (`-Dashboard.R`) | HTML con Plotly, D3 y un `rpivotTable` incrustado, devuelve ruta | Igual, nombre `Dashboard` | `html` |
| `R.Esquisse` (`-Esquisse.R`) | HTML con Plotly por CDN | Igual, nombre `Esquisse` | `html` |
| `R.Map` (`-Map.R`) | HTML con Leaflet y leaflet-heat por CDN | Igual, nombre `Map` | `html` |
| `R.Pivot` (`-Pivot.R`) | `saveWidget(rpivotTable, selfcontained)`, devuelve ruta | Lee el HTML temporal, publica y borra el temporal | `html` |
| `R.GR_PlotlyView` (`R4XCL-GR-PlotlyView.R`) | `saveWidget(plotly, selfcontained)` (~3,5 MB) | `plotly::plotly_build(p)` a JSON y publica | `plotly` |
| `R.GR_QuickPlot` (`R4XCL-GR-QuickPlot.R`) | TipoOutput <= 6: PNG con `png()`; resto: `saveWidget(ggplotly)` | <= 6: función de dibujo capturada por el helper a PNG; resto: `ggplotly` a JSON | `image` / `plotly` |

Los valores de `TipoOutput` y los argumentos de cada función no cambian. Solo cambia el valor de la celda.

### 12.2 Libros que las envuelven (medido en 173 libros)

Búsqueda de `NEVEN.v`, `NEVEN.View` y de las siete funciones en `src/libreria/EJEMPLOS`, `C:\NEVEN\examples` y `F:\ordenar` (los `.xlsb` no se leen):

- **`NEVEN.View`: 0 fórmulas.** **`NEVEN.v`: 13 fórmulas en 7 libros**, nombre ya renombrado y no registrado, así que dan `#NOMBRE?` hoy (por confirmar abriendo uno).

| Libro | Fórmulas relevantes | Tras la migración |
|---|---|---|
| `PRUEBA JULIA 0.xlsm` | `NEVEN.v(R.Pivot(A1:E11,1))`, `NEVEN.v(R.Dashboard(A1:D6,0))`, `R.GR_PlotlyView(A1:C7,0,0,"Test",0)`, `NEVEN.v("C:/NEVEN/neven-docs.html")` | Cambiar a `=R.Pivot(A1:E11,1)` y `=R.Dashboard(A1:D6,0)` (ya no hace falta envolver). `GR_PlotlyView` funciona sin cambio de fórmula. El HTML de documentación pasa a `=NEVEN.View("...")` (Etapa 2) |
| `Dashboard.xlsx` | `P.Dashboard(A2:E13,...)` y `NEVEN.v(G1)` | `NEVEN.v(G1)` apunta al resultado de `P.Dashboard`; al migrar `dashboard_builder.py` (paso 5), quitar la envoltura. A verificar la fórmula de `G1` |
| `Mapas.xlsx` | `NEVEN.v(A25)`, `NEVEN.v("C:/NEVEN/taskpane/neven-studio-launcher.html")` | Renombrar a `NEVEN.View`; el segundo abre un lanzador HTML local: queda en ventana nativa (recursos relativos probables) |
| `BigData v2.xlsx`, `GANT.xlsx`, `GRAFOS.xlsx` | `NEVEN.v(A1)`, `NEVEN.v(A15)`, `NEVEN.v(A18)` | Dependen del contenido de la celda referenciada: por inspeccionar en la implementación; si apuntan a un HTML de función Python o R, se quita la envoltura |
| `NEVEN Studio.xlsx` | `NEVEN.v("C:/NEVEN/taskpane/neven-studio-launcher.html")` | Renombrar a `NEVEN.View`; sigue en ventana nativa |
| `R4XL-Mapas.xlsx`, `R4XL-TextMining.xlsx`, `R4XL-SeriesDeTiempo.xlsx` | Funciones BERT (ver 1.5) | Se prueban en el paso 3 |

Regla de compatibilidad: ningún libro del autor deja de funcionar por esta tarea. Los libros con `NEVEN.v` ya estaban rotos; se corrigen en el paso 8 con un script de solo lectura que lista las celdas y una edición manual guiada, sin tocar los originales (copias en la carpeta de la tarea). El autor decide cuáles se reescriben.

### 12.3 Compatibilidad si alguien escribe `=NEVEN.View(R.Pivot(...))`

- Etapa 1: la celda interna devuelve `Grafico en el visor: Pivot`; `NEVEN.View` lo trataría como texto/Markdown y abriría una ventana nativa con esa línea. El gráfico sí sale en el visor. Aceptable porque no hay libros con `NEVEN.View`.
- Etapa 2: `RJ_View` reconoce el prefijo `Grafico en el visor:` y devuelve el mismo texto sin abrir ventana, de modo que la envoltura antigua sigue funcionando sin efectos.