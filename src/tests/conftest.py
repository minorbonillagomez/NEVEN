"""Fixtures compartidas de los tests del creador de funciones y de la sandbox HTTP.

Arrancan el servidor REAL (src/startup/neven_http_server.py) en un puerto libre,
con un motor falso (_FakePipe), un LLM falso (requests.post parcheado) y todas las
rutas en una carpeta temporal. Nunca tocan C:\\NEVEN, Studio, Excel ni la nube.
"""
import http.client
import importlib.util
import json
import os
import socket
import sys

import pytest

_SRC = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class FakePipe:
    """Motor falso: registra el codigo recibido y devuelve un escalar."""
    calls = []
    error = Exception

    def send_code(self, lines, wait=True):
        FakePipe.calls.append(list(lines))
        raise FakePipe.error("fake engine")

    def close(self):
        pass

    @classmethod
    def usuario(cls):
        """Llamadas que NO son sondeos del Package Manager Service (hilo de fondo del servidor)."""
        return [c for c in cls.calls if not any(("find_package(" in x or "Pkg.add" in x) for x in c)]


class FakeResp:
    status_code = 200

    def __init__(self, reply):
        self._reply = reply
        self.text = json.dumps({"choices": [{"message": {"content": reply}}]})

    def json(self):
        return json.loads(self.text)


def archivos_validos(proc="MiFuncion", motor="Python", codigo=None):
    ext = {"R": ".R", "Julia": ".jl", "Python": ".py"}[motor]
    sidecar = {"id": "UC_%s_%s" % (proc, motor), "family": "UC", "family_label": "Mis Funciones",
               "name": proc, "description": "Prueba. Llamada: =P.%s(A1:B2)." % proc,
               "languages": [motor.lower()], "function_name": proc, "function_name_xll": proc,
               "file": "usr_%s%s" % (proc, ext), "categoria": "An\u00e1lisis de datos",
               "tipo_outputs": [{"id": 0, "label": "Ayuda: salidas disponibles"}]}
    return [{"nombre": "usr_%s%s" % (proc, ext), "contenido": codigo or "# codigo de la funcion\n"},
            {"nombre": "UC_%s_%s.json" % (proc, motor), "contenido": json.dumps(sidecar, ensure_ascii=False)},
            {"nombre": "probar_%s%s" % (proc, ext), "contenido": "# prueba\n"}]


@pytest.fixture(scope="session")
def creador_srv_mod():
    path = os.path.join(_SRC, "startup", "neven_http_server.py")
    spec = importlib.util.spec_from_file_location("srv_creador_tests", path)
    srv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(srv)
    FakePipe.error = srv._PipeClientError
    return srv


@pytest.fixture
def creador_live(creador_srv_mod, tmp_path, monkeypatch):
    import creador_funciones
    import skill_loader
    srv = creador_srv_mod
    monkeypatch.setattr(skill_loader, "SKILLS_DIR", os.path.join(_SRC, "skills"))
    monkeypatch.setattr(srv, "_CONFIG_MANAGER_AVAILABLE", False)
    monkeypatch.delenv("NEVEN_STAGING_ROOT", raising=False)
    creador_funciones.reiniciar_sesiones()
    FakePipe.calls = []

    srv_dir = tmp_path / "srv"
    functions_dir = srv_dir / "functions"
    functions_dir.mkdir(parents=True)
    static_dir = srv_dir / "static"
    static_dir.mkdir()
    (static_dir / "taskpane.html").write_text("<html><head></head><body>x</body></html>", encoding="utf-8")
    staging = tmp_path / "NEVEN-funciones"
    token_file = tmp_path / "session.token"
    cfg_path = tmp_path / "neven-config.json"

    def set_perfil(provider="lmstudio", endpoint="http://localhost:1234/v1/chat/completions",
                   model="local-model", max_tokens=1000, timeout=60):
        cfg_path.write_text(json.dumps({
            "AI": {"enabled": True, "endpoint": endpoint, "model": model, "maxTokens": max_tokens,
                   "temperature": 0.3, "timeout": timeout, "apiKey": "clave-falsa-de-prueba",
                   "provider": provider},
            "prompts": {"prompts_directory": os.path.join(_SRC, "Install", "prompts")},
        }), encoding="utf-8")

    set_perfil()
    port = _free_port()
    cfg = srv.DEFAULT_CONFIG.copy()
    cfg.update({"port": port, "fallbackPort": _free_port(), "staticDir": str(static_dir),
                "functionsDir": str(functions_dir), "tokenFile": str(token_file),
                "stagingRoot": str(staging), "creadorFunciones": True,
                "pipe_client_factory": {"python": FakePipe, "r": FakePipe, "julia": FakePipe}})
    srv._rate_limiter.requests.clear()
    result = srv.start_server(cfg)
    assert result is not None
    _, bound = result
    token = token_file.read_text(encoding="utf-8")

    def req(method, path, body=None, token_ok=True, headers=None, host=None):
        srv._rate_limiter.requests.clear()      # las pruebas hacen muchas peticiones seguidas
        h = dict(headers or {})
        if token_ok:
            h["X-NEVEN-Token"] = token
        conn = http.client.HTTPConnection("127.0.0.1", bound, timeout=30)
        conn.putrequest(method, path, skip_host=host is not None)
        if host is not None:
            conn.putheader("Host", host)
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            h["Content-Type"] = "application/json"
            h["Content-Length"] = str(len(data))
        for k, v in h.items():
            conn.putheader(k, v)
        conn.endheaders(data)
        resp = conn.getresponse()
        raw = resp.read()
        hdrs = {k.lower(): v for k, v in resp.getheaders()}
        conn.close()
        try:
            js = json.loads(raw) if raw else None
        except ValueError:
            js = None
        return resp.status, js, hdrs

    ORDEN = ["pedido", "nombre", "librerias", "firma", "archivos", "prueba", "verificacion", "instalacion"]

    def avanzar(hasta, proc="MiFuncion", motor="Python", acepta_nube=True, codigo=None):
        """Recorre el flujo por HTTP (con el RUNNER falso del test) hasta dejar la sesion en el paso *hasta*."""
        st, js, _ = req("POST", "/api/creador/iniciar", {"acepta_nube": acepta_nube})
        assert st == 200, js
        sid = js["estado"]["sesion"]

        def ok(accion, **cuerpo):
            cuerpo["sesion"] = sid
            st, js2, _ = req("POST", "/api/creador/" + accion, cuerpo)
            assert st == 200, (accion, js2)
            return js2

        def llegado(p):
            return ORDEN.index(hasta) <= ORDEN.index(p)

        if llegado("pedido"):
            return sid
        ok("aprobar", paso="pedido", texto="Una funcion de prueba")
        if llegado("nombre"):
            return sid
        ok("nombre", proc=proc)
        ok("aprobar", paso="nombre")
        if llegado("librerias"):
            return sid
        ok("entorno", paquetes=[])
        ok("aprobar", paso="librerias")
        if llegado("firma"):
            return sid
        ok("aprobar", paso="firma", motor=motor, firma="f(x) -> y")
        if llegado("archivos"):
            return sid
        ok("stage", archivos=archivos_validos(proc, motor, codigo))
        r = ok("archivos")
        ok("aprobar", paso="archivos")
        if llegado("prueba"):
            return sid
        ok("test", confirmo_codigo=True, sha256={a["nombre"]: a["sha256"] for a in r["archivos"]})
        ok("aprobar", paso="prueba")
        if llegado("verificacion"):
            return sid
        ok("verify")
        ok("aprobar", paso="verificacion")
        return sid

    yield {"srv": srv, "port": bound, "req": req, "avanzar": avanzar, "archivos": archivos_validos, "functions": functions_dir, "static": static_dir,
           "bridge": srv_dir / "bridge", "staging": staging, "base": srv_dir, "token": token,
           "set_perfil": set_perfil, "cfg_path": cfg_path, "tmp": tmp_path,
           "src": _SRC, "pipe": FakePipe}
    srv.stop_server()
    creador_funciones.reiniciar_sesiones()


@pytest.fixture
def fake_llm(monkeypatch):
    """Reemplaza requests.post: captura el JSON enviado y responde con un texto fijo."""
    import requests
    estado = {"cuerpos": [], "reply": "Respuesta simulada.", "llamadas": 0}

    def _post(url, headers=None, data=None, timeout=None, **kw):
        estado["llamadas"] += 1
        estado["cuerpos"].append({"url": url, "json": json.loads(data.decode("utf-8")), "timeout": timeout})
        return FakeResp(estado["reply"])

    monkeypatch.setattr(requests, "post", _post)
    return estado


@pytest.fixture
def runner_falso(monkeypatch):
    """Reemplaza creador_funciones.RUNNER; registra cada llamada y devuelve respuestas por script."""
    import creador_funciones
    estado = {"llamadas": [], "respuestas": {}, "defecto": {"rc": 0, "salida": "OK", "tiempo_s": 0.01,
                                                              "agotado": False}}

    def _run(args, cwd=None, timeout=60, env=None):
        estado["llamadas"].append({"args": args, "cwd": cwd, "timeout": timeout, "env": env})
        for clave, resp in estado["respuestas"].items():
            if any(clave in a for a in args):
                return dict(resp)
        return dict(estado["defecto"])

    monkeypatch.setattr(creador_funciones, "RUNNER", _run)
    return estado
