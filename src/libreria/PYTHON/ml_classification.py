# ═══════════════════════════════════════════════════════════════════════════════
# NEVEN: Machine Learning — Clasificación (Python/scikit-learn)
# ═══════════════════════════════════════════════════════════════════════════════
# Patrón estándar NEVEN: TipoOutput
#   0 → Lista de outputs disponibles
#   1 → Métricas del modelo
#   2 → Importancia de variables
#   3 → Predicciones del modelo
#   4 → Matriz de confusión
#   5 → Reporte visual en Viewer
#
# Uso: =P.RandomForest(X, Y, 100, TipoOutput)
# Nombres: RegresionBinaria (LogisticRegression), ArbolDecision (DecisionTree), RedNeuronal (NeuralNetwork)

import numpy as np
import os
import json
try:
    from neven_visor import neven_visor
except ImportError:
    pass  # ControlPython carga neven_visor.py en el mismo espacio de nombres


def _to_array(data):
    """Convierte entrada Excel a numpy array."""
    if isinstance(data, (int, float)):
        return np.array([[data]])
    arr = np.array(data, dtype=float)
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    return arr


def _to_labels(data):
    """Convierte etiquetas a array 1D."""
    arr = np.array(data)
    return arr.flatten()


def _generate_viewer(model_name, metrics, importances, confusion, classes, y_pred, params):
    """Genera el HTML del reporte ML y lo devuelve (TipoOutput 5 lo publica en el visor)."""
    metrics_json = json.dumps(metrics)
    imp_json = json.dumps(importances) if importances else "[]"
    conf_json = json.dumps(confusion) if confusion else "[]"
    classes_json = json.dumps(classes) if classes else "[]"
    params_json = json.dumps(params)

    html = f'''<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>NEVEN ML — {model_name}</title>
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
<h1>NEVEN ML Studio — {model_name}</h1>
<p class="sub">Resultado del entrenamiento | Python + scikit-learn</p>
<div class="stats" id="stats"></div>
<div class="grid">
  <div class="card"><h2>Importancia de Variables</h2><div class="chart" id="ch1"></div></div>
  <div class="card"><h2>Matriz de Confusion</h2><div class="chart" id="ch2"></div></div>
</div>
<div class="params" id="info"></div>
<script>
var metrics={metrics_json}, imp={imp_json}, conf={conf_json}, cls={classes_json}, params={params_json};
var s='';for(var k in metrics){{var v=metrics[k];if(typeof v==='number')v=v.toFixed(4);s+='<div class="st"><div class="v">'+v+'</div><div class="l">'+k+'</div></div>';}}
document.getElementById('stats').innerHTML=s;
if(imp.length){{var n=imp.map(x=>x[0]).reverse(),v=imp.map(x=>x[1]).reverse();Plotly.newPlot('ch1',[{{y:n,x:v,type:'bar',orientation:'h',marker:{{color:'#a8e600'}}}}],{{paper_bgcolor:'#383838',plot_bgcolor:'#383838',font:{{color:'#b0b0b0',size:10}},xaxis:{{gridcolor:'#4a4a4a'}},yaxis:{{gridcolor:'#4a4a4a'}},margin:{{t:5,r:10,b:30,l:80}}}},{{responsive:true}})}}
else{{document.getElementById('ch1').innerHTML='<p style="color:#555;padding:20px">No disponible</p>'}}
if(conf.length&&cls.length){{Plotly.newPlot('ch2',[{{z:conf,x:cls,y:cls,type:'heatmap',colorscale:[[0,'#2d2d2d'],[1,'#a8e600']],showscale:false}}],{{paper_bgcolor:'#383838',plot_bgcolor:'#383838',font:{{color:'#b0b0b0',size:10}},xaxis:{{title:'Predicho'}},yaxis:{{title:'Real'}},margin:{{t:5,r:10,b:40,l:50}}}},{{responsive:true}})}}
else{{document.getElementById('ch2').innerHTML='<p style="color:#555;padding:20px">No disponible</p>'}}
var p='<b>Modelo:</b> {model_name}<br>';for(var k in params)p+='<b>'+k+':</b> '+params[k]+'<br>';
document.getElementById('info').innerHTML=p;
</script></body></html>'''
    return html


def _nombre_visor(model_name):
    """Nombre estable del informe en el visor: el modelo sin sus parametros (KNN (K=5) -> ML.KNN)."""
    import unicodedata
    base = unicodedata.normalize('NFKD', model_name.split(' (')[0]).encode('ascii', 'ignore').decode('ascii')
    return 'ML.' + base.strip()


def _train_and_report(modelo, X, y, model_name, params_dict, TipoOutput):
    """Entrena modelo y retorna según TipoOutput."""
    from sklearn.model_selection import cross_val_score
    from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

    modelo.fit(X, y)
    y_pred = modelo.predict(X)
    classes = sorted([str(c) for c in np.unique(y)])
    
    acc = accuracy_score(y, y_pred)
    cv = cross_val_score(modelo, X, y, cv=min(5, len(y))).mean()
    prec = precision_score(y, y_pred, average='weighted', zero_division=0)
    rec = recall_score(y, y_pred, average='weighted', zero_division=0)
    f1 = f1_score(y, y_pred, average='weighted', zero_division=0)

    # Importancias
    importances = None
    if hasattr(modelo, 'feature_importances_'):
        imp = modelo.feature_importances_
        importances = [[f"Var{i+1}", round(float(v), 4)] for i, v in enumerate(imp)]
        importances.sort(key=lambda x: x[1], reverse=True)
    elif hasattr(modelo, 'coef_'):
        coef = modelo.coef_[0] if modelo.coef_.ndim > 1 else modelo.coef_
        importances = [[f"Var{i+1}", round(abs(float(v)), 4)] for i, v in enumerate(coef)]
        importances.sort(key=lambda x: x[1], reverse=True)

    cm = confusion_matrix(y, y_pred, labels=sorted(np.unique(y))).tolist()

    TipoOutput = int(TipoOutput)

    if TipoOutput == 0:
        return [
            f"=== {model_name} — Outputs Disponibles ===",
            "[0] Esta lista",
            "[1] Métricas del modelo (Accuracy, Precision, Recall, F1)",
            "[2] Importancia de variables",
            "[3] Predicciones del modelo",
            "[4] Matriz de confusión",
            "[5] Reporte visual en Viewer"
        ]

    if TipoOutput == 1:
        return [
            f"=== {model_name} — Métricas ===",
            f"Accuracy: {round(acc*100, 2)}%",
            f"Accuracy CV(5): {round(cv*100, 2)}%",
            f"Precision: {round(prec, 4)}",
            f"Recall: {round(rec, 4)}",
            f"F1-Score: {round(f1, 4)}",
            f"N: {len(y)}",
            f"Variables: {X.shape[1]}",
            f"Clases: {', '.join(classes)}"
        ]

    if TipoOutput == 2:
        if importances is None:
            return ["No hay importancia de variables para este modelo"]
        resultado = [f"=== {model_name} — Importancia de Variables ==="]
        for name, val in importances[:20]:
            bar = "█" * int(val * 40 / max(importances[0][1], 0.001))
            resultado.append(f"  {name:8s} {val:.4f} {bar}")
        return resultado

    if TipoOutput == 3:
        # Retorna predicciones como vector (array spill en Excel)
        return list(y_pred)

    if TipoOutput == 4:
        resultado = [f"=== {model_name} — Matriz de Confusión ===",
                     "Real\\Pred | " + " | ".join(classes)]
        for i, row in enumerate(cm):
            resultado.append(f"{classes[i]:>8s} | " + " | ".join(f"{v:4d}" for v in row))
        resultado.append(f"")
        resultado.append(f"Accuracy: {round(acc*100, 2)}%")
        return resultado

    if TipoOutput == 5:
        metrics = {
            "Accuracy": round(acc, 4),
            "CV(5)": round(cv, 4),
            "Precision": round(prec, 4),
            "Recall": round(rec, 4),
            "F1": round(f1, 4),
            "N": len(y)
        }
        params_dict["Plataforma"] = "Python / scikit-learn"
        html = _generate_viewer(model_name, metrics, importances, cm, classes, y_pred, params_dict)
        return neven_visor(html, nombre=_nombre_visor(model_name), titulo="Informe " + _nombre_visor(model_name)[3:])

    return [f"TipoOutput {TipoOutput} no válido. Use 0-5."]


# ═══════════════════════════════════════════════════════════════════════════════
# FUNCIONES PÚBLICAS
# ═══════════════════════════════════════════════════════════════════════════════

def KNN(datos_X, datos_Y, K=5, TipoOutput=1):
    """K-Nearest Neighbors. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer"""
    from sklearn.neighbors import KNeighborsClassifier
    X = _to_array(datos_X)
    y = _to_labels(datos_Y)
    k = int(K)
    modelo = KNeighborsClassifier(n_neighbors=k)
    return _train_and_report(modelo, X, y, f"KNN (K={k})", {"K": k}, TipoOutput)


def _random_forest_clasificacion(datos_X, datos_Y, n_arboles=100, TipoOutput=1):
    """Random Forest. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer"""
    from sklearn.ensemble import RandomForestClassifier
    X = _to_array(datos_X)
    y = _to_labels(datos_Y)
    n = int(n_arboles)
    modelo = RandomForestClassifier(n_estimators=n, random_state=42, n_jobs=-1)
    return _train_and_report(modelo, X, y, f"Random Forest (n={n})", {"Árboles": n}, TipoOutput)


def _gradient_boosting_clasificacion(datos_X, datos_Y, n_estimadores=100, TipoOutput=1):
    """Gradient Boosting. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer"""
    from sklearn.ensemble import GradientBoostingClassifier
    X = _to_array(datos_X)
    y = _to_labels(datos_Y)
    n = int(n_estimadores)
    modelo = GradientBoostingClassifier(n_estimators=n, random_state=42, max_depth=3)
    return _train_and_report(modelo, X, y, f"Gradient Boosting (n={n})", {"Estimadores": n}, TipoOutput)


def _y_es_continua(datos_Y):
    """True si Y es numerica con algun valor no entero (variable continua): se ajusta un modelo de regresion.
    Texto o numeros enteros (etiquetas de clase) siguen el camino de clasificacion."""
    try:
        y = np.array(datos_Y, dtype=float).flatten()
    except (TypeError, ValueError):
        return False
    y = y[~np.isnan(y)]
    return y.size > 0 and bool(np.any(y != np.round(y)))
def _modelo_de_regresion(nombre):
    """Variante de regresion (RandomForestReg, GradientBoostingReg) definida en ml_regression.py (mismo espacio de nombres)."""
    f = globals().get(nombre)
    if f is None:
        raise RuntimeError("falta " + nombre + " (ml_regression.py no esta cargado)")
    return f
def RandomForest(datos_X, datos_Y, n_arboles=100, TipoOutput=1, nuevos_datos=None):
    """Random Forest. Y con valores no enteros: regresion (usa nuevos_datos); si no, clasificacion (usa TipoOutput 0-5)."""
    if _y_es_continua(datos_Y):
        return _modelo_de_regresion("RandomForestReg")(datos_X, datos_Y, n_arboles, nuevos_datos)
    return _random_forest_clasificacion(datos_X, datos_Y, n_arboles, TipoOutput)
def GradientBoosting(datos_X, datos_Y, n_estimadores=100, TipoOutput=1, nuevos_datos=None):
    """Gradient Boosting. Y con valores no enteros: regresion (usa nuevos_datos); si no, clasificacion (usa TipoOutput 0-5)."""
    if _y_es_continua(datos_Y):
        return _modelo_de_regresion("GradientBoostingReg")(datos_X, datos_Y, n_estimadores, nuevos_datos)
    return _gradient_boosting_clasificacion(datos_X, datos_Y, n_estimadores, TipoOutput)
def RegresionBinaria(datos_X, datos_Y, max_iter=1000, TipoOutput=1):
    """Regresión Logística. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer"""
    from sklearn.linear_model import LogisticRegression as LR
    X = _to_array(datos_X)
    y = _to_labels(datos_Y)
    modelo = LR(max_iter=int(max_iter), random_state=42)
    return _train_and_report(modelo, X, y, "Regresión Logística", {"max_iter": int(max_iter)}, TipoOutput)


def SVM(datos_X, datos_Y, kernel="rbf", TipoOutput=1):
    """Support Vector Machine. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer"""
    from sklearn.svm import SVC
    from sklearn.preprocessing import StandardScaler
    X = _to_array(datos_X)
    y = _to_labels(datos_Y)
    k = str(kernel).strip().lower() if not isinstance(kernel, (int, float)) else "rbf"
    # Si kernel es un número, el usuario probablemente pasó TipoOutput como 3er param
    if isinstance(kernel, (int, float)):
        TipoOutput = int(kernel)
        k = "rbf"
    scaler = StandardScaler()
    X = scaler.fit_transform(X)
    modelo = SVC(kernel=k, random_state=42, probability=True)
    return _train_and_report(modelo, X, y, f"SVM (kernel={k})", {"Kernel": k}, TipoOutput)


def ArbolDecision(datos_X, datos_Y, max_depth=5, TipoOutput=1):
    """Árbol de Decisión. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer"""
    from sklearn.tree import DecisionTreeClassifier
    X = _to_array(datos_X)
    y = _to_labels(datos_Y)
    d = int(max_depth)
    modelo = DecisionTreeClassifier(max_depth=d, random_state=42)
    return _train_and_report(modelo, X, y, f"Árbol de Decisión (depth={d})", {"Profundidad": d}, TipoOutput)


def RedNeuronal(datos_X, datos_Y, capas="100,50", TipoOutput=1):
    """Red Neuronal (MLP). TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer"""
    from sklearn.neural_network import MLPClassifier
    from sklearn.preprocessing import StandardScaler
    X = _to_array(datos_X)
    y = _to_labels(datos_Y)
    if isinstance(capas, str):
        hidden = tuple(int(x.strip()) for x in capas.split(","))
    elif isinstance(capas, (int, float)):
        # Podría ser TipoOutput pasado como 3er param
        TipoOutput = int(capas)
        hidden = (100, 50)
        capas = "100,50"
    else:
        hidden = (100, 50)
    scaler = StandardScaler()
    X = scaler.fit_transform(X)
    modelo = MLPClassifier(hidden_layer_sizes=hidden, max_iter=500, random_state=42)
    return _train_and_report(modelo, X, y, f"Red Neuronal {hidden}", {"Capas": str(capas)}, TipoOutput)


def Metricas(reales, predichos):
    """Métricas de clasificación: Accuracy, Precisión, Recall, F1."""
    from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
    y_true = _to_labels(reales)
    y_pred = _to_labels(predichos)
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, average='weighted', zero_division=0)
    rec = recall_score(y_true, y_pred, average='weighted', zero_division=0)
    f1 = f1_score(y_true, y_pred, average='weighted', zero_division=0)
    return [
        "=== MÉTRICAS DE CLASIFICACIÓN ===",
        f"Accuracy: {round(acc*100, 2)}%",
        f"Precision: {round(prec, 4)}",
        f"Recall: {round(rec, 4)}",
        f"F1-Score: {round(f1, 4)}",
        f"N: {len(y_true)}"
    ]


# ─── Registro ─────────────────────────────────────────────────────────────────

LogisticRegression = RegresionBinaria
DecisionTree = ArbolDecision
NeuralNetwork = RedNeuronal
register_function("KNN",
    "K-Nearest Neighbors. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer",
    "Aprendizaje autom\u00e1tico",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Etiquetas (rango)"},
     {"name": "K", "description": "Vecinos (def: 5)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=métricas)"}])

register_function("RandomForest",
    "Random Forest. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer Y continua: regresión (usa nuevos_datos).",
    "Aprendizaje autom\u00e1tico",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Etiquetas (rango)"},
     {"name": "n_arboles", "description": "Árboles (def: 100)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=métricas)"},
     {"name": "nuevos_datos", "description": "Datos a predecir, solo si Y es continua (opcional)"}])

register_function("GradientBoosting",
    "Gradient Boosting. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer Y continua: regresión (usa nuevos_datos).",
    "Aprendizaje autom\u00e1tico",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Etiquetas (rango)"},
     {"name": "n_estimadores", "description": "Estimadores (def: 100)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=métricas)"},
     {"name": "nuevos_datos", "description": "Datos a predecir, solo si Y es continua (opcional)"}])

register_function("RegresionBinaria",
    "Regresión Logística. TipoOutput: 0=info, 1=métricas, 2=coefs, 3=predicciones, 4=confusión, 5=viewer",
    "Regresi\u00f3n",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Etiquetas (rango)"},
     {"name": "max_iter", "description": "Iteraciones (def: 1000)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=métricas)"}])
register_function("LogisticRegression",
    "Regresión Logística. TipoOutput: 0=info, 1=métricas, 2=coefs, 3=predicciones, 4=confusión, 5=viewer",
    "Regresi\u00f3n",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Etiquetas (rango)"},
     {"name": "max_iter", "description": "Iteraciones (def: 1000)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=métricas)"}])

register_function("SVM",
    "Support Vector Machine. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer",
    "Aprendizaje autom\u00e1tico",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Etiquetas (rango)"},
     {"name": "kernel", "description": "rbf, linear, poly (def: rbf)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=métricas)"}])

register_function("ArbolDecision",
    "Árbol de Decisión. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer",
    "Aprendizaje autom\u00e1tico",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Etiquetas (rango)"},
     {"name": "max_depth", "description": "Profundidad (def: 5)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=métricas)"}])
register_function("DecisionTree",
    "Árbol de Decisión. TipoOutput: 0=info, 1=métricas, 2=importancia, 3=predicciones, 4=confusión, 5=viewer",
    "Aprendizaje autom\u00e1tico",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Etiquetas (rango)"},
     {"name": "max_depth", "description": "Profundidad (def: 5)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=métricas)"}])

register_function("RedNeuronal",
    "Red Neuronal (MLP). TipoOutput: 0=info, 1=métricas, 2=pesos, 3=predicciones, 4=confusión, 5=viewer",
    "Aprendizaje autom\u00e1tico",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Etiquetas (rango)"},
     {"name": "capas", "description": "Capas ocultas: '100,50' (def)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=métricas)"}])
register_function("NeuralNetwork",
    "Red Neuronal (MLP). TipoOutput: 0=info, 1=métricas, 2=pesos, 3=predicciones, 4=confusión, 5=viewer",
    "Aprendizaje autom\u00e1tico",
    [{"name": "datos_X", "description": "Features (rango)"},
     {"name": "datos_Y", "description": "Etiquetas (rango)"},
     {"name": "capas", "description": "Capas ocultas: '100,50' (def)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=métricas)"}])

register_function("Metricas",
    "Métricas de clasificación: Accuracy, Precisión, Recall, F1.",
    "Aprendizaje autom\u00e1tico",
    [{"name": "reales", "description": "Valores reales (rango)"},
     {"name": "predichos", "description": "Valores predichos (rango)"}])
