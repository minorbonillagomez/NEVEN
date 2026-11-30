# ═══════════════════════════════════════════════════════════════════════════════
# NEVEN: Machine Learning — Regresión y Preprocesamiento (Python/scikit-learn)
# ═══════════════════════════════════════════════════════════════════════════════
# Funciones disponibles desde Excel:
#   =P.RegresionLineal(datos_X, datos_Y, nuevos_datos)
#   =P.RandomForestReg(datos_X, datos_Y, n_arboles, nuevos_datos)
#   =P.GradientBoostingReg(datos_X, datos_Y, n_estimadores, nuevos_datos)
#   =P.PCA(datos, n_componentes)
#   =P.KMeans(datos, K)
#   =P.Normalizar(datos, metodo)
#   =P.Correlacion(datos)
#   =P.Descriptiva(datos)

import numpy as np
import json


def _to_array(data):
    """Convierte entrada Excel a numpy array."""
    if isinstance(data, (int, float)):
        return np.array([[data]])
    arr = np.array(data, dtype=float)
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    return arr


def RegresionLineal(datos_X, datos_Y, nuevos_datos=None):
    """Regresión Lineal Múltiple. Retorna coeficientes, R², predicciones."""
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import cross_val_score

    X = _to_array(datos_X)
    y = np.array(datos_Y, dtype=float).flatten()

    modelo = LinearRegression()
    modelo.fit(X, y)

    y_pred = modelo.predict(X)
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0
    n = len(y)
    p = X.shape[1]
    r2_adj = 1 - (1 - r2) * (n - 1) / (n - p - 1) if n > p + 1 else r2
    rmse = np.sqrt(ss_res / n)

    if nuevos_datos is not None:
        X_new = _to_array(nuevos_datos)
        preds = modelo.predict(X_new)
        resultado = [["=== Regresión Lineal — Predicciones ==="],
                     ["R²: {:.6f}".format(r2)]]
        for i, p in enumerate(preds):
            resultado.append(["Obs {}: {:.4f}".format(i+1, p)])
        return resultado

    resultado = [["=== REGRESIÓN LINEAL MÚLTIPLE ==="],
                 ["R²: {:.6f}".format(r2)],
                 ["R² ajustado: {:.6f}".format(r2_adj)],
                 ["RMSE: {:.6f}".format(rmse)],
                 ["N: {}".format(n)],
                 ["Variables: {}".format(p)],
                 [""],
                 ["--- Coeficientes ---"],
                 ["Intercepto: {:.6f}".format(modelo.intercept_)]]
    for i, c in enumerate(modelo.coef_):
        resultado.append(["  β{}: {:.6f}".format(i+1, c)])
    return resultado


def RandomForestReg(datos_X, datos_Y, n_arboles=100, nuevos_datos=None):
    """Random Forest para Regresión."""
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.model_selection import cross_val_score

    X = _to_array(datos_X)
    y = np.array(datos_Y, dtype=float).flatten()
    n = int(n_arboles)

    modelo = RandomForestRegressor(n_estimators=n, random_state=42, n_jobs=-1)
    modelo.fit(X, y)

    cv_scores = cross_val_score(modelo, X, y, cv=min(5, len(y)), scoring='r2')
    r2_cv = cv_scores.mean()
    importancias = modelo.feature_importances_

    if nuevos_datos is not None:
        X_new = _to_array(nuevos_datos)
        preds = modelo.predict(X_new)
        resultado = [["=== Random Forest Regresión (n={}) ===".format(n)],
                     ["R² CV(5): {:.4f}".format(r2_cv)]]
        for i, p in enumerate(preds):
            resultado.append(["Obs {}: {:.4f}".format(i+1, p)])
        return resultado

    resultado = [["=== RANDOM FOREST REGRESIÓN ==="],
                 ["Árboles: {}".format(n)],
                 ["R² CV(5): {:.4f}".format(r2_cv)],
                 ["N: {}".format(len(y))],
                 [""],
                 ["--- Importancia de Variables ---"]]
    for i, imp in enumerate(importancias):
        resultado.append(["  Var{}: {:.4f} ({:.1f}%)".format(i+1, imp, imp*100)])
    return resultado


def GradientBoostingReg(datos_X, datos_Y, n_estimadores=100, nuevos_datos=None):
    """Gradient Boosting para Regresión."""
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.model_selection import cross_val_score

    X = _to_array(datos_X)
    y = np.array(datos_Y, dtype=float).flatten()
    n = int(n_estimadores)

    modelo = GradientBoostingRegressor(n_estimators=n, random_state=42, max_depth=3)
    modelo.fit(X, y)

    cv_scores = cross_val_score(modelo, X, y, cv=min(5, len(y)), scoring='r2')
    r2_cv = cv_scores.mean()
    importancias = modelo.feature_importances_

    if nuevos_datos is not None:
        X_new = _to_array(nuevos_datos)
        preds = modelo.predict(X_new)
        resultado = [["=== Gradient Boosting Regresión ==="],
                     ["R² CV(5): {:.4f}".format(r2_cv)]]
        for i, p in enumerate(preds):
            resultado.append(["Obs {}: {:.4f}".format(i+1, p)])
        return resultado

    resultado = [["=== GRADIENT BOOSTING REGRESIÓN ==="],
                 ["Estimadores: {}".format(n)],
                 ["R² CV(5): {:.4f}".format(r2_cv)],
                 ["N: {}".format(len(y))],
                 [""],
                 ["--- Importancia de Variables ---"]]
    for i, imp in enumerate(importancias):
        resultado.append(["  Var{}: {:.4f} ({:.1f}%)".format(i+1, imp, imp*100)])
    return resultado


def ACP(datos, n_componentes=2, TipoOutput=1):
    """Analisis de Componentes Principales.
    TipoOutput: 0=info, 1=varianza, 2=loadings, 3=coordenadas, 4=eigenvalues, 5=html
    """
    from sklearn.decomposition import PCA as PCA_sk
    from sklearn.preprocessing import StandardScaler

    X = _to_array(datos)
    n_comp = int(n_componentes)
    n_comp = min(n_comp, X.shape[1], X.shape[0])
    TipoOutput = int(TipoOutput)

    if TipoOutput == 0:
        return [
            "=== PCA (n={}) -- Outputs Disponibles ===".format(n_comp),
            "[0] Esta lista",
            "[1] Varianza explicada por componente",
            "[2] Loadings (pesos de cada variable)",
            "[3] Coordenadas (scores por observacion)",
            "[4] Eigenvalues",
            "[5] Reporte visual en Viewer"
        ]

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    pca = PCA_sk(n_components=n_comp)
    coords = pca.fit_transform(X_scaled)
    var_exp = pca.explained_variance_ratio_

    if TipoOutput == 1:
        resultado = ["=== PCA (n={}) -- Varianza Explicada ===".format(n_comp)]
        acum = 0
        for i, v in enumerate(var_exp):
            acum += v
            resultado.append("  PC{}: {:.2f}% (acum: {:.2f}%)".format(i+1, v*100, acum*100))
        resultado.append("")
        resultado.append("Total: {:.2f}%".format(acum*100))
        return resultado

    if TipoOutput == 2:
        resultado = ["=== PCA -- Loadings ==="]
        for i in range(n_comp):
            vals = ", ".join("{:.4f}".format(v) for v in pca.components_[i])
            resultado.append("  PC{}: {}".format(i+1, vals))
        return resultado

    if TipoOutput == 3:
        return coords.tolist()

    if TipoOutput == 4:
        resultado = ["=== PCA -- Eigenvalues ==="]
        for i, ev in enumerate(pca.explained_variance_):
            resultado.append("  L{}: {:.4f}".format(i+1, ev))
        return resultado

    if TipoOutput == 5:
        metrics = {
            "Componentes": n_comp,
            "VarTotal": round(sum(var_exp) * 100, 2),
            "N": X.shape[0],
            "Variables": X.shape[1]
        }
        importances = [[f"PC{i+1}", round(float(v), 4)] for i, v in enumerate(var_exp)]
        params = {"Algoritmo": "ACP / PCA", "Componentes": str(n_comp), "Plataforma": "Python / scikit-learn"}
        metrics_json = json.dumps(metrics)
        imp_json = json.dumps(importances)
        params_json = json.dumps(params)
        html = f'''<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>NEVEN ML — ACP (PCA)</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Segoe UI',sans-serif;background:#2d2d2d;color:#e0e0e0;padding:20px}}
h1{{color:#a8e600;font-size:20px;margin-bottom:4px}}
.sub{{color:#b0b0b0;font-size:11px;margin-bottom:16px}}
.stats{{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}}
.st{{background:#4a4a4a;border-radius:6px;padding:12px 18px;text-align:center;min-width:100px}}
.st .v{{font-size:20px;font-weight:700;color:#a8e600}}
.st .l{{font-size:9px;color:#b0b0b0;margin-top:2px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}}
.card{{background:#383838;border-radius:8px;padding:16px}}
.card h2{{color:#8bc34a;font-size:12px;text-transform:uppercase;letter-spacing:1px;margin-bottom:10px}}
.chart{{height:300px}}
.params{{font-size:11px;color:#b0b0b0;margin-top:12px;padding:10px;background:#4a4a4a;border-radius:6px;line-height:1.8}}
.params b{{color:#8bc34a}}
</style></head><body>
<h1>NEVEN ML Studio — ACP (PCA)</h1>
<p class="sub">Resultado del entrenamiento | Python + scikit-learn</p>
<div class="stats" id="stats"></div>
<div class="grid">
  <div class="card"><h2>Varianza por Componente</h2><div class="chart" id="ch1"></div></div>
  <div class="card"><h2>Scree Plot</h2><div class="chart" id="ch2"></div></div>
</div>
<div class="params" id="info"></div>
<script>
var metrics={metrics_json}, imp={imp_json}, params={params_json};
var s='';for(var k in metrics){{var v=metrics[k];if(typeof v==='number')v=v.toFixed?v.toFixed(4):v;s+='<div class="st"><div class="v">'+v+'</div><div class="l">'+k+'</div></div>';}}
document.getElementById('stats').innerHTML=s;
if(imp.length){{var n=imp.map(x=>x[0]),v=imp.map(x=>x[1]);Plotly.newPlot('ch1',[{{x:n,y:v,type:'bar',marker:{{color:'#a8e600'}}}}],{{paper_bgcolor:'#383838',plot_bgcolor:'#383838',font:{{color:'#b0b0b0',size:10}},xaxis:{{gridcolor:'#4a4a4a'}},yaxis:{{gridcolor:'#4a4a4a',title:'Varianza'}},margin:{{t:5,r:10,b:30,l:50}}}},{{responsive:true}});var acum=[];var s2=0;v.forEach(x=>{{s2+=x;acum.push(s2)}});Plotly.newPlot('ch2',[{{x:n,y:acum,type:'scatter',mode:'lines+markers',marker:{{color:'#a8e600'}},line:{{color:'#a8e600'}}}}],{{paper_bgcolor:'#383838',plot_bgcolor:'#383838',font:{{color:'#b0b0b0',size:10}},xaxis:{{gridcolor:'#4a4a4a'}},yaxis:{{gridcolor:'#4a4a4a',title:'Acumulada'}},margin:{{t:5,r:10,b:30,l:50}}}},{{responsive:true}})}}
var p='<b>Modelo:</b> ACP (PCA)<br>';for(var k in params)p+='<b>'+k+':</b> '+params[k]+'<br>';
document.getElementById('info').innerHTML=p;
</script></body></html>'''
        path = "C:/NEVEN/workspace/ml-report.html"
        with open(path, 'w', encoding='utf-8') as f:
            f.write(html)
        return path

    return ["TipoOutput no valido"]


def KMeans(datos, K=3):
    """K-Means Clustering. Retorna: asignaciones, centros, WCSS."""
    from sklearn.cluster import KMeans as KM
    from sklearn.preprocessing import StandardScaler

    X = _to_array(datos)
    k = int(K)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    modelo = KM(n_clusters=k, random_state=42, n_init=10)
    modelo.fit(X_scaled)

    labels = modelo.labels_
    centros = scaler.inverse_transform(modelo.cluster_centers_)
    wcss = modelo.inertia_

    resultado = [["=== K-MEANS CLUSTERING (K={}) ===".format(k)],
                 ["WCSS: {:.4f}".format(wcss)],
                 ["N: {}".format(len(labels))],
                 [""],
                 ["--- Centros (espacio original) ---"]]
    for i in range(k):
        vals = ", ".join("{:.3f}".format(c) for c in centros[i])
        n_cluster = sum(labels == i)
        resultado.append(["  Cluster {}: [{}] (n={})".format(i+1, vals, n_cluster)])

    resultado.append([""])
    resultado.append(["--- Asignaciones (primeras 50) ---"])
    for i in range(min(50, len(labels))):
        resultado.append(["  Obs {}: Cluster {}".format(i+1, labels[i]+1)])

    return resultado


def Normalizar(datos, metodo="zscore"):
    """Normaliza datos. metodo: 'zscore', 'minmax', 'robust'."""
    from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler

    X = _to_array(datos)
    m = str(metodo).lower().strip()

    if m == "minmax":
        scaler = MinMaxScaler()
    elif m == "robust":
        scaler = RobustScaler()
    else:
        scaler = StandardScaler()

    result = scaler.fit_transform(X)
    return result.tolist()


def Correlacion(datos):
    """Matriz de correlación de Pearson."""
    X = _to_array(datos)
    if X.shape[1] < 2:
        return "Error: Se necesitan al menos 2 variables"

    corr = np.corrcoef(X, rowvar=False)
    n = corr.shape[0]

    resultado = [["=== MATRIZ DE CORRELACIÓN ==="],
                 ["\t" + "\t".join("V{}".format(j+1) for j in range(n))]]
    for i in range(n):
        row = "V{}\t".format(i+1) + "\t".join("{:.4f}".format(corr[i,j]) for j in range(n))
        resultado.append([row])
    return resultado


def Descriptiva(datos):
    """Estadística descriptiva completa por variable."""
    X = _to_array(datos)
    n_obs, n_vars = X.shape

    resultado = [["=== ESTADÍSTICA DESCRIPTIVA ==="],
                 ["Observaciones: {}".format(n_obs)],
                 ["Variables: {}".format(n_vars)],
                 [""],
                 ["Var\tMedia\tStd\tMin\tQ1\tMediana\tQ3\tMax"]]

    for j in range(n_vars):
        col = X[:, j]
        q1, med, q3 = np.percentile(col, [25, 50, 75])
        resultado.append(["V{}\t{:.4f}\t{:.4f}\t{:.4f}\t{:.4f}\t{:.4f}\t{:.4f}\t{:.4f}".format(
            j+1, np.mean(col), np.std(col), np.min(col), q1, med, q3, np.max(col))])
    return resultado


# ─── Registro ─────────────────────────────────────────────────────────────────

register_function("RegresionLineal",
    "Regresión Lineal Múltiple con R², coeficientes y predicción.",
    "Machine Learning",
    [{"name": "datos_X", "description": "Variables independientes (rango)"},
     {"name": "datos_Y", "description": "Variable dependiente (rango)"},
     {"name": "nuevos_datos", "description": "Datos a predecir (opcional)"}])

register_function("RandomForestReg",
    "Random Forest para Regresión.",
    "Machine Learning",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Variable dependiente (rango)"},
     {"name": "n_arboles", "description": "Número de árboles (def: 100)"},
     {"name": "nuevos_datos", "description": "Datos a predecir (opcional)"}])

register_function("GradientBoostingReg",
    "Gradient Boosting para Regresión.",
    "Machine Learning",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Variable dependiente (rango)"},
     {"name": "n_estimadores", "description": "Estimadores (def: 100)"},
     {"name": "nuevos_datos", "description": "Datos a predecir (opcional)"}])

register_function("ACP",
    "ACP. TipoOutput: 0=info, 1=varianza, 2=loadings, 3=coordenadas, 4=eigenvalues, 5=viewer",
    "Machine Learning",
    [{"name": "datos", "description": "Datos numericos (rango)"},
     {"name": "n_componentes", "description": "Componentes a extraer (def: 2)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=varianza)"}])

register_function("KMeans",
    "K-Means Clustering. Agrupa datos en K clusters.",
    "Machine Learning",
    [{"name": "datos", "description": "Datos numéricos (rango)"},
     {"name": "K", "description": "Número de clusters (def: 3)"}])

register_function("Normalizar",
    "Normaliza datos: zscore, minmax, robust.",
    "Machine Learning",
    [{"name": "datos", "description": "Datos a normalizar (rango)"},
     {"name": "metodo", "description": "Método: zscore, minmax, robust (def: zscore)"}])

register_function("Correlacion",
    "Matriz de correlación de Pearson.",
    "Machine Learning",
    [{"name": "datos", "description": "Datos numéricos (rango multivariable)"}])

register_function("Descriptiva",
    "Estadística descriptiva completa por variable.",
    "Machine Learning",
    [{"name": "datos", "description": "Datos numéricos (rango)"}])
