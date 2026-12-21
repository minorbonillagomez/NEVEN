# NEVEN - Creador de funciones: el 422 r_no_ascii explica que archivo, que lineas y que caracteres (21-12, tercer reporte)
# y el agente recibe la regla "R solo ASCII" en el preambulo, en el anexo y en prompts\creador_funciones.txt.
import os
import creador_funciones as C
from test_creador_seguridad_f1 import _post, _arbol
def _stage_r(L, sid, contenido):
    a = L["archivos"]("MiFuncion", "R")
    a[0]["contenido"] = contenido
    return _post(L, "stage", sesion=sid, archivos=a)
def test_422_r_no_ascii_trae_archivo_lineas_y_caracteres(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("firma", motor="R")
    st, js, _ = _post(L, "aprobar", sesion=sid, paso="firma", motor="R", firma="f")
    assert st == 200
    antes = _arbol(L["tmp"])
    st, js, _ = _stage_r(L, sid, "# ok\n# descripción\nx <- 'añ'\ny <- 1\n")
    assert st == 422 and js["code"] == "r_no_ascii"
    d = js["detalle"]
    assert d["archivo"] == "usr_MiFuncion.R" and d["total"] == 2 and d["lineas"] == [2, 3]
    assert d["caracteres"][0] == {"linea": 2, "columna": 12, "caracter": "ó", "escape": "\\u00f3"}
    assert d["caracteres"][1]["caracter"] == "ñ" and d["caracteres"][1]["escape"] == "\\u00f1"
    m = js["message"]
    assert "usr_MiFuncion.R" in m and "líneas 2, 3" in m and "«ó» en la línea 2, columna 12" in m and "\\uXXXX" in m
    assert _arbol(L["tmp"]) == antes            # el servidor no escribio ni reescribio nada
def test_el_detalle_se_acota_y_el_sidecar_utf8_sigue_permitido(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("firma", motor="R")
    _post(L, "aprobar", sesion=sid, paso="firma", motor="R", firma="f")
    st, js, _ = _stage_r(L, sid, "x <- '" + "é" * 50 + "'\n")
    assert st == 422 and js["detalle"]["total"] == 50 and len(js["detalle"]["caracteres"]) == 10
    assert "…" in js["message"]
    a = L["archivos"]("MiFuncion", "R")
    import json
    sc = json.loads(a[1]["contenido"]); sc["descripcion"] = "Estimación con ñ"
    a[1]["contenido"] = json.dumps(sc, ensure_ascii=False)
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 200
def test_errores_sin_detalle_no_agregan_la_clave(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    a = L["archivos"]("MiFuncion", "Python")
    a[0]["contenido"] = "\ufeffprint(1)\n"
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 422 and js["code"] == "bom_no_permitido" and "detalle" not in js
def test_regla_ascii_en_preambulo_anexo_y_prompt():
    for texto in (C.PREAMBULO_RESPALDO, C.ANEXO_MODO_PANEL):
        assert "ASCII" in texto and "\\uXXXX" in texto and ".R" in texto
    assert "127" in C.ANEXO_MODO_PANEL and "comentarios" in C.ANEXO_MODO_PANEL
    ruta = os.path.join(os.path.dirname(__file__), "..", "Install", "prompts", "creador_funciones.txt")
    with open(ruta, encoding="utf-8") as f:
        prompt = f.read()
    assert "ASCII puro" in prompt and "\\uXXXX" in prompt and "comentarios" in prompt and "127" in prompt