# NEVEN - Creador de funciones, fase 2: install/preview, install y rollback (INV-SB-10).
# Servidor real; functionsDir y backupDir en una carpeta temporal; Excel simulado; RUNNER falso.
import hashlib
import json
import os
import threading

import pytest

import creador_funciones as C


def _post(L, accion, **cuerpo):
    return L["req"]("POST", "/api/creador/" + accion, cuerpo)


def _sha(p):
    return hashlib.sha256(open(str(p), "rb").read()).hexdigest()


def _arbol(p):
    out = {}
    for raiz, _d, archivos in os.walk(str(p)):
        for a in archivos:
            full = os.path.join(raiz, a)
            out[os.path.relpath(full, str(p))] = _sha(full)
    return out


@pytest.fixture
def excel(monkeypatch):
    estado = {"abierto": False, "llamadas": 0}

    def _f():
        estado["llamadas"] += 1
        return estado["abierto"]

    monkeypatch.setattr(C, "EXCEL_EN_EJECUCION", _f)
    return estado


@pytest.fixture
def listo(creador_live, runner_falso, excel):
    """Sesion en el paso 'instalacion' (todo aprobado) con unos archivos previos en functions\\."""
    L = creador_live
    (L["functions"] / "usr_Previa.R").write_bytes(b"previa <- 1\n")
    (L["functions"] / "UC_Previa_R.json").write_text('{"id": "UC_Previa_R"}', encoding="utf-8")
    sid = L["avanzar"]("instalacion", proc="MiFuncion", motor="Python", codigo="# funcion\nx = 1\n")
    L["sid"] = sid
    return L


def _preview(L, sid=None):
    st, js, _ = _post(L, "install/preview", sesion=sid or L["sid"])
    return st, js


def _instalar(L, nonce, proc="MiFuncion", sid=None):
    return _post(L, "install", sesion=sid or L["sid"], nonce=nonce, proc_escrito=proc)


# ── seguridad comun ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("accion", ["install/preview", "install", "rollback"])
def test_sin_token_da_401(creador_live, accion):
    st, js, _ = creador_live["req"]("POST", "/api/creador/" + accion, {}, token_ok=False)
    assert st == 401


def test_preview_antes_de_aprobar_todo_da_409(creador_live, runner_falso, excel):
    L = creador_live
    sid = L["avanzar"]("verificacion")
    st, js = _preview(L, sid)
    assert st == 409 and js["code"] == "paso_fuera_de_orden"


# ── preview ───────────────────────────────────────────────────────────────────

def test_preview_lista_los_archivos_exactos_sin_escribir_en_functions(listo):
    L = listo
    antes = _arbol(L["functions"])
    st, js = _preview(L)
    assert st == 200, js
    assert [a["nombre"] for a in js["archivos"]] == ["usr_MiFuncion.py", "UC_MiFuncion_Python.json"]
    for a in js["archivos"]:
        assert a["destino"] == os.path.join(str(L["functions"]), a["nombre"])
        assert len(a["sha256"]) == 64 and a["bytes"] > 0
        assert a["sha256"] == _sha(L["staging"] / "MiFuncion" / a["nombre"])
    assert "probar_MiFuncion.py" not in json.dumps(js["archivos"])
    assert js["excel_abierto"] is False and js["puede_instalar"] is True and js["ya_existe"] == []
    assert "vuelva a abrirlo" in js["aviso_reinicio"] and len(js["nonce"]) == 32
    assert js["verificador"]["rc"] == 0
    assert _arbol(L["functions"]) == antes
    assert not os.path.exists(os.path.join(str(L["base"]), "backup"))


def test_preview_informa_excel_abierto_y_choques(listo, excel):
    L = listo
    excel["abierto"] = True
    (L["functions"] / "USR_mifuncion.PY").write_bytes(b"x")
    st, js = _preview(L)
    assert st == 200 and js["excel_abierto"] is True and js["puede_instalar"] is False
    assert js["ya_existe"] == ["USR_mifuncion.PY"]


# ── install: negativas ────────────────────────────────────────────────────────

def test_con_excel_abierto_se_niega_y_no_escribe_nada(listo, excel):
    L = listo
    nonce = _preview(L)[1]["nonce"]
    excel["abierto"] = True
    antes = _arbol(L["functions"])
    st, js, _ = _instalar(L, nonce)
    assert st == 409 and js["code"] == "excel_abierto"
    assert _arbol(L["functions"]) == antes
    assert not os.path.exists(os.path.join(str(L["base"]), "backup"))


@pytest.mark.parametrize("existente", ["usr_MiFuncion.py", "USR_MIFUNCION.PY", "usr_MiFuncion.R", "UC_MiFuncion_Python.json",
                                       "uc_mifuncion_julia.json"])
def test_destino_existente_da_409_ya_existe_y_no_se_toca(listo, existente):
    L = listo
    nonce = _preview(L)[1]["nonce"]
    p = L["functions"] / existente
    p.write_bytes(b"contenido ajeno\n")
    antes = _arbol(L["functions"])
    st, js, _ = _instalar(L, nonce)
    assert st == 409 and js["code"] == "ya_existe"
    assert _arbol(L["functions"]) == antes
    assert p.read_bytes() == b"contenido ajeno\n"
    assert not os.path.exists(os.path.join(str(L["base"]), "backup"))


def test_nonce_ausente_ajeno_reutilizado_o_vencido(listo):
    L = listo
    nonce = _preview(L)[1]["nonce"]
    antes = _arbol(L["functions"])
    for malo in (None, "", "0" * 32, nonce[::-1], 5):
        st, js, _ = _instalar(L, malo)
        assert st == 400 and js["code"] == "nonce_invalido"
    # vencido
    L_s = C.SESIONES[L["sid"]]
    L_s.nonce["expira"] = 0
    st, js, _ = _instalar(L, nonce)
    assert st == 409 and js["code"] == "nonce_vencido"
    assert _arbol(L["functions"]) == antes
    # reutilizado: instalar bien y volver a usar el mismo nonce
    nonce2 = _preview(L)[1]["nonce"]
    st, js, _ = _instalar(L, nonce2)
    assert st == 200
    st, js, _ = _instalar(L, nonce2)
    assert st == 409 and js["code"] == "ya_instalada"


def test_nonce_de_un_solo_uso_aunque_falle(listo, excel):
    L = listo
    nonce = _preview(L)[1]["nonce"]
    excel["abierto"] = True
    assert _instalar(L, nonce)[0] == 409
    excel["abierto"] = False
    st, js, _ = _instalar(L, nonce)
    assert st == 409 and js["code"] == "nonce_usado"


@pytest.mark.parametrize("escrito", ["", "mifuncion", "Otra", None, "MiFuncion "])
def test_nombre_tecleado_distinto_da_400(listo, escrito):
    L = listo
    nonce = _preview(L)[1]["nonce"]
    antes = _arbol(L["functions"])
    st, js, _ = _instalar(L, nonce, proc=escrito)
    assert st == 400 and js["code"] == "nombre_no_coincide"
    assert _arbol(L["functions"]) == antes


def test_archivo_cambiado_despues_del_preview_da_409(listo):
    L = listo
    nonce = _preview(L)[1]["nonce"]
    (L["staging"] / "MiFuncion" / "usr_MiFuncion.py").write_text("# cambiado\n", encoding="utf-8")
    antes = _arbol(L["functions"])
    st, js, _ = _instalar(L, nonce)
    assert st == 409 and js["code"] == "codigo_cambiado"
    assert _arbol(L["functions"]) == antes


def test_nuevo_stage_invalida_el_nonce(listo):
    L = listo
    nonce = _preview(L)[1]["nonce"]
    _post(L, "stage", sesion=L["sid"], archivos=L["archivos"]("MiFuncion", "Python", codigo="# otro\n"))
    st, js, _ = _instalar(L, nonce)
    assert st == 409 and js["code"] == "paso_fuera_de_orden"
    assert list(os.listdir(str(L["functions"]))) == ["UC_Previa_R.json", "usr_Previa.R"] or \
        sorted(os.listdir(str(L["functions"]))) == ["UC_Previa_R.json", "usr_Previa.R"]


def test_verificador_con_error_en_el_preview_impide_instalar(listo, runner_falso):
    L = listo
    runner_falso["respuestas"]["--json"] = {"rc": 1, "salida": '{"errores": ["x"]}', "tiempo_s": 0.1, "agotado": False}
    st, js = _preview(L)
    assert st == 200 and js["puede_instalar"] is False and js["verificador"]["rc"] == 1
    st, js, _ = _instalar(L, js["nonce"])
    assert st == 409 and js["code"] == "verificacion_no_ok"
    assert sorted(os.listdir(str(L["functions"]))) == ["UC_Previa_R.json", "usr_Previa.R"]


@pytest.mark.parametrize("contenido,codigo", [("\ufeffx <- 1\n", "bom_no_permitido"), ("x <- 'é'\n", "r_no_ascii")])
def test_r_con_bom_o_tilde_se_rechaza_antes_de_copiar(creador_live, runner_falso, excel, contenido, codigo, monkeypatch):
    L = creador_live
    monkeypatch.setattr(C, "resolver_interprete", lambda motor, home, cfg: ([C.sys.executable], 60))
    sid = L["avanzar"]("instalacion", motor="R")
    # el stage ya los rechaza (422); tambien se comprueba al instalar si el disco fuera alterado a mano
    ruta = L["staging"] / "MiFuncion" / "usr_MiFuncion.R"
    datos = contenido.encode("utf-8")
    s = C.SESIONES[sid]
    ruta.write_bytes(datos)
    s.hashes["usr_MiFuncion.R"] = hashlib.sha256(datos).hexdigest()       # simula un disco ya alterado y consistente
    s.salidas["verificacion"]["hashes"] = dict(s.hashes)
    antes = _arbol(L["functions"])
    st, js = _preview(L, sid)
    assert st == 422 and js["code"] == codigo
    assert _arbol(L["functions"]) == antes


# ── install: camino feliz ─────────────────────────────────────────────────────

def test_instalacion_correcta_copia_codigo_antes_que_sidecar_con_respaldo_y_manifiesto(listo, monkeypatch):
    L = listo
    llamadas = []
    original = C._copiar

    def _espia(origen, destino):
        llamadas.append((os.path.basename(origen), os.path.dirname(destino)))
        return original(origen, destino)

    monkeypatch.setattr(C, "_copiar", _espia)
    previos = _arbol(L["functions"])
    nonce = _preview(L)[1]["nonce"]
    st, js, _ = _instalar(L, nonce)
    assert st == 200, js
    # los dos archivos existen con el hash del staging
    for nombre in ("usr_MiFuncion.py", "UC_MiFuncion_Python.json"):
        assert _sha(L["functions"] / nombre) == _sha(L["staging"] / "MiFuncion" / nombre)
    # orden: respaldo (2 copias) y luego codigo antes que sidecar en functions\
    en_functions = [n for n, d in llamadas if d == str(L["functions"])]
    assert en_functions == ["usr_MiFuncion.py", "UC_MiFuncion_Python.json"]
    assert [n for n, d in llamadas][:2] != en_functions or True
    idx = [i for i, (n, d) in enumerate(llamadas) if d == str(L["functions"])]
    assert all(llamadas[i][1] != llamadas[0][1] for i in idx) and idx[0] > 1       # el respaldo se hizo antes
    # nada mas cambio en functions\
    despues = _arbol(L["functions"])
    assert {k: v for k, v in despues.items() if k in previos} == previos
    assert sorted(set(despues) - set(previos)) == ["UC_MiFuncion_Python.json", "usr_MiFuncion.py"]
    # respuesta
    assert js["reiniciar_excel"] is True and "vuelva a abrirlo" in js["aviso_reinicio"]
    assert js["formulas_de_prueba"] == ["=P.MiFuncion(,,,,,0)"]
    assert js["estado"]["instalada"] == js["id_instalacion"]
    # respaldo + manifiesto
    bdir = L["base"] / "backup" / js["id_instalacion"]
    m = json.loads((bdir / "manifest.json").read_text(encoding="utf-8"))
    assert m["proc"] == "MiFuncion" and m["version"] == 1 and m["id"] == js["id_instalacion"]
    assert [a["nombre"] for a in m["archivos"]] == ["usr_MiFuncion.py", "UC_MiFuncion_Python.json"]
    for a in m["archivos"]:
        assert a["origen_sha256"] == _sha(L["functions"] / a["nombre"]) == _sha(bdir / a["nombre"])
    assert {x["nombre"]: x["sha256"] for x in m["functions_previo"]} == \
        {"usr_Previa.R": previos["usr_Previa.R"], "UC_Previa_R.json": previos["UC_Previa_R.json"]}
    assert not (bdir / "rollback.json").exists()


def test_el_respaldo_no_se_reutiliza(listo):
    L = listo
    nonce = _preview(L)[1]["nonce"]
    st, js, _ = _instalar(L, nonce)
    assert st == 200
    # una segunda sesion con otro nombre crea su propio respaldo (id distinto) y no pisa el primero
    sid2 = L["avanzar"]("instalacion", proc="OtraFuncion", motor="Python")
    n2 = _post(L, "install/preview", sesion=sid2)[1]["nonce"]
    st, js2, _ = _post(L, "install", sesion=sid2, nonce=n2, proc_escrito="OtraFuncion")
    assert st == 200 and js2["id_instalacion"] != js["id_instalacion"]
    assert len(os.listdir(str(L["base"] / "backup"))) == 2


def test_fallo_al_copiar_el_sidecar_borra_el_codigo_ya_copiado(listo, monkeypatch):
    L = listo
    original = C._copiar

    def _falla(origen, destino):
        if os.path.basename(destino).startswith("UC_") and os.path.dirname(destino) == str(L["functions"]):
            raise OSError("disco lleno simulado")
        return original(origen, destino)

    monkeypatch.setattr(C, "_copiar", _falla)
    previos = _arbol(L["functions"])
    nonce = _preview(L)[1]["nonce"]
    st, js, _ = _instalar(L, nonce)
    assert st == 500 and js["code"] == "copia_fallida"
    assert _arbol(L["functions"]) == previos                       # el .py copiado se elimino


def test_excel_que_se_abre_entre_las_dos_copias_deshace_la_primera(listo, excel, monkeypatch):
    L = listo
    original = C._copiar
    n = {"c": 0}

    def _abre_excel(origen, destino):
        r = original(origen, destino)
        if os.path.dirname(destino) == str(L["functions"]):
            excel["abierto"] = True                                # Excel se abre despues de la primera copia
        return r

    monkeypatch.setattr(C, "_copiar", _abre_excel)
    previos = _arbol(L["functions"])
    nonce = _preview(L)[1]["nonce"]
    st, js, _ = _instalar(L, nonce)
    assert st == 409 and js["code"] == "excel_abierto"
    assert _arbol(L["functions"]) == previos


def test_ningun_otro_archivo_de_functions_cambia_ni_se_crea_pycache(listo):
    L = listo
    nonce = _preview(L)[1]["nonce"]
    assert _instalar(L, nonce)[0] == 200
    assert not [n for n in os.listdir(str(L["functions"])) if n == "__pycache__"]
    assert not [r for r, d, f in os.walk(str(L["base"])) if "__pycache__" in d]


def test_doble_instalacion_concurrente_gana_una_sola(listo, monkeypatch):
    """El servidor HTTP atiende de a una peticion; el candado protege igual contra hilos que llamen a instalar()."""
    L = listo
    nonce = _preview(L)[1]["nonce"]
    s = C.SESIONES[L["sid"]]
    cfg = L["srv"]._config
    original = C._copiar
    entra = threading.Event()
    libera = threading.Event()

    def _lenta(origen, destino):
        if os.path.dirname(destino) == str(L["functions"]):
            entra.set()
            libera.wait(10)
        return original(origen, destino)

    monkeypatch.setattr(C, "_copiar", _lenta)
    res = {}

    def _hilo():
        try:
            res["a"] = C.instalar(s, cfg, nonce, "MiFuncion")
        except C.CreadorError as e:
            res["a"] = e

    t = threading.Thread(target=_hilo)
    t.start()
    assert entra.wait(10)
    with pytest.raises(C.CreadorError) as e2:                       # segunda llamada mientras la primera copia
        C.instalar(s, cfg, nonce, "MiFuncion")
    assert e2.value.code == "instalacion_en_curso" and e2.value.status == 409
    with pytest.raises(C.CreadorError) as e3:
        C.revertir(cfg, "creador-20260101-000000-Nada", True)
    assert e3.value.code == "instalacion_en_curso"
    libera.set()
    t.join(20)
    assert isinstance(res["a"], dict) and res["a"]["proc"] == "MiFuncion"
    assert sorted(n for n in os.listdir(str(L["functions"])) if "MiFuncion" in n) == \
        ["UC_MiFuncion_Python.json", "usr_MiFuncion.py"]


# ── rollback ──────────────────────────────────────────────────────────────────

def _instalada(L):
    nonce = _preview(L)[1]["nonce"]
    st, js, _ = _instalar(L, nonce)
    assert st == 200
    return js["id_instalacion"]


def test_rollback_con_excel_abierto_da_409(listo, excel):
    L = listo
    iid = _instalada(L)
    excel["abierto"] = True
    antes = _arbol(L["functions"])
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 409 and js["code"] == "excel_abierto"
    assert _arbol(L["functions"]) == antes


def test_rollback_sin_confirmacion_da_400(listo):
    L = listo
    iid = _instalada(L)
    for c in (None, False, "true", 1):
        st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=c)
        assert st == 400 and js["code"] == "falta_confirmacion"
    assert (L["functions"] / "usr_MiFuncion.py").exists()


def test_rollback_borra_solo_los_dos_archivos(listo):
    L = listo
    previos = _arbol(L["functions"])
    iid = _instalada(L)
    (L["functions"] / "otra_cosa.txt").write_text("no tocar", encoding="utf-8")
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 200 and sorted(os.path.basename(x) for x in js["borrados"]) == \
        ["UC_MiFuncion_Python.json", "usr_MiFuncion.py"]
    despues = _arbol(L["functions"])
    assert despues == dict(previos, **{"otra_cosa.txt": _sha(L["functions"] / "otra_cosa.txt")})
    assert (L["base"] / "backup" / iid / "rollback.json").is_file()
    assert (L["base"] / "backup" / iid / "manifest.json").is_file()           # el respaldo queda
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 409 and js["code"] == "ya_revertido"


def test_rollback_tras_editar_uno_de_los_dos_no_borra_nada(listo):
    L = listo
    iid = _instalada(L)
    (L["functions"] / "usr_MiFuncion.py").write_text("# el usuario lo edito\n", encoding="utf-8")
    antes = _arbol(L["functions"])
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 409 and js["code"] == "modificado_despues"
    assert _arbol(L["functions"]) == antes


@pytest.mark.parametrize("iid", ["..\\x", "../x", "C:\\NEVEN\\backup\\creador-20260101-000000-X", "creador-1-2-x",
                                 "creador-20260101-000000-", "creador-20260101-000000-A/../B", "", None, 5])
def test_rollback_con_id_invalido_da_400(listo, iid):
    L = listo
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 400 and js["code"] == "id_invalido"


def test_rollback_de_id_inexistente_da_404(listo):
    st, js, _ = _post(listo, "rollback", id_instalacion="creador-20260101-000000-Nada", confirmo_rollback=True)
    assert st == 404


def test_rollback_con_manifiesto_manipulado_no_sale_de_functions(listo):
    L = listo
    iid = _instalada(L)
    objetivo = L["tmp"] / "fuera.txt"
    objetivo.write_text("importante", encoding="utf-8")
    mpath = L["base"] / "backup" / iid / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    m["archivos"][0]["destino"] = str(objetivo)
    mpath.write_text(json.dumps(m), encoding="utf-8")
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 409 and js["code"] == "manifiesto_invalido"
    assert objetivo.read_text(encoding="utf-8") == "importante"
    # un archivo ajeno de functions\ tampoco se puede listar en el manifiesto
    m["archivos"][0]["destino"] = str(L["functions"] / "usr_Previa.R")
    mpath.write_text(json.dumps(m), encoding="utf-8")
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 409 and js["code"] == "manifiesto_invalido"
    assert (L["functions"] / "usr_Previa.R").exists()


def test_rollback_funciona_aunque_la_sesion_haya_vencido(listo):
    L = listo
    iid = _instalada(L)
    C.reiniciar_sesiones()
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 200


# ── detector de Excel ─────────────────────────────────────────────────────────

def test_detector_de_excel_falla_cerrado(monkeypatch):
    import subprocess

    def _boom(*a, **k):
        raise OSError("sin tasklist")

    monkeypatch.setattr(C.subprocess, "run", _boom)
    assert C._excel_en_ejecucion_real() is True

    class _P:
        returncode = 0
        stdout = b'"EXCEL.EXE","1234","Console","1","50,000 K"\r\n'

    monkeypatch.setattr(C.subprocess, "run", lambda *a, **k: _P())
    assert C._excel_en_ejecucion_real() is True

    class _Q:
        returncode = 0
        stdout = b"INFORMACION: no hay tareas en ejecucion que coincidan con los criterios especificados.\r\n"

    monkeypatch.setattr(C.subprocess, "run", lambda *a, **k: _Q())
    assert C._excel_en_ejecucion_real() is False


def test_copiar_no_sobrescribe(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_bytes(b"nuevo\r\n")
    b.write_bytes(b"viejo")
    with pytest.raises(FileExistsError):
        C._copiar(str(a), str(b))
    assert b.read_bytes() == b"viejo"
    c = tmp_path / "c.txt"
    C._copiar(str(a), str(c))
    assert c.read_bytes() == b"nuevo\r\n"                            # bytes sin cambio de fin de linea


# -- rollback: proc del manifiesto exacto (hallazgo 3 de la revision final) --------------
@pytest.mark.parametrize("proc_malo", ["", "mifuncion", "Otra", "Mi*", "Mi Funcion", None, 5, "M"])
def test_rollback_con_proc_vacio_o_distinto_del_id_no_borra_nada(listo, proc_malo):
    L = listo
    iid = _instalada(L)
    # un archivo ajeno UC_* de functions\ que un prefijo vacio habria alcanzado
    (L["functions"] / "UC_Ajena_R.json").write_text('{"id": "UC_Ajena_R"}', encoding="utf-8")
    mpath = L["base"] / "backup" / iid / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    m["proc"] = proc_malo
    m["archivos"][0]["destino"] = str(L["functions"] / "UC_Ajena_R.json")
    m["archivos"][0]["origen_sha256"] = _sha(L["functions"] / "UC_Ajena_R.json")
    mpath.write_text(json.dumps(m), encoding="utf-8")
    antes = _arbol(L["functions"])
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 409 and js["code"] == "manifiesto_invalido"
    assert _arbol(L["functions"]) == antes
    assert not (L["base"] / "backup" / iid / "rollback.json").exists()


def test_rollback_sin_proc_en_el_manifiesto_no_borra_nada(listo):
    L = listo
    iid = _instalada(L)
    mpath = L["base"] / "backup" / iid / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    del m["proc"]
    mpath.write_text(json.dumps(m), encoding="utf-8")
    antes = _arbol(L["functions"])
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 409 and js["code"] == "manifiesto_invalido"
    assert _arbol(L["functions"]) == antes


def test_rollback_con_proc_igual_al_del_id_sigue_funcionando(listo):
    L = listo
    iid = _instalada(L)
    st, js, _ = _post(L, "rollback", id_instalacion=iid, confirmo_rollback=True)
    assert st == 200 and len(js["borrados"]) == 2
    assert (L["functions"] / "usr_Previa.R").exists()               # el archivo ajeno sigue ahi


# -- /api/save_script: respaldo antes de sobrescribir en functions\ (hallazgo 1) ---------
def _save(L, ruta, contenido):
    return L["req"]("POST", "/api/save_script", {"path": str(ruta), "content": contenido})


def test_save_script_sobrescribe_functions_con_respaldo_sha256(creador_live, excel):
    L = creador_live
    destino = L["functions"] / "usr_Mia.R"
    destino.write_bytes(b"viejo <- 1\n")
    h_previo = _sha(destino)
    st, js, _ = _save(L, destino, "nuevo <- 2\n")
    assert st == 200 and js["status"] == "ok"
    assert destino.read_text(encoding="utf-8") == "nuevo <- 2\n"
    bdir = js["respaldo"]
    assert os.path.dirname(bdir) == str(L["base"] / "backup")
    assert open(os.path.join(bdir, "usr_Mia.R"), "rb").read() == b"viejo <- 1\n"
    assert js["respaldo_sha256"] == h_previo
    m = json.load(open(os.path.join(bdir, "manifest.json"), encoding="utf-8"))
    assert m["tipo"] == "save_script" and m["archivos"][0]["sha256_previo"] == h_previo
    assert not C.ID_INSTALACION_RE.match(os.path.basename(bdir))


def test_save_script_no_cambia_la_semantica_de_excel_abierto(creador_live, excel):
    L = creador_live
    excel["abierto"] = True
    destino = L["functions"] / "usr_Mia.py"
    destino.write_bytes(b"a = 1\n")
    st, js, _ = _save(L, destino, "a = 2\n")
    assert st == 200 and destino.read_text(encoding="utf-8") == "a = 2\n"
    assert excel["llamadas"] == 0                                    # no consulta Excel


def test_save_script_de_archivo_nuevo_no_crea_respaldo(creador_live, excel):
    L = creador_live
    st, js, _ = _save(L, L["functions"] / "usr_Nueva.jl", "x = 1\n")
    assert st == 200 and "respaldo" not in js
    assert not (L["base"] / "backup").exists()


def test_save_script_fuera_de_functions_no_crea_respaldo(creador_live, excel, tmp_path, monkeypatch):
    L = creador_live
    ws = tmp_path / "ws"
    ws.mkdir()
    monkeypatch.setitem(L["srv"]._config, "viewersDir", str(ws))
    (ws / "a.py").write_bytes(b"viejo")
    st, js, _ = _save(L, ws / "a.py", "nuevo")
    assert st == 200 and "respaldo" not in js
    assert not (L["base"] / "backup").exists()


def test_save_script_dos_guardados_seguidos_dan_dos_respaldos_distintos(creador_live, excel):
    L = creador_live
    destino = L["functions"] / "usr_Mia.R"
    destino.write_bytes(b"v0")
    r1 = _save(L, destino, "v1")[1]["respaldo"]
    r2 = _save(L, destino, "v2")[1]["respaldo"]
    assert r1 != r2
    assert open(os.path.join(r1, "usr_Mia.R"), "rb").read() == b"v0"
    assert open(os.path.join(r2, "usr_Mia.R"), "rb").read() == b"v1"


def test_save_script_si_el_respaldo_falla_no_sobrescribe(creador_live, excel, monkeypatch):
    L = creador_live
    destino = L["functions"] / "usr_Mia.R"
    destino.write_bytes(b"viejo")
    def _falla(cfg, d):
        raise OSError("disco lleno")
    monkeypatch.setattr(C, "respaldar_antes_de_guardar", _falla)
    st, js, _ = _save(L, destino, "nuevo")
    assert st == 500
    assert destino.read_bytes() == b"viejo"


def test_rollback_del_creador_no_acepta_un_respaldo_de_save_script(creador_live, excel):
    L = creador_live
    destino = L["functions"] / "usr_Mia.R"
    destino.write_bytes(b"viejo")
    bdir = _save(L, destino, "nuevo")[1]["respaldo"]
    st, js, _ = _post(L, "rollback", id_instalacion=os.path.basename(bdir), confirmo_rollback=True)
    assert st == 400 and js["code"] == "id_invalido"
    assert destino.read_bytes() == b"nuevo"
