# NEVEN - Creador de funciones: accion "Convertir a ASCII" (22-12). El agente ignora la regla "R solo ASCII" y el
# servidor rechaza con 422 r_no_ascii; el autor puede pedir una conversion determinista, ver el diff y aprobarla.
import os
import shutil
import subprocess

import pytest

import creador_funciones as C
from test_creador_seguridad_f1 import _post, _arbol

RSCRIPT = r"C:\Program Files\R\R-4.6.1\bin\Rscript.exe"
if not os.path.exists(RSCRIPT):
    RSCRIPT = shutil.which("Rscript")


def _conv(t):
    nuevo, pend = C.convertir_r_a_ascii(t)
    assert pend == [], pend
    return nuevo


# ── Convertidor: cadenas, comentarios, escapes ───────────────────────────────

def test_cadena_con_tilde_pasa_a_escape():
    assert _conv('x <- "ó y ñ"\n') == 'x <- "\\u00f3 y \\u00f1"\n'
    assert _conv("x <- 'a\u00e9b'\n") == "x <- 'a\\u00e9b'\n"


def test_comentario_se_translitera_y_no_toca_el_codigo():
    assert _conv("# descripción ¿qué? ¡hola! pingüino NIÑO\nx <- 1\n") == "# descripcion que? hola! pinguino NINHO\nx <- 1\n"
    assert _conv("x <- 1  # año\n") == "x <- 1  # anho\n"


def test_roxygen_cuenta_como_comentario():
    assert _conv("#' Calcula la derivación\n#' @param x número\nf <- function(x) x\n") == \
        "#' Calcula la derivacion\n#' @param x numero\nf <- function(x) x\n"


def test_almohadilla_dentro_de_cadena_no_es_comentario_y_comilla_dentro_de_comentario_no_abre_cadena():
    assert _conv('x <- "# ñ"\n') == 'x <- "# \\u00f1"\n'
    assert _conv("# no es cadena: \"é\n'ñ' <- 1\n".replace("'ñ'", "y")) == "# no es cadena: \"e\ny <- 1\n"


def test_comillas_anidadas_y_escapes_existentes_se_respetan():
    assert _conv('x <- "di \\"hola\\" ó \\\\"\n') == 'x <- "di \\"hola\\" \\u00f3 \\\\"\n'
    assert _conv("x <- 'it\\'s é'\n") == "x <- 'it\\'s \\u00e9'\n"
    assert _conv('x <- "ñ \'a\' é"\n') == 'x <- "\\u00f1 \'a\' \\u00e9"\n'
    assert _conv('x <- "\\u00f3 \\n \\t ñ"\n') == 'x <- "\\u00f3 \\n \\t \\u00f1"\n'      # no se escapa dos veces


def test_fuera_del_plano_basico_usa_u_mayuscula():
    assert _conv('x <- "\U0001F600"\n') == 'x <- "\\U0001f600"\n'


def test_cadena_cruda_y_nombres_entre_acentos_graves():
    assert _conv('x <- r"(C:\\ñ)"\n') == 'x <- "C:\\\\\\u00f1"\n'
    assert _conv('x <- r"(C:\\a)"\n') == 'x <- r"(C:\\a)"\n'           # ASCII: no se toca
    assert _conv('x <- R"--(a "q" ó)--"\n') == 'x <- "a \\"q\\" \\u00f3"\n'
    assert C.convertir_r_a_ascii("`a\u00f1o` <- 1\n")[1][0]["linea"] == 1               # R no admite \u dentro de acentos graves: queda pendiente
    assert _conv("bar\"ñ\"\n") == "bar\"\\u00f1\"\n"                    # 'r' al final de un identificador no es prefijo crudo


def test_es_idempotente_y_lo_ya_ascii_no_cambia():
    t = '# año\nx <- "á"  # ñ\n#\' ü\n'
    una = _conv(t)
    assert una.isascii() and _conv(una) == una
    asc = "x <- 'a'\n# nada\n"
    assert _conv(asc) == asc


def test_codigo_con_no_ascii_fuera_de_cadenas_queda_pendiente_sin_tocarse():
    nuevo, pend = C.convertir_r_a_ascii("año <- 1\n# é\n")
    assert nuevo.startswith("año <- 1") and pend and pend[0]["linea"] == 1 and pend[0]["columna"] == 2
    nuevo, pend = C.convertir_r_a_ascii('x <- "a\\ó"\n')
    assert pend and "barra invertida" in pend[0]["motivo"]


def test_transliteracion_de_signos_comunes():
    assert _conv("# “a” – b … ß € ≤ \U0001F600\n") == '# "a" - b ... ss EUR <= ?\n'


# ── Convertidor evaluado con R: mismo valor antes y despues ───────────────────

CASOS_R = [
    'v1 <- "áéíóú ñ ü Ñ"',
    "v2 <- 'it\\'s \u00e9 \"dq\"'",
    'v3 <- "\\u00f3 \\\\ ñ \\n \\t"',
    'v4 <- "a # ñ b"  # comentario con ñ',
    'v5 <- "\U0001F600 y \u00e9"',
    'v6 <- r"(C:\\ñ\\a "x")"',
    'v7 <- R"--(ó)--"',
    '#\' roxygen con tildes: úñ\nv8 <- paste("a", "é")',
    "v10 <- c('a', \"ñ\", 'é')[2]",
    'v11 <- "línea1\nlínea2"',
]


def _evaluar(codigo, tmp, codificacion):
    f = os.path.join(str(tmp), "caso.R")
    with open(f, "wb") as fh:
        fh.write(codigo.encode("utf-8"))
    prog = ("e <- new.env(); sys.source(%r, e, keep.source = FALSE); "
            "for (n in sort(ls(e))) { v <- get(n, e); if (is.character(v)) cat(n, paste(utf8ToInt(enc2utf8(v)), "
            "collapse = ','), '\\n') }" % f.replace("\\", "/"))
    r = subprocess.run([RSCRIPT, "--vanilla", "-e", prog], capture_output=True, timeout=60)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return r.stdout.decode("utf-8", "replace")


@pytest.mark.skipif(not RSCRIPT, reason="Rscript no disponible")
def test_con_rscript_el_codigo_convertido_parsea_y_da_las_mismas_cadenas(tmp_path):
    original = "\n".join(CASOS_R) + "\n"
    nuevo = _conv(original)
    assert nuevo.isascii()
    # R usa la codificacion nativa (UTF-8 en R >= 4.2 de Windows) para el original; lo convertido es ASCII puro
    a = _evaluar(original, tmp_path, "UTF-8")
    b = _evaluar(nuevo, tmp_path, "ascii")
    assert a == b and a.strip(), (a, b)
    assert "v1 " in a and "v8" in a
    # el parseo de lo convertido (comentarios incluidos) no da error, ni siquiera linea por linea
    for caso in CASOS_R:
        assert _evaluar(_conv(caso + "\n"), tmp_path, "ascii") == _evaluar(caso + "\n", tmp_path, "UTF-8"), caso


# ── Servidor: rechazo -> vista previa -> aprobacion -> stage ──────────────────

def _paquete_con_acentos(L):
    a = L["archivos"]("MiFuncion", "R")
    a[0]["contenido"] = "# descripción\nf <- function(x) {\n  stop(\"valor inválido\")\n}\n"
    a[2]["contenido"] = "# prueba ñ\nprint(1)\n"
    return a


def _listo(L):
    sid = L["avanzar"]("firma", motor="R")
    st, js, _ = _post(L, "aprobar", sesion=sid, paso="firma", motor="R", firma="f")
    assert st == 200
    return sid


def test_flujo_rechazo_vista_previa_aprobacion_y_stage(creador_live, runner_falso):
    L = creador_live
    sid = _listo(L)
    a = _paquete_con_acentos(L)
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 422 and js["code"] == "r_no_ascii"
    antes = _arbol(L["tmp"])
    st, js, _ = _post(L, "convertir/preview", sesion=sid, archivos=a)
    assert st == 200, js
    assert _arbol(L["tmp"]) == antes                           # la vista previa no escribe nada
    d = js["diff"]
    assert {x["archivo"] for x in d} == {"usr_MiFuncion.R", "probar_MiFuncion.R"}
    uno = [x for x in d if x["archivo"] == "usr_MiFuncion.R"]
    assert uno[0] == {"archivo": "usr_MiFuncion.R", "linea": 1, "antes": "# descripción", "despues": "# descripcion"}
    assert uno[1]["linea"] == 3 and uno[1]["despues"] == '  stop("valor inv\\u00e1lido")'
    assert js["lineas"] == 3 and C.SESIONES[sid].iteraciones == 0 and not C.SESIONES[sid].hashes
    st, js2, _ = _post(L, "convertir/aprobar", sesion=sid, token="0" * 64)
    assert st == 409 and js2["code"] == "conversion_no_vigente"
    assert _arbol(L["tmp"]) == antes
    st, js3, _ = _post(L, "convertir/aprobar", sesion=sid, token=js["token"])
    assert st == 200, js3
    assert set(js3["sha256"]) == {"usr_MiFuncion.R", "UC_MiFuncion_R.json", "probar_MiFuncion.R"}
    carpeta = js3["carpeta"]
    for n in ("usr_MiFuncion.R", "probar_MiFuncion.R"):
        assert open(os.path.join(carpeta, n), "rb").read().isascii()
    s = C.SESIONES[sid]
    assert s.iteraciones == 1 and s.conversion is None
    # el token es de un solo uso
    st, js4, _ = _post(L, "convertir/aprobar", sesion=sid, token=js["token"])
    assert st == 409 and js4["code"] == "conversion_no_vigente"
    # lo que se ve despues es lo aprobado
    st, js5, _ = _post(L, "archivos", sesion=sid)
    assert st == 200 and "valor inv\\u00e1lido" in [x for x in js5["archivos"] if x["nombre"] == "usr_MiFuncion.R"][0]["contenido"]


def test_convertir_no_escribe_en_functions_ni_toca_el_sidecar(creador_live, runner_falso):
    L = creador_live
    sid = _listo(L)
    a = _paquete_con_acentos(L)
    antes = _arbol(L["tmp"])
    st, js, _ = _post(L, "convertir/preview", sesion=sid, archivos=a)
    assert st == 200 and all(not x["archivo"].endswith(".json") for x in js["diff"])
    assert _arbol(L["tmp"]) == antes


def test_sin_cambios_y_conversion_incompleta(creador_live, runner_falso):
    L = creador_live
    sid = _listo(L)
    a = L["archivos"]("MiFuncion", "R")
    st, js, _ = _post(L, "convertir/preview", sesion=sid, archivos=a)
    assert st == 409 and js["code"] == "sin_cambios"
    a[0]["contenido"] = "año <- 1\n"
    st, js, _ = _post(L, "convertir/preview", sesion=sid, archivos=a)
    assert st == 422 and js["code"] == "conversion_incompleta" and "línea 1" in js["message"]
    assert not C.SESIONES[sid].conversion


def test_el_tope_de_correcciones_sigue_mandando(creador_live, runner_falso):
    L = creador_live
    sid = _listo(L)
    a = _paquete_con_acentos(L)
    st, js, _ = _post(L, "convertir/preview", sesion=sid, archivos=a)
    C.SESIONES[sid].iteraciones = C.MAX_ITERACIONES
    st, js2, _ = _post(L, "convertir/aprobar", sesion=sid, token=js["token"])
    assert st == 409 and js2["code"] == "tope_iteraciones"


def test_el_stage_normal_invalida_la_conversion_pendiente(creador_live, runner_falso):
    L = creador_live
    sid = _listo(L)
    a = _paquete_con_acentos(L)
    st, js, _ = _post(L, "convertir/preview", sesion=sid, archivos=a)
    ok = L["archivos"]("MiFuncion", "R")
    assert _post(L, "stage", sesion=sid, archivos=ok)[0] == 200
    st, js2, _ = _post(L, "convertir/aprobar", sesion=sid, token=js["token"])
    assert st == 409 and js2["code"] == "conversion_no_vigente"
