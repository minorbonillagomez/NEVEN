# NEVEN: Analisis de Componentes Principales (ACP) en Python.
# Misma firma, mismas salidas y mismos numeros que R.ACP (princomp con cor=TRUE). Paridad D10.
# Solo usa numpy. Ayudantes en neven_contrato.py (el host los carga en el mismo espacio de nombres).
# Funcion disponible desde Excel:
#   =P.ACP(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir)
import json
import numpy as np
try:
    from neven_contrato import (NevenError, _def, _ejecutar, _entero, _err,
                                _es_numero, _mascara_filtro, _matriz_con_encabezado)
except ImportError:
    pass  # ControlPython carga neven_contrato.py en el mismo espacio de nombres
_ACP_AYUDA = [
    "[01] Matriz de Correlaciones",
    "[02] Matriz de Covarianza",
    "[03] Gráfico de Correlaciones",
    "[04] Componentes Principales",
    "[05] Coordenadas de Individuos",
    "[06] COS^2 de Individuos",
    "[07] Contribución de individuos",
    "[08] Aporte a la Varianza del CP(i)",
    "[09] COS^2 de variables",
    "[10] Contribución de variables",
    "[11] Predicción fuera de muestra",
    "[12] Gráfico Biplot",
    "[13] Tabla_Completa_Outputs",
    "[14] Informe visual en el Viewer",
]
_ACP_RUTA_INFORME = "C:/NEVEN/workspace/ml-report.html"
class _Ajuste:
    """Ajuste unico: todas las salidas leen de aqui. Coordenadas con divisor n (como princomp),
    covarianza con n-1, signo de cada vector propio con el primer elemento no negativo (fix_sign)."""
    def __init__(self, X, nombres):
        self.n, self.p = X.shape
        self.nombres = nombres
        self.X = X
        self.m = X.mean(axis=0)
        self.sn = X.std(axis=0, ddof=0)
        for j in range(self.p):
            if not self.sn[j] > 0:
                raise NevenError("la variable '{}' es constante".format(nombres[j]))
        self.R = np.atleast_2d(np.corrcoef(X, rowvar=False))
        try:
            w, V = np.linalg.eigh(self.R)
        except np.linalg.LinAlgError as e:
            import sys
            print("NEVEN P.ACP: {}".format(e), file=sys.stderr)
            raise NevenError("fallo numerico en la descomposicion propia")
        o = np.argsort(w)[::-1]
        self.lam = np.clip(w[o], 0.0, None)
        V = V[:, o]
        V = V * np.where(V[0, :] < 0, -1.0, 1.0)
        self.V = V
        self.Z = (X - self.m) / self.sn
        self.S = self.Z @ V
        self.comps = ["Comp.{}".format(k + 1) for k in range(self.p)]
def _acp_ajustar(X, nombres):
    return _Ajuste(X, nombres)
def _acp_tabla(M, columnas, filas=None):
    """Disposicion con rotulos: fila de encabezado y, si hay nombres de fila, columna de nombres con esquina ''."""
    M = np.asarray(M, dtype=float).tolist()
    if filas is None:
        return [list(columnas)] + M
    return [[""] + list(columnas)] + [[f] + r for f, r in zip(filas, M)]
def _acp_tabla_completa(a):
    """Salida 13: tabla larga Seccion, Parametro, Metrica, Valor."""
    t = [["Seccion", "Parametro", "Metrica", "Valor"],
         ["Resumen", "Observaciones", "n", float(a.n)],
         ["Resumen", "Variables", "p", float(a.p)]]
    prop = a.lam / a.lam.sum()
    acum = np.cumsum(prop)
    for k in range(a.p):
        t.append(["ValoresPropios", a.comps[k], "ValorPropio", float(a.lam[k])])
        t.append(["ValoresPropios", a.comps[k], "Varianza", float(prop[k])])
        t.append(["ValoresPropios", a.comps[k], "Acumulado", float(acum[k])])
    for k in range(a.p):
        for j in range(a.p):
            t.append(["Cargas", a.nombres[j], a.comps[k], float(a.V[j, k])])
    for j in range(a.p):
        t.append(["Centro", a.nombres[j], "Media", float(a.m[j])])
    for j in range(a.p):
        t.append(["Escala", a.nombres[j], "DesvEstandar_n", float(a.sn[j])])
    return t
def _acp_datos_correlaciones(a):
    """Datos del grafico 3 (el cableado al visor queda pendiente)."""
    return a.R
def _acp_datos_biplot(a):
    """Datos del grafico 12 (el cableado al visor queda pendiente)."""
    k = min(2, a.p)
    coord = a.S[:, :k]
    cargas = a.V[:, :k]
    factor = np.abs(coord).max() / np.abs(cargas).max() * 0.8
    return {"coordenadas": coord, "cargas": cargas * factor,
            "varianza_pct": np.round(a.lam[:k] / a.lam.sum() * 100, 1)}
def _acp_html_report(metrics, importances, params):
    """Informe HTML del Viewer. Devuelve la ruta del archivo escrito."""
    plataforma = params.get("Plataforma", "Python")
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
<p class="sub">Resultado del entrenamiento | {plataforma}</p>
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
    try:
        with open(_ACP_RUTA_INFORME, 'w', encoding='utf-8') as f:
            f.write(html)
    except OSError as e:
        import sys
        print("NEVEN P.ACP: {}".format(e), file=sys.stderr)
        raise NevenError("no se pudo escribir el informe en {}".format(_ACP_RUTA_INFORME))
    return _ACP_RUTA_INFORME
def _acp_informe(a):
    var_exp = a.lam / a.lam.sum()
    metrics = {"Componentes": a.p, "VarPC1": round(float(var_exp[0]) * 100, 2), "N": a.n, "Variables": a.p}
    importances = [["PC{}".format(k + 1), round(float(v), 4)] for k, v in enumerate(var_exp)]
    params = {"Algoritmo": "ACP / PCA", "Componentes": str(a.p), "Plataforma": "Python / numpy"}
    return _acp_html_report(metrics, importances, params)
def _acp_principal(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir):
    to = _entero(TipoOutput, 0, "TipoOutput")
    if to == 0:
        return [[s] for s in _ACP_AYUDA]
    if to < 0 or to > 14:
        raise NevenError("TipoOutput {} no existe; use 0 para ver las salidas".format(to))
    esc = _entero(Escala, 0, "Escala", minimo=0, maximo=1)
    _entero(Categorica, 0, "Categorica", minimo=0, maximo=2)
    if to in (3, 12):
        raise NevenError("la salida {} {} requiere el visor de NEVEN, aun no disponible".format(
            to, "(grafico de correlaciones)" if to == 3 else "(biplot)"))
    nombres, X0 = _matriz_con_encabezado(
        SetDatosX, "SetDatosX",
        msg_texto="Categorica aun no esta disponible en P.ACP; use solo columnas numericas")
    X0 = X0[_mascara_filtro(Filtro, X0.shape[0]), :]
    n, p = X0.shape
    if n < 2 or n < p:
        raise NevenError("quedan {} filas y {} variables: se necesitan al menos tantas filas como variables".format(n, p))
    X = X0
    if esc == 1:
        for j in range(p):
            if not X0[:, j].std(ddof=1) > 0:
                raise NevenError("la variable '{}' es constante".format(nombres[j]))
        X = (X0 - X0.mean(axis=0)) / X0.std(axis=0, ddof=1)
    a = _acp_ajustar(X, nombres)
    if to == 1:
        return _acp_tabla(a.R, nombres, filas=nombres)
    if to == 2:
        return _acp_tabla(np.atleast_2d(np.cov(X, rowvar=False)), nombres, filas=nombres)
    if to == 4:
        return _acp_tabla(np.vstack([a.V, a.lam]), a.comps, filas=nombres + ["SIGMA_2"])
    if to == 5:
        return _acp_tabla(a.S, a.comps)
    if to == 6:
        d2 = (a.Z ** 2).sum(axis=1)
        return _acp_tabla(a.S ** 2 / d2[:, None], a.comps)
    if to == 7:
        return _acp_tabla(100.0 * a.S ** 2 / (a.n * a.lam[None, :]), a.comps)
    if to == 8:
        prop = a.lam / a.lam.sum()
        return _acp_tabla(np.column_stack([a.lam, prop, np.cumsum(prop)]),
                          ["Valores Propios", "Aporte a la Varianza", "Aporte Acumulado"], filas=a.comps)
    if to == 9:
        return _acp_tabla((a.V * np.sqrt(a.lam)[None, :]) ** 2, a.comps, filas=nombres)
    if to == 10:
        cs = (a.V * np.sqrt(a.lam)[None, :]) ** 2
        return _acp_tabla(cs * 100.0 / cs.sum(axis=0)[None, :], a.comps, filas=nombres)
    if to == 11:
        sin_datos = SetDatosPredecir is None or (hasattr(SetDatosPredecir, "__len__") and len(SetDatosPredecir) < 2)
        if sin_datos:
            return _acp_tabla(a.S, a.comps)
        _, N = _matriz_con_encabezado(SetDatosPredecir, "SetDatosPredecir")
        if N.shape[1] != p:
            raise NevenError("SetDatosPredecir debe tener las mismas columnas que SetDatosX")
        a0 = _acp_ajustar(X0, nombres) if esc == 1 else a
        P = ((N - a0.m) / a0.sn) @ a0.V
        return _acp_tabla(P, ["R4XCL_PrediccionFueraDeMuestra." + c for c in a0.comps])
    if to == 13:
        return _acp_tabla_completa(a)
    return _acp_informe(a)
def _acp_legado(datos, n_componentes, TipoOutput):
    """Forma antigua (transitoria): ACP(datos, n_componentes, TipoOutput) sin encabezado, salidas 0 a 5.
    Se retira cuando ML.xlsx use la firma nueva."""
    from sklearn.decomposition import PCA as PCA_sk
    from sklearn.preprocessing import StandardScaler
    X = np.array(datos, dtype=float)
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    n_comp = int(n_componentes)
    n_comp = min(n_comp, X.shape[1], X.shape[0])
    TipoOutput = int(_def(TipoOutput, 1))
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
        return _acp_html_report(metrics, importances, params)
    return ["TipoOutput no valido"]
def ACP(SetDatosX=None, SetDatosY=None, Escala=0, Categorica=0, Filtro=None, TipoOutput=0, SetDatosPredecir=None):
    """Analisis de Componentes Principales. TipoOutput 0 lista las salidas (0 a 14). SetDatosY no se usa."""
    if _es_numero(SetDatosY):
        return _ejecutar("P", "ACP", lambda: _acp_legado(SetDatosX, SetDatosY, Escala))
    return _ejecutar("P", "ACP", lambda: _acp_principal(
        SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir))
register_function("ACP",
    "Analisis de Componentes Principales. TipoOutput 0 lista las salidas (0 a 14). Encabezado en la fila 1.",
    "Análisis de datos",
    [{"name": "SetDatosX", "description": "Variables numericas, encabezado en la fila 1"},
     {"name": "SetDatosY", "description": "No se usa en ACP (reservado)"},
     {"name": "Escala", "description": "Escalar datos? 1:SI, 0:NO (0:Default)"},
     {"name": "Categorica", "description": "Reservado: el texto en los datos produce un error en P.ACP (0:Default)"},
     {"name": "Filtro", "description": "Una columna con encabezado. 0:Incluir registro, distinto de 0:Excluir registro"},
     {"name": "TipoOutput", "description": "0:Ayuda, 1:Correlacion, 2:Covarianza, 3:Graf. correlaciones, 4:Cargas, 5:Coord. individuos, 6:COS2 indiv., 7:Contrib. indiv., 8:Varianza, 9:COS2 var., 10:Contrib. var., 11:Prediccion, 12:Biplot, 13:Tabla, 14:Informe visual"},
     {"name": "SetDatosPredecir", "description": "Observaciones nuevas con encabezado (solo TipoOutput 11)"}])
