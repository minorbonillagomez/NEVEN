# Revision visor-paleta

Veredicto: APROBADO. No hay bloqueantes.

Evidencia revisada (diff master...HEAD, commit 265cb64a):
- plotly-palette.js es una funcion pura (clona la figura). Solo toca trazas con `meta.neven.color`. Sin meta o `fixed` no cambia nada, asi que los rojo/verde de alertas se conservan. `sequential` reemplaza colorscale por la escala de la paleta ordenada por luminancia. `layout.colorway` siempre se fija.
- datalab.js: `_renderPlotlyJSON` tematiza solo si `slot.themable`. Vuelve a tematizar el JSON original con Plotly.react al llamar al callback registrado. PNG y SVG usan Plotly.downloadImage sobre el div ya dibujado, asi que salen con la paleta. Enviar a Slide usa la figura tematizada. buildSlotElement y _renderPlotlyJSON se reutilizan, sin renderer duplicado.
- visor.js: marca solo los envelopes plotly como themable. Se suscribe a ColorPalettes.onPaletteChange (existe, color-palettes.js:155). `redrawAll` no pide datos a Excel ni reconstruye la tarjeta. El callback se reinicia en cada reconstruccion de tarjeta.
- R: `.neven_visor_color()`. El biplot declara puntos con indice 0 y flechas con indice 1 (annotations). El mapa de calor declara `sequential`. El JSON se serializa con auto_unbox=TRUE, y test_visor_r.R comprueba `color` e `index` ya decodificados. R4XCL-0-Visor.R es ASCII sin BOM (primeros bytes `#CC`, 0 bytes > 127). Julia y Python documentan la convencion, y es retrocompatible.
- Los ?v= de datalab.js y visor.js subieron, y plotly-palette.js es nuevo con ?v=.
- Sin C++, .kiro ni CHAT.md.
- Registro del coder: pytest (visor_taskpane, visor_endpoints, neven_visor_py, html_sandbox_a08) 52 passed; plotly_palette_check.js 10 ok; html_sandbox_check ok; visor_check.js con caso nuevo de redibujo; test_visor_r.R ok. Cubre las pruebas pedidas (aplicador puro, respeto de fijos y escalas, redibujo al cambiar la paleta). No se reejecutaron.

Notas no bloqueantes: algunas paletas oscuras (Monocromatico, Oceano) contrastan poco con el fondo oscuro del Visor. Esto viene de las paletas de Studio y no es un defecto del cambio.
