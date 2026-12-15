# ═══════════════════════════════════════════════════════════════════════════════
# NEVEN: Machine Learning — Regresión y Preprocesamiento (Python/scikit-learn)
# ═══════════════════════════════════════════════════════════════════════════════
# Funciones disponibles desde Excel:
#   =P.RegresionLineal(datos_X, datos_Y, nuevos_datos)
#   =P.RandomForestReg(datos_X, datos_Y, n_arboles, nuevos_datos)
#   =P.GradientBoostingReg(datos_X, datos_Y, n_estimadores, nuevos_datos)
#   =P.KMedias(datos, K)   (KMeans queda como alias)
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


def KMedias(datos, K=3):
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

KMeans = KMedias
register_function("RegresionLineal",
    "Regresión Lineal Múltiple con R², coeficientes y predicción.",
    "Regresi\u00f3n",
    [{"name": "datos_X", "description": "Variables independientes (rango)"},
     {"name": "datos_Y", "description": "Variable dependiente (rango)"},
     {"name": "nuevos_datos", "description": "Datos a predecir (opcional)"}])

register_function("RandomForestReg",
    "Random Forest para Regresión.",
    "Aprendizaje autom\u00e1tico",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Variable dependiente (rango)"},
     {"name": "n_arboles", "description": "Número de árboles (def: 100)"},
     {"name": "nuevos_datos", "description": "Datos a predecir (opcional)"}])

register_function("GradientBoostingReg",
    "Gradient Boosting para Regresión.",
    "Aprendizaje autom\u00e1tico",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Variable dependiente (rango)"},
     {"name": "n_estimadores", "description": "Estimadores (def: 100)"},
     {"name": "nuevos_datos", "description": "Datos a predecir (opcional)"}])

register_function("KMedias",
    "K-Means Clustering. Agrupa datos en K clusters.",
    "An\u00e1lisis de datos",
    [{"name": "datos", "description": "Datos numéricos (rango)"},
     {"name": "K", "description": "Número de clusters (def: 3)"}])
register_function("KMeans",
    "K-Means Clustering. Agrupa datos en K clusters.",
    "An\u00e1lisis de datos",
    [{"name": "datos", "description": "Datos numéricos (rango)"},
     {"name": "K", "description": "Número de clusters (def: 3)"}])

register_function("Normalizar",
    "Normaliza datos: zscore, minmax, robust.",
    "An\u00e1lisis de datos",
    [{"name": "datos", "description": "Datos a normalizar (rango)"},
     {"name": "metodo", "description": "Método: zscore, minmax, robust (def: zscore)"}])

register_function("Correlacion",
    "Matriz de correlación de Pearson.",
    "An\u00e1lisis de datos",
    [{"name": "datos", "description": "Datos numéricos (rango multivariable)"}])

register_function("Descriptiva",
    "Estadística descriptiva completa por variable.",
    "An\u00e1lisis de datos",
    [{"name": "datos", "description": "Datos numéricos (rango)"}])
