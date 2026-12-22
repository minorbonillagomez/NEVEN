# NEVEN - Creador de funciones: regresion v2 del paso 5 (21-12, segundo reporte).
# El chat del asistente corrompia el bloque neven-funcion-paquete (ver tests/js/creador_funciones_check.js) y
# el SKILL, escrito para un agente con herramientas, hacia que el modelo dijera haber escrito archivos.
# Aqui: el chat del asistente SIEMPRE lleva las instrucciones del creador, la respuesta se clasifica y se
# registra, el stage crea la carpeta de preparacion y los endpoints del creador dejan rastro en el log.
import json
import logging
import os
import time
import threading
import creador_funciones as C
BLOQUE_OK = {"proc": "MiFuncion", "motor": "Python", "descripcion": "x", "archivos": [
    {"nombre": "usr_MiFuncion.py", "contenido": "def f():\n    return 1\n"},
    {"nombre": "UC_MiFuncion_Python.json", "contenido": "{}"},
    {"nombre": "probar_MiFuncion.py", "contenido": "print(1)\n"}]}
def _mensajes(caplog, hasta=None):
    """El servidor registra DESPUES de responder: se espera un instante a que el hilo escriba la linea."""
    for _ in range(40):
        msgs = [r.getMessage() for r in caplog.records]
        if hasta is None or hasta(msgs):
            return msgs
        time.sleep(0.05)
    return [r.getMessage() for r in caplog.records]
def _chat(L, sid):
    return L["req"]("POST", "/api/ai/chat", {"messages": [{"role": "user", "content": "dame los archivos"}],
                                             "creador_sesion": sid})
def test_chat_del_asistente_lleva_preambulo_skill_y_anexo(creador_live, fake_llm, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    st, _, _ = _chat(L, sid)
    assert st == 200
    sistema = fake_llm["cuerpos"][-1]["json"]["messages"][0]["content"]
    assert "neven-funcion-paquete" in sistema and "No termines con una pregunta" in sistema   # preambulo
    assert "## SKILL: neven-crear-funcion" in sistema                                           # SKILL completo
    assert sistema.rstrip().endswith(C.ANEXO_MODO_PANEL.rstrip())                              # anexo al final
    assert "paso_actual: archivos" in sistema
    # el anexo va DESPUES del SKILL (recencia): lo que el SKILL dice de escribir carpetas queda desautorizado
    assert sistema.index("## ANEXO DEL MODO PANEL") > sistema.index("## SKILL: neven-crear-funcion")
def test_anexo_y_preambulo_estan_aunque_falte_el_archivo_de_prompts(tmp_path):
    C.reiniciar_sesiones()
    s = C.iniciar(False, None)
    t = C.componer_prompt_creacion(s, str(tmp_path / "no_existe"), "", {})
    assert t.startswith(C.PREAMBULO_RESPALDO) and C.ANEXO_MODO_PANEL in t
    C.reiniciar_sesiones()
def test_chat_sin_sesion_no_es_modo_creacion_y_se_registra(creador_live, fake_llm, caplog):
    L = creador_live
    with caplog.at_level(logging.INFO, logger="NEVEN.HTTP"):
        st, _, _ = L["req"]("POST", "/api/ai/chat", {"messages": [{"role": "user", "content": "hola"}]})
    assert st == 200
    assert "ANEXO DEL MODO PANEL" not in fake_llm["cuerpos"][-1]["json"]["messages"][0]["content"]
    assert any("[Chat] modo=general" in r.getMessage() for r in caplog.records)
def test_respuesta_se_clasifica_y_se_registra(creador_live, fake_llm, runner_falso, caplog):
    L = creador_live
    sid = L["avanzar"]("archivos")
    casos = [("Escribi los archivos en C:\\Users\\x\\NEVEN-funciones\\Derivar.", "sin_bloque"),
             ("```neven-funcion-paquete\n{\"proc\": \"X\", \"archivos\": [\n```", "invalido"),
             ("Listo:\n```neven-funcion-paquete\n" + json.dumps(BLOQUE_OK) + "\n```", "ok")]
    with caplog.at_level(logging.INFO, logger="NEVEN.HTTP"):
        for texto, esperado in casos:
            fake_llm["reply"] = texto
            st, js, _ = _chat(L, sid)
            assert st == 200 and "bloque_paquete" not in js["creador"]      # el contrato de la respuesta no cambia
            assert any(("bloque_paquete=" + esperado) in m for m in _mensajes(caplog, lambda ms: any(("bloque_paquete=" + esperado) in x for x in ms)))
    msgs = [r.getMessage() for r in caplog.records]
    assert any("[Creador] prompt de creacion" in m and "anexo=si" in m for m in msgs)
    assert any("[Chat] modo=creacion" in m for m in msgs)
def test_stage_crea_la_carpeta_de_preparacion_y_se_registra(creador_live, runner_falso, caplog):
    L = creador_live
    assert not L["staging"].exists()                       # como en el equipo del autor: no existe de antemano
    sid = L["avanzar"]("archivos")
    with caplog.at_level(logging.INFO, logger="NEVEN.HTTP"):
        st, js, _ = L["req"]("POST", "/api/creador/stage", {"sesion": sid, "archivos": L["archivos"]("MiFuncion", "Python")})
    assert st == 200, js
    assert L["staging"].is_dir() and os.path.isfile(os.path.join(js["carpeta"], "usr_MiFuncion.py"))
    assert os.path.commonpath([str(L["staging"]), js["carpeta"]]) == str(L["staging"])
    msgs = _mensajes(caplog, lambda ms: any(m.startswith("[Creador] stage sesion=" + sid[:8] + " ok") for m in ms))
    assert any(m.startswith("[Creador] stage: 3 archivos en ") for m in msgs)
    assert any(m.startswith("[Creador] stage sesion=" + sid[:8] + " ok") for m in msgs)
def test_aprobar_y_cancelar_dejan_rastro_sin_filtrar_el_id_completo(creador_live, runner_falso, caplog):
    L = creador_live
    with caplog.at_level(logging.INFO, logger="NEVEN.HTTP"):
        sid = L["avanzar"]("nombre")
        L["req"]("POST", "/api/creador/aprobar", {"sesion": sid, "paso": "archivos"})        # fuera de orden
        assert L["req"]("POST", "/api/creador/cancelar", {"sesion": sid})[0] == 200
        assert L["req"]("POST", "/api/creador/cancelar", {"sesion": sid})[0] == 404
    msgs = [m for m in _mensajes(caplog, lambda ms: sum("cancelar sesion=" in m for m in ms) >= 2) if "[Creador]" in m]
    assert any(m.startswith("[Creador] aprobar sesion=%s rechazado: 409 paso_fuera_de_orden" % sid[:8]) for m in msgs)
    assert any(m.startswith("[Creador] cancelar sesion=%s ok" % sid[:8]) for m in msgs)
    assert any(m.startswith("[Creador] cancelar sesion=%s rechazado: 404 sesion_desconocida" % sid[:8]) for m in msgs)
    assert not any(sid in m for m in msgs)                 # solo los 8 primeros caracteres
def test_flujo_completo_respuesta_con_bloque_luego_stage_y_ver_codigo(creador_live, fake_llm, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    bloque = dict(BLOQUE_OK, archivos=L["archivos"]("MiFuncion", "Python"))
    fake_llm["reply"] = "Aqui va:\n```neven-funcion-paquete\n" + json.dumps(bloque) + "\n```"
    st, js, _ = _chat(L, sid)
    assert js["reply"].startswith("Aqui va:")
    paquete = json.loads(js["reply"].split("```neven-funcion-paquete\n")[1].split("\n```")[0])
    st, js, _ = L["req"]("POST", "/api/creador/stage", {"sesion": sid, "archivos": paquete["archivos"]})
    assert st == 200, js
    assert os.path.isdir(js["carpeta"])
    st, js, _ = L["req"]("POST", "/api/creador/archivos", {"sesion": sid})
    assert st == 200 and len(js["archivos"]) == 3