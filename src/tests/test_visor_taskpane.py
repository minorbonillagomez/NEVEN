"""Visor de graficos (D11): pestana Visor del TaskPane. El comportamiento corre en node
(tests/js/visor_check.js); aqui se vigila que el visor reutilice buildSlotElement y no abra
caminos nuevos de insercion de HTML (A-08, INV-TF-01)."""
import pathlib
import shutil
import subprocess
import pytest

_SRC = pathlib.Path(__file__).resolve().parents[1]
_TP = _SRC / "TaskPane"
_JS_CHECK = _SRC / "tests" / "js" / "visor_check.js"


def _read(name):
    return (_TP / name).read_text(encoding="utf-8")


@pytest.mark.skipif(not shutil.which("node"), reason="node no esta en el PATH")
def test_comportamiento_del_visor_en_node():
    r = subprocess.run(["node", str(_JS_CHECK)], capture_output=True, timeout=60)
    out = (r.stdout + r.stderr).decode("utf-8", "replace")
    assert r.returncode == 0, out
    assert "todos los casos pasaron" in out


@pytest.mark.skipif(not shutil.which("node"), reason="node no esta en el PATH")
@pytest.mark.parametrize("name", ["visor.js", "datalab.js", "plotly-palette.js"])
def test_sintaxis_javascript(name):
    r = subprocess.run(["node", "--check", str(_TP / name)], capture_output=True, timeout=60)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")


def test_visor_js_no_tiene_renderer_propio():
    js = _read("visor.js")
    assert "buildSlotElement" in js
    for prohibido in ("Plotly.newPlot", "srcdoc", "allow-same-origin", "innerHTML", "eval(", "document.write"):
        assert prohibido not in js, prohibido


def test_buildslotelement_conoce_los_tipos_del_visor():
    dl = _read("datalab.js")
    cuerpo = dl[dl.index("function buildSlotElement"):dl.index("function _renderPedagogyWarning")]
    for tipo in ("'image'", "'pdf'", "'latex'", "'html'"):
        assert f"case {tipo}:" in cuerpo, tipo


def test_taskpane_tiene_la_pestana_y_carga_visor_js_despues_de_datalab():
    html = _read("taskpane.html")
    assert 'data-tab="visor"' in html
    assert 'id="visor"' in html and 'id="visor-cards"' in html and 'id="visor-status"' in html
    assert html.index('src="datalab.js') < html.index('src="visor.js')
    assert html.index('src="html-sandbox.js') < html.index('src="visor.js')


def test_el_manifiesto_no_cambia():
    """El visor detecta ExcelApi 1.9 en tiempo de ejecucion: no se sube MinVersion (obligaria a recargar el complemento)."""
    manifest = _read("manifest.xml")
    assert 'ExcelApi' in manifest and 'MinVersion="1.1"' in manifest

_JS_PALETA = _SRC / "tests" / "js" / "plotly_palette_check.js"


@pytest.mark.skipif(not shutil.which("node"), reason="node no esta en el PATH")
def test_aplicador_de_paleta_en_node():
    r = subprocess.run(["node", str(_JS_PALETA)], capture_output=True, timeout=60)
    out = (r.stdout + r.stderr).decode("utf-8", "replace")
    assert r.returncode == 0, out
    assert "todos los casos pasaron" in out


def test_paleta_del_visor_se_carga_en_orden_y_con_version_nueva():
    html = _read("taskpane.html")
    assert html.index('src="color-palettes.js') < html.index('src="plotly-palette.js') < html.index('src="datalab.js')
    # A-08: cada JS cambiado sube su ?v= para que WebView2 no sirva la copia en cache
    for nombre in ("datalab.js",):
        assert f'src="{nombre}?v=20261203palette"' in html, nombre
    assert 'src="visor.js?v=20261203quitar"' in html
    assert 'src="plotly-palette.js?v=' in html


def test_visor_usa_colorpalettes_sin_renderer_propio():
    js = _read("visor.js")
    assert "ColorPalettes.onPaletteChange" in js and "registerRedraw" in js
