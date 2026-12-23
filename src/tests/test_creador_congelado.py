# NEVEN - Interruptor TaskPane.creadorFunciones: el asistente "Crear funcion NEVEN" congelado (false, por defecto)
# o activo (true). Servidor real, motor falso y LLM falso. Las pruebas del creador corren con el interruptor en true
# (fixture creador_live); aqui se cubren los dos estados.
import importlib.util
import json
import os
import pytest
import creador_funciones as C

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FRASE_BOTON = "Crear funcion NEVEN"


def _arbol(p):
    out = []
    for raiz, _d, archivos in os.walk(str(p)):
        for a in archivos:
            out.append(os.path.relpath(os.path.join(raiz, a), str(p)))
    return sorted(out)


def _congelar(L, monkeypatch):
    monkeypatch.setitem(L["srv"]._config, "creadorFunciones", False)


def _system(fake_llm):
    msgs = fake_llm["cuerpos"][-1]["json"]["messages"]
    return "\n".join(m["content"] for m in msgs if m["role"] == "system")


# ── Interruptor: lectura de la clave ──────────────────────────────────────────
def test_features_refleja_el_interruptor(creador_live, monkeypatch):
    L = creador_live
    st, js, _ = L["req"]("GET", "/api/features")
    assert st == 200 and js["creadorFunciones"] is True
    _congelar(L, monkeypatch)
    st, js, _ = L["req"]("GET", "/api/features")
    assert st == 200 and js["creadorFunciones"] is False


@pytest.mark.parametrize("valor,esperado", [(True, True), (False, False), ("true", False), (1, False), (None, False)])
def test_solo_el_booleano_true_habilita(creador_live, monkeypatch, valor, esperado):
    L = creador_live
    monkeypatch.setitem(L["srv"]._config, "creadorFunciones", valor)
    assert L["srv"]._creador_habilitado() is esperado


@pytest.mark.parametrize("seccion,esperado", [
    ({"creadorFunciones": True}, True), ({"creadorFunciones": False}, False), ({}, False),
    ({"creadorFunciones": "true"}, False), ("no es un dict", False)])
def test_sin_clave_en_config_lee_neven_config_json(creador_live, monkeypatch, seccion, esperado):
    L = creador_live
    srv = L["srv"]
    cfg = dict(srv._config)
    cfg.pop("creadorFunciones")
    monkeypatch.setattr(srv, "_config", cfg)
    (L["base"] / "neven-config.json").write_text(json.dumps({"TaskPane": seccion}), encoding="utf-8")
    assert srv._creador_habilitado() is esperado


def test_sin_clave_y_sin_archivo_queda_congelado(creador_live, monkeypatch):
    L = creador_live
    srv = L["srv"]
    cfg = dict(srv._config)
    cfg.pop("creadorFunciones")
    monkeypatch.setattr(srv, "_config", cfg)
    assert not (L["base"] / "neven-config.json").exists()
    assert srv._creador_habilitado() is False
    (L["base"] / "neven-config.json").write_text("{ no es json", encoding="utf-8")
    assert srv._creador_habilitado() is False
    assert srv.DEFAULT_CONFIG.get("creadorFunciones", False) is False


def test_plantilla_de_config_trae_el_interruptor_en_false():
    with open(os.path.join(_SRC, "Install", "neven-config.template.json"), encoding="utf-8") as fh:
        cfg = json.load(fh)
    assert cfg["TaskPane"]["creadorFunciones"] is False


# ── Congelado: endpoints del creador ──────────────────────────────────────────
ACCIONES = ["iniciar", "aprobar", "nombre", "entorno", "stage", "archivos", "test", "verify", "instalar",
            "rollback", "cualquier-otra"]


@pytest.mark.parametrize("accion", ACCIONES)
def test_congelado_endpoints_responden_403_sin_efectos(creador_live, monkeypatch, runner_falso, accion):
    L = creador_live
    _congelar(L, monkeypatch)
    antes = _arbol(L["tmp"])
    st, js, _ = L["req"]("POST", "/api/creador/" + accion,
                         {"sesion": "x" * 8, "acepta_nube": True, "archivos": L["archivos"]("MiFuncion", "Python"),
                          "proc": "MiFuncion", "id_instalacion": "x", "confirmo_rollback": True})
    assert st == 403 and js["status"] == "error" and js["code"] == "creador_deshabilitado"
    assert "deshabilitado" in js["message"]
    assert _arbol(L["tmp"]) == antes
    assert not C.SESIONES
    assert runner_falso["llamadas"] == []


def test_congelado_info_responde_403(creador_live, monkeypatch):
    L = creador_live
    _congelar(L, monkeypatch)
    st, js, _ = L["req"]("GET", "/api/creador/info")
    assert st == 403 and js["code"] == "creador_deshabilitado"


def test_congelado_el_chat_no_acepta_sesion_de_creador(creador_live, monkeypatch, fake_llm):
    L = creador_live
    sid = L["avanzar"]("pedido")           # sesion creada mientras estaba activo
    _congelar(L, monkeypatch)
    st, js, _ = L["req"]("POST", "/api/ai/chat",
                         {"messages": [{"role": "user", "content": "hola"}], "creador_sesion": sid})
    assert st == 403 and js["code"] == "creador_deshabilitado"
    assert fake_llm["llamadas"] == 0


def test_activo_endpoints_y_chat_de_creador_funcionan(creador_live, fake_llm):
    L = creador_live
    st, js, _ = L["req"]("GET", "/api/creador/info")
    assert st == 200 and js["status"] == "ok"
    sid = L["avanzar"]("pedido")
    st, js, _ = L["req"]("POST", "/api/ai/chat",
                         {"messages": [{"role": "user", "content": "hola"}], "creador_sesion": sid})
    assert st == 200
    assert "neven-crear-funcion" in _system(fake_llm)


# ── Congelado: el agente no ofrece crear funciones; lo demas queda igual ──────
def _chat_general(L):
    return L["req"]("POST", "/api/ai/chat",
                    {"messages": [{"role": "user", "content": "hola"}],
                     "context": "=== DATOS DE EXCEL ===\nA1=1"})   # rama con la pista de ejecucion (_run_hint)


def test_activo_el_prompt_ofrece_el_boton_y_el_skill(creador_live, fake_llm):
    L = creador_live
    st, _, _ = _chat_general(L)
    assert st == 200
    sistema = _system(fake_llm)
    assert _FRASE_BOTON in sistema
    assert "SKILL DISPONIBLE" in sistema and "neven-crear-funcion" in sistema


def test_congelado_el_prompt_no_ofrece_crear_funciones(creador_live, monkeypatch, fake_llm):
    L = creador_live
    _congelar(L, monkeypatch)
    st, _, _ = _chat_general(L)
    assert st == 200                         # el chat general (ontologias, RAG, catalogo) sigue funcionando
    sistema = _system(fake_llm)
    assert _FRASE_BOTON not in sistema and "Crear función NEVEN" not in sistema
    assert "SKILL DISPONIBLE" not in sistema and "neven-crear-funcion" not in sistema
    assert "La creacion de funciones nuevas no esta disponible en Studio" in sistema


def test_congelado_el_chat_sin_contexto_no_anuncia_el_skill(creador_live, monkeypatch, fake_llm):
    L = creador_live
    _congelar(L, monkeypatch)
    st, _, _ = L["req"]("POST", "/api/ai/chat", {"messages": [{"role": "user", "content": "hola"}]})
    assert st == 200
    assert "neven-crear-funcion" not in _system(fake_llm)


def test_catalogo_de_funciones_segun_el_interruptor():
    path = os.path.join(_SRC, "ControlPython", "startup", "catalog_loader.py")
    spec = importlib.util.spec_from_file_location("catalog_loader_congelado", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    activo = mod.build_catalog_prompt_section(creador_habilitado=True)
    congelado = mod.build_catalog_prompt_section()
    assert "Crear función NEVEN" in activo
    assert "Crear función NEVEN" not in congelado
    assert "no propongas crearla" in activo.lower() and "no propongas crearla" in congelado.lower()
    assert "no está disponible en Studio" in congelado


def test_prompt_del_consultor_excel_de_agentservice_segun_el_interruptor(monkeypatch):
    pytest.importorskip("fastapi")
    path = os.path.join(_SRC, "AgentService", "neven_ai_service.py")
    spec = importlib.util.spec_from_file_location("neven_ai_service_congelado", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "_config", {"TaskPane": {"creadorFunciones": True}})
    activo = mod._build_excel_consultant_prompt("ctx")
    monkeypatch.setattr(mod, "_config", {})
    congelado = mod._build_excel_consultant_prompt("ctx")
    assert "Creación de funciones" in activo and "6. **Expansión" in activo
    assert "Creación de funciones" not in congelado
    assert "5. **Expansión de conocimiento**" in congelado and "6. **Expansión" not in congelado
    assert "Auditoría" in congelado and "Base de conocimiento" in congelado   # ontologias intactas


# ── Frontend: panel y tarjetas solo con el interruptor ────────────────────────
def test_taskpane_oculta_el_panel_hasta_que_el_servidor_lo_habilita():
    with open(os.path.join(_SRC, "TaskPane", "taskpane.html"), encoding="utf-8") as fh:
        html = fh.read()
    assert 'id="ai-creador-card" style="display:none"' in html
    assert "/api/features" in html and "creadorFunciones" in html
    assert "window.NEVENCreador && window._aiCreadorHabilitado" in html
    # la unica creacion del panel esta dentro de _aiCreadorIniciar, que solo corre con el interruptor en true
    assert html.count("NEVENCreador.crearPanel(") == 1
    ini = html.index("var _aiCreadorIniciar")
    assert ini < html.index("NEVENCreador.crearPanel(") < html.index("/api/features")


# ── config_manager conserva la clave al guardar ───────────────────────────────
def test_config_manager_conserva_creador_funciones(tmp_path):
    path = os.path.join(_SRC, "ControlPython", "startup", "config_manager.py")
    spec = importlib.util.spec_from_file_location("config_manager_congelado", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cfg = tmp_path / "neven-config.json"
    cfg.write_text(json.dumps({"config_version": 2, "TaskPane": {"port": 5555, "creadorFunciones": False}}),
                   encoding="utf-8")
    mgr = mod.ConfigManager(str(cfg))
    mgr.load()
    assert mgr.save()
    assert json.loads(cfg.read_text(encoding="utf-8"))["TaskPane"]["creadorFunciones"] is False
