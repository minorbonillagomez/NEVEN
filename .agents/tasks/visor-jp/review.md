# Revision visor-jp

Veredicto: APPROVED. No hay bloqueadores.

Evidencia revisada: diff `master...HEAD` (17 archivos), `inventario.md` y los resultados registrados en el mensaje de commit. No volvi a ejecutar las suites.

- **J.ACP y P.ACP TipoOutput 3 y 12:** se quito el error "aun no disponible". Ambos usan `_acp_datos_biplot` y `_acp_datos_correlaciones`, y publican con `_neven_visor` / `neven_visor`. Las claves son `ACP.3` y `ACP.12` con huella de nombres, y devuelven `Grafico en el visor: <titulo>`. Los titulos son 'Biplot ACP' y 'Grafico de correlaciones'. Hay guarda para p<2 en el biplot. El 14 queda intacto.
- **Paleta:** biplot con puntos `categorical` indice 0 y anotaciones `categorical` indice 1. El mapa de calor es `sequential`. Es la misma convencion de R.
- **Migraciones directas:** los informes ML de Julia y Python (TipoOutput 5) y `P.AnalizarTexto(,1)` pasan al visor. `P.AnalizarTexto` sigue devolviendo la lista de estadisticas. `_ml_html_report` sigue escribiendo el archivo para J.ACP 14. Ningun libro revisado depende de la ruta devuelta, y el inventario lo documenta.
- **No migradas:** Dashboard, DataStudio, Timeline, Red, Geodata, GeoLive, `render_plot` y NEVEN-SIM. Estan listadas con opciones de diseno.
- **Pruebas:**
  - Paridad R/Julia/Python (12 passed).
  - Suites de ACP, visor y lint (71 y 39 passed).
  - Pruebas de R y Julia pasan.
  - `--enforce` OK.
  - El unico fallo, `test_datalab_handler`, no esta relacionado con el cambio.
