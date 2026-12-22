# NEVEN - Creador de funciones: el nombre de la sesion manda (wizard-name-authority).
# Reproduce la sesion 92dee1e4: sesion PruebaDerivar6 con un paquete del agente que trae PruebaDerivar4.
# Cubre: rechazo sin renombrar, restage identico, contexto del prompt (nombre, paso, hashes, falla de la
# prueba de referencia, reglas) y la salida de la prueba fallida en el 409 y en el estado.
# Servidor real con LLM y motores falsos; todo en carpetas temporales (nunca C:\NEVEN).
import logging
import os
import re
import time

import pytest

import creador_funciones as C

_SRC = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
_PROMPTS = os.path.join(_SRC, "Install", "prompts")


def _post(L, accion, **cuerpo):
    return L["req"]("POST", "/api/creador/" + accion, cuerpo)


def _ok(L, accion, sid, **cuerpo):
    st, js, _ = _post(L, accion, sesion=sid, **cuerpo)
    assert st == 200, (accion, js)
    return js


def _stage(L, sid, proc="MiFuncion", motor="Python", codigo=None):
    return _post(L, "stage", sesion=sid, archivos=L["archivos"](proc, motor, codigo))


def _prompt(sid):
    return C.componer_prompt_creacion(C.SESIONES[sid], _PROMPTS, "", {})


def _mensajes(caplog, hasta):
    for _ in range(40):
        msgs = [r.getMessage() for r in caplog.records]
        if hasta(msgs):
            return msgs
        time.sleep(0.05)
    return [r.getMessage() for r in caplog.records]


# -- el nombre de la sesion es autoritativo ---------------------------------------------------------------

def test_secuencia_92dee1e4_paquete_con_otro_nombre_se_rechaza_y_no_renombra(creador_live, runner_falso, caplog):
    L = creador_live
    caplog.set_level(logging.INFO)
    sid = L["avanzar"]("archivos", proc="PruebaDerivar6", motor="R")
    st, js, _ = _stage(L, sid, proc="PruebaDerivar4", motor="R")
    assert st == 400 and js["code"] == "nombre_no_permitido", js
    assert "PruebaDerivar6" in js["message"] and "no cambia el nombre de la sesión" in js["message"]
    assert js["detalle"]["proc_esperado"] == "PruebaDerivar6"
    s = C.SESIONES[sid]
    assert s.proc == "PruebaDerivar6" and s.reescrituras == 0 and s.hashes == {}
    assert not (L["staging"] / "PruebaDerivar4").exists() and not (L["staging"] / "PruebaDerivar6").exists()
    # y con el nombre vigente el mismo flujo sigue
    st, js, _ = _stage(L, sid, proc="PruebaDerivar6", motor="R")
    assert st == 200, js
    assert js["estado"]["proc"] == "PruebaDerivar6"
    msgs = _mensajes(caplog, lambda m: any(x.startswith("[Creador] stage sesion=%s" % sid[:8]) for x in m))
    assert not any("renombrar sesion=%s" % sid[:8] in m for m in msgs)


def test_mezcla_de_nombres_de_archivo_tambien_se_rechaza(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos", proc="PruebaDerivar6", motor="R")
    archivos = L["archivos"]("PruebaDerivar6", "R")
    archivos[2]["nombre"] = "probar_PruebaDerivar4.R"
    st, js, _ = _post(L, "stage", sesion=sid, archivos=archivos)
    assert st == 400 and js["code"] == "nombre_no_permitido"
    assert "probar_PruebaDerivar6.R" in js["message"]
    assert C.SESIONES[sid].proc == "PruebaDerivar6"


def test_el_prompt_declara_el_nombre_vigente_y_los_nombres_descartados(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba", proc="PruebaDerivar4", motor="R")
    _ok(L, "renombrar", sid, proc="PruebaDerivar5")
    t = _prompt(sid)
    assert "nombre_vigente: PruebaDerivar5" in t
    assert "nombres_descartados_en_esta_sesion: PruebaDerivar4" in t
    assert "usr_PruebaDerivar5.R" in t and "probar_PruebaDerivar5.R" in t and "UC_PruebaDerivar5_R.json" in t
    assert "EXACTAMENTE el nombre vigente" in t and "no renombra la sesión" in t
    assert "aplica TODOS los cambios" in t
    assert _ok(L, "renombrar", sid, proc="PruebaDerivar6")["estado"]["nombres_previos"] == ["PruebaDerivar4", "PruebaDerivar5"]


# -- restage identico ---------------------------------------------------------------------------------------

def test_restage_identico_se_informa_y_no_gasta_correccion(creador_live, runner_falso, caplog):
    L = creador_live
    caplog.set_level(logging.INFO)
    sid = L["avanzar"]("prueba", codigo="x = 1\n")
    s = C.SESIONES[sid]
    antes = dict(s.hashes)
    iter_antes = s.iteraciones
    paso = s.paso
    st, js, _ = _stage(L, sid, codigo="x = 1\n")
    assert st == 200, js
    est = js["estado"]
    assert est["stage_identico"] is True
    assert est["iteracion"] == iter_antes and est["paso"] == paso and est["archivos"] == antes
    assert js["sha256"] == antes
    assert "prueba" in est["salidas"] or "archivos" in est["aprobados"]      # no se descartó nada
    # varias veces seguidas no agotan el tope de correcciones
    for _ in range(C.MAX_ITERACIONES + 2):
        st, js, _ = _stage(L, sid, codigo="x = 1\n")
        assert st == 200 and js["estado"]["stage_identico"] is True
    assert C.SESIONES[sid].iteraciones == iter_antes
    assert "AVISO: el último paquete que devolviste era idéntico" in _prompt(sid)
    msgs = _mensajes(caplog, lambda m: any("IDENTICO" in x for x in m))
    assert any("IDENTICO a lo preparado" in m for m in msgs)
    # contenido distinto: cuenta como corrección y el aviso desaparece
    st, js, _ = _stage(L, sid, codigo="x = 2\n")
    assert st == 200 and js["estado"]["stage_identico"] is False and js["estado"]["iteracion"] == iter_antes + 1
    assert "AVISO: el último paquete que devolviste era idéntico" not in _prompt(sid)


def test_restage_identico_pero_con_el_disco_alterado_si_reescribe(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba", codigo="x = 1\n")
    carpeta = C.SESIONES[sid].carpeta
    with open(os.path.join(carpeta, "usr_MiFuncion.py"), "w", encoding="utf-8") as f:
        f.write("# alterado\n")
    st, js, _ = _stage(L, sid, codigo="x = 1\n")
    assert st == 200 and js["estado"]["stage_identico"] is False
    assert open(os.path.join(carpeta, "usr_MiFuncion.py"), encoding="utf-8").read() == "x = 1\n"


def test_el_log_del_stage_trae_los_hashes_nuevos(creador_live, runner_falso, caplog):
    L = creador_live
    caplog.set_level(logging.INFO)
    sid = L["avanzar"]("prueba", codigo="x = 1\n")
    _stage(L, sid, codigo="x = 2\n")
    msgs = _mensajes(caplog, lambda m: any("iteracion=2" in x for x in m))
    linea = [m for m in msgs if "iteracion=2" in m][0]
    assert "nuevos={" in linea and "usr_MiFuncion.py" in linea.split("nuevos=")[1]


# -- salida de la prueba de referencia ----------------------------------------------------------------------

FALLA = "Error en derivar(x): se esperaba 2*x y se obtuvo 3"


def _probar_con_falla(L, sid):
    runner = L  # solo para legibilidad
    r = _ok(L, "archivos", sid)
    st, js, _ = _post(L, "test", sesion=sid, confirmo_codigo=True, sha256={a["nombre"]: a["sha256"] for a in r["archivos"]})
    assert st == 200, js
    return js


def test_aprobar_prueba_fallida_trae_la_salida_en_el_409(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba", codigo="x = 1\n")
    runner_falso["respuestas"]["probar_"] = {"rc": 1, "salida": FALLA, "tiempo_s": 0.01, "agotado": False}
    js = _probar_con_falla(L, sid)
    assert js["ok"] is False
    st, err, _ = _post(L, "aprobar", sesion=sid, paso="prueba")
    assert st == 409 and err["code"] == "prueba_no_ok"
    assert FALLA in err["message"] and "código de salida 1" in err["message"]
    assert err["detalle"]["salida"]["rc"] == 1


def test_aprobar_prueba_no_ejecutada_lo_dice(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba", codigo="x = 1\n")
    st, err, _ = _post(L, "aprobar", sesion=sid, paso="prueba")
    assert st == 409 and err["code"] == "prueba_no_ok" and "no se ejecutó" in err["message"]


def test_la_falla_sobrevive_al_restage_y_al_renombrado_y_llega_al_prompt(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba", proc="PruebaDerivar4", motor="Python", codigo="x = 1\n")
    runner_falso["respuestas"]["probar_"] = {"rc": 1, "salida": FALLA, "tiempo_s": 0.01, "agotado": False}
    _probar_con_falla(L, sid)
    est = C.vista(C.SESIONES[sid])
    assert est["ultima_falla"]["rc"] == 1 and FALLA in est["ultima_falla"]["salida"] and est["ultima_falla"]["paso"] == "prueba"
    # restage con codigo nuevo: la salida vigente se borra, la ultima falla no
    st, js, _ = _stage(L, sid, proc="PruebaDerivar4", codigo="x = 2\n")
    assert st == 200 and "prueba" not in js["estado"]["salidas"]
    assert FALLA in js["estado"]["ultima_falla"]["salida"]
    # y despues de renombrar tambien
    js = _ok(L, "renombrar", sid, proc="PruebaDerivar5")
    assert FALLA in js["estado"]["ultima_falla"]["salida"]
    t = _prompt(sid)
    assert "ÚLTIMA FALLA DE LA PRUEBA DE REFERENCIA" in t and FALLA in t and "PruebaDerivar4" in t
    assert "<<<DATOS_NO_CONFIABLES" in t.split("ÚLTIMA FALLA")[1].split("##")[0]


def test_una_prueba_exitosa_borra_la_falla(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba", codigo="x = 1\n")
    runner_falso["respuestas"]["probar_"] = {"rc": 1, "salida": FALLA, "tiempo_s": 0.01, "agotado": False}
    _probar_con_falla(L, sid)
    _stage(L, sid, codigo="x = 3\n")
    _ok(L, "archivos", sid)
    _ok(L, "aprobar", sid, paso="archivos")
    runner_falso["respuestas"].clear()
    _probar_con_falla(L, sid)
    assert C.vista(C.SESIONES[sid])["ultima_falla"] is None
    assert "ÚLTIMA FALLA" not in _prompt(sid)


# -- contexto del prompt ---------------------------------------------------------------------------------------

def test_el_prompt_trae_paso_nombre_pedido_y_resumen_de_archivos_con_hashes(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("prueba", proc="PruebaDerivar6", motor="Python", codigo="x = 1\n")
    s = C.SESIONES[sid]
    t = _prompt(sid)
    assert "paso_actual: prueba" in t and "nombre: PruebaDerivar6" in t and "motor: Python" in t
    assert "RESUMEN DE LOS ARCHIVOS PREPARADOS (iteración 1)" in t
    for nombre, h in s.hashes.items():
        assert re.search(r"- %s: \d+ bytes, \d+ líneas, sha256 %s" % (re.escape(nombre), h[:8]), t), nombre
    assert "PEDIDO Y FIRMA APROBADOS" in t and "Una funcion de prueba" in t
    # el pedido va como dato no confiable
    assert "<<<DATOS_NO_CONFIABLES" in t.split("PEDIDO Y FIRMA APROBADOS")[1].split("##")[0]


def test_las_reglas_de_ubicacion_estan_en_el_prompt(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    t = _prompt(sid)
    assert "«Preparar archivos»" in t and "NEVEN-funciones" in t and "<nombre>" in t
    assert "Nunca digas que están «en functions»" in t
    assert "ni tildes" in t or "sin tildes" in t         # la regla D sigue presente


def test_el_preambulo_ya_no_promete_renombrar_por_el_paquete():
    t = open(os.path.join(_PROMPTS, "creador_funciones.txt"), encoding="utf-8").read()
    assert "el panel lo aplica cuando tu bloque trae un nombre distinto" not in t
    assert "el servidor lo rechaza y no renombra la sesión" in t


# -- cliente: el historial viaja por sesion --------------------------------------------------------------------

def test_taskpane_solo_envia_la_conversacion_de_la_sesion_actual():
    html = open(os.path.join(_SRC, "TaskPane", "taskpane.html"), encoding="utf-8").read()
    assert "_aiState.creadorDesde = _aiState.messages.length" in html
    assert "payload.messages = _aiState.messages.slice(Math.min(_aiState.creadorDesde" in html
    assert "i >= (_aiState.creadorDesde || 0)" in html
    assert re.search(r"creador-funciones\.js\?v=20261222nombre", html)
