# NEVEN - Creador de funciones: bucle de revision (wizard-revision-loop).
# Reescribir/depurar tras la prueba: volver, renombrar, restage despues del paso 5, tope de reescrituras,
# colision de nombre que ignora la preparacion propia, y guarda: nada se escribe en functions\ antes de instalar.
# Servidor real con LLM y motores falsos; todo en carpetas temporales (nunca C:\NEVEN).
import json
import logging
import os
import subprocess
import sys
import time

import pytest

import creador_funciones as C

_SRC = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
VERIFICADOR = os.path.join(_SRC, "skills", "neven-crear-funcion", "scripts", "verificar_funcion.py")


def _post(L, accion, **cuerpo):
    return L["req"]("POST", "/api/creador/" + accion, cuerpo)


def _snap(carpeta):
    """Foto recursiva (ruta, tamano, mtime_ns) de una carpeta: detecta cualquier escritura."""
    out = {}
    for raiz, dirs, archivos in os.walk(str(carpeta)):
        for d in dirs:
            out[os.path.relpath(os.path.join(raiz, d), str(carpeta)) + os.sep] = None
        for a in archivos:
            p = os.path.join(raiz, a)
            st = os.stat(p)
            out[os.path.relpath(p, str(carpeta))] = (st.st_size, st.st_mtime_ns)
    return out


def _estado(L, sid):
    s = C.SESIONES[sid]
    return C.vista(s)


def _ok(L, accion, sid, **cuerpo):
    st, js, _ = _post(L, accion, sesion=sid, **cuerpo)
    assert st == 200, (accion, js)
    return js


def _stage(L, sid, proc="MiFuncion", motor="Python", codigo=None):
    return _post(L, "stage", sesion=sid, archivos=L["archivos"](proc, motor, codigo))


def _mensajes(caplog, hasta=None):
    """El servidor registra DESPUES de responder: se espera un instante a que el hilo escriba la linea."""
    for _ in range(40):
        msgs = [r.getMessage() for r in caplog.records]
        if hasta is None or hasta(msgs):
            return msgs
        time.sleep(0.05)
    return [r.getMessage() for r in caplog.records]


@pytest.fixture
def excel(monkeypatch):
    estado = {"abierto": False}
    monkeypatch.setattr(C, "EXCEL_EN_EJECUCION", lambda: estado["abierto"])
    return estado


# -- restage despues del paso 5 ---------------------------------------------------------------

@pytest.mark.parametrize("hasta", ["prueba", "verificacion"])
def test_stage_de_un_paquete_corregido_desde_prueba_y_verificacion(creador_live, runner_falso, hasta):
    L = creador_live
    sid = L["avanzar"](hasta, codigo="x = 1\n")
    antes = dict(C.SESIONES[sid].hashes)
    st, js, _ = _stage(L, sid, codigo="x = 2  # corregido\n")
    assert st == 200, js
    est = js["estado"]
    assert est["paso"] == "archivos" and est["iteracion"] == 2
    assert est["aprobados"] == ["pedido", "nombre", "librerias", "firma"]
    assert js["sha256"]["usr_MiFuncion.py"] != antes["usr_MiFuncion.py"]
    assert (L["staging"] / "MiFuncion" / "usr_MiFuncion.py").read_text(encoding="utf-8") == "x = 2  # corregido\n"
    assert "prueba" not in est["salidas"] and "verificacion" not in est["salidas"]
    # y el flujo continua: ver, aprobar, probar
    r = _ok(L, "archivos", sid)
    _ok(L, "aprobar", sid, paso="archivos")
    _ok(L, "test", sid, confirmo_codigo=True, sha256={a["nombre"]: a["sha256"] for a in r["archivos"]})


# -- renombrar ----------------------------------------------------------------------------------

def test_renombrar_libera_el_nombre_viejo_y_el_stage_siguiente_usa_el_nuevo(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba")
    assert (L["staging"] / "MiFuncion").is_dir()
    js = _ok(L, "renombrar", sid, proc="OtraFuncion")
    est = js["estado"]
    assert est["proc"] == "OtraFuncion" and est["paso"] == "archivos" and est["archivos"] == {}
    assert est["iteracion"] == 0 and est["reescrituras"] == 1 and est["max_reescrituras"] == 3
    assert est["aprobados"] == ["pedido", "nombre", "librerias", "firma"]
    assert not (L["staging"] / "MiFuncion").exists()                      # la preparacion vieja se libero
    # el nombre viejo ya no sirve para el paquete; el nuevo si
    assert _stage(L, sid, proc="MiFuncion")[0] == 400
    st, js, _ = _stage(L, sid, proc="OtraFuncion")
    assert st == 200, js
    assert sorted(os.listdir(L["staging"] / "OtraFuncion")) == sorted(
        [".neven-sesion.json", "UC_OtraFuncion_Python.json", "probar_OtraFuncion.py", "usr_OtraFuncion.py"])
    # el nombre viejo queda disponible para otra sesion
    sid2 = L["avanzar"]("nombre")
    assert _ok(L, "nombre", sid2, proc="MiFuncion")["libre"] is True


def test_renombrar_sin_paquete_no_gasta_reescritura(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    est = _ok(L, "renombrar", sid, proc="OtroNombre")["estado"]
    assert est["proc"] == "OtroNombre" and est["reescrituras"] == 0


def test_renombrar_a_un_nombre_ocupado_deja_la_sesion_intacta(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba")
    antes = _estado(L, sid)
    arbol = _snap(L["staging"])
    runner_falso["respuestas"]["--nombre"] = {"rc": 1, "salida": "NOMBRE OCUPADO O NO VALIDO: Ocupada\n  - ya existe el archivo X",
                                              "tiempo_s": 0.01, "agotado": False}
    st, js, _ = _post(L, "renombrar", sesion=sid, proc="Ocupada")
    assert st == 409 and js["code"] == "nombre_ocupado" and "ya existe" in js["message"]
    assert _estado(L, sid) == antes and _snap(L["staging"]) == arbol


def test_renombrar_validaciones(creador_live, runner_falso):
    L = creador_live
    sid_nombre = L["avanzar"]("nombre")
    assert _post(L, "renombrar", sesion=sid_nombre, proc="Otra")[1]["code"] == "paso_fuera_de_orden"
    sid = L["avanzar"]("prueba")
    assert _post(L, "renombrar", sesion=sid, proc="mal nombre")[1]["code"] == "proc_invalido"
    assert _post(L, "renombrar", sesion=sid, proc="MiFuncion")[1]["code"] == "mismo_nombre"
    assert _post(L, "renombrar", sesion=sid)[1]["code"] == "proc_invalido"
    assert _post(L, "renombrar", sesion="a" * 32, proc="Otra")[0] == 404
    assert _post(L, "renombrar", sesion=sid, proc="Otra")[0] == 200


# -- volver -------------------------------------------------------------------------------------

def test_volver_a_nombre_libera_el_nombre_y_la_preparacion(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("verificacion")
    est = _ok(L, "volver", sid, a="nombre")["estado"]
    assert est["paso"] == "nombre" and est["proc"] is None and est["motor"] is None
    assert est["aprobados"] == ["pedido"] and est["archivos"] == {} and est["reescrituras"] == 1
    assert not (L["staging"] / "MiFuncion").exists()
    # se puede elegir otro nombre (o el mismo) y seguir
    assert _ok(L, "nombre", sid, proc="Distinta")["libre"] is True
    _ok(L, "aprobar", sid, paso="nombre")
    _ok(L, "entorno", sid, paquetes=[])
    _ok(L, "aprobar", sid, paso="librerias")
    _ok(L, "aprobar", sid, paso="firma", motor="Python", firma="f(x) -> y")
    assert _stage(L, sid, proc="Distinta")[0] == 200


def test_volver_a_librerias_y_a_firma_conservan_el_nombre(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba")
    est = _ok(L, "volver", sid, a="librerias")["estado"]
    assert est["paso"] == "librerias" and est["proc"] == "MiFuncion" and est["aprobados"] == ["pedido", "nombre"]
    assert "entorno" not in est["salidas"]
    assert not (L["staging"] / "MiFuncion").exists()
    _ok(L, "entorno", sid, paquetes=["R:forecast"])
    _ok(L, "aprobar", sid, paso="librerias")
    est = _ok(L, "volver", sid, a="firma")["estado"]
    assert est["paso"] == "firma" and est["reescrituras"] == 1               # sin paquete: no gasta reescritura
    _ok(L, "aprobar", sid, paso="firma", motor="R", firma="f(x) -> y")
    assert C.SESIONES[sid].motor == "R" and C.SESIONES[sid].paquetes == ["R:forecast"]


def test_volver_a_archivos_conserva_los_archivos_y_anula_prueba(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("verificacion")
    est = _ok(L, "volver", sid, a="archivos")["estado"]
    assert est["paso"] == "archivos" and est["archivos"] and est["reescrituras"] == 0
    assert "prueba" not in est["salidas"] and est["aprobados"] == ["pedido", "nombre", "librerias", "firma"]
    assert (L["staging"] / "MiFuncion" / "usr_MiFuncion.py").is_file()


def test_volver_validaciones(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("firma")
    assert _post(L, "volver", sesion=sid, a="prueba")[1]["code"] == "destino_invalido"
    assert _post(L, "volver", sesion=sid, a="archivos")[1]["code"] == "paso_fuera_de_orden"
    assert _post(L, "volver", sesion=sid)[1]["code"] == "destino_invalido"
    assert _post(L, "volver", sesion=sid, a="nombre")[0] == 200


# -- topes --------------------------------------------------------------------------------------

def test_tope_de_correcciones_sugiere_renombrar_y_renombrar_lo_reinicia(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    for i in range(3):
        assert _stage(L, sid, codigo="x = %d\n" % i)[0] == 200
    st, js, _ = _stage(L, sid, codigo="x = 9\n")
    assert st == 409 and js["code"] == "tope_iteraciones" and "Renombrar" in js["message"] and "3 reescrituras" in js["message"]
    est = _ok(L, "renombrar", sid, proc="Nueva")["estado"]
    assert est["iteracion"] == 0 and est["reescrituras"] == 1
    assert _stage(L, sid, proc="Nueva")[0] == 200


def test_tope_de_reescrituras(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    assert _stage(L, sid)[0] == 200
    for i in range(3):
        nuevo = "Nombre%d" % i
        assert _post(L, "renombrar", sesion=sid, proc=nuevo)[0] == 200
        assert _stage(L, sid, proc=nuevo)[0] == 200
    antes = _estado(L, sid)
    st, js, _ = _post(L, "renombrar", sesion=sid, proc="Nombre9")
    assert st == 409 and js["code"] == "tope_reescrituras"
    assert _post(L, "volver", sesion=sid, a="nombre")[1]["code"] == "tope_reescrituras"
    assert _estado(L, sid) == antes
    assert (L["staging"] / "Nombre2").is_dir()
    for i in range(3):                                                       # agota las correcciones del ultimo diseno
        _stage(L, sid, proc="Nombre2", codigo="y = %d\n" % i)
    st, js, _ = _stage(L, sid, proc="Nombre2", codigo="y = 9\n")
    assert st == 409 and js["code"] == "tope_iteraciones" and "empiece una sesión nueva" in js["message"]


# -- colision de nombres ---------------------------------------------------------------------------

def test_colision_ignora_la_preparacion_propia_y_cuenta_la_ajena(creador_live, runner_falso, tmp_path):
    L = creador_live
    cfg = {"stagingRoot": str(L["staging"]), "functionsDir": str(L["functions"])}
    sid = L["avanzar"]("prueba")
    s = C.SESIONES[sid]
    assert (L["staging"] / "MiFuncion").is_dir()
    out = C._nombre_libre(s, "MiFuncion", cfg)                              # su propia carpeta no cuenta
    assert out["rc"] == 0
    # carpeta de otra sesion y carpeta sin marcador: ocupadas
    ajena = L["staging"] / "Ajena"
    ajena.mkdir()
    (ajena / C.MARCADOR).write_text(json.dumps({"sesion": "otra-sesion"}), encoding="utf-8")
    sin = L["staging"] / "SinMarca"
    sin.mkdir()
    for nombre in ("Ajena", "SinMarca"):
        out = C._nombre_libre(s, nombre, cfg)
        assert out["rc"] == 1 and "NOMBRE OCUPADO" in out["salida"] and str(L["staging"] / nombre) in out["salida"]
    st, js, _ = _post(L, "renombrar", sesion=sid, proc="Ajena")
    assert st == 409 and js["code"] == "nombre_ocupado" and "Ajena" in js["message"]
    assert ajena.is_dir() and (ajena / C.MARCADOR).is_file()                 # no se toca lo ajeno


def test_nombre_en_el_paso_nombre_registra_la_ruta_que_choca(creador_live, runner_falso, caplog):
    L = creador_live
    (L["staging"] / "Choca").mkdir(parents=True)
    sid = L["avanzar"]("nombre")
    with caplog.at_level(logging.INFO, logger="NEVEN.HTTP"):
        st, js, _ = _post(L, "nombre", sesion=sid, proc="Choca")
        msgs = _mensajes(caplog, lambda ms: any("libre=no" in m for m in ms))
    assert st == 200 and js["libre"] is False
    linea = [m for m in msgs if m.startswith("[Creador] nombre sesion=")][-1]
    assert "proc=Choca" in linea and "libre=no" in linea and str(L["staging"] / "Choca") in linea


def test_verificador_dice_la_ruta_del_choque(tmp_path):
    base = tmp_path / "NEVEN"
    (base / "functions").mkdir(parents=True)
    (base / "functions" / "usr_Repetida.R").write_text("Repetida <- function(x) x\n", encoding="ascii")
    p = subprocess.run([sys.executable, VERIFICADOR, "--nombre", "Repetida", "--base", str(base)],
                       capture_output=True, text=True, timeout=60)
    assert p.returncode == 1 and "NOMBRE OCUPADO" in p.stdout
    assert str(base / "functions" / "usr_Repetida.R") in p.stdout
    p = subprocess.run([sys.executable, VERIFICADOR, "--nombre", "Libre", "--base", str(base)],
                       capture_output=True, text=True, timeout=60)
    assert p.returncode == 0 and "NOMBRE LIBRE" in p.stdout


# -- guarda: nada en functions antes del paso 8 -------------------------------------------------------

def test_functions_no_cambia_hasta_instalar(creador_live, runner_falso, excel):
    L = creador_live
    (L["functions"] / "usr_Previa.R").write_bytes(b"previa <- 1\n")
    foto = _snap(L["functions"])
    sid = L["avanzar"]("instalacion", codigo="x = 1\n")                     # nombre, entorno, stage, archivos, test, verify
    assert _snap(L["functions"]) == foto
    assert (L["staging"] / "MiFuncion").is_dir()
    assert _stage(L, sid, codigo="x = 2\n")[0] == 200                       # restage tras el paso 5
    assert _post(L, "renombrar", sesion=sid, proc="Nueva")[0] == 200
    assert _stage(L, sid, proc="Nueva", codigo="x = 3\n")[0] == 200
    assert _post(L, "volver", sesion=sid, a="firma")[0] == 200
    _ok(L, "aprobar", sid, paso="firma", motor="Python", firma="f(x) -> y")
    assert _stage(L, sid, proc="Nueva", codigo="x = 4\n")[0] == 200
    r = _ok(L, "archivos", sid)
    _ok(L, "aprobar", sid, paso="archivos")
    _ok(L, "test", sid, confirmo_codigo=True, sha256={a["nombre"]: a["sha256"] for a in r["archivos"]})
    _ok(L, "aprobar", sid, paso="prueba")
    _ok(L, "verify", sid)
    _ok(L, "aprobar", sid, paso="verificacion")
    _ok(L, "install/preview", sid)
    assert _snap(L["functions"]) == foto                                    # ni la vista previa escribe
    nonce = _ok(L, "install/preview", sid)["nonce"]
    _ok(L, "install", sid, nonce=nonce, proc_escrito="Nueva")
    nuevo = _snap(L["functions"])
    assert "usr_Nueva.py" in nuevo and "UC_Nueva_Python.json" in nuevo
    assert not any("MiFuncion" in k for k in nuevo)                         # el nombre descartado nunca llego
    assert _post(L, "volver", sesion=sid, a="nombre")[0] == 409             # ya instalada: no se reescribe


def test_la_prueba_de_referencia_carga_el_codigo_de_la_preparacion_no_de_functions(creador_live, runner_falso):
    L = creador_live
    L["avanzar"]("verificacion")
    llamadas = [c for c in runner_falso["llamadas"] if any(a.startswith("probar_") for a in c["args"])]
    assert llamadas, "la prueba no se ejecuto"
    cwd = os.path.realpath(llamadas[-1]["cwd"])
    functions = os.path.realpath(str(L["functions"]))
    assert os.path.commonpath([cwd, functions]) != functions                # el codigo se carga del directorio temporal
    assert os.path.commonpath([cwd, os.path.realpath(str(L["staging"]))]) != os.path.realpath(str(L["staging"]))
    assert llamadas[-1]["args"][-1] == str(L["functions"])                  # functions solo como argumento de lectura
    assert not os.path.exists(cwd)                                          # la copia temporal se borra


def test_el_codigo_solo_escribe_en_functions_desde_instalar():
    """Guarda estatica: las funciones que pueden escribir en functions\\ son exactamente las conocidas."""
    import ast
    with open(os.path.join(_SRC, "startup", "creador_funciones.py"), encoding="utf-8") as f:
        arbol = ast.parse(f.read())
    usan_functions = set()
    for fn in [n for n in arbol.body if isinstance(n, ast.FunctionDef)]:
        for n in ast.walk(fn):
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("functions_dir", "_destinos"):
                usan_functions.add(fn.name)
    # solo lectura/comprobacion o la instalacion: ninguna de las acciones del bucle de revision lo usa
    for nombre in ("stage", "volver", "renombrar", "_liberar_staging", "_descartar_paquete", "_nombre_libre",
                   "comprobar_nombre", "evaluar_entorno", "leer_archivos", "verificar"):
        assert nombre not in usan_functions, nombre


# -- seguridad del borrado de la preparacion -------------------------------------------------------------

def test_renombrar_no_borra_carpetas_ajenas_ni_sigue_enlaces(creador_live, runner_falso, tmp_path):
    L = creador_live
    sid = L["avanzar"]("prueba")
    carpeta = L["staging"] / "MiFuncion"
    # la carpeta pasa a ser de otra sesion: no se borra
    marca = carpeta / C.MARCADOR
    marca.write_text(json.dumps({"sesion": "ajena"}), encoding="utf-8")
    assert _post(L, "renombrar", sesion=sid, proc="Otra")[0] == 200
    assert carpeta.is_dir() and marca.is_file() and (carpeta / "usr_MiFuncion.py").is_file()
    # un enlace en lugar de carpeta: tampoco se sigue
    destino = tmp_path / "destino_sensible"
    destino.mkdir()
    (destino / "usr_Otra.py").write_text("no tocar\n", encoding="utf-8")
    (destino / C.MARCADOR).write_text("{}", encoding="utf-8")
    enlace = L["staging"] / "Otra"
    try:
        os.symlink(str(destino), str(enlace), target_is_directory=True)
    except (OSError, NotImplementedError):
        if os.name != "nt" or subprocess.run(["cmd", "/c", "mklink", "/J", str(enlace), str(destino)],
                                             capture_output=True).returncode != 0:
            pytest.skip("no se pueden crear enlaces en este equipo")
    s = C.SESIONES[sid]
    s.hashes = {"usr_Otra.py": "x"}
    cfg = {"stagingRoot": str(L["staging"]), "functionsDir": str(L["functions"])}
    assert C._liberar_staging(s, cfg) is None
    assert (destino / "usr_Otra.py").read_text(encoding="utf-8") == "no tocar\n"


def test_liberar_staging_no_borra_archivos_que_no_son_de_la_sesion(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba")
    carpeta = L["staging"] / "MiFuncion"
    (carpeta / "notas_del_autor.txt").write_text("mis notas\n", encoding="utf-8")
    assert _post(L, "renombrar", sesion=sid, proc="Otra")[0] == 200
    assert (carpeta / "notas_del_autor.txt").is_file()
    # los archivos propios se borran; el marcador se conserva y la carpeta se avisa como pendiente
    assert not (carpeta / "usr_MiFuncion.py").exists() and (carpeta / C.MARCADOR).is_file()
    assert C.vista(C.SESIONES[sid])["huerfanas"] == [str(carpeta)]


# -- carpeta vieja que no se puede liberar (aviso y limpieza) -------------------------------------------
def test_si_no_se_puede_borrar_la_carpeta_vieja_se_avisa_con_la_ruta_y_limpiar_la_quita(creador_live, runner_falso, monkeypatch):
    L = creador_live
    sid = L["avanzar"]("prueba")
    carpeta = L["staging"] / "MiFuncion"
    real_rmdir = os.rmdir

    def rmdir_falla(p, *a, **k):
        if os.path.normpath(str(p)) == os.path.normpath(str(carpeta)):
            raise PermissionError("en uso")
        return real_rmdir(p, *a, **k)
    monkeypatch.setattr(os, "rmdir", rmdir_falla)
    js = _ok(L, "renombrar", sid, proc="Otra")
    assert js["estado"]["huerfanas"] == [str(carpeta)]           # la ruta llega al cliente
    assert carpeta.is_dir() and (carpeta / C.MARCADOR).is_file()    # el marcador propio se conserva
    assert not (carpeta / "usr_MiFuncion.py").exists()
    monkeypatch.setattr(os, "rmdir", real_rmdir)
    js = _ok(L, "limpiar", sid)
    assert js["estado"]["huerfanas"] == [] and not carpeta.exists()


def test_stage_y_cancelar_reintentan_la_limpieza_de_carpetas_propias(creador_live, runner_falso, monkeypatch):
    L = creador_live
    sid = L["avanzar"]("prueba")
    carpeta = L["staging"] / "MiFuncion"
    (carpeta / "notas.txt").write_text("mias\n", encoding="utf-8")
    _ok(L, "renombrar", sid, proc="Otra")
    assert C.vista(C.SESIONES[sid])["huerfanas"] == [str(carpeta)]
    (carpeta / "notas.txt").unlink()                              # el autor libera la carpeta
    st, js, _ = _stage(L, sid, proc="Otra")
    assert st == 200 and js["estado"]["huerfanas"] == [] and not carpeta.exists()


def test_limpiar_no_borra_carpetas_sin_marcador_ni_de_otra_sesion(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba")
    s = C.SESIONES[sid]
    sin_marca = L["staging"] / "SinMarca"
    sin_marca.mkdir()
    (sin_marca / "usr_SinMarca.py").write_text("x = 1\n", encoding="utf-8")
    ajena = L["staging"] / "Ajena"
    ajena.mkdir()
    (ajena / C.MARCADOR).write_text(json.dumps({"sesion": "otra"}), encoding="utf-8")
    s.huerfanas = [str(sin_marca), str(ajena)]                    # aunque algo las registrara por error
    js = _ok(L, "limpiar", sid)
    assert (sin_marca / "usr_SinMarca.py").is_file() and (ajena / C.MARCADOR).is_file()
    assert js["estado"]["huerfanas"] == [str(sin_marca), str(ajena)] or js["estado"]["huerfanas"] == []
    # y no escribe ni borra nada en functions
    antes = _snap(L["functions"])
    _ok(L, "limpiar", sid)
    assert _snap(L["functions"]) == antes


def test_limpiar_encuentra_carpetas_con_el_marcador_de_la_sesion_sin_registro(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba")
    vieja = L["staging"] / "Vieja"
    vieja.mkdir()
    (vieja / C.MARCADOR).write_text(json.dumps({"sesion": sid}), encoding="utf-8")
    (vieja / "usr_Vieja.py").write_text("x = 1\n", encoding="utf-8")
    js = _ok(L, "limpiar", sid)
    assert not vieja.exists() and js["estado"]["huerfanas"] == []
    assert (L["staging"] / "MiFuncion" / "usr_MiFuncion.py").is_file()   # la preparacion actual no se toca

# -- registro ------------------------------------------------------------------------------------------

def test_registro_de_renombrar_volver_y_restage(creador_live, runner_falso, caplog):
    L = creador_live
    with caplog.at_level(logging.INFO, logger="NEVEN.HTTP"):
        sid = L["avanzar"]("prueba")
        assert _stage(L, sid, codigo="x = 5\n")[0] == 200
        assert _post(L, "renombrar", sesion=sid, proc="Otra")[0] == 200
        assert _post(L, "volver", sesion=sid, a="nombre")[0] == 200
        assert _post(L, "renombrar", sesion=sid, proc="Z")[1]["code"] == "paso_fuera_de_orden"
        msgs = _mensajes(caplog, lambda ms: any("[Creador] renombrar sesion=" in m and "rechazado" in m for m in ms))
    sid8 = sid[:8]
    assert any(m.startswith("[Creador] stage sesion=%s" % sid8) and "reestage=si" in m and "iteracion=2" in m
               and "paso_previo=prueba" in m for m in msgs)
    assert any(m.startswith("[Creador] renombrar sesion=%s de=MiFuncion a=Otra reescrituras=1" % sid8) for m in msgs)
    assert any(m.startswith("[Creador] volver sesion=%s a=nombre libera=Otra" % sid8) for m in msgs)
    assert any("[Creador] staging liberado" in m and "MiFuncion" in m for m in msgs)
    assert any("[Creador] renombrar sesion=%s rechazado: 409 paso_fuera_de_orden" % sid8 in m for m in msgs)
    assert any(m.startswith("[Creador] nombre sesion=%s proc=MiFuncion libre=si" % sid8) for m in msgs)


# -- prompt ------------------------------------------------------------------------------------------------

def test_el_prompt_informa_reescrituras_y_explica_el_bucle(creador_live, runner_falso, tmp_path):
    L = creador_live
    sid = L["avanzar"]("prueba")
    _ok(L, "renombrar", sid, proc="Otra")
    t = C.componer_prompt_creacion(C.SESIONES[sid], os.path.join(_SRC, "Install", "prompts"), "", {})
    assert "reescrituras_usadas: 1 de 3" in t and "correcciones_usadas: 0 de 3" in t
    assert "nombre: Otra" in t
    assert "Renombrar" in t and "R.Instalar" in t                           # reglas del bucle en preambulo/SKILL
