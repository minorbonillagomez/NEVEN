"""Paridad de forma de los graficos de ACP (TipoOutput 3 y 12) entre R, Julia y Python.
Cada motor publica en un NEVEN_HOME temporal; se compara la estructura de trazas, los titulos, las marcas de
color de la paleta (meta.neven) y las coordenadas (tolerancia 1e-8 sobre los valores publicados).
R y Julia se ejecutan como procesos; se omiten si no estan instalados (variables NEVEN_RSCRIPT, NEVEN_JULIA)."""
import base64
import glob
import json
import os
import shutil
import subprocess
import sys
import numpy as np
import pytest
_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_SRC, "libreria", "PYTHON"))
import ad_acp  # noqa: E402
import neven_contrato as nc  # noqa: E402
import neven_visor as nv  # noqa: E402
_DAT = os.path.join(_SRC, "tests", "data", "acp")
TOL = 1e-8
RSCRIPT = os.environ.get("NEVEN_RSCRIPT") or shutil.which("Rscript") or r"C:\Program Files\R\R-4.6.1\bin\Rscript.exe"
JULIA = os.environ.get("NEVEN_JULIA") or shutil.which("julia") or \
    r"C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32\bin\julia.exe"
TITULOS = {3: "Grafico de correlaciones", 12: "Biplot ACP"}
def _rango(d):
    import csv
    with open(os.path.join(_DAT, d + ".csv"), encoding="utf-8", newline="") as fh:
        m = list(csv.reader(fh))
    return [m[0]] + [[float(c) for c in r] for r in m[1:]]
def _leer_publicados(home, prefijo):
    """{(tipo_output, huella): (envoltura, figura)} de los .json de <home>/bridge/visor."""
    out = {}
    for ruta in glob.glob(os.path.join(home, "bridge", "visor", prefijo + ".*.json")):
        env = json.load(open(ruta, encoding="utf-8"))
        assert env["v"] == 1 and env["tipo"] == "plotly"
        m = env["valor"]
        assert m.startswith("<neven-plotly>") and m.endswith("</neven-plotly>")
        fig = json.loads(base64.b64decode(m[len("<neven-plotly>"):-len("</neven-plotly>")]).decode("ascii"))
        out[env["clave"]] = (env, fig)
    return out
def _por_salida(pub, motor):
    """Agrupa por TipoOutput y por conjunto de datos (iris o sint, por el nombre de la primera variable)."""
    r = {}
    for clave, (env, fig) in pub.items():
        to = int(clave.split(".")[2])
        d = "iris" if "Sepal" in _primer_nombre(fig, to) else "sint"
        r[(d, to)] = (env, fig)
    return r
def _primer_nombre(fig, to):
    return fig["data"][0]["x"][0] if to == 3 else fig["layout"]["annotations"][0]["text"]
@pytest.fixture(scope="module")
def graficos(tmp_path_factory):
    res = {}
    base = tmp_path_factory.mktemp("acp_visor")
    # Python (en proceso)
    old = os.environ.get("NEVEN_HOME")
    ph = str(base / "p")
    os.environ["NEVEN_HOME"] = ph
    try:
        for d in ("iris", "sint"):
            for t in (3.0, 12.0):
                txt = ad_acp.ACP(_rango(d), None, 0.0, 0.0, None, t)
                assert txt == "Grafico en el visor: " + TITULOS[int(t)]
    finally:
        if old is None:
            os.environ.pop("NEVEN_HOME")
        else:
            os.environ["NEVEN_HOME"] = old
    res["P"] = _por_salida(_leer_publicados(ph, "P.ACP"), "P")
    for motor, exe, script, pref in (("R", RSCRIPT, "acp_visor_gen.R", "R.ACP"), ("J", JULIA, "acp_visor_gen.jl", "J.ACP")):
        if not os.path.isfile(exe):
            res[motor] = None
            continue
        home = str(base / motor)
        env = dict(os.environ, NEVEN_HOME=home)
        r = subprocess.run([exe, os.path.join("tests", script)], cwd=_SRC, env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        res[motor] = _por_salida(_leer_publicados(home, pref), motor)
    return res
def _forma(o):
    """Estructura sin valores numericos: claves y tipos, listas por su primer elemento."""
    if isinstance(o, dict):
        return {k: _forma(v) for k, v in sorted(o.items())}
    if isinstance(o, list):
        return [_forma(o[0])] if o else []
    if isinstance(o, bool):
        return "bool"
    if isinstance(o, (int, float)):
        return "num"
    return type(o).__name__
CASOS = [(d, t) for d in ("iris", "sint") for t in (3, 12)]
@pytest.mark.parametrize("d,t", CASOS)
def test_clave_titulo_y_json_valido(graficos, d, t):
    for motor in ("P", "R", "J"):
        if graficos[motor] is None:
            pytest.skip("motor " + motor + " no instalado")
        env, fig = graficos[motor][(d, t)]
        assert env["clave"].startswith(motor + ".ACP." + str(t) + ".")
        assert env["titulo"] == TITULOS[t] and env["motor"] == motor and env["proc"] == "ACP"
        assert fig["layout"]["title"]["text"] == TITULOS[t]
        json.dumps(fig)
@pytest.mark.parametrize("d,t", CASOS)
def test_misma_estructura_de_trazas_y_paleta(graficos, d, t):
    ref = graficos["P"][(d, t)][1]
    for motor in ("R", "J"):
        if graficos[motor] is None:
            continue
        fig = graficos[motor][(d, t)][1]
        assert [tr["type"] for tr in fig["data"]] == [tr["type"] for tr in ref["data"]]
        assert _forma(fig) == _forma(ref), motor
        assert [tr.get("meta") for tr in fig["data"]] == [tr.get("meta") for tr in ref["data"]]
        assert fig["layout"].get("meta") == ref["layout"].get("meta")
        assert fig["layout"]["title"] == ref["layout"]["title"]
        assert fig["layout"].get("xaxis", {}).get("title") == ref["layout"].get("xaxis", {}).get("title")
@pytest.mark.parametrize("d", ["iris", "sint"])
def test_coordenadas_del_biplot_y_celdas_del_mapa(graficos, d):
    ref3, ref12 = graficos["P"][(d, 3)][1], graficos["P"][(d, 12)][1]
    for motor in ("R", "J"):
        if graficos[motor] is None:
            continue
        f3, f12 = graficos[motor][(d, 3)][1], graficos[motor][(d, 12)][1]
        assert np.allclose(np.array(f3["data"][0]["z"], float), np.array(ref3["data"][0]["z"], float), atol=TOL, rtol=0)
        assert f3["data"][0]["x"] == ref3["data"][0]["x"] and f3["data"][0]["y"] == ref3["data"][0]["y"]
        for k in ("x", "y"):
            assert np.allclose(f12["data"][0][k], ref12["data"][0][k], atol=TOL, rtol=0)
        a, b = f12["layout"]["annotations"], ref12["layout"]["annotations"]
        assert [x["text"] for x in a] == [x["text"] for x in b]
        for k in ("x", "y"):
            assert np.allclose([x[k] for x in a], [x[k] for x in b], atol=TOL, rtol=0)
def test_mapa_de_calor_con_valores_y_biplot_de_iris(graficos):
    tr = graficos["P"][("iris", 3)][1]["data"][0]
    assert tr["type"] == "heatmap" and tr["zmin"] == -1 and tr["zmax"] == 1 and tr["texttemplate"] == "%{z:.2f}"
    assert len(tr["z"]) == 4 and tr["x"] == ["Sepal.Length", "Sepal.Width", "Petal.Length", "Petal.Width"]
    assert tr["meta"] == {"neven": {"color": "sequential"}}
    bp = graficos["P"][("iris", 12)][1]
    assert bp["data"][0]["type"] == "scatter" and len(bp["data"][0]["x"]) == 150
    assert bp["data"][0]["meta"] == {"neven": {"color": "categorical", "index": 0}}
    assert bp["layout"]["meta"] == {"neven": {"annotations": {"color": "categorical", "index": 1}}}
    assert bp["layout"]["xaxis"]["title"]["text"] == "PC1 (73%)"
    assert bp["layout"]["yaxis"]["title"]["text"] == "PC2 (22.9%)"
def test_biplot_con_una_variable_da_error_claro():
    X = [["a"], [1.0], [2.0], [3.0]]
    assert ad_acp.ACP(X, None, 0.0, 0.0, None, 12.0) == "#NEVEN! P.ACP: el biplot necesita al menos 2 variables"