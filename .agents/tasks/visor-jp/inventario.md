# Inventario de salidas graficas de Julia y Python (rama visor-jp)

Alcance: `src/libreria/JULIA`, `src/libreria/PYTHON`, `src/startup` y `C:\NEVEN\functions\*.jl|*.py`.
Produccion (`C:\NEVEN\functions`) tiene los mismos archivos que el repo; solo difieren `ad_acp.py`,
`neven_visor.py`, `J4XCL-AD-ACP.jl`, `J4XCL-Visor.jl` (esta rama), `J4XCL-AD-Descriptiva.Studio.jl` y
`R4XCL-0-NevenX.jl` (cambios de otras ramas). No hay funciones graficas solo en produccion.

Libros revisados con lectura directa del XML de las hojas (sin openpyxl): 155 libros en el repo, `C:\NEVEN\examples`
y `F:\ordenar`. Las formulas que dependen de la ruta devuelta son `=NEVEN.v(<celda>)` (nombre ya retirado
del registro, ahora `NEVEN.View`) en `F:\ordenar\Ejemplos NEVEN`:

| Libro | Formula de la funcion | Formula que depende de ella |
|---|---|---|
| `BigData v2.xlsx` | A1 `P.DataStudio(...,1)` | A2 `NEVEN.v(A1)` |
| `Dashboard.xlsx` | G1 `P.Dashboard(...)` | G2 `NEVEN.v(G1)` |
| `GANT.xlsx` | A15 `P.Timeline(...)` | A16 `NEVEN.v(A15)` |
| `GRAFOS.xlsx` | A18 `P.Red(...)` | A19 `NEVEN.v(A18)` |
| `Mapas.xlsx` | A25 (ruta de mapa) | A26 `NEVEN.v(A25)`; A30 `P.GeoLive(...)` |

## Migradas en esta rama

| Funcion | Archivo | Que cambia | Compatibilidad |
|---|---|---|---|
| `J.ACP` TipoOutput 3 y 12 | `J4XCL-AD-ACP.jl` | Publican el mapa de calor y el biplot con `_neven_visor` (claves `J.ACP.3.<h8>`, `J.ACP.12.<h8>`). La celda devuelve `Grafico en el visor: <titulo>` | Antes daba error; ningun libro las usa |
| `P.ACP` TipoOutput 3 y 12 | `ad_acp.py` | Igual, con `neven_visor` (`P.ACP.3.<h8>`, `P.ACP.12.<h8>`) | Igual |
| `J.KNN`, `J.RandomForest`, `J.ArbolDecision`, `J.GradientBoosting`, `J.RedNeuronal` TipoOutput 5 | `J4XCL-ML-Avanzado.jl` | El informe HTML se publica con `_ml_html_visor` (clave `J.ML.<modelo>`); la celda devuelve `Grafico en el visor: Informe <modelo>` en vez de la ruta `C:/NEVEN/workspace/ml-report.html` | Ningun libro usa la ruta devuelta: `JULIA.xlsx` (`J.KNN` con TipoOutput en L2:L7) y `ML.xlsx` son formulas finales sin dependientes. `_ml_html_report` (escribe el archivo y devuelve la ruta) queda intacto porque lo usa `J.ACP` TipoOutput 14 |
| `P.KNN`, `P.RandomForest`, `P.GradientBoosting`, `P.LogisticRegression`, `P.SVM`, `P.DecisionTree`, `P.NeuralNetwork` TipoOutput 5 | `ml_classification.py` | `_generate_viewer` devuelve el HTML y `_train_and_report` lo publica con `neven_visor` (clave `P.ML.<modelo sin parametros>`); la celda devuelve `Grafico en el visor: Informe <modelo>` | Igual que arriba (`ML.xlsx`, `ensayo-huecos.xlsx` no tienen dependientes) |
| `P.AnalizarTexto(texto, 1)` | `text_analysis.py` | El informe HTML (nube, barras, bigramas, sentimiento) se publica en el visor (clave `P.AnalisisTexto`) en lugar de escribir `C:/NEVEN/workspace/text-report.html`. **Sigue devolviendo la lista de estadisticas** | `AnalisisDeTexto.xlsx` usa la lista; no cambia |

## No migradas: requieren decision de diseno

| Funcion | Archivo | Devuelve hoy | Por que no se migra | Opciones |
|---|---|---|---|---|
| `P.Dashboard` | `dashboard_builder.py` | Ruta `C:/NEVEN/workspace/dashboard.html` | `Dashboard.xlsx` tiene `NEVEN.v(G1)` sobre la celda | (a) publicar en el visor y seguir devolviendo la ruta; (b) devolver el texto estandar y actualizar los libros a mano; (c) dejar como esta hasta la Etapa 2 (`NEVEN.View` publica en el visor) |
| `P.DataStudio` | `data_studio.py` | Ruta `C:/NEVEN/workspace/data-studio.html` | `BigData v2.xlsx` A2 depende de A1. Ademas `P.DataSQL` usa el archivo cargado | Igual que `P.Dashboard` |
| `P.Timeline` | `timeline_viewer.py` | Ruta `.../timeline.html` | `GANT.xlsx` A16 depende de A15 | Igual |
| `P.Red` | `network_graph.py` | Ruta `.../network.html` | `GRAFOS.xlsx` A19 depende de A18 | Igual |
| `P.Geodata` | `geo_visualization.py` | Ruta `.../geo-report.html`; la ayuda del archivo indica `=NEVEN.v("C:/NEVEN/workspace/geo-report.html")` con la ruta fija | `Mapas.xlsx` A26 usa una ruta; los usuarios pueden tener la ruta fija en sus formulas | Igual |
| `P.GeoLive` | `z_geo_live.py` | Avisa al visor activo (`_signal_active_viewer('geo-report.html')`) | Usa el visor nativo con senal de recarga; `Mapas.xlsx` A30 | Decidir junto con la Etapa 2 de `NEVEN.View` |
| `render_plot` | `startup.py` | Bytes de una figura matplotlib | Funcion registrada para uso interno (`Graphics`); devolver bytes a una celda no es util y puede usarla `NEVEN.Chart.P` desde C++ | Dejar, o convertir a `neven_visor(fig, ...)` si se confirma que no hay llamadores C++ |
| `_ml_html_report` en `NEVEN-SIM/libreria/JULIA/J4XCL-ML-Avanzado.jl` | copia propia del modulo de simulacion | Ruta | Es otro XLL con su propia sysimage y sin `J4XCL-Visor.jl`; migrarla exige cargar el helper en ese modulo | Decidir si NEVEN-SIM incluye el helper |

Excluidas por no ser graficos de celda: `quarto_functions.py` (`quarto_render*` producen documentos en disco),
`neven_http_server.py` y los `ontology_*enricher.py` (servidor y herramientas, no funciones de Excel),
`TM_TextAnalysis.Studio.py`, `J4XCL-*.Studio.jl` (devuelven slots a Data Lab) y `ml_regression.py`
(sin salida grafica). Julia no tiene ningun otro uso de Plots/Makie en `libreria/JULIA`.

## Nota sobre colores y paleta

Los graficos nuevos de ACP marcan sus trazas con `meta.neven` igual que `R.ACP`: puntos `categorical` indice 0,
flechas (anotaciones del layout) `categorical` indice 1, mapa de calor `sequential`. Los informes HTML de ML y de
texto se publican como `html` (iframe aislado) y no usan la paleta, igual que antes.
