# Linea base del lint de conformidad (CF-01..CF-12), modo informe

Fuente: repo (src/libreria + sidecars en src/Install/functions y src/functions). Generado por `src/scripts/neven_lint.py`. No falla: solo informa.

Firma estandar (D1-D3): 1 SetDatosX, 2 SetDatosY, 3 Escala, 4 Categorica, 5 Filtro, 6 TipoOutput, 7 SetDatosPredecir; extras desde la posicion 8.

## Conteo de funciones por motor y tipo

- J: alias=11, excel=32, interna=23, studio=2
- P: excel=33, sin_registro=16, studio=1
- R: excel=59, interna=31, studio=33
- Ficheros de codigo: 109; sidecars: 32; aliases (aliases.json): 62

## Resumen por regla

| Regla | Descripcion | Aplicables | Cumplen | No cumplen |
|---|---|---|---|---|
| CF-01 | Nombre publico unico por motor; sin colision entre alias y funcion real | 177 | 161 | 16 |
| CF-02 | Firma estandar: las 7 posiciones fijas en orden (D1-D3); extras solo desde la 8 | 115 | 8 | 107 |
| CF-03 | TipoOutput existe, con ese nombre y default 0 | 115 | 35 | 80 |
| CF-04 | Metadato minimo: descripcion, categoria y tipo_outputs (y registro en Python) | 131 | 14 | 117 |
| CF-05 | Sidecar: function_name_xll existe como funcion en el codigo (sin distinguir mayusculas, como Excel; NEVEN.* son del XLL) | 25 | 17 | 8 |
| CF-06 | Alias: el destino existe como funcion real | 62 | 34 | 28 |
| CF-07 | .R de libreria: ASCII sin BOM y llaves balanceadas (INV-NX-01/02) | 78 | 16 | 62 |
| CF-08 | .R de libreria: sin library()/require() en nivel top-level (INV-LR-02) | 78 | 78 | 0 |
| CF-09 | Aridad <= 16 argumentos | 115 | 115 | 0 |
| CF-10 | La funcion de produccion esta versionada en src/libreria | 0 | 0 | 0 |
| CF-11 | Test dorado: el nombre de la funcion aparece en algun test del repositorio (heuristica) | 115 | 10 | 105 |
| CF-12 | Documentos: sin =NEVEN.x("Nombre", ...) ni cita a _function_aliases | 450 | 436 | 14 |

## Sidecars fantasma (CF-05): 8

- `R4XCL-AD-ClusteringJerarquico.json` -> function_name_xll `AD_ClusteringJerarquico.C`
- `RG_Davidson_MacKinnon.json` -> function_name_xll `MR_Davidson_MacKinnon`
- `RG_FGLS.json` -> function_name_xll `MR_FGLS`
- `RG_HECKIT.json` -> function_name_xll `MR_HECKIT`
- `RG_Newey_West.json` -> function_name_xll `MR_Newey_West`
- `RG_RESET.json` -> function_name_xll `MR_RESET`
- `ST_ECM.json` -> function_name_xll `ST_ECM`
- `ST_VAR.json` -> function_name_xll `ST_VAR`

## Aliases fantasma (CF-06): 28

- `BarChart` -> `GR_Barras.C`
- `Barras` -> `GR_Barras.C`
- `Box` -> `GR_BoxPlot.C`
- `BoxPlot` -> `GR_BoxPlot.C`
- `Clustering` -> `AD_ClusteringJerarquico.C`
- `Cointegracion` -> `ST_ECM`
- `Cor` -> `AD_Correlacion.C`
- `CorrPlot` -> `GR_Correlaciones.C`
- `Correlacion` -> `AD_Correlacion.C`
- `Correlaciones` -> `GR_Correlaciones.C`
- `Davidson` -> `MR_Davidson_MacKinnon`
- `Dispersion` -> `GR_Scatter.C`
- `ECM` -> `ST_ECM`
- `ErrorCorrection` -> `ST_ECM`
- `FGLS` -> `MR_FGLS`
- `GLS` -> `MR_FGLS`
- `HAC` -> `MR_Newey_West`
- `HClust` -> `AD_ClusteringJerarquico.C`
- `Heckit` -> `MR_HECKIT`
- `Heckman` -> `MR_HECKIT`
- `Hist` -> `GR_Histograma.C`
- `Histograma` -> `GR_Histograma.C`
- `MacKinnon` -> `MR_Davidson_MacKinnon`
- `NeweyWest` -> `MR_Newey_West`
- `RESET` -> `MR_RESET`
- `Scatter` -> `GR_Scatter.C`
- `VAR` -> `ST_VAR`
- `VectorAR` -> `ST_VAR`

## CF-01: Nombre publico unico por motor; sin colision entre alias y funcion real

Aplicables 177; cumplen 161; no cumplen 16.

Detalle: `{"duplicados": {"J:jc_transformar": ["J4XCL-CN-Conectividad.jl", "functions.jl"], "J:jc_utilidades": ["J4XCL-CN-Conectividad.jl", "functions.jl"], "J:jml_clasificacion": ["J4XCL-ML-Aprendizaje.jl", "functions.jl"], "J:jml_clustering": ["J4XCL-ML-Aprendizaje.jl", "functions.jl"], "J:jml_estadistica": ["J4XCL-ML-Aprendizaje.jl", "functions.jl"], "J:knn": ["J4XCL-ML-Avanzado.jl", "functions.jl"], "J:jm_algebra": ["J4XCL-MT-Matematicas.jl", "functions.jl"], "J:jm_calculo": ["J4XCL-MT-Matematicas.jl", "functions.jl"], "J:jm_edo": ["J4XCL-MT-Matematicas.jl", "functions.jl"], "J:jo_optimizar": ["J4XCL-OP-Optimizacion.jl", "functions.jl"]}, "alias_que_son_funcion": {"NeweyWest": "MR_Newey_West", "FGLS": "MR_FGLS", "Heckit": "MR_HECKIT", "RESET": "MR_RESET", "ECM": "ST_ECM", "VAR": "ST_VAR"}}`

Cumplen: `J:ACP`, `J:AD_Descriptiva_Studio`, `J:Algebra`, `J:ArbolDecision`, `J:Calculo`, `J:Clasificacion`, `J:Clustering`, `J:EDO`, `J:Estadistica`, `J:GradientBoosting`, `J:Instalar`, `J:InteresCompuesto`, `J:JC_Archivos`, `J:JML_KNN`, `J:JML_Regresion`, `J:JM_Cholesky`, `J:Optimizar`, `J:Paquetes`, `J:RG_Lineal_Studio`, `J:RandomForest`, `J:RedNeuronal`, `J:Regresion`, `J:Transformar`, `J:Utilidades`, `J:Verificar`, `P:ACP`, `P:AnalizarTexto`, `P:BuscarEnTexto`, `P:Correlacion`, `P:Dashboard`, `P:DataSQL`, `P:DataStudio`, `P:DecisionTree`, `P:Descriptiva`, `P:FrecuenciaPalabras`, `P:GeoLive`, `P:Geodata`, `P:GradientBoosting`, `P:GradientBoostingReg`, `P:KMeans`, `P:KNN`, `P:LeerDOCX`, `P:LeerPDF`, `P:LogisticRegression`, `P:Metricas`, `P:NeuralNetwork`, `P:Normalizar`, `P:PM_Cholesky`, `P:RandomForest`, `P:RandomForestReg`, `P:Receive`, `P:Red`, `P:RegresionLineal`, `P:ResumirTexto`, `P:SVM`, `P:Send`, `P:Sentimiento`, `P:TM_TextAnalysis_Studio`, `P:Timeline`, `P:ai_apply_template`, `P:ai_batch_call`, `P:ai_get_config`, `P:bridge_read_range`, `P:bridge_read_selection`, `P:distancia`, `P:instalar`, `P:neven_bridge_receive`, `P:neven_bridge_send`, `P:neven_bridge_status`, `P:paquetes`, `P:quarto_check`, `P:quarto_preview`, `P:quarto_render`, `P:quarto_render_inline`, `P:verificar`, `R:AD_ACP.C`, `R:AD_ACP.Studio`, `R:AD_ArbolDeDecision.C`, `R:AD_ClusteringJerarquico.Studio`, `R:AD_KMedias.C`, `R:AD_KMedias.Studio`, `R:AD_KmediasClasificar`, `R:AD_NonParRolCor`, `R:AD_prueba`, `R:D3`, `R:DB_Pivote`, `R:DB_Recodificar`, `R:DB_Unicos`, `R:DB_Union`, `R:DS_ObtenerDatos`, `R:DS_Wooldridge`, `R:DS_Wooldridge.Studio`, `R:DS_Wooldridge_Benchmark.Studio`, `R:Dashboard`, `R:DavidsonMacKinnon`, `R:Esquisse`, `R:FX_AleatorioNormal`, `R:FX_AleatorioUniforme`, `R:FX_Distancias`, `R:FX_Muestreo`, `R:GR_Barras.Studio`, `R:GR_BoxPlot.Studio`, `R:GR_Correlaciones.Studio`, `R:GR_EjemploAvanzado.Studio`, `R:GR_GraficoInteractivo`, `R:GR_Graficos.D`, `R:GR_Histograma.Studio`, `R:GR_Lineas.Studio`, `R:GR_Mapa.Studio`, `R:GR_PlotlyView`, `R:GR_QuickPlot`, `R:GR_Scatter.Studio`, `R:GR_SeriesTiempo.Studio`, `R:GradientBoosting`, `R:IMC`, `R:Jerarquico`, `R:KNN`, `R:MM_Algebra.C`, `R:MM_Cholesky`, `R:MP_MapaISO03`, `R:MR_2SLS`, `R:MR_Binario.C`, `R:MR_Lineal`, `R:MR_PanelData.C`, `R:MR_Poisson.C`, `R:MR_ROC`, `R:MR_SVM`, `R:MR_Tobit.C`, `R:Map`, `R:NEVEN.pluto_list`, `R:NEVEN.pluto_read`, `R:Pivot`, `R:RG_2SLS.Studio`, `R:RG_ArbolDecision.Studio`, `R:RG_DatosPanel.Studio`, `R:RG_Davidson_MacKinnon.Studio`, `R:RG_FGLS.Studio`, `R:RG_HECKIT.Studio`, `R:RG_Lineal.Studio`, `R:RG_Logistica.Studio`, `R:RG_Newey_West.Studio`, `R:RG_Poisson.Studio`, `R:RG_RESET.Studio`, `R:RG_SVM.Studio`, `R:RG_SeriesTiempo.Studio`, `R:RG_Tobit.Studio`, `R:RandomForest`, `R:RedNeuronal`, `R:ST_Autoregresivos`, `R:ST_ECM.Studio`, `R:ST_Filtro`, `R:ST_SeriesTemporales`, `R:ST_VAR.Studio`, `R:TM_TextMining`, `R:UC_EjemploAvanzado.Studio`, `R:UC_EjemploBasico.Studio`, `R:UC_EjemploFactoMineR.Studio`, `R:UT_Computo_Vars`, `R:instalar`, `R:paquetes`, `R:verificar`

No cumplen: `J:JC_Transformar`, `J:JC_Utilidades`, `J:JML_Clasificacion`, `J:JML_Clustering`, `J:JML_Estadistica`, `J:JM_Algebra`, `J:JM_Calculo`, `J:JM_EDO`, `J:JO_Optimizar`, `J:KNN`, `R:ECM`, `R:FGLS`, `R:Heckit`, `R:NeweyWest`, `R:RESET`, `R:VAR`

## CF-02: Firma estandar: las 7 posiciones fijas en orden (D1-D3); extras solo desde la 8

Aplicables 115; cumplen 8; no cumplen 107.

- categorias:
  - nombre_no_estandar:Datos: J:JC_Archivos, J:JC_Transformar, J:JC_Transformar
  - nombre_no_estandar:Matriz: J:JM_Algebra, J:JM_Algebra, J:JM_Cholesky, J:JO_Optimizar, J:JO_Optimizar
  - nombre_no_estandar:TipoOutPut: R:ST_Autoregresivos, R:ST_SeriesTemporales
  - nombre_no_estandar:VectorX: J:JM_Calculo, J:JM_Calculo, J:JM_EDO, J:JM_EDO
  - nombre_no_estandar:VectorY: J:JM_Calculo, J:JM_Calculo, J:JM_EDO, J:JM_EDO
  - nombre_no_estandar:datos: P:ACP, P:Correlacion, P:Dashboard, P:Descriptiva, P:Geodata, P:KMeans, P:Normalizar
  - nombre_no_estandar:datos_X: P:DecisionTree, P:GradientBoosting, P:GradientBoostingReg, P:KNN, P:LogisticRegression, P:NeuralNetwork, P:RandomForest, P:RandomForestReg, P:RegresionLineal, P:SVM
  - nombre_no_estandar:datos_Y: P:DecisionTree, P:GradientBoosting, P:GradientBoostingReg, P:KNN, P:LogisticRegression, P:NeuralNetwork, P:RandomForest, P:RandomForestReg, P:RegresionLineal, P:SVM
  - nombre_no_estandar:nuevos_datos: P:GradientBoostingReg, P:RandomForestReg, P:RegresionLineal
  - subconjunto_en_orden_(opcion_B): J:ACP, J:ArbolDecision, J:GradientBoosting, J:JC_Utilidades, J:JC_Utilidades, J:JML_Clasificacion, J:JML_Clasificacion, J:JML_Clustering, J:JML_Clustering, J:JML_Estadistica, J:JML_Estadistica, J:JML_KNN, J:JML_Regresion, J:KNN, J:RandomForest, J:RedNeuronal, P:DataStudio, P:Red, P:Timeline, R:AD_ACP.C, R:AD_KMedias.C, R:AD_NonParRolCor, R:D3, R:DB_Pivote, R:DB_Recodificar, R:DB_Unicos, R:DB_Union, R:Dashboard, R:Esquisse, R:FX_Distancias, R:FX_Muestreo, R:GR_GraficoInteractivo, R:GR_PlotlyView, R:GR_QuickPlot, R:GradientBoosting, R:KNN, R:MM_Algebra.C, R:MM_Cholesky, R:Map, R:Pivot, R:RandomForest, R:RedNeuronal, R:ST_Filtro, R:TM_TextMining, R:UT_Computo_Vars
  - y_primero: R:AD_ArbolDeDecision.C, R:GR_Graficos.D, R:MR_2SLS, R:MR_Binario.C, R:MR_Lineal, R:MR_PanelData.C, R:MR_Poisson.C, R:MR_ROC, R:MR_SVM, R:MR_Tobit.C
- posicion_de_TipoOutput:
  - 1: 1
  - 2: 9
  - 3: 5
  - 4: 32
  - 5: 5
  - 6: 13
  - 7: 1
  - 8: 3
  - 9: 1
  - None: 45

Cumplen: `R:DavidsonMacKinnon`, `R:ECM`, `R:FGLS`, `R:Heckit`, `R:Jerarquico`, `R:NeweyWest`, `R:RESET`, `R:VAR`

No cumplen: `J:ACP`, `J:ArbolDecision`, `J:GradientBoosting`, `J:Instalar`, `J:InteresCompuesto`, `J:JC_Archivos`, `J:JC_Transformar`, `J:JC_Utilidades`, `J:JML_Clasificacion`, `J:JML_Clustering`, `J:JML_Estadistica`, `J:JML_KNN`, `J:JML_Regresion`, `J:JM_Algebra`, `J:JM_Calculo`, `J:JM_Cholesky`, `J:JM_EDO`, `J:JO_Optimizar`, `J:KNN`, `J:Paquetes`, `J:RandomForest`, `J:RedNeuronal`, `J:Verificar`, `P:ACP`, `P:Correlacion`, `P:Dashboard`, `P:DataSQL`, `P:DataStudio`, `P:DecisionTree`, `P:Descriptiva`, `P:Geodata`, `P:GradientBoosting`, `P:GradientBoostingReg`, `P:KMeans`, `P:KNN`, `P:LogisticRegression`, `P:Metricas`, `P:NeuralNetwork`, `P:Normalizar`, `P:RandomForest`, `P:RandomForestReg`, `P:Red`, `P:RegresionLineal`, `P:SVM`, `P:Timeline`, `P:ai_apply_template`, `P:ai_batch_call`, `P:ai_get_config`, `P:distancia`, `P:instalar`, `P:paquetes`, `P:quarto_check`, `P:quarto_preview`, `P:quarto_render`, `P:quarto_render_inline`, `P:verificar`, `R:AD_ACP.C`, `R:AD_ArbolDeDecision.C`, `R:AD_KMedias.C`, `R:AD_KmediasClasificar`, `R:AD_NonParRolCor`, `R:AD_prueba`, `R:D3`, `R:DB_Pivote`, `R:DB_Recodificar`, `R:DB_Unicos`, `R:DB_Union`, `R:DS_ObtenerDatos`, `R:DS_Wooldridge`, `R:Dashboard`, `R:Esquisse`, `R:FX_AleatorioNormal`, `R:FX_AleatorioUniforme`, `R:FX_Distancias`, `R:FX_Muestreo`, `R:GR_GraficoInteractivo`, `R:GR_Graficos.D`, `R:GR_PlotlyView`, `R:GR_QuickPlot`, `R:GradientBoosting`, `R:IMC`, `R:KNN`, `R:MM_Algebra.C`, `R:MM_Cholesky`, `R:MP_MapaISO03`, `R:MR_2SLS`, `R:MR_Binario.C`, `R:MR_Lineal`, `R:MR_PanelData.C`, `R:MR_Poisson.C`, `R:MR_ROC`, `R:MR_SVM`, `R:MR_Tobit.C`, `R:Map`, `R:NEVEN.pluto_list`, `R:NEVEN.pluto_read`, `R:Pivot`, `R:RandomForest`, `R:RedNeuronal`, `R:ST_Autoregresivos`, `R:ST_Filtro`, `R:ST_SeriesTemporales`, `R:TM_TextMining`, `R:UT_Computo_Vars`, `R:instalar`, `R:paquetes`, `R:verificar`

## CF-03: TipoOutput existe, con ese nombre y default 0

Aplicables 115; cumplen 35; no cumplen 80.

- causas:
  - TipoOutput_con_otro_nombre:TipoOutPut: R:ST_Autoregresivos, R:ST_SeriesTemporales
  - TipoOutput_default:1: J:ACP, J:ArbolDecision, J:GradientBoosting, J:JM_Cholesky, J:KNN, J:RandomForest, J:RedNeuronal, P:ACP, P:Dashboard, P:DataStudio, P:DecisionTree, P:Geodata, P:GradientBoosting, P:KNN, P:LogisticRegression, P:NeuralNetwork, P:RandomForest, P:Red, P:SVM, P:Timeline, R:DB_Pivote, R:DavidsonMacKinnon, R:ECM, R:FGLS, R:GR_GraficoInteractivo, R:Heckit, R:Jerarquico, R:MM_Cholesky, R:MR_2SLS, R:MR_Lineal, R:MR_PanelData.C, R:MR_ROC, R:NeweyWest, R:RESET, R:VAR
  - sin_TipoOutput: J:Instalar, J:InteresCompuesto, J:Paquetes, J:Verificar, P:Correlacion, P:DataSQL, P:Descriptiva, P:GradientBoostingReg, P:KMeans, P:Metricas, P:Normalizar, P:RandomForestReg, P:RegresionLineal, P:ai_apply_template, P:ai_batch_call, P:ai_get_config, P:distancia, P:instalar, P:paquetes, P:quarto_check, P:quarto_preview, P:quarto_render, P:quarto_render_inline, P:verificar, R:AD_KmediasClasificar, R:AD_NonParRolCor, R:AD_prueba, R:DB_Recodificar, R:DB_Unicos, R:DS_ObtenerDatos, R:DS_Wooldridge, R:FX_AleatorioNormal, R:FX_AleatorioUniforme, R:FX_Distancias, R:GR_Graficos.D, R:IMC, R:MP_MapaISO03, R:NEVEN.pluto_list, R:NEVEN.pluto_read, R:UT_Computo_Vars, R:instalar, R:paquetes, R:verificar

Cumplen: `J:JC_Archivos`, `J:JC_Transformar`, `J:JC_Utilidades`, `J:JML_Clasificacion`, `J:JML_Clustering`, `J:JML_Estadistica`, `J:JML_KNN`, `J:JML_Regresion`, `J:JM_Algebra`, `J:JM_Calculo`, `J:JM_EDO`, `J:JO_Optimizar`, `R:AD_ACP.C`, `R:AD_ArbolDeDecision.C`, `R:AD_KMedias.C`, `R:D3`, `R:DB_Union`, `R:Dashboard`, `R:Esquisse`, `R:FX_Muestreo`, `R:GR_PlotlyView`, `R:GR_QuickPlot`, `R:GradientBoosting`, `R:KNN`, `R:MM_Algebra.C`, `R:MR_Binario.C`, `R:MR_Poisson.C`, `R:MR_SVM`, `R:MR_Tobit.C`, `R:Map`, `R:Pivot`, `R:RandomForest`, `R:RedNeuronal`, `R:ST_Filtro`, `R:TM_TextMining`

No cumplen: `J:ACP`, `J:ArbolDecision`, `J:GradientBoosting`, `J:Instalar`, `J:InteresCompuesto`, `J:JM_Cholesky`, `J:KNN`, `J:Paquetes`, `J:RandomForest`, `J:RedNeuronal`, `J:Verificar`, `P:ACP`, `P:Correlacion`, `P:Dashboard`, `P:DataSQL`, `P:DataStudio`, `P:DecisionTree`, `P:Descriptiva`, `P:Geodata`, `P:GradientBoosting`, `P:GradientBoostingReg`, `P:KMeans`, `P:KNN`, `P:LogisticRegression`, `P:Metricas`, `P:NeuralNetwork`, `P:Normalizar`, `P:RandomForest`, `P:RandomForestReg`, `P:Red`, `P:RegresionLineal`, `P:SVM`, `P:Timeline`, `P:ai_apply_template`, `P:ai_batch_call`, `P:ai_get_config`, `P:distancia`, `P:instalar`, `P:paquetes`, `P:quarto_check`, `P:quarto_preview`, `P:quarto_render`, `P:quarto_render_inline`, `P:verificar`, `R:AD_KmediasClasificar`, `R:AD_NonParRolCor`, `R:AD_prueba`, `R:DB_Pivote`, `R:DB_Recodificar`, `R:DB_Unicos`, `R:DS_ObtenerDatos`, `R:DS_Wooldridge`, `R:DavidsonMacKinnon`, `R:ECM`, `R:FGLS`, `R:FX_AleatorioNormal`, `R:FX_AleatorioUniforme`, `R:FX_Distancias`, `R:GR_GraficoInteractivo`, `R:GR_Graficos.D`, `R:Heckit`, `R:IMC`, `R:Jerarquico`, `R:MM_Cholesky`, `R:MP_MapaISO03`, `R:MR_2SLS`, `R:MR_Lineal`, `R:MR_PanelData.C`, `R:MR_ROC`, `R:NEVEN.pluto_list`, `R:NEVEN.pluto_read`, `R:NeweyWest`, `R:RESET`, `R:ST_Autoregresivos`, `R:ST_SeriesTemporales`, `R:UT_Computo_Vars`, `R:VAR`, `R:instalar`, `R:paquetes`, `R:verificar`

## CF-04: Metadato minimo: descripcion, categoria y tipo_outputs (y registro en Python)

Aplicables 131; cumplen 14; no cumplen 117.
Nota: categoria cuenta tambien 'family' del sidecar; tipo_outputs tambien el del sidecar

Detalle: `{"descripcion": 91, "categoria": 58, "tipo_outputs": 15, "sin_registro_python": 16}`

Cumplen: `J:JM_Cholesky`, `R:AD_ACP.C`, `R:AD_ArbolDeDecision.C`, `R:AD_KMedias.C`, `R:MM_Cholesky`, `R:MR_2SLS`, `R:MR_Binario.C`, `R:MR_Lineal`, `R:MR_PanelData.C`, `R:MR_Poisson.C`, `R:MR_ROC`, `R:MR_SVM`, `R:MR_Tobit.C`, `R:TM_TextMining`

No cumplen: `J:ACP`, `J:ArbolDecision`, `J:GradientBoosting`, `J:Instalar`, `J:InteresCompuesto`, `J:JC_Archivos`, `J:JC_Transformar`, `J:JC_Utilidades`, `J:JML_Clasificacion`, `J:JML_Clustering`, `J:JML_Estadistica`, `J:JML_KNN`, `J:JML_Regresion`, `J:JM_Algebra`, `J:JM_Calculo`, `J:JM_EDO`, `J:JO_Optimizar`, `J:KNN`, `J:Paquetes`, `J:RandomForest`, `J:RedNeuronal`, `J:Verificar`, `P:ACP`, `P:AnalizarTexto`, `P:BuscarEnTexto`, `P:Correlacion`, `P:Dashboard`, `P:DataSQL`, `P:DataStudio`, `P:DecisionTree`, `P:Descriptiva`, `P:FrecuenciaPalabras`, `P:GeoLive`, `P:Geodata`, `P:GradientBoosting`, `P:GradientBoostingReg`, `P:KMeans`, `P:KNN`, `P:LeerDOCX`, `P:LeerPDF`, `P:LogisticRegression`, `P:Metricas`, `P:NeuralNetwork`, `P:Normalizar`, `P:PM_Cholesky`, `P:RandomForest`, `P:RandomForestReg`, `P:Receive`, `P:Red`, `P:RegresionLineal`, `P:ResumirTexto`, `P:SVM`, `P:Send`, `P:Sentimiento`, `P:Timeline`, `P:ai_apply_template`, `P:ai_batch_call`, `P:ai_get_config`, `P:bridge_read_range`, `P:bridge_read_selection`, `P:distancia`, `P:instalar`, `P:neven_bridge_receive`, `P:neven_bridge_send`, `P:neven_bridge_status`, `P:paquetes`, `P:quarto_check`, `P:quarto_preview`, `P:quarto_render`, `P:quarto_render_inline`, `P:verificar`, `R:AD_KmediasClasificar`, `R:AD_NonParRolCor`, `R:AD_prueba`, `R:D3`, `R:DB_Pivote`, `R:DB_Recodificar`, `R:DB_Unicos`, `R:DB_Union`, `R:DS_ObtenerDatos`, `R:DS_Wooldridge`, `R:Dashboard`, `R:DavidsonMacKinnon`, `R:ECM`, `R:Esquisse`, `R:FGLS`, `R:FX_AleatorioNormal`, `R:FX_AleatorioUniforme`, `R:FX_Distancias`, `R:FX_Muestreo`, `R:GR_GraficoInteractivo`, `R:GR_Graficos.D`, `R:GR_PlotlyView`, `R:GR_QuickPlot`, `R:GradientBoosting`, `R:Heckit`, `R:IMC`, `R:Jerarquico`, `R:KNN`, `R:MM_Algebra.C`, `R:MP_MapaISO03`, `R:Map`, `R:NEVEN.pluto_list`, `R:NEVEN.pluto_read`, `R:NeweyWest`, `R:Pivot`, `R:RESET`, `R:RandomForest`, `R:RedNeuronal`, `R:ST_Autoregresivos`, `R:ST_Filtro`, `R:ST_SeriesTemporales`, `R:UT_Computo_Vars`, `R:VAR`, `R:instalar`, `R:paquetes`, `R:verificar`

## CF-05: Sidecar: function_name_xll existe como funcion en el codigo (sin distinguir mayusculas, como Excel; NEVEN.* son del XLL)

Aplicables 25; cumplen 17; no cumplen 8.

Sidecars sin function_name_xll (solo Studio/DataLab): ['DS_Wooldridge_Benchmark.json', 'J4XCL-AD-Descriptiva.json', 'J4XCL-RG-Lineal.json', 'R4XCL-DS-Wooldridge.json', 'UC_EjemploAvanzado.json', 'UC_EjemploBasico.json', 'UC_EjemploFactoMineR.json']; JSON invalido: []

Cumplen: `MT_Cholesky_Julia.json`, `MT_Cholesky_Python.json`, `MT_Cholesky_R.json`, `NEVEN_Chart.json`, `R4XCL-AD-ACP.json`, `R4XCL-AD-KMediass.json`, `R4XCL-RG-ArbolDecision.json`, `R4XCL-RG-DatosPanel.json`, `R4XCL-RG-Lineal.json`, `R4XCL-RG-Logistica.json`, `R4XCL-RG-Poisson.json`, `R4XCL-RG-SVM.json`, `R4XCL-RG-SeriesTiempo.json`, `R4XCL-RG-Tobit.json`, `RG_2SLS.json`, `RG_ROC.json`, `TM_TextAnalysis.json`

No cumplen: `R4XCL-AD-ClusteringJerarquico.json`, `RG_Davidson_MacKinnon.json`, `RG_FGLS.json`, `RG_HECKIT.json`, `RG_Newey_West.json`, `RG_RESET.json`, `ST_ECM.json`, `ST_VAR.json`

## CF-06: Alias: el destino existe como funcion real

Aplicables 62; cumplen 34; no cumplen 28.

Totales: aliases.json 62, tabla R 60; solo en JSON: ['BarChart', 'Barras']; solo en tabla R: []; destino distinto: []

Cumplen: `2SLS`, `ACP`, `AR`, `ARIMA`, `AUC`, `Arbol`, `AutoRegresivo`, `Binario`, `CART`, `Choleski`, `Cholesky`, `CurvaROC`, `DecisionTree`, `IV`, `Instrumentales`, `KMeans`, `KMedias`, `LM`, `Lineal`, `Logistica`, `Logit`, `NLP`, `OLS`, `PCA`, `Panel`, `PanelData`, `Poisson`, `ROC`, `SVM`, `SeriesTiempo`, `SupportVector`, `TextMining`, `Texto`, `Tobit`

No cumplen: `BarChart`, `Barras`, `Box`, `BoxPlot`, `Clustering`, `Cointegracion`, `Cor`, `CorrPlot`, `Correlacion`, `Correlaciones`, `Davidson`, `Dispersion`, `ECM`, `ErrorCorrection`, `FGLS`, `GLS`, `HAC`, `HClust`, `Heckit`, `Heckman`, `Hist`, `Histograma`, `MacKinnon`, `NeweyWest`, `RESET`, `Scatter`, `VAR`, `VectorAR`

## CF-07: .R de libreria: ASCII sin BOM y llaves balanceadas (INV-NX-01/02)

Aplicables 78; cumplen 16; no cumplen 62.

Detalle: `{"con_bom": [], "con_bytes_no_ascii": ["DS_Wooldridge_Benchmark.Studio.R", "Ejemplo_R.r", "GR_Barras.Studio.R", "GR_BoxPlot.Studio.R", "GR_Correlaciones.Studio.R", "GR_EjemploAvanzado.Studio.R", "GR_Histograma.Studio.R", "GR_Lineas.Studio.R", "GR_Mapa.Studio.R", "GR_Scatter.Studio.R", "GR_SeriesTiempo.Studio.R", "R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-0-UT-Ayuda.R", "R4XCL-0-UT-InstalaPaqueterias.R", "R4XCL-AD-ACP.R", "R4XCL-AD-ACP.Studio.R", "R4XCL-AD-ClusteringJerarquico.Studio.R", "R4XCL-AD-D3.R", "R4XCL-AD-Dashboard.R", "R4XCL-AD-Esquisse.R", "R4XCL-AD-KMediass.R", "R4XCL-AD-KMediass.Studio.R", "R4XCL-AD-Map.R", "R4XCL-AD-TextMining.R", "R4XCL-BD-ObtieneDatos.R", "R4XCL-DS-Wooldridge.R", "R4XCL-DS-Wooldridge.Studio.R", "R4XCL-FX-Aleatorios.R", "R4XCL-FX-Calculos.R", "R4XCL-GR-Graficacion.R", "R4XCL-GR-Interactivos.R", "R4XCL-GR-Mapa.R", "R4XCL-GR-QuickPlot.R", "R4XCL-MT-AlgebraLineal.R", "R4XCL-NEVEN-pluto-read.R", "R4XCL-RG-ArbolDecision.R", "R4XCL-RG-ArbolDecision.Studio.R", "R4XCL-RG-Binaria.R", "R4XCL-RG-DatosPanel.Studio.R", "R4XCL-RG-Lineal.Studio.R", "R4XCL-RG-Logistica.Studio.R", "R4XCL-RG-Poisson.R", "R4XCL-RG-Poisson.Studio.R", "R4XCL-RG-SVM.Studio.R", "R4XCL-RG-SeriesTiempo.R", "R4XCL-RG-SeriesTiempo.Studio.R", "R4XCL-RG-Tobit.R", "R4XCL-RG-Tobit.Studio.R", "R4XCL-UT-Pivote.R", "RG_2SLS.Studio.R", "RG_Davidson_MacKinnon.Studio.R", "RG_FGLS.Studio.R", "RG_HECKIT.Studio.R", "RG_Newey_West.Studio.R", "RG_RESET.Studio.R", "ST_ECM`

Cumplen: `R4XCL-0-NevenX.R`, `R4XCL-0-Shared-WebView.R`, `R4XCL-AD-ClusteringJerarquico.R`, `R4XCL-AD-NonParRolCor.R`, `R4XCL-AD-Pivot.R`, `R4XCL-GR-PlotlyView.R`, `R4XCL-MT-Cholesky.R`, `R4XCL-RG-2SLS.R`, `R4XCL-RG-DatosPanel.R`, `R4XCL-RG-Econometria.R`, `R4XCL-RG-Lineal.R`, `R4XCL-RG-ML-Avanzado.R`, `R4XCL-RG-ROC.R`, `R4XCL-RG-SVM.R`, `R4XCL-ST-Multivariadas.R`, `R4XCL-UT-Paquetes.R`

No cumplen: `DS_Wooldridge_Benchmark.Studio.R`, `Ejemplo_R.r`, `GR_Barras.Studio.R`, `GR_BoxPlot.Studio.R`, `GR_Correlaciones.Studio.R`, `GR_EjemploAvanzado.Studio.R`, `GR_Histograma.Studio.R`, `GR_Lineas.Studio.R`, `GR_Mapa.Studio.R`, `GR_Scatter.Studio.R`, `GR_SeriesTiempo.Studio.R`, `R4XCL-0-Interno-1.R`, `R4XCL-0-Interno-2.R`, `R4XCL-0-Interno-3.R`, `R4XCL-0-UT-Ayuda.R`, `R4XCL-0-UT-InstalaPaqueterias.R`, `R4XCL-AD-ACP.R`, `R4XCL-AD-ACP.Studio.R`, `R4XCL-AD-ClusteringJerarquico.Studio.R`, `R4XCL-AD-D3.R`, `R4XCL-AD-Dashboard.R`, `R4XCL-AD-Esquisse.R`, `R4XCL-AD-KMediass.R`, `R4XCL-AD-KMediass.Studio.R`, `R4XCL-AD-Map.R`, `R4XCL-AD-TextMining.R`, `R4XCL-BD-ObtieneDatos.R`, `R4XCL-DS-Wooldridge.R`, `R4XCL-DS-Wooldridge.Studio.R`, `R4XCL-FX-Aleatorios.R`, `R4XCL-FX-Calculos.R`, `R4XCL-GR-Graficacion.R`, `R4XCL-GR-Interactivos.R`, `R4XCL-GR-Mapa.R`, `R4XCL-GR-QuickPlot.R`, `R4XCL-MT-AlgebraLineal.R`, `R4XCL-NEVEN-pluto-read.R`, `R4XCL-RG-ArbolDecision.R`, `R4XCL-RG-ArbolDecision.Studio.R`, `R4XCL-RG-Binaria.R`, `R4XCL-RG-DatosPanel.Studio.R`, `R4XCL-RG-Lineal.Studio.R`, `R4XCL-RG-Logistica.Studio.R`, `R4XCL-RG-Poisson.R`, `R4XCL-RG-Poisson.Studio.R`, `R4XCL-RG-SVM.Studio.R`, `R4XCL-RG-SeriesTiempo.R`, `R4XCL-RG-SeriesTiempo.Studio.R`, `R4XCL-RG-Tobit.R`, `R4XCL-RG-Tobit.Studio.R`, `R4XCL-UT-Pivote.R`, `RG_2SLS.Studio.R`, `RG_Davidson_MacKinnon.Studio.R`, `RG_FGLS.Studio.R`, `RG_HECKIT.Studio.R`, `RG_Newey_West.Studio.R`, `RG_RESET.Studio.R`, `ST_ECM.Studio.R`, `ST_VAR.Studio.R`, `UC_EjemploAvanzado.Studio.R`, `UC_EjemploBasico.Studio.R`, `UC_EjemploFactoMineR.Studio.R`

## CF-08: .R de libreria: sin library()/require() en nivel top-level (INV-LR-02)

Aplicables 78; cumplen 78; no cumplen 0.

Detalle: `{"_ficheros_con_library_o_require_indentado_(dentro_de_funciones, no medido como violacion)": ["R4XCL-0-Interno-1.R", "R4XCL-0-UT-Ayuda.R", "R4XCL-0-UT-InstalaPaqueterias.R", "R4XCL-AD-ACP.R", "R4XCL-AD-D3.R", "R4XCL-AD-Dashboard.R", "R4XCL-AD-Esquisse.R", "R4XCL-AD-KMediass.R", "R4XCL-AD-Map.R", "R4XCL-AD-NonParRolCor.R", "R4XCL-AD-Pivot.R", "R4XCL-AD-TextMining.R", "R4XCL-BD-ObtieneDatos.R", "R4XCL-DS-Wooldridge.R", "R4XCL-FX-Calculos.R", "R4XCL-GR-Graficacion.R", "R4XCL-GR-Interactivos.R", "R4XCL-GR-Mapa.R", "R4XCL-GR-PlotlyView.R", "R4XCL-GR-QuickPlot.R", "R4XCL-RG-2SLS.R", "R4XCL-RG-ArbolDecision.R", "R4XCL-RG-Binaria.R", "R4XCL-RG-DatosPanel.R", "R4XCL-RG-Lineal.R", "R4XCL-RG-Poisson.R", "R4XCL-RG-SVM.R", "R4XCL-RG-SeriesTiempo.R", "R4XCL-RG-Tobit.R", "R4XCL-UT-Pivote.R"]}`

Cumplen: `DS_Wooldridge_Benchmark.Studio.R`, `Ejemplo_R.r`, `GR_Barras.Studio.R`, `GR_BoxPlot.Studio.R`, `GR_Correlaciones.Studio.R`, `GR_EjemploAvanzado.Studio.R`, `GR_Histograma.Studio.R`, `GR_Lineas.Studio.R`, `GR_Mapa.Studio.R`, `GR_Scatter.Studio.R`, `GR_SeriesTiempo.Studio.R`, `R4XCL-0-Interno-1.R`, `R4XCL-0-Interno-2.R`, `R4XCL-0-Interno-3.R`, `R4XCL-0-NevenX.R`, `R4XCL-0-Shared-WebView.R`, `R4XCL-0-UT-Ayuda.R`, `R4XCL-0-UT-InstalaPaqueterias.R`, `R4XCL-AD-ACP.R`, `R4XCL-AD-ACP.Studio.R`, `R4XCL-AD-ClusteringJerarquico.R`, `R4XCL-AD-ClusteringJerarquico.Studio.R`, `R4XCL-AD-D3.R`, `R4XCL-AD-Dashboard.R`, `R4XCL-AD-Esquisse.R`, `R4XCL-AD-KMediass.R`, `R4XCL-AD-KMediass.Studio.R`, `R4XCL-AD-Map.R`, `R4XCL-AD-NonParRolCor.R`, `R4XCL-AD-Pivot.R`, `R4XCL-AD-TextMining.R`, `R4XCL-BD-ObtieneDatos.R`, `R4XCL-DS-Wooldridge.R`, `R4XCL-DS-Wooldridge.Studio.R`, `R4XCL-FX-Aleatorios.R`, `R4XCL-FX-Calculos.R`, `R4XCL-GR-Graficacion.R`, `R4XCL-GR-Interactivos.R`, `R4XCL-GR-Mapa.R`, `R4XCL-GR-PlotlyView.R`, `R4XCL-GR-QuickPlot.R`, `R4XCL-MT-AlgebraLineal.R`, `R4XCL-MT-Cholesky.R`, `R4XCL-NEVEN-pluto-read.R`, `R4XCL-RG-2SLS.R`, `R4XCL-RG-ArbolDecision.R`, `R4XCL-RG-ArbolDecision.Studio.R`, `R4XCL-RG-Binaria.R`, `R4XCL-RG-DatosPanel.R`, `R4XCL-RG-DatosPanel.Studio.R`, `R4XCL-RG-Econometria.R`, `R4XCL-RG-Lineal.R`, `R4XCL-RG-Lineal.Studio.R`, `R4XCL-RG-Logistica.Studio.R`, `R4XCL-RG-ML-Avanzado.R`, `R4XCL-RG-Poisson.R`, `R4XCL-RG-Poisson.Studio.R`, `R4XCL-RG-ROC.R`, `R4XCL-RG-SVM.R`, `R4XCL-RG-SVM.Studio.R`, `R4XCL-RG-SeriesTiempo.R`, `R4XCL-RG-SeriesTiempo.Studio.R`, `R4XCL-RG-Tobit.R`, `R4XCL-RG-Tobit.Studio.R`, `R4XCL-ST-Multivariadas.R`, `R4XCL-UT-Paquetes.R`, `R4XCL-UT-Pivote.R`, `RG_2SLS.Studio.R`, `RG_Davidson_MacKinnon.Studio.R`, `RG_FGLS.Studio.R`, `RG_HECKIT.Studio.R`, `RG_Newey_West.Studio.R`, `RG_RESET.Studio.R`, `ST_ECM.Studio.R`, `ST_VAR.Studio.R`, `UC_EjemploAvanzado.Studio.R`, `UC_EjemploBasico.Studio.R`, `UC_EjemploFactoMineR.Studio.R`

No cumplen: ninguno

## CF-09: Aridad <= 16 argumentos

Aplicables 115; cumplen 115; no cumplen 0.

Cumplen: `J:ACP`, `J:ArbolDecision`, `J:GradientBoosting`, `J:Instalar`, `J:InteresCompuesto`, `J:JC_Archivos`, `J:JC_Transformar`, `J:JC_Utilidades`, `J:JML_Clasificacion`, `J:JML_Clustering`, `J:JML_Estadistica`, `J:JML_KNN`, `J:JML_Regresion`, `J:JM_Algebra`, `J:JM_Calculo`, `J:JM_Cholesky`, `J:JM_EDO`, `J:JO_Optimizar`, `J:KNN`, `J:Paquetes`, `J:RandomForest`, `J:RedNeuronal`, `J:Verificar`, `P:ACP`, `P:Correlacion`, `P:Dashboard`, `P:DataSQL`, `P:DataStudio`, `P:DecisionTree`, `P:Descriptiva`, `P:Geodata`, `P:GradientBoosting`, `P:GradientBoostingReg`, `P:KMeans`, `P:KNN`, `P:LogisticRegression`, `P:Metricas`, `P:NeuralNetwork`, `P:Normalizar`, `P:RandomForest`, `P:RandomForestReg`, `P:Red`, `P:RegresionLineal`, `P:SVM`, `P:Timeline`, `P:ai_apply_template`, `P:ai_batch_call`, `P:ai_get_config`, `P:distancia`, `P:instalar`, `P:paquetes`, `P:quarto_check`, `P:quarto_preview`, `P:quarto_render`, `P:quarto_render_inline`, `P:verificar`, `R:AD_ACP.C`, `R:AD_ArbolDeDecision.C`, `R:AD_KMedias.C`, `R:AD_KmediasClasificar`, `R:AD_NonParRolCor`, `R:AD_prueba`, `R:D3`, `R:DB_Pivote`, `R:DB_Recodificar`, `R:DB_Unicos`, `R:DB_Union`, `R:DS_ObtenerDatos`, `R:DS_Wooldridge`, `R:Dashboard`, `R:DavidsonMacKinnon`, `R:ECM`, `R:Esquisse`, `R:FGLS`, `R:FX_AleatorioNormal`, `R:FX_AleatorioUniforme`, `R:FX_Distancias`, `R:FX_Muestreo`, `R:GR_GraficoInteractivo`, `R:GR_Graficos.D`, `R:GR_PlotlyView`, `R:GR_QuickPlot`, `R:GradientBoosting`, `R:Heckit`, `R:IMC`, `R:Jerarquico`, `R:KNN`, `R:MM_Algebra.C`, `R:MM_Cholesky`, `R:MP_MapaISO03`, `R:MR_2SLS`, `R:MR_Binario.C`, `R:MR_Lineal`, `R:MR_PanelData.C`, `R:MR_Poisson.C`, `R:MR_ROC`, `R:MR_SVM`, `R:MR_Tobit.C`, `R:Map`, `R:NEVEN.pluto_list`, `R:NEVEN.pluto_read`, `R:NeweyWest`, `R:Pivot`, `R:RESET`, `R:RandomForest`, `R:RedNeuronal`, `R:ST_Autoregresivos`, `R:ST_Filtro`, `R:ST_SeriesTemporales`, `R:TM_TextMining`, `R:UT_Computo_Vars`, `R:VAR`, `R:instalar`, `R:paquetes`, `R:verificar`

No cumplen: ninguno

## CF-10: La funcion de produccion esta versionada en src/libreria

Aplicables 0; cumplen 0; no cumplen 0.
Nota: sin directorio de produccion: no medible

Cumplen: ninguno

No cumplen: ninguno

## CF-11: Test dorado: el nombre de la funcion aparece en algun test del repositorio (heuristica)

Aplicables 115; cumplen 10; no cumplen 105.
Nota: heuristica: el nombre aparece en src/tests o src/TaskPane/tests; no prueba TipoOutput=0/1

Cumplen: `P:instalar`, `P:paquetes`, `P:verificar`, `R:MM_Cholesky`, `R:MR_Lineal`, `R:MR_ROC`, `R:VAR`, `R:instalar`, `R:paquetes`, `R:verificar`

No cumplen: `J:ACP`, `J:ArbolDecision`, `J:GradientBoosting`, `J:Instalar`, `J:InteresCompuesto`, `J:JC_Archivos`, `J:JC_Transformar`, `J:JC_Utilidades`, `J:JML_Clasificacion`, `J:JML_Clustering`, `J:JML_Estadistica`, `J:JML_KNN`, `J:JML_Regresion`, `J:JM_Algebra`, `J:JM_Calculo`, `J:JM_Cholesky`, `J:JM_EDO`, `J:JO_Optimizar`, `J:KNN`, `J:Paquetes`, `J:RandomForest`, `J:RedNeuronal`, `J:Verificar`, `P:ACP`, `P:Correlacion`, `P:Dashboard`, `P:DataSQL`, `P:DataStudio`, `P:DecisionTree`, `P:Descriptiva`, `P:Geodata`, `P:GradientBoosting`, `P:GradientBoostingReg`, `P:KMeans`, `P:KNN`, `P:LogisticRegression`, `P:Metricas`, `P:NeuralNetwork`, `P:Normalizar`, `P:RandomForest`, `P:RandomForestReg`, `P:Red`, `P:RegresionLineal`, `P:SVM`, `P:Timeline`, `P:ai_apply_template`, `P:ai_batch_call`, `P:ai_get_config`, `P:distancia`, `P:quarto_check`, `P:quarto_preview`, `P:quarto_render`, `P:quarto_render_inline`, `R:AD_ACP.C`, `R:AD_ArbolDeDecision.C`, `R:AD_KMedias.C`, `R:AD_KmediasClasificar`, `R:AD_NonParRolCor`, `R:AD_prueba`, `R:D3`, `R:DB_Pivote`, `R:DB_Recodificar`, `R:DB_Unicos`, `R:DB_Union`, `R:DS_ObtenerDatos`, `R:DS_Wooldridge`, `R:Dashboard`, `R:DavidsonMacKinnon`, `R:ECM`, `R:Esquisse`, `R:FGLS`, `R:FX_AleatorioNormal`, `R:FX_AleatorioUniforme`, `R:FX_Distancias`, `R:FX_Muestreo`, `R:GR_GraficoInteractivo`, `R:GR_Graficos.D`, `R:GR_PlotlyView`, `R:GR_QuickPlot`, `R:GradientBoosting`, `R:Heckit`, `R:IMC`, `R:Jerarquico`, `R:KNN`, `R:MM_Algebra.C`, `R:MP_MapaISO03`, `R:MR_2SLS`, `R:MR_Binario.C`, `R:MR_PanelData.C`, `R:MR_Poisson.C`, `R:MR_SVM`, `R:MR_Tobit.C`, `R:Map`, `R:NEVEN.pluto_list`, `R:NEVEN.pluto_read`, `R:NeweyWest`, `R:Pivot`, `R:RESET`, `R:RandomForest`, `R:RedNeuronal`, `R:ST_Autoregresivos`, `R:ST_Filtro`, `R:ST_SeriesTemporales`, `R:TM_TextMining`, `R:UT_Computo_Vars`

## CF-12: Documentos: sin =NEVEN.x("Nombre", ...) ni cita a _function_aliases

Aplicables 450; cumplen 436; no cumplen 14.

Coincidencias totales: 51.
- src/docs/AGENT_INSTRUCTIONS.md: NEVEN.x("Nombre",...) 2, _function_aliases 0
- src/docs/COMO_AGREGAR_FUNCIONES.md: NEVEN.x("Nombre",...) 3, _function_aliases 3
- src/docs/Docusaurus/09-mantenimiento.md: NEVEN.x("Nombre",...) 1, _function_aliases 0
- src/docs/Docusaurus/13-neven-studio.md: NEVEN.x("Nombre",...) 2, _function_aliases 1
- src/docs/Docusaurus/16-python-ejemplos.md: NEVEN.x("Nombre",...) 14, _function_aliases 0
- src/docs/Docusaurus/21-office-addin.md: NEVEN.x("Nombre",...) 2, _function_aliases 0
- src/docs/Latex/NEVEN_Paper.tex: NEVEN.x("Nombre",...) 2, _function_aliases 0
- src/docs/SIDECAR_FORMAT.md: NEVEN.x("Nombre",...) 2, _function_aliases 0
- src/docs/agent-context/ALIASES.md: NEVEN.x("Nombre",...) 3, _function_aliases 3
- src/docs/agent-context/CHECKLIST_PRE_CAMBIOS.md: NEVEN.x("Nombre",...) 0, _function_aliases 1
- src/docs/agent-context/COMO_AGREGAR_FUNCIONES.md: NEVEN.x("Nombre",...) 3, _function_aliases 3
- src/docs/agent-context/INVARIANTES.md: NEVEN.x("Nombre",...) 0, _function_aliases 2
- src/docs/audit/hallazgos_seguridad.md: NEVEN.x("Nombre",...) 2, _function_aliases 0
- src/libreria/R/R4XCL-0-NevenX.R: NEVEN.x("Nombre",...) 2, _function_aliases 0

## Indicadores por decision (D1-D6)

- D1_funciones_con_CentrarDatos (0): ninguno
- D1_funciones_con_Escala (15): `R:AD_ACP.C`, `R:AD_ArbolDeDecision.C`, `R:AD_KMedias.C`, `R:AD_KmediasClasificar`, `R:DavidsonMacKinnon`, `R:ECM`, `R:FGLS`, `R:Heckit`, `R:Jerarquico`, `R:MR_2SLS`, `R:MR_Binario.C`, `R:MR_Lineal`, `R:NeweyWest`, `R:RESET`, `R:VAR`
- D2_y_primero (10): `R:AD_ArbolDeDecision.C`, `R:GR_Graficos.D`, `R:MR_2SLS`, `R:MR_Binario.C`, `R:MR_Lineal`, `R:MR_PanelData.C`, `R:MR_Poisson.C`, `R:MR_ROC`, `R:MR_SVM`, `R:MR_Tobit.C`
- D3_posicion_de_TipoOutput: {'1': 1, '2': 9, '3': 5, '4': 32, '5': 5, '6': 13, '7': 1, '8': 3, '9': 1, 'None': 45}
- D6_nombres_con_prefijo_de_familia_o_sufijo_C (49): `J:JC_Archivos`, `J:JC_Transformar`, `J:JC_Utilidades`, `J:JML_Clasificacion`, `J:JML_Clustering`, `J:JML_Estadistica`, `J:JML_KNN`, `J:JML_Regresion`, `J:JM_Algebra`, `J:JM_Calculo`, `J:JM_Cholesky`, `J:JM_EDO`, `J:JO_Optimizar`, `R:AD_ACP.C`, `R:AD_ArbolDeDecision.C`, `R:AD_KMedias.C`, `R:AD_KmediasClasificar`, `R:AD_NonParRolCor`, `R:AD_prueba`, `R:DB_Pivote`, `R:DB_Recodificar`, `R:DB_Unicos`, `R:DB_Union`, `R:DS_ObtenerDatos`, `R:DS_Wooldridge`, `R:FX_AleatorioNormal`, `R:FX_AleatorioUniforme`, `R:FX_Distancias`, `R:FX_Muestreo`, `R:GR_GraficoInteractivo`, `R:GR_Graficos.D`, `R:GR_PlotlyView`, `R:GR_QuickPlot`, `R:MM_Algebra.C`, `R:MM_Cholesky`, `R:MP_MapaISO03`, `R:MR_2SLS`, `R:MR_Binario.C`, `R:MR_Lineal`, `R:MR_PanelData.C`, `R:MR_Poisson.C`, `R:MR_ROC`, `R:MR_SVM`, `R:MR_Tobit.C`, `R:ST_Autoregresivos`, `R:ST_Filtro`, `R:ST_SeriesTemporales`, `R:TM_TextMining`, `R:UT_Computo_Vars`
- D5_ficheros_con_R4XCL_Error (5): `R4XCL-0-NevenX.R`, `R4XCL-AD-ACP.R`, `R4XCL-MT-Cholesky.R`, `R4XCL-RG-2SLS.R`, `R4XCL-RG-ROC.R`
- D5_ficheros_con_formato_NEVEN (0): ninguno

D4 (encabezado en la primera fila) no es medible por analisis estatico; se verificara con los tests dorados (CF-11).
