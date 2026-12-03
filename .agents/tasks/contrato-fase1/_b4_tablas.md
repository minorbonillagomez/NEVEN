#### Tabla de funciones visibles (108 de la linea base + P.PM_Cholesky, que existe en codigo pero no esta registrada): nombre actual, nombre corto propuesto, categoría


**Motor R** (52 funciones)

| Nombre actual | Nombre corto propuesto | Categoría | Subcategoría | Nota |
|---|---|---|---|---|
| `R.ACP (ML-Avanzado)` | `(sin nombre corto; ver B2)` | Análisis de datos | Reducción de dimensión | Cede R.ACP a AD_ACP.C; ver B2 |
| `R.AD_ACP.C` | `ACP` | Análisis de datos | Reducción de dimensión | Nombre oficial por F1-2 |
| `R.AD_ArbolDeDecision.C` | `ArbolDecision` | Aprendizaje automático | Clasificación y regresión | Alias actuales: Arbol, DecisionTree, CART |
| `R.AD_KMedias.C` | `KMedias` | Análisis de datos | Agrupamiento | Alias actuales: KMeans, KMedias |
| `R.AD_KmediasClasificar` | `KMediasClasificar` | Análisis de datos | Agrupamiento |  |
| `R.AD_NonParRolCor` | `CorNoParam` | Análisis de datos | Estadística descriptiva | Contenido por verificar (correlación no paramétrica) |
| `R.AD_prueba` | `(retirar)` | Ejemplos | Pruebas internas | Función de prueba; propuesta: retirar |
| `R.D3` | `D3` | Gráficos y mapas | Paneles interactivos |  |
| `R.DB_Pivote` | `Pivote` | Manejo de datos | Transformación |  |
| `R.DB_Recodificar` | `Recodificar` | Manejo de datos | Transformación |  |
| `R.DB_Unicos` | `Unicos` | Manejo de datos | Transformación |  |
| `R.DB_Union` | `Union` | Manejo de datos | Transformación | Choca en sentido con la función UNIR de Excel; solo cualificada R.Union |
| `R.DS_ObtenerDatos` | `ObtenerDatos` | Manejo de datos | Importación |  |
| `R.DS_Wooldridge` | `Wooldridge` | Manejo de datos | Datos de ejemplo |  |
| `R.Dashboard` | `Dashboard` | Gráficos y mapas | Paneles interactivos | Igual en P |
| `R.Esquisse` | `Esquisse` | Gráficos y mapas | Paneles interactivos |  |
| `R.FX_AleatorioNormal` | `AleatorioNormal` | Probabilidad y simulación | Números aleatorios | Más corto posible sin ambigüedad con la densidad Normal |
| `R.FX_AleatorioUniforme` | `AleatorioUniforme` | Probabilidad y simulación | Números aleatorios |  |
| `R.FX_Distancias` | `Distancias` | Análisis de datos | Distancias | Igual a P.distancia |
| `R.FX_Muestreo` | `Muestreo` | Probabilidad y simulación | Muestreo |  |
| `R.GR_GraficoInteractivo` | `GraficoInteractivo` | Gráficos y mapas | Gráficos |  |
| `R.GR_Graficos.D` | `Graficos` | Gráficos y mapas | Gráficos | Y primero hoy (D2) |
| `R.GR_PlotlyView` | `Plotly` | Gráficos y mapas | Gráficos |  |
| `R.GR_QuickPlot` | `GraficoRapido` | Gráficos y mapas | Gráficos | Cubre barras, dispersión e histograma |
| `R.GradientBoosting` | `GradientBoosting` | Aprendizaje automático | Clasificación y regresión | Ya es corto; igual en J y P |
| `R.IMC` | `IMC` | Ejemplos | Ejemplos | Ejemplo didáctico |
| `R.KNN` | `KNN` | Aprendizaje automático | Clasificación y regresión | Igual en J y P |
| `R.MM_Algebra.C` | `Algebra` | Álgebra lineal | Descomposiciones y sistemas | Igual a J.Algebra |
| `R.MM_Cholesky` | `Cholesky` | Álgebra lineal | Descomposiciones y sistemas | CONGELADA (despliegue actual) |
| `R.MP_MapaISO03` | `MapaISO` | Gráficos y mapas | Mapas |  |
| `R.MR_2SLS` | `IV` | Regresión | Variables instrumentales | No se puede llamar 2SLS (empieza con dígito); alias actuales IV, 2SLS, Instrumentales |
| `R.MR_Binario.C` | `Binario` | Regresión | Respuesta binaria y de conteo | Alias actuales Logistica, Logit |
| `R.MR_Lineal` | `Lineal` | Regresión | Modelos lineales | Alias actuales Lineal, LM, OLS |
| `R.MR_PanelData.C` | `Panel` | Regresión | Datos de panel |  |
| `R.MR_Poisson.C` | `Poisson` | Regresión | Respuesta binaria y de conteo |  |
| `R.MR_ROC` | `ROC` | Regresión | Evaluación de modelos | CONGELADA (despliegue actual) |
| `R.MR_SVM` | `SVM` | Aprendizaje automático | Clasificación y regresión | Por contenido pasa de Regresión a Aprendizaje automático (decide el autor) |
| `R.MR_Tobit.C` | `Tobit` | Regresión | Respuesta limitada |  |
| `R.Map` | `Mapa` | Gráficos y mapas | Mapas |  |
| `R.NEVEN.pluto_list` | `PlutoLista` | Sistema y utilidades | Notebooks Pluto |  |
| `R.NEVEN.pluto_read` | `PlutoLeer` | Sistema y utilidades | Notebooks Pluto |  |
| `R.Pivot` | `Pivot` | Manejo de datos | Tablas dinámicas | Interfaz interactiva; no confundir con DB_Pivote |
| `R.RandomForest` | `RandomForest` | Aprendizaje automático | Clasificación y regresión | Ya es corto; igual en J y P |
| `R.RedNeuronal` | `RedNeuronal` | Aprendizaje automático | Redes neuronales | Igual en J |
| `R.ST_Autoregresivos` | `Autoregresivos` | Series de tiempo | Modelos ARIMA |  |
| `R.ST_Filtro` | `FiltroSerie` | Series de tiempo | Filtros y tendencia | Se evita 'Filtro' porque es el nombre de un parámetro estándar |
| `R.ST_SeriesTemporales` | `Serie` | Series de tiempo | Diagnóstico (raíz unitaria, cointegración) |  |
| `R.TM_TextMining` | `Texto` | Minería de texto | Minería de texto |  |
| `R.UT_Computo_Vars` | `Dummies` | Manejo de datos | Transformación | Crea variables dummy |
| `R.instalar` | `Instalar` | Sistema y utilidades | Paquetes | Igual en J y P |
| `R.paquetes` | `Paquetes` | Sistema y utilidades | Paquetes | Igual en J y P |
| `R.verificar` | `Verificar` | Sistema y utilidades | Paquetes | Igual en J y P |

**Motor J** (23 funciones)

| Nombre actual | Nombre corto propuesto | Categoría | Subcategoría | Nota |
|---|---|---|---|---|
| `J.ACP` | `ACP` | Análisis de datos | Reducción de dimensión | Misma firma que R.ACP (ver B2) |
| `J.ArbolDecision` | `ArbolDecision` | Aprendizaje automático | Clasificación y regresión |  |
| `J.GradientBoosting` | `GradientBoosting` | Aprendizaje automático | Clasificación y regresión |  |
| `J.Instalar` | `Instalar` | Sistema y utilidades | Paquetes |  |
| `J.InteresCompuesto` | `InteresCompuesto` | Ejemplos | Ejemplos | Ejemplo didáctico (Ejemplo_J.jl); si se quiere categoría 'Financieras' hay que decidirla |
| `J.JC_Archivos` | `Archivos` | Manejo de datos | Archivos |  |
| `J.JC_Transformar` | `Transformar` | Manejo de datos | Transformación |  |
| `J.JC_Utilidades` | `Utilidades` | Manejo de datos | Utilidades | Mezcla fecha, secuencia, aleatorios y reemplazo; candidata a dividirse (usada 73 veces en libros) |
| `J.JML_Clasificacion` | `Clasificacion` | Aprendizaje automático | Clasificación y regresión |  |
| `J.JML_Clustering` | `KMedias` | Análisis de datos | Agrupamiento | Alias actual Clustering (67 usos en libros); conservar como alias |
| `J.JML_Estadistica` | `Estadistica` | Análisis de datos | Estadística descriptiva | Alias actual Estadistica (91 usos en libros) |
| `J.JML_KNN` | `KNN` | Aprendizaje automático | Clasificación y regresión | COLISIÓN con J.KNN (ML-Avanzado) |
| `J.JML_Regresion` | `Lineal` | Regresión | Modelos lineales | Alias actual Regresion; hoy comparte nombre con otros |
| `J.JM_Algebra` | `Algebra` | Álgebra lineal | Descomposiciones y sistemas | 157 usos en libros |
| `J.JM_Calculo` | `Calculo` | Cálculo numérico | Derivación, integración, raíces, interpolación | 73 usos en libros |
| `J.JM_Cholesky` | `Cholesky` | Álgebra lineal | Descomposiciones y sistemas | CONGELADA (despliegue actual) |
| `J.JM_EDO` | `EDO` | Ecuaciones diferenciales | Métodos de Euler y Runge-Kutta |  |
| `J.JO_Optimizar` | `Optimizar` | Optimización | Gradiente, simplex, NNLS, programación cuadrática | 74 usos en libros |
| `J.KNN` | `KNN` | Aprendizaje automático | Clasificación y regresión | COLISIÓN con JML_KNN |
| `J.Paquetes` | `Paquetes` | Sistema y utilidades | Paquetes |  |
| `J.RandomForest` | `RandomForest` | Aprendizaje automático | Clasificación y regresión |  |
| `J.RedNeuronal` | `RedNeuronal` | Aprendizaje automático | Redes neuronales |  |
| `J.Verificar` | `Verificar` | Sistema y utilidades | Paquetes |  |

**Motor P** (34 funciones)

| Nombre actual | Nombre corto propuesto | Categoría | Subcategoría | Nota |
|---|---|---|---|---|
| `P.ACP` | `ACP` | Análisis de datos | Reducción de dimensión | Misma firma que R.ACP (ver B2) |
| `P.PM_Cholesky` | `Cholesky` | Álgebra lineal | Descomposiciones y sistemas | CONGELADA. Hoy sin register_function: =P.PM_Cholesky no existe como funcion de Excel |
| `P.Correlacion` | `Correlacion` | Análisis de datos | Estadística descriptiva | Sin equivalente en R (alias fantasma R Correlacion) |
| `P.Dashboard` | `Dashboard` | Gráficos y mapas | Paneles interactivos |  |
| `P.DataSQL` | `SQL` | Manejo de datos | Bases de datos |  |
| `P.DataStudio` | `DataStudio` | Manejo de datos | Exploración |  |
| `P.DecisionTree` | `ArbolDecision` | Aprendizaje automático | Clasificación y regresión | Pasa a español (D6) |
| `P.Descriptiva` | `Descriptiva` | Análisis de datos | Estadística descriptiva |  |
| `P.Geodata` | `Geodatos` | Gráficos y mapas | Mapas |  |
| `P.GradientBoosting` | `GradientBoosting` | Aprendizaje automático | Clasificación y regresión |  |
| `P.GradientBoostingReg` | `GradientBoostingReg` | Aprendizaje automático | Clasificación y regresión | Variante de regresión; en R y J es la misma función |
| `P.KMeans` | `KMedias` | Análisis de datos | Agrupamiento | Pasa a español (D6) |
| `P.KNN` | `KNN` | Aprendizaje automático | Clasificación y regresión |  |
| `P.LogisticRegression` | `Binario` | Regresión | Respuesta binaria y de conteo | Pasa a español; alineada con R.Binario |
| `P.Metricas` | `Metricas` | Aprendizaje automático | Evaluación de modelos |  |
| `P.NeuralNetwork` | `RedNeuronal` | Aprendizaje automático | Redes neuronales | Pasa a español (D6) |
| `P.Normalizar` | `Normalizar` | Manejo de datos | Transformación |  |
| `P.RandomForest` | `RandomForest` | Aprendizaje automático | Clasificación y regresión |  |
| `P.RandomForestReg` | `RandomForestReg` | Aprendizaje automático | Clasificación y regresión | Variante de regresión |
| `P.Red` | `Grafo` | Gráficos y mapas | Redes y grafos | 'Red' se confunde con RedNeuronal; es un grafo de red |
| `P.RegresionLineal` | `Lineal` | Regresión | Modelos lineales | Alineada con R.Lineal |
| `P.SVM` | `SVM` | Aprendizaje automático | Clasificación y regresión |  |
| `P.Timeline` | `LineaTiempo` | Gráficos y mapas | Gráficos |  |
| `P.ai_apply_template` | `PlantillaIA` | Sistema y utilidades | Inteligencia artificial |  |
| `P.ai_batch_call` | `LoteIA` | Sistema y utilidades | Inteligencia artificial |  |
| `P.ai_get_config` | `ConfigIA` | Sistema y utilidades | Inteligencia artificial |  |
| `P.distancia` | `Distancias` | Análisis de datos | Distancias | Igual a R.FX_Distancias |
| `P.instalar` | `Instalar` | Sistema y utilidades | Paquetes |  |
| `P.paquetes` | `Paquetes` | Sistema y utilidades | Paquetes |  |
| `P.quarto_check` | `QuartoVerificar` | Sistema y utilidades | Quarto |  |
| `P.quarto_preview` | `QuartoVista` | Sistema y utilidades | Quarto |  |
| `P.quarto_render` | `QuartoRender` | Sistema y utilidades | Quarto | 17 usos en libros |
| `P.quarto_render_inline` | `QuartoInline` | Sistema y utilidades | Quarto |  |
| `P.verificar` | `Verificar` | Sistema y utilidades | Paquetes |  |

#### Conteo por categoría y subcategoría

| Categoría | Funciones | R | J | P | Subcategorías (n) |
|---|---|---|---|---|---|
| Análisis de datos | 14 | 6 | 3 | 5 | Reducción de dimensión (4); Agrupamiento (4); Estadística descriptiva (4); Distancias (2) |
| Aprendizaje automático | 22 | 6 | 7 | 9 | Clasificación y regresión (18); Redes neuronales (3); Evaluación de modelos (1) |
| Ejemplos | 3 | 2 | 1 | 0 | Pruebas internas (1); Ejemplos (2) |
| Gráficos y mapas | 13 | 9 | 0 | 4 | Paneles interactivos (4); Gráficos (5); Mapas (3); Redes y grafos (1) |
| Manejo de datos | 14 | 8 | 3 | 3 | Transformación (7); Importación (1); Datos de ejemplo (1); Tablas dinámicas (1); Archivos (1); Utilidades (1); Bases de datos (1); Exploración (1) |
| Probabilidad y simulación | 3 | 3 | 0 | 0 | Números aleatorios (2); Muestreo (1) |
| Álgebra lineal | 5 | 2 | 2 | 1 | Descomposiciones y sistemas (5) |
| Regresión | 10 | 7 | 1 | 2 | Variables instrumentales (1); Respuesta binaria y de conteo (3); Modelos lineales (3); Datos de panel (1); Evaluación de modelos (1); Respuesta limitada (1) |
| Sistema y utilidades | 18 | 5 | 3 | 10 | Notebooks Pluto (2); Paquetes (9); Inteligencia artificial (3); Quarto (4) |
| Series de tiempo | 3 | 3 | 0 | 0 | Modelos ARIMA (1); Filtros y tendencia (1); Diagnóstico (raíz unitaria, cointegración) (1) |
| Minería de texto | 1 | 1 | 0 | 0 | Minería de texto (1) |
| Cálculo numérico | 1 | 0 | 1 | 0 | Derivación, integración, raíces, interpolación (1) |
| Ecuaciones diferenciales | 1 | 0 | 1 | 0 | Métodos de Euler y Runge-Kutta (1) |
| Optimización | 1 | 0 | 1 | 0 | Gradiente, simplex, NNLS, programación cuadrática (1) |
| **Total** | **109** | 52 | 23 | 34 | |

#### Colisiones de nombre corto dentro de un mismo motor

| Motor | Nombre corto | Funciones actuales que lo reclaman |
|---|---|---|
| J | `knn` | `JML_KNN`, `KNN` |
