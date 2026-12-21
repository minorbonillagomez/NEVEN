# NEVEN - Creador de funciones: regresion del paso 5 atascado (21-12).
# El agente contesto con una pregunta en prosa y sin bloque neven-funcion-paquete; el panel dejaba
# botones sin efecto. Servidor real, motor falso, LLM falso. La parte de interfaz esta en
# tests/js/creador_funciones_check.js (casos "paso 5" y "Cancelar siempre funciona").
import json
import os
import creador_funciones as C


def _post(L, accion, **cuerpo):
    return L["req"]("POST", "/api/creador/" + accion, cuerpo)


def _chat(L, **extra):
    cuerpo = {"messages": [{"role": "user", "content": "quiero una funcion"}]}
    cuerpo.update(extra)
    return L["req"]("POST", "/api/ai/chat", cuerpo)


def _texto_sistema(fake_llm):
    return fake_llm["cuerpos"][-1]["json"]["messages"][0]["content"]

def test_prompt_exige_el_bloque_en_la_misma_respuesta(creador_live, fake_llm, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    st, _, _ = _chat(L, creador_sesion=sid)
    assert st == 200
    c = _texto_sistema(fake_llm)
    assert "No termines con una pregunta" in c and "neven-funcion-paquete" in c
    assert "sin preguntar antes" in C.PREAMBULO_RESPALDO
def test_estado_en_paso_archivos_sin_stage_no_tiene_archivos(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    st, js, _ = _post(L, "archivos", sesion=sid)
    assert st == 409 and js["code"] == "sin_archivos"
    st, js, _ = _post(L, "aprobar", sesion=sid, paso="archivos")
    assert st == 409                                     # nada que aprobar sin archivos preparados
def test_cancelar_dos_veces_da_404_la_segunda_y_no_rompe_el_servidor(creador_live, runner_falso):
    L = creador_live
    sid = L["avanzar"]("archivos")
    assert _post(L, "cancelar", sesion=sid)[0] == 200
    st, js, _ = _post(L, "cancelar", sesion=sid)
    assert st == 404 and js["code"] == "sesion_desconocida"   # el panel limpia igual (ver check JS)
    assert L["req"]("GET", "/api/creador/info")[0] == 200