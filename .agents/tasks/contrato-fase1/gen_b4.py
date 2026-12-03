# Genera la seccion B4 (tabla nombre actual -> nombre corto -> categoria) y los conteos.
# Salida: _b4_tablas.md
from collections import OrderedDict, Counter

# (motor, nombre actual, nombre corto propuesto, categoria, subcategoria, nota)
E = []
def add(m, actual, corto, cat, sub, nota=""):
    E.append((m, actual, corto, cat, sub, nota))

AD, ML, RG, ST = "Análisis de datos", "Aprendizaje automático", "Regresión", "Series de tiempo"
AL, CA, ED, OP = "Álgebra lineal", "Cálculo numérico", "Ecuaciones diferenciales", "Optimización"
PS, GM, MD = "Probabilidad y simulación", "Gráficos y mapas", "Manejo de datos"
TX, SY, EJ = "Minería de texto", "Sistema y utilidades", "Ejemplos"

# ---------------- R (52) ----------------
add("R", "ACP (ML-Avanzado)", "(sin nombre corto; ver B2)", AD, "Reducción de dimensión", "Cede R.ACP a AD_ACP.C; ver B2")
add("R", "AD_ACP.C", "ACP", AD, "Reducción de dimensión", "Nombre oficial por F1-2")
add("R", "AD_ArbolDeDecision.C", "ArbolDecision", ML, "Clasificación y regresión", "Alias actuales: Arbol, DecisionTree, CART")
add("R", "AD_KMedias.C", "KMedias", AD, "Agrupamiento", "Alias actuales: KMeans, KMedias")
add("R", "AD_KmediasClasificar", "KMediasClasificar", AD, "Agrupamiento", "")
add("R", "AD_NonParRolCor", "CorNoParam", AD, "Estadística descriptiva", "Contenido por verificar (correlación no paramétrica)")
add("R", "AD_prueba", "(retirar)", EJ, "Pruebas internas", "Función de prueba; propuesta: retirar")
add("R", "D3", "D3", GM, "Paneles interactivos", "")
add("R", "DB_Pivote", "Pivote", MD, "Transformación", "")
add("R", "DB_Recodificar", "Recodificar", MD, "Transformación", "")
add("R", "DB_Unicos", "Unicos", MD, "Transformación", "")
add("R", "DB_Union", "Union", MD, "Transformación", "Choca en sentido con la función UNIR de Excel; solo cualificada R.Union")
add("R", "DS_ObtenerDatos", "ObtenerDatos", MD, "Importación", "")
add("R", "DS_Wooldridge", "Wooldridge", MD, "Datos de ejemplo", "")
add("R", "Dashboard", "Dashboard", GM, "Paneles interactivos", "Igual en P")
add("R", "Esquisse", "Esquisse", GM, "Paneles interactivos", "")
add("R", "FX_AleatorioNormal", "AleatorioNormal", PS, "Números aleatorios", "Más corto posible sin ambigüedad con la densidad Normal")
add("R", "FX_AleatorioUniforme", "AleatorioUniforme", PS, "Números aleatorios", "")
add("R", "FX_Distancias", "Distancias", AD, "Distancias", "Igual a P.distancia")
add("R", "FX_Muestreo", "Muestreo", PS, "Muestreo", "")
add("R", "GR_GraficoInteractivo", "GraficoInteractivo", GM, "Gráficos", "")
add("R", "GR_Graficos.D", "Graficos", GM, "Gráficos", "Y primero hoy (D2)")
add("R", "GR_PlotlyView", "Plotly", GM, "Gráficos", "")
add("R", "GR_QuickPlot", "GraficoRapido", GM, "Gráficos", "Cubre barras, dispersión e histograma")
add("R", "GradientBoosting", "GradientBoosting", ML, "Clasificación y regresión", "Ya es corto; igual en J y P")
add("R", "IMC", "IMC", EJ, "Ejemplos", "Ejemplo didáctico")
add("R", "KNN", "KNN", ML, "Clasificación y regresión", "Igual en J y P")
add("R", "MM_Algebra.C", "Algebra", AL, "Descomposiciones y sistemas", "Igual a J.Algebra")
add("R", "MM_Cholesky", "Cholesky", AL, "Descomposiciones y sistemas", "CONGELADA (despliegue actual)")
add("R", "MP_MapaISO03", "MapaISO", GM, "Mapas", "")
add("R", "MR_2SLS", "IV", RG, "Variables instrumentales", "No se puede llamar 2SLS (empieza con dígito); alias actuales IV, 2SLS, Instrumentales")
add("R", "MR_Binario.C", "Binario", RG, "Respuesta binaria y de conteo", "Alias actuales Logistica, Logit")
add("R", "MR_Lineal", "Lineal", RG, "Modelos lineales", "Alias actuales Lineal, LM, OLS")
add("R", "MR_PanelData.C", "Panel", RG, "Datos de panel", "")
add("R", "MR_Poisson.C", "Poisson", RG, "Respuesta binaria y de conteo", "")
add("R", "MR_ROC", "ROC", RG, "Evaluación de modelos", "CONGELADA (despliegue actual)")
add("R", "MR_SVM", "SVM", ML, "Clasificación y regresión", "Por contenido pasa de Regresión a Aprendizaje automático (decide el autor)")
add("R", "MR_Tobit.C", "Tobit", RG, "Respuesta limitada", "")
add("R", "Map", "Mapa", GM, "Mapas", "")
add("R", "NEVEN.pluto_list", "PlutoLista", SY, "Notebooks Pluto", "")
add("R", "NEVEN.pluto_read", "PlutoLeer", SY, "Notebooks Pluto", "")
add("R", "Pivot", "Pivot", MD, "Tablas dinámicas", "Interfaz interactiva; no confundir con DB_Pivote")
add("R", "RandomForest", "RandomForest", ML, "Clasificación y regresión", "Ya es corto; igual en J y P")
add("R", "RedNeuronal", "RedNeuronal", ML, "Redes neuronales", "Igual en J")
add("R", "ST_Autoregresivos", "Autoregresivos", ST, "Modelos ARIMA", "")
add("R", "ST_Filtro", "FiltroSerie", ST, "Filtros y tendencia", "Se evita 'Filtro' porque es el nombre de un parámetro estándar")
add("R", "ST_SeriesTemporales", "Serie", ST, "Diagnóstico (raíz unitaria, cointegración)", "")
add("R", "TM_TextMining", "Texto", TX, "Minería de texto", "")
add("R", "UT_Computo_Vars", "Dummies", MD, "Transformación", "Crea variables dummy")
add("R", "instalar", "Instalar", SY, "Paquetes", "Igual en J y P")
add("R", "paquetes", "Paquetes", SY, "Paquetes", "Igual en J y P")
add("R", "verificar", "Verificar", SY, "Paquetes", "Igual en J y P")

# ---------------- J (23) ----------------
add("J", "ACP", "ACP", AD, "Reducción de dimensión", "Misma firma que R.ACP (ver B2)")
add("J", "ArbolDecision", "ArbolDecision", ML, "Clasificación y regresión", "")
add("J", "GradientBoosting", "GradientBoosting", ML, "Clasificación y regresión", "")
add("J", "Instalar", "Instalar", SY, "Paquetes", "")
add("J", "InteresCompuesto", "InteresCompuesto", EJ, "Ejemplos", "Ejemplo didáctico (Ejemplo_J.jl); si se quiere categoría 'Financieras' hay que decidirla")
add("J", "JC_Archivos", "Archivos", MD, "Archivos", "")
add("J", "JC_Transformar", "Transformar", MD, "Transformación", "")
add("J", "JC_Utilidades", "Utilidades", MD, "Utilidades", "Mezcla fecha, secuencia, aleatorios y reemplazo; candidata a dividirse (usada 73 veces en libros)")
add("J", "JML_Clasificacion", "Clasificacion", ML, "Clasificación y regresión", "")
add("J", "JML_Clustering", "KMedias", AD, "Agrupamiento", "Alias actual Clustering (67 usos en libros); conservar como alias")
add("J", "JML_Estadistica", "Estadistica", AD, "Estadística descriptiva", "Alias actual Estadistica (91 usos en libros)")
add("J", "JML_KNN", "KNN", ML, "Clasificación y regresión", "COLISIÓN con J.KNN (ML-Avanzado)")
add("J", "JML_Regresion", "Lineal", RG, "Modelos lineales", "Alias actual Regresion; hoy comparte nombre con otros")
add("J", "JM_Algebra", "Algebra", AL, "Descomposiciones y sistemas", "157 usos en libros")
add("J", "JM_Calculo", "Calculo", CA, "Derivación, integración, raíces, interpolación", "73 usos en libros")
add("J", "JM_Cholesky", "Cholesky", AL, "Descomposiciones y sistemas", "CONGELADA (despliegue actual)")
add("J", "JM_EDO", "EDO", ED, "Métodos de Euler y Runge-Kutta", "")
add("J", "JO_Optimizar", "Optimizar", OP, "Gradiente, simplex, NNLS, programación cuadrática", "74 usos en libros")
add("J", "KNN", "KNN", ML, "Clasificación y regresión", "COLISIÓN con JML_KNN")
add("J", "Paquetes", "Paquetes", SY, "Paquetes", "")
add("J", "RandomForest", "RandomForest", ML, "Clasificación y regresión", "")
add("J", "RedNeuronal", "RedNeuronal", ML, "Redes neuronales", "")
add("J", "Verificar", "Verificar", SY, "Paquetes", "")

# ---------------- P (33) ----------------
add("P", "ACP", "ACP", AD, "Reducción de dimensión", "Misma firma que R.ACP (ver B2)")
add("P", "PM_Cholesky", "Cholesky", AL, "Descomposiciones y sistemas", "CONGELADA. Hoy sin register_function: =P.PM_Cholesky no existe como funcion de Excel")
add("P", "Correlacion", "Correlacion", AD, "Estadística descriptiva", "Sin equivalente en R (alias fantasma R Correlacion)")
add("P", "Dashboard", "Dashboard", GM, "Paneles interactivos", "")
add("P", "DataSQL", "SQL", MD, "Bases de datos", "")
add("P", "DataStudio", "DataStudio", MD, "Exploración", "")
add("P", "DecisionTree", "ArbolDecision", ML, "Clasificación y regresión", "Pasa a español (D6)")
add("P", "Descriptiva", "Descriptiva", AD, "Estadística descriptiva", "")
add("P", "Geodata", "Geodatos", GM, "Mapas", "")
add("P", "GradientBoosting", "GradientBoosting", ML, "Clasificación y regresión", "")
add("P", "GradientBoostingReg", "GradientBoostingReg", ML, "Clasificación y regresión", "Variante de regresión; en R y J es la misma función")
add("P", "KMeans", "KMedias", AD, "Agrupamiento", "Pasa a español (D6)")
add("P", "KNN", "KNN", ML, "Clasificación y regresión", "")
add("P", "LogisticRegression", "Binario", RG, "Respuesta binaria y de conteo", "Pasa a español; alineada con R.Binario")
add("P", "Metricas", "Metricas", ML, "Evaluación de modelos", "")
add("P", "NeuralNetwork", "RedNeuronal", ML, "Redes neuronales", "Pasa a español (D6)")
add("P", "Normalizar", "Normalizar", MD, "Transformación", "")
add("P", "RandomForest", "RandomForest", ML, "Clasificación y regresión", "")
add("P", "RandomForestReg", "RandomForestReg", ML, "Clasificación y regresión", "Variante de regresión")
add("P", "Red", "Grafo", GM, "Redes y grafos", "'Red' se confunde con RedNeuronal; es un grafo de red")
add("P", "RegresionLineal", "Lineal", RG, "Modelos lineales", "Alineada con R.Lineal")
add("P", "SVM", "SVM", ML, "Clasificación y regresión", "")
add("P", "Timeline", "LineaTiempo", GM, "Gráficos", "")
add("P", "ai_apply_template", "PlantillaIA", SY, "Inteligencia artificial", "")
add("P", "ai_batch_call", "LoteIA", SY, "Inteligencia artificial", "")
add("P", "ai_get_config", "ConfigIA", SY, "Inteligencia artificial", "")
add("P", "distancia", "Distancias", AD, "Distancias", "Igual a R.FX_Distancias")
add("P", "instalar", "Instalar", SY, "Paquetes", "")
add("P", "paquetes", "Paquetes", SY, "Paquetes", "")
add("P", "quarto_check", "QuartoVerificar", SY, "Quarto", "")
add("P", "quarto_preview", "QuartoVista", SY, "Quarto", "")
add("P", "quarto_render", "QuartoRender", SY, "Quarto", "17 usos en libros")
add("P", "quarto_render_inline", "QuartoInline", SY, "Quarto", "")
add("P", "verificar", "Verificar", SY, "Paquetes", "")

assert Counter(e[0] for e in E) == {"R": 52, "J": 23, "P": 34}, Counter(e[0] for e in E)
assert len(E) == 109

out = []
out.append("#### Tabla de funciones visibles (108 de la linea base + P.PM_Cholesky, que existe en codigo pero no esta registrada): nombre actual, nombre corto propuesto, categoría\n")
for m in "RJP":
    out.append(f"\n**Motor {m}** ({sum(1 for e in E if e[0]==m)} funciones)\n")
    out.append("| Nombre actual | Nombre corto propuesto | Categoría | Subcategoría | Nota |")
    out.append("|---|---|---|---|---|")
    for e in E:
        if e[0] == m:
            out.append(f"| `{e[0]}.{e[1]}` | `{e[2]}` | {e[3]} | {e[4]} | {e[5]} |")

# conteos
cats = OrderedDict()
for e in E:
    cats.setdefault(e[3], Counter())[e[4]] += 1
out.append("\n#### Conteo por categoría y subcategoría\n")
out.append("| Categoría | Funciones | R | J | P | Subcategorías (n) |")
out.append("|---|---|---|---|---|---|")
tot = 0
for c, sub in cats.items():
    n = sum(sub.values()); tot += n
    r = sum(1 for e in E if e[3] == c and e[0] == "R")
    j = sum(1 for e in E if e[3] == c and e[0] == "J")
    p = sum(1 for e in E if e[3] == c and e[0] == "P")
    out.append(f"| {c} | {n} | {r} | {j} | {p} | " + "; ".join(f"{s} ({k})" for s, k in sub.items()) + " |")
out.append(f"| **Total** | **{tot}** | {sum(1 for e in E if e[0]=='R')} | {sum(1 for e in E if e[0]=='J')} | {sum(1 for e in E if e[0]=='P')} | |")

# colisiones: mismo nombre corto dentro de un motor
out.append("\n#### Colisiones de nombre corto dentro de un mismo motor\n")
by = {}
for e in E:
    by.setdefault((e[0], e[2].lower()), []).append(e[1])
col = [(k, v) for k, v in by.items() if len(v) > 1]
out.append("| Motor | Nombre corto | Funciones actuales que lo reclaman |")
out.append("|---|---|---|")
for (m, n), v in col:
    out.append(f"| {m} | `{n}` | " + ", ".join(f"`{x}`" for x in v) + " |")
open(r"F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\contrato-fase1\_b4_tablas.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out[-40:]))
print(len(col), "colisiones")
