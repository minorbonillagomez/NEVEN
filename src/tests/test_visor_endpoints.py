# NEVEN - Visor de graficos (D11): endpoints de solo lectura sobre bridge/visor.
# Arranca el servidor REAL en un puerto libre (como test_sec_01_03_http_security.py).
import http.client
import importlib.util
import json
import os
import socket
import tempfile
import pytest

_SRC = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
os.environ["NEVEN_LOG_DIR"] = tempfile.mkdtemp(prefix="neven_test_log_")
SERVER = os.path.join(_SRC, "startup", "neven_http_server.py")


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _env(clave, valor="<neven-plotly>e30=</neven-plotly>", tipo="plotly", actualizado="2026-12-02T12:00:00Z", titulo="T"):
    return {"v": 1, "clave": clave, "titulo": titulo, "motor": "R", "proc": clave.split(".")[1],
            "tipo": tipo, "hash": "0" * 32, "actualizado": actualizado, "valor": valor}


@pytest.fixture(scope="module")
def live(tmp_path_factory):
    spec = importlib.util.spec_from_file_location("srv_visor", SERVER)
    srv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(srv)
    root = tmp_path_factory.mktemp("visor")
    (root / "functions").mkdir()
    static_dir = root / "static"
    static_dir.mkdir()
    (static_dir / "taskpane.html").write_text("<html><head></head><body>x</body></html>", encoding="utf-8")
    vdir = root / "bridge" / "visor"
    token_file = root / "session.token"
    port = _free_port()
    cfg = srv.DEFAULT_CONFIG.copy()
    cfg.update({"port": port, "fallbackPort": _free_port(), "staticDir": str(static_dir),
                "functionsDir": str(root / "functions"), "tokenFile": str(token_file)})
    result = srv.start_server(cfg)
    assert result is not None
    _, bound = result
    yield {"srv": srv, "port": bound, "vdir": vdir, "root": root}
    srv.stop_server()


def _get(live, path, host=None):
    conn = http.client.HTTPConnection("127.0.0.1", live["port"], timeout=10)
    conn.putrequest("GET", path, skip_host=host is not None)
    if host is not None:
        conn.putheader("Host", host)
    conn.endheaders()
    resp = conn.getresponse()
    raw = resp.read()
    hdrs = {k.lower(): v for k, v in resp.getheaders()}
    conn.close()
    return resp.status, hdrs, raw


def _clean(live):
    vdir = live["vdir"]
    if vdir.exists():
        for f in vdir.rglob("*"):
            if f.is_file():
                f.unlink()


def test_list_vacio_si_no_existe_el_directorio(live):
    _clean(live)
    status, _, raw = _get(live, "/api/visor/list")
    assert status == 200
    assert json.loads(raw) == {"status": "ok", "items": []}


def test_list_con_dos_claves_sin_valor_y_ordenado(live):
    _clean(live)
    live["vdir"].mkdir(parents=True, exist_ok=True)
    (live["vdir"] / "R.ACP.3.aaaaaaaa.json").write_text(json.dumps(_env("R.ACP.3.aaaaaaaa", actualizado="2026-12-02T10:00:00Z")), encoding="utf-8")
    (live["vdir"] / "R.ACP.12.bbbbbbbb.json").write_text(json.dumps(_env("R.ACP.12.bbbbbbbb", actualizado="2026-12-02T11:00:00Z")), encoding="utf-8")
    status, _, raw = _get(live, "/api/visor/list")
    items = json.loads(raw)["items"]
    assert status == 200
    assert [i["clave"] for i in items] == ["R.ACP.12.bbbbbbbb", "R.ACP.3.aaaaaaaa"]
    assert all("valor" not in i for i in items)
    assert items[0]["bytes"] == len("<neven-plotly>e30=</neven-plotly>")
    assert items[0]["hash"] == "0" * 32


def test_list_ignora_tmp_y_omite_json_corrupto(live):
    _clean(live)
    live["vdir"].mkdir(parents=True, exist_ok=True)
    (live["vdir"] / "R.X.1.json").write_text(json.dumps(_env("R.X.1")), encoding="utf-8")
    (live["vdir"] / "R.Y.1.json.tmp").write_text(json.dumps(_env("R.Y.1")), encoding="utf-8")
    (live["vdir"] / "R.Z.1.json").write_text("{esto no es json", encoding="utf-8")
    status, _, raw = _get(live, "/api/visor/list")
    assert status == 200
    assert [i["clave"] for i in json.loads(raw)["items"]] == ["R.X.1"]


def test_get_valido_devuelve_la_envoltura_completa(live):
    _clean(live)
    live["vdir"].mkdir(parents=True, exist_ok=True)
    (live["vdir"] / "R.ACP.12.bbbbbbbb.json").write_text(json.dumps(_env("R.ACP.12.bbbbbbbb", valor="<h1>\u00f1</h1>", tipo="html")), encoding="utf-8")
    status, _, raw = _get(live, "/api/visor/get?clave=R.ACP.12.bbbbbbbb")
    body = json.loads(raw)
    assert status == 200
    assert body["data"]["valor"] == "<h1>\u00f1</h1>"
    assert body["data"]["tipo"] == "html"


@pytest.mark.parametrize("clave", ["..%2F..%2Fsession.token", "%2e%2e%2fsession", "R..X", "a" * 121, "a%5Cb", "con%20espacio"])
def test_get_rechaza_claves_invalidas(live, clave):
    status, _, raw = _get(live, "/api/visor/get?clave=" + clave)
    assert status == 400, raw
    assert json.loads(raw)["status"] == "error"


def test_get_sin_clave_400_e_inexistente_404(live):
    assert _get(live, "/api/visor/get")[0] == 400
    assert _get(live, "/api/visor/get?clave=R.NoExiste.1")[0] == 404


def test_get_json_corrupto_da_500(live):
    _clean(live)
    live["vdir"].mkdir(parents=True, exist_ok=True)
    (live["vdir"] / "R.Roto.1.json").write_text("{no json", encoding="utf-8")
    assert _get(live, "/api/visor/get?clave=R.Roto.1")[0] == 500


def test_file_solo_sirve_desde_files(live):
    _clean(live)
    (live["vdir"] / "files").mkdir(parents=True, exist_ok=True)
    (live["vdir"] / "files" / "R.Doc.1.pdf").write_bytes(b"%PDF-1.4 prueba")
    # un pdf fuera de files/ no se sirve
    (live["vdir"] / "R.Fuera.1.pdf").write_bytes(b"%PDF-1.4 fuera")
    status, hdrs, raw = _get(live, "/api/visor/file?clave=R.Doc.1")
    assert status == 200
    assert hdrs["content-type"] == "application/pdf"
    assert raw == b"%PDF-1.4 prueba"
    assert _get(live, "/api/visor/file?clave=R.Fuera.1")[0] == 404
    assert _get(live, "/api/visor/file?clave=..%2FR.Fuera.1")[0] == 400


def test_host_no_local_rechazado(live):
    for path in ("/api/visor/list", "/api/visor/get?clave=R.X.1", "/api/visor/file?clave=R.X.1"):
        status, _, raw = _get(live, path, host="evil.example.com")
        assert status == 403
        assert json.loads(raw)["code"] == "forbidden_origin"
