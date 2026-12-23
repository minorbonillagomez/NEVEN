# NEVEN - FEAT-004: el servidor atiende cada conexion en su hilo, pero el estado compartido sigue
# protegido (una ruta a la vez) salvo /health y /api/ai/chat. Servidor real, LLM falso y lento.
import json
import threading
import time

import pytest

LENTO_S = 1.5


class _Resp:
    status_code = 200

    def __init__(self, reply):
        self.text = json.dumps({"choices": [{"message": {"content": reply}}]})

    def json(self):
        return json.loads(self.text)


@pytest.fixture
def llm_lento(monkeypatch):
    """requests.post tarda LENTO_S segundos (simula un modelo lento) y avisa cuando empieza."""
    import requests
    estado = {"empezo": threading.Event(), "llamadas": 0}

    def _post(url, headers=None, data=None, timeout=None, **kw):
        estado["llamadas"] += 1
        estado["empezo"].set()
        time.sleep(LENTO_S)
        return _Resp("Respuesta lenta.")
    monkeypatch.setattr(requests, "post", _post)
    return estado


def _chat_en_hilo(L, resultado):
    def run():
        t0 = time.time()
        resultado["resp"] = L["req"]("POST", "/api/ai/chat",
                                     {"messages": [{"role": "user", "content": "hola"}]})
        resultado["seg"] = time.time() - t0
    hilo = threading.Thread(target=run, daemon=True)
    hilo.start()
    return hilo


def test_health_responde_con_un_chat_lento_en_curso(creador_live, llm_lento):
    L = creador_live
    resultado = {}
    hilo = _chat_en_hilo(L, resultado)
    assert llm_lento["empezo"].wait(10), "el chat no llego al LLM falso"
    t0 = time.time()
    st, js, _ = L["req"]("GET", "/health", token_ok=False)
    seg_health = time.time() - t0
    assert st == 200 and js["status"] == "ok"
    assert seg_health < LENTO_S / 2, "/health tardo %.2f s con un chat en curso" % seg_health
    hilo.join(30)
    st, js, _ = resultado["resp"]
    assert st == 200 and js["status"] == "ok" and js["reply"] == "Respuesta lenta."
    assert resultado["seg"] >= LENTO_S * 0.9


def test_las_rutas_del_creador_no_esperan_al_chat(creador_live, llm_lento):
    L = creador_live
    resultado = {}
    hilo = _chat_en_hilo(L, resultado)
    assert llm_lento["empezo"].wait(10)
    t0 = time.time()
    st, js, _ = L["req"]("GET", "/api/creador/info", token_ok=False)
    seg = time.time() - t0
    assert st == 200 and "pasos" in js
    assert seg < LENTO_S / 2, "creador/info tardo %.2f s con un chat en curso" % seg
    hilo.join(30)


def test_las_rutas_con_estado_compartido_siguen_de_a_una(creador_live, monkeypatch):
    """Las rutas sin auditar (fuera de _RUTAS_RECURSOS) nunca se ejecutan a la vez (candado global)."""
    L = creador_live
    srv = L["srv"]
    dentro = {"ahora": 0, "maximo": 0}
    candado = threading.Lock()

    def lenta(self):
        with candado:
            dentro["ahora"] += 1
            dentro["maximo"] = max(dentro["maximo"], dentro["ahora"])
        time.sleep(0.25)
        with candado:
            dentro["ahora"] -= 1
        self._send_json({"status": "ok", "functions": []})
    monkeypatch.setattr(srv.NEVENHandler, "_handle_ayuda_funciones", lenta)
    hilos = [threading.Thread(target=lambda: L["req"]("GET", "/api/ayuda/funciones", token_ok=False), daemon=True)
             for _ in range(4)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(30)
    assert dentro["maximo"] == 1, "se ejecutaron %d a la vez" % dentro["maximo"]


def test_la_peticion_sin_turno_recibe_503_y_no_cuelga(creador_live, monkeypatch):
    L = creador_live
    srv = L["srv"]
    monkeypatch.setattr(srv, "_ESPERA_CANDADO_S", 0.3)
    srv._ESTADO_LOCK.acquire()          # simula otra peticion en curso (este hilo es distinto del servidor)
    try:
        t0 = time.time()
        st, js, _ = L["req"]("GET", "/api/ayuda/funciones", token_ok=False)
        assert st == 503 and time.time() - t0 < 5
        st, js, _ = L["req"]("GET", "/health", token_ok=False)   # /health no usa el candado
        assert st == 200
    finally:
        srv._ESTADO_LOCK.release()


def test_el_servidor_usa_hilos():
    import inspect
    import importlib.util
    import os
    src = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "startup", "neven_http_server.py"))
    with open(src, "r", encoding="utf-8") as f:
        texto = f.read()
    assert "_StudioServer(('127.0.0.1', port), NEVENHandler)" in texto
    assert "class _StudioServer(ThreadingHTTPServer)" in texto
    assert "'api/ai/chat': ()," in texto
