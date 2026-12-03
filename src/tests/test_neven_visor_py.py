"""Visor de graficos (D11): helper Python neven_visor (libreria/PYTHON/neven_visor.py)."""
import base64
import importlib.util
import json
import os
import pathlib
import time
import pytest

_SRC = pathlib.Path(__file__).resolve().parents[1]
_HELPER = _SRC / "libreria" / "PYTHON" / "neven_visor.py"


@pytest.fixture()
def nv(tmp_path, monkeypatch):
    monkeypatch.setenv("NEVEN_HOME", str(tmp_path))
    spec = importlib.util.spec_from_file_location("neven_visor_t", _HELPER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.vdir = tmp_path / "bridge" / "visor"
    return mod


def _fig(y=(1, 2, 3)):
    return {"data": [{"type": "scatter", "x": [1, 2, 3], "y": list(y)}], "layout": {"title": {"text": "t"}}}


def _leer(nv, clave):
    return json.loads((nv.vdir / (clave + ".json")).read_text(encoding="utf-8"))


def _decod(valor):
    b64 = valor[len("<neven-plotly>"):-len("</neven-plotly>")]
    return json.loads(base64.b64decode(b64).decode("ascii"))


def test_publica_plotly_con_el_esquema_v1(nv):
    txt = nv.neven_visor(_fig(), nombre="ACP.12", titulo="Biplot", huella=["a", "b"])
    assert txt == "Grafico en el visor: Biplot"
    fs = [p for p in nv.vdir.iterdir() if p.suffix == ".json"]
    assert len(fs) == 1
    env = json.loads(fs[0].read_text(encoding="utf-8"))
    assert env["v"] == 1 and env["tipo"] == "plotly" and env["motor"] == "P" and env["proc"] == "ACP"
    assert len(env["hash"]) == 32
    assert env["clave"].startswith("P.ACP.12.") and len(env["clave"].split(".")[-1]) == 8
    assert _decod(env["valor"])["data"][0]["type"] == "scatter"
    assert not fs[0].read_bytes().startswith(b"\xef\xbb\xbf")
    assert list(nv.vdir.glob("*.tmp")) == []


def test_mismo_contenido_no_reescribe_y_distinto_actualiza(nv):
    nv.neven_visor(_fig(), nombre="Estable", titulo="T")
    ruta = nv.vdir / "P.Estable.json"
    os.utime(ruta, (1577836800, 1577836800))
    nv.neven_visor(_fig(), nombre="Estable", titulo="T")
    assert ruta.stat().st_mtime == 1577836800
    h1 = _leer(nv, "P.Estable")["hash"]
    nv.neven_visor(_fig((3, 2, 1)), nombre="Estable", titulo="T")
    assert ruta.stat().st_mtime > 1577836800
    assert _leer(nv, "P.Estable")["hash"] != h1
    assert len(list(nv.vdir.glob("P.Estable*"))) == 1


def test_nombre_normalizado_y_vacio_da_error(nv):
    nv.neven_visor(_fig(), nombre="..\\..\\evil name", titulo="x")
    nombres = [p.name for p in nv.vdir.iterdir()]
    assert len(nombres) == 1 and ".." not in nombres[0] and " " not in nombres[0] and "\\" not in nombres[0]
    for malo in ("", "   ", "...", None):
        with pytest.raises(ValueError, match="nombre de grafico vacio"):
            nv.neven_visor(_fig(), nombre=malo)


def test_mas_de_5_mb_da_error_sin_escribir(nv):
    with pytest.raises(ValueError, match="supera el limite de 5 MB"):
        nv.neven_visor("<html>" + "x" * (5 * 1024 * 1024 + 10) + "</html>", nombre="Enorme")
    assert not nv.vdir.exists() or list(nv.vdir.glob("*Enorme*")) == []


def test_html_texto_ruta_png_svg_y_tipo_no_soportado(nv, tmp_path):
    png = tmp_path / "a.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 20)
    svg = tmp_path / "a.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")
    htm = tmp_path / "a.html"
    htm.write_text("<html><body>hola</body></html>", encoding="utf-8")
    nv.neven_visor("<h1>x</h1>", nombre="Texto")
    nv.neven_visor(str(png), nombre="Png")
    nv.neven_visor(str(svg), nombre="Svg")
    nv.neven_visor(str(htm), nombre="Htm")
    assert _leer(nv, "P.Texto")["tipo"] == "html"
    assert _leer(nv, "P.Png")["valor"].startswith("data:image/png;base64,")
    assert _leer(nv, "P.Svg")["valor"].startswith("data:image/svg+xml;base64,")
    assert "hola" in _leer(nv, "P.Htm")["valor"]
    with pytest.raises(ValueError, match="tipo de grafico no soportado"):
        nv.neven_visor(42, nombre="Malo")
    with pytest.raises(ValueError, match="tipo de grafico no soportado"):
        nv.neven_visor("ni html ni ruta", nombre="Malo")


def test_no_ascii_viaja_escapado(nv):
    fig = {"data": [{"type": "bar", "x": ["a\u00f1o", "caf\u00e9"], "y": [1, 2]}], "layout": {}}
    nv.neven_visor(fig, nombre="Acentos")
    valor = _leer(nv, "P.Acentos")["valor"]
    crudo = base64.b64decode(valor[len("<neven-plotly>"):-len("</neven-plotly>")])
    assert all(b < 128 for b in crudo)
    assert json.loads(crudo)["data"][0]["x"] == ["a\u00f1o", "caf\u00e9"]


def test_arrays_numpy_se_serializan_como_listas(nv):
    np = pytest.importorskip("numpy")
    fig = {"data": [{"type": "scatter", "x": np.arange(3), "y": np.array([0.5, 1.5, 2.5])}], "layout": {}}
    nv.neven_visor(fig, nombre="Np")
    assert _decod(_leer(nv, "P.Np")["valor"])["data"][0]["y"] == [0.5, 1.5, 2.5]


def test_figura_de_matplotlib_se_guarda_como_png(nv):
    plt = pytest.importorskip("matplotlib.pyplot")
    import matplotlib
    matplotlib.use("Agg")
    fig = plt.figure()
    plt.plot([1, 2, 3])
    nv.neven_visor(fig, nombre="Mpl")
    plt.close(fig)
    assert _leer(nv, "P.Mpl")["valor"].startswith("data:image/png;base64,")


def test_figura_de_plotly_usa_to_dict(nv):
    go = pytest.importorskip("plotly.graph_objects")
    nv.neven_visor(go.Figure(go.Scatter(x=[1, 2], y=[3, 4])), nombre="Go")
    assert _decod(_leer(nv, "P.Go")["valor"])["data"][0]["type"] == "scatter"


def test_se_conservan_como_maximo_12_claves(nv):
    for i in range(15):
        nv.neven_visor(_fig(), nombre="Lote%d" % i)
        time.sleep(0.01)
    assert len(list(nv.vdir.glob("*.json"))) <= 12
    assert (nv.vdir / "P.Lote14.json").exists()


def test_directorio_no_escribible_da_error_claro(nv, tmp_path, monkeypatch):
    malo = tmp_path / "malo"
    malo.mkdir()
    (malo / "bridge").write_text("no soy un directorio", encoding="utf-8")
    monkeypatch.setenv("NEVEN_HOME", str(malo))
    with pytest.raises(OSError, match="no se pudo escribir"):
        nv.neven_visor(_fig(), nombre="NoEscribe")


def test_el_helper_no_registra_funciones_de_excel():
    src = _HELPER.read_text(encoding="utf-8")
    assert "register_function" not in src
    assert src.isascii()

def test_meta_de_paleta_viaja_intacta_en_el_json(nv):
    fig = _fig()
    fig["data"][0]["meta"] = {"neven": {"color": "categorical", "index": 0}}
    fig["layout"]["meta"] = {"neven": {"annotations": {"color": "categorical", "index": 1}}}
    nv.neven_visor(fig, nombre="Paleta", titulo="T")
    out = _decod(_leer(nv, "P.Paleta")["valor"])
    assert out["data"][0]["meta"]["neven"] == {"color": "categorical", "index": 0}
    assert out["layout"]["meta"]["neven"]["annotations"]["index"] == 1


def test_constructores_del_biplot_y_del_mapa_de_calor(nv):
    coord = [[1.0, 2.0], [-1.0, 0.5], [0.25, -1.5]]
    cargas = [[0.8, 0.1], [-0.2, 0.9]]
    bp = nv._nv_biplot(coord, cargas, [73.0, 22.9], ["a", "b"], "Biplot ACP")
    assert bp["data"][0]["type"] == "scatter" and bp["data"][0]["text"] == ["1", "2", "3"]
    assert bp["data"][0]["meta"]["neven"] == {"color": "categorical", "index": 0}
    assert bp["layout"]["meta"]["neven"]["annotations"]["index"] == 1
    assert bp["layout"]["xaxis"]["title"]["text"] == "PC1 (73%)" and bp["layout"]["yaxis"]["title"]["text"] == "PC2 (22.9%)"
    assert [a["text"] for a in bp["layout"]["annotations"]] == ["<b>a</b>", "<b>b</b>"]
    assert nv.neven_visor(bp, nombre="Bp", titulo="Biplot ACP") == "Grafico en el visor: Biplot ACP"
    hm = nv._nv_heatmap([[1.0, 0.5], [0.5, 1.0]], ["a", "b"], ["a", "b"], titulo="Grafico de correlaciones", zmin=-1, zmax=1)
    t = hm["data"][0]
    assert t["type"] == "heatmap" and t["zmin"] == -1 and t["zmax"] == 1 and t["texttemplate"] == "%{z:.2f}"
    assert t["meta"]["neven"] == {"color": "sequential"} and hm["layout"]["yaxis"]["autorange"] == "reversed"
    with pytest.raises(ValueError):
        nv._nv_biplot([[1.0], [2.0]], [[1.0]], [1, 2], ["a"])
    nv.neven_visor(hm, nombre="Hm", titulo="Grafico de correlaciones")
    assert _leer(nv, "P.Hm")["tipo"] == "plotly"


def _cargar_libreria(nombre, monkeypatch):
    import builtins
    monkeypatch.setattr(builtins, "register_function", lambda *a, **k: None, raising=False)
    monkeypatch.syspath_prepend(str(_SRC / "libreria" / "PYTHON"))
    return importlib.import_module(nombre)


def test_informes_de_ml_van_al_visor(nv, monkeypatch):
    pytest.importorskip("sklearn")
    ml = _cargar_libreria("ml_classification", monkeypatch)
    X = [[1, 2], [1, 3], [2, 2], [8, 9], [9, 8], [9, 9]] * 2
    y = ["a", "a", "a", "b", "b", "b"] * 2
    assert ml.KNN(X, y, 3, 5) == "Grafico en el visor: Informe KNN"
    env = _leer(nv, "P.ML.KNN")
    assert env["tipo"] == "html" and env["proc"] == "ML" and env["valor"].startswith("<!DOCTYPE html>")
    assert ml.RandomForest(X, y, 5, 5) == "Grafico en el visor: Informe Random Forest"
    assert (nv.vdir / "P.ML.Random_Forest.json").exists()
    assert ml._nombre_visor("\u00c1rbol de Decisi\u00f3n (depth=5)") == "ML.Arbol de Decision"


def test_analizar_texto_publica_el_informe_y_sigue_devolviendo_las_estadisticas(nv, monkeypatch):
    ta = _cargar_libreria("text_analysis", monkeypatch)
    texto = ("El analisis de datos es fundamental en la toma de decisiones. " * 6 +
             "Los datos permiten mejorar los resultados del negocio cada mes. " * 6)
    r = ta.AnalizarTexto(texto, 1)
    assert isinstance(r, list) and len(r) > 5
    env = _leer(nv, "P.AnalisisTexto")
    assert env["tipo"] == "html" and "Plotly.newPlot" in env["valor"]
    assert not (nv.vdir.parent.parent / "workspace" / "text-report.html").exists()

