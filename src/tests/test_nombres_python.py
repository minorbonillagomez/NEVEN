"""Nombres de las funciones de Python en Excel (<MOTOR>.<PROCEDIMIENTO>, FEAT-004): cada nombre nuevo es la funcion,
el viejo sigue disponible como alias (y registrado, salvo instalar/verificar/paquetes por el choque de mayusculas).
Carga los .py en un mismo espacio de nombres, como read_script_file de startup.py, con un registro que recuerda las llamadas.
Ejecutar: python -m pytest src/tests/test_nombres_python.py"""
import os
import subprocess
import types

import numpy as np
import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PY = os.path.join(_SRC, "libreria", "PYTHON")
ARCHIVOS = ["Ejemplo_P.py", "ad_acp.py", "dashboard_builder.py", "data_studio.py", "geo_visualization.py",
            "ml_classification.py", "ml_regression.py", "neven_algebra.py", "neven_contrato.py", "neven_linalg_functions.py",
            "neven_visor.py", "network_graph.py", "package_manager.py", "text_analysis.py", "timeline_viewer.py"]
CATEGORIAS = {"An\u00e1lisis de datos", "Regresi\u00f3n", "Series de tiempo", "\u00c1lgebra lineal", "C\u00e1lculo num\u00e9rico",
              "Ecuaciones diferenciales", "Optimizaci\u00f3n", "Aprendizaje autom\u00e1tico", "Manejo de datos",
              "Gr\u00e1ficos y mapas", "Probabilidad y simulaci\u00f3n", "Miner\u00eda de texto", "Sistema y utilidades", "Ejemplos"}
# (viejo, nuevo, el viejo sigue registrado en Excel)
PARES = [("KMeans", "KMedias", True), ("LogisticRegression", "RegresionBinaria", True),
         ("DecisionTree", "ArbolDecision", True), ("NeuralNetwork", "RedNeuronal", True),
         ("distancia", "Distancias", True), ("DataSQL", "SQL", True), ("Timeline", "LineaTiempo", True),
         ("Geodata", "Mapa", True), ("Geodatos", "Mapa", True), ("PM_Cholesky", "Cholesky", True),
         ("instalar", "Instalar", False), ("verificar", "Verificar", False), ("paquetes", "Paquetes", False)]
SIN_CAMBIO = ["ACP", "KNN", "RandomForest", "GradientBoosting", "SVM", "Metricas", "RegresionLineal", "Normalizar",
              "Correlacion", "Descriptiva", "DataStudio", "Dashboard", "Red", "Descomposicion", "PropiedadesMatriz",
              "ResolverSistema", "AnalizarTexto", "RandomForestReg", "GradientBoostingReg"]


@pytest.fixture(scope="module")
def host():
    """Espacio de nombres compartido (como el __main__ de ControlPython) y la lista de registros."""
    registro = []
    ns = {"__name__": "__main__"}
    ns["register_function"] = lambda name, description="", category="Python", arguments=None: registro.append(
        {"name": name, "description": description, "category": category, "arguments": arguments or []})
    real_run = subprocess.run
    subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 0, "pip 0.0", "")  # package_manager llama a pip al cargar
    try:
        for f in ARCHIVOS:
            ruta = os.path.join(_PY, f)
            with open(ruta, "r", encoding="utf-8") as fh:
                exec(compile(fh.read(), ruta, "exec"), ns)
    finally:
        subprocess.run = real_run
    return ns, registro


def _cat(registro):
    return {r["name"]: r["category"] for r in registro}


@pytest.mark.parametrize("viejo,nuevo,viejo_registrado", PARES, ids=[p[1] for p in PARES])
def test_viejo_es_alias_del_nuevo(host, viejo, nuevo, viejo_registrado):
    ns, registro = host
    cat = _cat(registro)
    assert callable(ns[nuevo])
    assert ns[viejo] is ns[nuevo]
    assert nuevo in cat
    if viejo_registrado:
        assert cat[viejo] == cat[nuevo]
    else:
        assert viejo not in cat


def test_cada_nombre_se_registra_una_sola_vez(host):
    _, registro = host
    nombres = [r["name"] for r in registro]
    assert len(nombres) == len(set(nombres))
    # Excel no distingue mayusculas: ningun par de registros difiere solo en ellas
    assert len({n.lower() for n in nombres}) == len(nombres)


@pytest.mark.parametrize("nombre", SIN_CAMBIO)
def test_nombres_sin_cambio_registrados(host, nombre):
    ns, registro = host
    assert callable(ns[nombre])
    assert nombre in _cat(registro)


def test_categorias_del_contrato(host):
    _, registro = host
    fuera = {r["name"]: r["category"] for r in registro if r["category"] not in CATEGORIAS}
    assert fuera == {}, fuera


def test_categorias_esperadas(host):
    _, registro = host
    cat = _cat(registro)
    assert cat["RegresionBinaria"] == cat["RegresionLineal"] == "Regresi\u00f3n"
    assert cat["KNN"] == cat["RandomForest"] == cat["ArbolDecision"] == cat["RedNeuronal"] == "Aprendizaje autom\u00e1tico"
    assert cat["KMedias"] == cat["Distancias"] == cat["ACP"] == "An\u00e1lisis de datos"
    assert cat["Cholesky"] == cat["Descomposicion"] == "\u00c1lgebra lineal"
    assert cat["Instalar"] == cat["Paquetes"] == cat["Verificar"] == "Sistema y utilidades"
    assert cat["AnalizarTexto"] == "Miner\u00eda de texto"


def test_instalar_minuscula_resuelve_al_mismo_proceso(host):
    ns, _ = host
    assert ns["instalar"].__name__ == "Instalar"
    assert ns["verificar"].__name__ == "Verificar"
    assert ns["paquetes"].__name__ == "Paquetes"


# ---------------------------------------------------------------- RandomForest / GradientBoosting unificadas
def test_y_continua(host):
    ns, _ = host
    f = ns["_y_es_continua"]
    assert f([[1.5], [2.0], [3.25]]) is True
    assert f([[0.0], [1.0], [1.0]]) is False        # etiquetas enteras (Excel entrega floats)
    assert f([["a"], ["b"]]) is False                # texto
    assert f([[1.0], [None], [2.5]]) is True         # la celda vacia se ignora


def test_random_forest_elige_regresion_o_clasificacion(host):
    ns, _ = host
    llamadas = []
    ns["RandomForestReg"] = lambda *a: llamadas.append(("reg",) + a) or "reg"
    ns["_random_forest_clasificacion"] = lambda *a: llamadas.append(("clf",) + a) or "clf"
    X = [[1.0], [2.0], [3.0]]
    assert ns["RandomForest"](X, [[1.5], [2.5], [3.5]], 10, 1, [[4.0]]) == "reg"
    assert llamadas[-1] == ("reg", X, [[1.5], [2.5], [3.5]], 10, [[4.0]])
    assert ns["RandomForest"](X, [[0.0], [1.0], [1.0]], 10, 3) == "clf"
    assert llamadas[-1] == ("clf", X, [[0.0], [1.0], [1.0]], 10, 3)


def test_gradient_boosting_elige_regresion_o_clasificacion(host):
    ns, _ = host
    llamadas = []
    ns["GradientBoostingReg"] = lambda *a: llamadas.append(("reg",) + a) or "reg"
    ns["_gradient_boosting_clasificacion"] = lambda *a: llamadas.append(("clf",) + a) or "clf"
    X = [[1.0], [2.0], [3.0]]
    assert ns["GradientBoosting"](X, [[1.5], [2.5], [3.5]], 20, 1, [[4.0]]) == "reg"
    assert llamadas[-1] == ("reg", X, [[1.5], [2.5], [3.5]], 20, [[4.0]])
    assert ns["GradientBoosting"](X, [["a"], ["b"], ["a"]], 20, 2) == "clf"
    assert llamadas[-1] == ("clf", X, [["a"], ["b"], ["a"]], 20, 2)


def test_random_forest_sin_modulo_de_regresion_da_error_claro(host):
    ns, _ = host
    sin = dict(ns)
    sin.pop("RandomForestReg", None)
    f = types.FunctionType(ns["_modelo_de_regresion"].__code__, sin, "_modelo_de_regresion")
    with pytest.raises(RuntimeError, match="RandomForestReg"):
        f("RandomForestReg")


def test_random_forest_real_regresion_y_clasificacion():
    """Con scikit-learn real: Y continua da lo mismo que RandomForestReg; Y de clases lo mismo que el clasificador."""
    pytest.importorskip("sklearn")
    ns = {"__name__": "__main__", "register_function": lambda *a, **k: None}
    for f in ("ml_classification.py", "ml_regression.py"):
        ruta = os.path.join(_PY, f)
        with open(ruta, "r", encoding="utf-8") as fh:
            exec(compile(fh.read(), ruta, "exec"), ns)
    rng = np.random.RandomState(0)
    X = rng.rand(30, 2).tolist()
    yc = [[float(i % 2) + 0.5 * x[0]] for i, x in enumerate(X)]
    assert ns["RandomForest"](X, yc, 20) == ns["RandomForestReg"](X, yc, 20, None)
    assert ns["GradientBoosting"](X, yc, 20) == ns["GradientBoostingReg"](X, yc, 20, None)
    yk = [[float(i % 2)] for i in range(30)]
    assert ns["RandomForest"](X, yk, 20, 1) == ns["_random_forest_clasificacion"](X, yk, 20, 1)
    assert ns["GradientBoosting"](X, yk, 20, 1) == ns["_gradient_boosting_clasificacion"](X, yk, 20, 1)


def test_kmedias_igual_que_kmeans_y_regresion_binaria_que_logistic():
    pytest.importorskip("sklearn")
    ns = {"__name__": "__main__", "register_function": lambda *a, **k: None}
    for f in ("ml_classification.py", "ml_regression.py"):
        ruta = os.path.join(_PY, f)
        with open(ruta, "r", encoding="utf-8") as fh:
            exec(compile(fh.read(), ruta, "exec"), ns)
    rng = np.random.RandomState(1)
    X = rng.rand(40, 2).tolist()
    assert ns["KMedias"](X, 3) == ns["KMeans"](X, 3)
    y = [[float(i % 2)] for i in range(40)]
    assert ns["RegresionBinaria"](X, y, 200, 1) == ns["LogisticRegression"](X, y, 200, 1)
    assert ns["ArbolDecision"](X, y, 3, 1) == ns["DecisionTree"](X, y, 3, 1)


def test_distancias_igual_que_distancia(host):
    ns, _ = host
    assert ns["Distancias"](3, 4) == 5.0 == ns["distancia"](3, 4)

def _startup_registro():
    """Carga solo el registro de startup.py (el resto ejecuta _startup() y toca el entorno)."""
    ruta = os.path.join(_SRC, "startup", "startup.py")
    with open(ruta, "r", encoding="utf-8") as fh:
        fuente = fh.read()
    ini = fuente.index("_registered_functions = []")
    fin = fuente.index("def read_script_file")
    ns = {}
    exec(compile(fuente[ini:fin], ruta, "exec"), ns)
    return ns
def test_register_alias_hereda_descripcion_categoria_y_argumentos():
    ns = _startup_registro()
    args = [{"name": "latitudes", "description": "Columna de latitudes"}, {"name": "TipoOutput", "description": "0:Ayuda"}]
    ns["register_function"]("Mapa", "Mapa interactivo", "Gr\u00e1ficos y mapas", args)
    assert ns["register_alias"]("Geodatos", "Mapa") is True
    nuevo, viejo = ns["list_functions"]()
    assert viejo["name"] == "Geodatos"
    assert (viejo["description"], viejo["category"], viejo["arguments"]) == (nuevo["description"], nuevo["category"], nuevo["arguments"])
    assert viejo["arguments"] is not nuevo["arguments"]
def test_register_alias_destino_desconocido_o_repetido_no_registra():
    ns = _startup_registro()
    ns["register_function"]("Mapa", "Mapa", "Gr\u00e1ficos y mapas", [])
    assert ns["register_alias"]("Viejo", "NoExiste") is False
    assert ns["register_alias"]("Geodata", "Mapa") is True
    assert ns["register_alias"]("Geodata", "Mapa") is False
    assert [e["name"] for e in ns["list_functions"]()] == ["Mapa", "Geodata"]