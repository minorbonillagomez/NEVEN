# NEVEN - Creador de funciones, F1-3 / F1-9: el cliente ya no usa el flujo antiguo y carga el panel nuevo.
import os
import re
import shutil
import subprocess

import pytest

SRC = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
TP = os.path.join(SRC, "TaskPane")


def _leer(*partes):
    with open(os.path.join(SRC, *partes), "r", encoding="utf-8") as f:
        return f.read()


def test_taskpane_carga_el_panel_una_sola_vez():
    html = _leer("TaskPane", "taskpane.html")
    assert len(re.findall(r'<script src="creador-funciones\.js\?v=[^"]+"></script>', html)) == 1
    assert html.count("creador-funciones.js") == 1
    assert 'id="ai-creador-panel"' in html
    # el modulo se carga antes que el codigo que lo usa (initAITab / _aiAddMessage)
    assert html.index("creador-funciones.js") < html.index("function initAITab")


@pytest.mark.parametrize("archivo", ["taskpane.html", "datalab.js", "taskpane.js", "chart-gallery.js", "ayuda.js"])
def test_ya_no_queda_rastro_del_flujo_antiguo(archivo):
    t = _leer("TaskPane", archivo)
    for cadena in ("functions/create", "_onCreateFunction", "_renderCreateFunctionBlock", "neven-create-function",
                   "_nevenCreateFunctions"):
        assert cadena not in t, (archivo, cadena)


def test_servidor_y_prompts_ya_no_ofrecen_el_flujo_antiguo():
    srv = _leer("startup", "neven_http_server.py")
    assert "/api/functions/create" not in srv.replace("# ", "") or "retira" in srv
    assert "_handle_function_create" not in srv
    assert "neven-create-function" not in srv and "neven-install" not in srv
    assert "neven-install" not in _leer("ControlPython", "startup", "catalog_loader.py")


def test_chat_pasa_la_sesion_y_hidrata_despues_de_pintar():
    html = _leer("TaskPane", "taskpane.html")
    assert "payload.creador_sesion = window._aiCreadorPanel.sesion()" in html
    i_pintar = html.index("bubble.innerHTML = typeof _markdownToHtml")
    i_hid = html.index("NEVENCreador.hidratarBloques(bubble)")
    assert i_pintar < i_hid


def test_el_modulo_nuevo_no_usa_apis_que_interpretan_html():
    js = _leer("TaskPane", "creador-funciones.js")
    for prohibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):
        assert prohibido not in js


def test_los_js_de_la_tarjeta_tienen_sintaxis_valida():
    node = shutil.which("node") or r"C:\Program Files\nodejs\node.exe"
    if not os.path.isfile(node) and not shutil.which("node"):
        pytest.skip("node no disponible")
    for f in ("creador-funciones.js", "datalab.js"):
        r = subprocess.run([node, "--check", os.path.join(TP, f)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr


def test_la_prueba_node_del_panel_pasa():
    node = shutil.which("node") or r"C:\Program Files\nodejs\node.exe"
    if not os.path.isfile(node) and not shutil.which("node"):
        pytest.skip("node no disponible")
    r = subprocess.run([node, os.path.join(SRC, "tests", "js", "creador_funciones_check.js")],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr


def test_galeria_ya_no_ejecuta_r_python_julia_ni_tiene_ruta_fija():
    js = _leer("TaskPane", "chart-gallery.js")
    assert "const canRunBackend = false;" in js
    assert "executeBackendChart" not in js
    assert "/api/r'" not in js and "'/api/python" not in js and "Minor Bonilla" not in js
    assert "Users/" not in js.replace("C:/Users/ejemplo", "")
    assert "getElementById('script-input')" in js            # el editor real de Run Script
    assert "script-code" not in js
    for idioma in ("es.js", "en.js"):
        assert "runFromScript" in _leer("TaskPane", "lang", idioma)
