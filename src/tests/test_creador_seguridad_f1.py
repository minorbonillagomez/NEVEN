# NEVEN - Creador de funciones, F1-5: preparacion de archivos, escritura confinada,
# tope de correcciones y prueba de referencia con confirmacion.
import hashlib
import json
import os
import subprocess

import pytest

import creador_funciones as C


def _post(L, accion, **cuerpo):
    return L["req"]("POST", "/api/creador/" + accion, cuerpo)


def _arbol(p):
    out = {}
    for raiz, dirs, archivos in os.walk(str(p)):
        for a in archivos:
            full = os.path.join(raiz, a)
            out[os.path.relpath(full, str(p))] = hashlib.sha256(open(full, "rb").read()).hexdigest()
        for d in dirs:
            out[os.path.relpath(os.path.join(raiz, d), str(p)) + os.sep] = ""
    return out


def _con_nombre(L, idx, nombre):
    a = L["archivos"]("MiFuncion", "Python")
    a[idx]["nombre"] = nombre
    return a


# ── Nombres y contenidos no permitidos ────────────────────────────────────────

@pytest.mark.parametrize("nombre", [
    "..\\x.py", "../x.py", "C:\\NEVEN\\functions\\usr_MiFuncion.py", "/etc/passwd", "usr_Otro.py",
    "usr_MiFuncion.exe", "usr_MiFuncion.py ", "USR_MiFuncion.py", "sub\\usr_MiFuncion.py", "usr_MiFuncion.py:ads",
    "usr_MiFuncion.py\x00.txt", "", ".neven-sesion.json"])
def test_stage_rechaza_nombres_no_permitidos(creador_live, runner_falso, nombre):
    L = creador_live
    sid = L["avanzar"]("archivos")
    antes = _arbol(L["tmp"])
    st, js, _ = _post(L, "stage", sesion=sid, archivos=_con_nombre(L, 0, nombre))
    assert st == 400 and js["code"] == "nombre_no_permitido"
    assert _arbol(L["tmp"]) == antes
    assert C.SESIONES[sid].iteraciones == 0


def test_stage_rechaza_cantidades_y_formas_invalidas(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    antes = _arbol(L["tmp"])
    a = L["archivos"]("MiFuncion", "Python")
    casos = [a + [{"nombre": "extra.py", "contenido": "x"}], a[:2], a + [a[0]], "texto", None, {},
             [a[0], a[0], a[1]], [{"nombre": 5, "contenido": "x"}] * 3, [5, 6, 7]]
    for caso in casos:
        st, js, _ = _post(L, "stage", sesion=sid, archivos=caso)
        assert st == 400, caso
    assert _arbol(L["tmp"]) == antes


def test_stage_rechaza_tamano_bom_no_ascii_y_json_roto(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    antes = _arbol(L["tmp"])
    a = L["archivos"]("MiFuncion", "Python")
    a[0]["contenido"] = "x" * (200 * 1024 + 1)
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 413 and js["code"] == "archivo_grande"
    a = L["archivos"]("MiFuncion", "Python")
    a[0]["contenido"] = "\ufeffprint(1)\n"
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 422 and js["code"] == "bom_no_permitido"
    a = L["archivos"]("MiFuncion", "Python")
    a[1]["contenido"] = "{no es json"
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 422 and js["code"] == "sidecar_invalido"
    a = L["archivos"]("MiFuncion", "Python")
    sc = json.loads(a[1]["contenido"])
    sc["function_name_xll"] = "Otro"
    a[1]["contenido"] = json.dumps(sc)
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 422 and "function_name_xll" in js["message"]
    sc["function_name_xll"] = "MiFuncion"
    sc["file"] = "C:\\NEVEN\\functions\\usr_MiFuncion.py"
    a[1]["contenido"] = json.dumps(sc)
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 422 and "file" in js["message"]
    a = L["archivos"]("MiFuncion", "Python")
    a[0]["contenido"] = "x\x00y"
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 422
    assert _arbol(L["tmp"]) == antes


def test_r_con_bom_o_tilde_da_422_y_ascii_se_escribe_sin_bom_con_lf(creador_live, runner_falso, monkeypatch):
    L = creador_live
    sid = L["avanzar"]("firma", motor="R")
    st, js, _ = _post(L, "aprobar", sesion=sid, paso="firma", motor="R", firma="f")
    assert st == 200
    antes = _arbol(L["tmp"])
    for contenido, codigo in (("\ufeffx <- 1\n", "bom_no_permitido"), ("x <- 'é'\n", "r_no_ascii"),
                              ("# tilde: ñ\n", "r_no_ascii")):
        a = L["archivos"]("MiFuncion", "R")
        a[0]["contenido"] = contenido
        st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
        assert st == 422 and js["code"] == codigo, contenido
    assert _arbol(L["tmp"]) == antes
    a = L["archivos"]("MiFuncion", "R")
    a[0]["contenido"] = "x <- 1\r\ny <- 2\r\n"
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 200
    crudo = (L["staging"] / "MiFuncion" / "usr_MiFuncion.R").read_bytes()
    assert crudo == b"x <- 1\ny <- 2\n" and crudo[:3] != b"\xef\xbb\xbf" and b"\r" not in crudo


def test_los_no_r_se_escriben_utf8_sin_bom_y_con_lf(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    a = L["archivos"]("MiFuncion", "Python")
    a[0]["contenido"] = "# función\r\nx = 'ñ'\r\n"
    st, js, _ = _post(L, "stage", sesion=sid, archivos=a)
    assert st == 200
    crudo = (L["staging"] / "MiFuncion" / "usr_MiFuncion.py").read_bytes()
    assert crudo == "# función\nx = 'ñ'\n".encode("utf-8")


# ── Confinamiento ─────────────────────────────────────────────────────────────

def test_stage_solo_escribe_en_la_carpeta_de_preparacion(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    antes_fuera = _arbol(L["base"])
    st, js, _ = _post(L, "stage", sesion=sid, archivos=L["archivos"]("MiFuncion", "Python"))
    assert st == 200
    assert _arbol(L["base"]) == antes_fuera                         # srv\ (functions, static) intacto
    escritos = [k for k in _arbol(L["staging"]) if not k.endswith(os.sep)]
    assert sorted(escritos) == sorted(["MiFuncion\\usr_MiFuncion.py", "MiFuncion\\UC_MiFuncion_Python.json",
                                       "MiFuncion\\probar_MiFuncion.py", "MiFuncion\\.neven-sesion.json"]
                                      if os.name == "nt" else
                                      ["MiFuncion/usr_MiFuncion.py", "MiFuncion/UC_MiFuncion_Python.json",
                                       "MiFuncion/probar_MiFuncion.py", "MiFuncion/.neven-sesion.json"])
    marca = json.loads((L["staging"] / "MiFuncion" / ".neven-sesion.json").read_text(encoding="utf-8"))
    assert marca["sesion"] == sid and len(marca["hashes"]) == 3


def test_carpeta_ajena_sin_marcador_da_409(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    ajena = L["staging"] / "MiFuncion"
    ajena.mkdir(parents=True)
    (ajena / "mio.txt").write_text("importante", encoding="utf-8")
    st, js, _ = _post(L, "stage", sesion=sid, archivos=L["archivos"]("MiFuncion", "Python"))
    assert st == 409 and js["code"] == "carpeta_ajena"
    assert [p.name for p in ajena.iterdir()] == ["mio.txt"]


def test_carpeta_de_otra_sesion_da_409(creador_live, runner_falso):
    L = creador_live
    sid1 = L["avanzar"]("archivos")
    st, _, _ = _post(L, "stage", sesion=sid1, archivos=L["archivos"]("MiFuncion", "Python"))
    assert st == 200
    # la comprobacion del nombre ya cuenta la carpeta ajena como ocupada (wizard-revision-loop)...
    sid_nombre = L["avanzar"]("nombre")
    st, js, _ = _post(L, "nombre", sesion=sid_nombre, proc="MiFuncion")
    assert st == 200 and js["libre"] is False
    # ...y el stage sigue negandose por si el estado llegara a otro nombre (defensa en profundidad)
    sid2 = L["avanzar"]("archivos", proc="Otra")
    C.SESIONES[sid2].proc = "MiFuncion"
    st, js, _ = _post(L, "stage", sesion=sid2, archivos=L["archivos"]("MiFuncion", "Python"))
    assert st == 409 and js["code"] == "carpeta_ajena"


@pytest.mark.skipif(os.name != "nt", reason="la union de directorios se prueba en Windows")
def test_carpeta_que_es_una_union_no_se_sigue(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    destino = L["tmp"] / "fuera"
    destino.mkdir()
    L["staging"].mkdir(parents=True)
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(L["staging"] / "MiFuncion"), str(destino)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip("no se pudo crear la union: " + r.stdout + r.stderr)
    st, js, _ = _post(L, "stage", sesion=sid, archivos=L["archivos"]("MiFuncion", "Python"))
    assert st in (400, 409)
    assert list(destino.iterdir()) == []


# ── Tope de correcciones ──────────────────────────────────────────────────────

def test_tope_de_iteraciones_y_reinicio_de_aprobaciones(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("verificacion")
    assert C.SESIONES[sid].iteraciones == 1
    for i in (2, 3):
        st, js, _ = _post(L, "stage", sesion=sid, archivos=L["archivos"]("MiFuncion", "Python",
                                                                          codigo="# v%d\n" % i))
        assert st == 200 and js["estado"]["iteracion"] == i
        assert js["estado"]["paso"] == "archivos"                   # hay que revisar y aprobar de nuevo
        assert "prueba" not in js["estado"]["aprobados"] and "archivos" not in js["estado"]["aprobados"]
        assert js["estado"]["salidas"].get("prueba") is None
        # volver a mostrar y aprobar para poder hacer otra correccion
        r = _post(L, "archivos", sesion=sid)[1]
        _post(L, "aprobar", sesion=sid, paso="archivos")
    st, js, _ = _post(L, "stage", sesion=sid, archivos=L["archivos"]("MiFuncion", "Python", codigo="# v4\n"))
    assert st == 409 and js["code"] == "tope_iteraciones"
    assert b"# v3" in (L["staging"] / "MiFuncion" / "usr_MiFuncion.py").read_bytes()


# ── Prueba de referencia ──────────────────────────────────────────────────────

def _hashes(L, sid):
    r = _post(L, "archivos", sesion=sid)[1]
    return {a["nombre"]: a["sha256"] for a in r["archivos"]}


def test_archivos_devuelve_el_contenido_completo_y_registra_lo_mostrado(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    _post(L, "stage", sesion=sid, archivos=L["archivos"]("MiFuncion", "Python", codigo="print('hola')\n"))
    st, js, _ = _post(L, "archivos", sesion=sid)
    assert st == 200 and js["coincide_con_preparacion"] is True
    por = {a["nombre"]: a for a in js["archivos"]}
    assert por["usr_MiFuncion.py"]["contenido"] == "print('hola')\n"
    assert por["usr_MiFuncion.py"]["bytes"] == len("print('hola')\n")
    assert por["usr_MiFuncion.py"]["sha256"] == hashlib.sha256(b"print('hola')\n").hexdigest()
    assert C.SESIONES[sid].mostrado == C.SESIONES[sid].hashes


def test_archivos_sin_stage_da_409(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    st, js, _ = _post(L, "archivos", sesion=sid)
    assert st == 409 and js["code"] == "sin_archivos"


def test_aprobar_archivos_exige_haberlos_visto(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    _post(L, "stage", sesion=sid, archivos=L["archivos"]("MiFuncion", "Python"))
    st, js, _ = _post(L, "aprobar", sesion=sid, paso="archivos")
    assert st == 409 and js["code"] == "archivos_no_mostrados"


def test_test_sin_archivos_previos_da_409(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba")
    # en 'prueba' los archivos ya se mostraron; borramos lo mostrado para simular "nunca los vio"
    C.SESIONES[sid].mostrado = {}
    st, js, _ = _post(L, "test", sesion=sid, confirmo_codigo=True, sha256={})
    assert st == 409 and js["code"] == "archivos_no_mostrados"


def test_test_sin_confirmo_codigo_da_400(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba")
    h = _hashes(L, sid)
    antes = len(runner_falso["llamadas"])
    for conf in (None, False, "true", 1):
        st, js, _ = _post(L, "test", sesion=sid, confirmo_codigo=conf, sha256=h)
        assert st == 400 and js["code"] == "falta_confirmacion"
    assert len(runner_falso["llamadas"]) == antes


def test_test_con_hashes_distintos_o_disco_cambiado_da_409(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba")
    h = _hashes(L, sid)
    antes = len(runner_falso["llamadas"])
    malos = dict(h)
    malos["usr_MiFuncion.py"] = "0" * 64
    st, js, _ = _post(L, "test", sesion=sid, confirmo_codigo=True, sha256=malos)
    assert st == 409 and js["code"] == "codigo_cambiado"
    st, js, _ = _post(L, "test", sesion=sid, confirmo_codigo=True, sha256="x")
    assert st == 409
    (L["staging"] / "MiFuncion" / "usr_MiFuncion.py").write_text("# cambiado a mano\n", encoding="utf-8")
    st, js, _ = _post(L, "test", sesion=sid, confirmo_codigo=True, sha256=h)
    assert st == 409 and js["code"] == "codigo_cambiado"
    assert len(runner_falso["llamadas"]) == antes                       # nunca se ejecuto nada


def test_test_ejecuta_con_lista_sin_shell_en_directorio_temporal_y_con_limite(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba")
    h = _hashes(L, sid)
    st, js, _ = _post(L, "test", sesion=sid, confirmo_codigo=True, sha256=h)
    assert st == 200 and js["ok"] is True
    ll = runner_falso["llamadas"][-1]
    assert isinstance(ll["args"], list) and all(isinstance(x, str) for x in ll["args"])
    assert ll["args"][0] == C.sys.executable and ll["args"][1] == "probar_MiFuncion.py"
    assert ll["timeout"] == C.TIMEOUT_PRUEBA_S
    assert ll["cwd"] and os.path.realpath(ll["cwd"]) != os.path.realpath(str(L["staging"] / "MiFuncion"))
    assert not os.path.exists(ll["cwd"])                                 # el directorio temporal se borra
    assert "OPENAI_API_KEY" not in ll["env"] and "AZURE_OPENAI_API_KEY" not in ll["env"]


def test_test_con_rc_distinto_de_cero_no_se_puede_aprobar(creador_live, runner_falso):
    L = creador_live
    runner_falso["respuestas"]["probar_MiFuncion.py"] = {"rc": 1, "salida": "FALLA algo", "tiempo_s": 0.2,
                                                         "agotado": False}
    sid = L["avanzar"]("prueba")
    h = _hashes(L, sid)
    st, js, _ = _post(L, "test", sesion=sid, confirmo_codigo=True, sha256=h)
    assert st == 200 and js["ok"] is False and "FALLA" in js["resultado"]["salida"]
    st, js, _ = _post(L, "aprobar", sesion=sid, paso="prueba")
    assert st == 409 and js["code"] == "prueba_no_ok"


def test_interprete_ausente_da_409_sin_ejecutar(creador_live, runner_falso, monkeypatch):
    L = creador_live
    monkeypatch.setattr(L["srv"], "_detect_engine_installations", lambda *a, **k: {"r": {"home": ""}})
    monkeypatch.setattr(C.shutil, "which", lambda *_: None)
    sid = L["avanzar"]("firma", motor="R")
    _post(L, "aprobar", sesion=sid, paso="firma", motor="R", firma="f")
    _post(L, "stage", sesion=sid, archivos=L["archivos"]("MiFuncion", "R"))
    h = _hashes(L, sid)
    _post(L, "aprobar", sesion=sid, paso="archivos")
    antes = len(runner_falso["llamadas"])
    st, js, _ = _post(L, "test", sesion=sid, confirmo_codigo=True, sha256=h)
    assert st == 409 and js["code"] == "interprete_no_encontrado"
    assert len(runner_falso["llamadas"]) == antes


def test_prueba_en_r_usa_rscript_vanilla_y_la_carpeta_functions(creador_live, runner_falso, tmp_path):
    L = creador_live
    home = tmp_path / "R-9.9"
    (home / "bin").mkdir(parents=True)
    (home / "bin" / "Rscript.exe").write_text("", encoding="utf-8")
    L["srv"]._detect_engine_installations = lambda *a, **k: {"r": {"home": str(home)}}
    sid = L["avanzar"]("firma", motor="R")
    _post(L, "aprobar", sesion=sid, paso="firma", motor="R", firma="f")
    _post(L, "stage", sesion=sid, archivos=L["archivos"]("MiFuncion", "R"))
    h = _hashes(L, sid)
    _post(L, "aprobar", sesion=sid, paso="archivos")
    st, js, _ = _post(L, "test", sesion=sid, confirmo_codigo=True, sha256=h)
    assert st == 200, js
    args = runner_falso["llamadas"][-1]["args"]
    assert args == [str(home / "bin" / "Rscript.exe"), "--vanilla", "probar_MiFuncion.R", str(L["functions"])]


def test_stage_nuevo_invalida_la_prueba_anterior(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("verificacion")
    assert C.SESIONES[sid].salidas.get("prueba")
    _post(L, "stage", sesion=sid, archivos=L["archivos"]("MiFuncion", "Python", codigo="# nuevo\n"))
    s = C.SESIONES[sid]
    assert s.paso == "archivos" and "prueba" not in s.salidas and s.mostrado == {}
    st, js, _ = _post(L, "verify", sesion=sid)
    assert st == 409                                                    # paso_fuera_de_orden
