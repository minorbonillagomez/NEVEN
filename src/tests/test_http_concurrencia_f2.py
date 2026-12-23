# NEVEN - concurrencia del servidor de Studio (fase 4): un chat lento no bloquea al resto, cada motor
# atiende una conversacion a la vez, DuckDB/RAG/sesiones del creador son seguros entre hilos y los
# chequeos de seguridad siguen en pie bajo carga. Servidor real, motores y LLM falsos. No toca
# C:\NEVEN, Studio, Excel ni la nube.
import http.client
import json
import socket
import ssl
import threading
import time

import pytest

LENTO_S = 1.5
RAPIDO_S = 0.75


class _Resp:
    status_code = 200

    def __init__(self, reply):
        self.text = json.dumps({"choices": [{"message": {"content": reply}}]})

    def json(self):
        return json.loads(self.text)


class _RagFalso:
    """Motor RAG falso y rapido (el real tarda segundos en arrancar y no es el objeto de la prueba)."""

    def get_available_languages(self):
        return ["es"]

    def translate_query_for_languages(self, q, langs):
        return q

    def query_with_ontology(self, q, top_k=3):
        return {"results": [], "detected_domains": []}

    def get_stats(self):
        return {"documents": 0}


@pytest.fixture
def rag_falso(creador_live, monkeypatch):
    srv = creador_live["srv"]
    motor = _RagFalso()
    monkeypatch.setattr(srv, "_RAG_AVAILABLE", True)
    monkeypatch.setattr(srv, "_get_rag_engine", lambda: motor)
    return motor


@pytest.fixture
def llm_lento(monkeypatch):
    import requests
    estado = {"empezo": threading.Event(), "llamadas": 0}

    def _post(url, headers=None, data=None, timeout=None, **kw):
        estado["llamadas"] += 1
        estado["empezo"].set()
        time.sleep(LENTO_S)
        return _Resp("Respuesta lenta.")
    monkeypatch.setattr(requests, "post", _post)
    return estado


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def _en_hilos(funciones):
    resultados = [None] * len(funciones)
    errores = []

    def correr(i, f):
        try:
            resultados[i] = f()
        except BaseException as exc:    # noqa: BLE001 - se informa en el hilo principal
            errores.append(exc)
    hilos = [threading.Thread(target=correr, args=(i, f), daemon=True) for i, f in enumerate(funciones)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(60)
    assert not errores, errores
    assert not any(h.is_alive() for h in hilos), "hilos colgados"
    return resultados


def _chat_en_hilo(L):
    res = {}

    def run():
        t0 = time.time()
        res["resp"] = L["req"]("POST", "/api/ai/chat", {"messages": [{"role": "user", "content": "hola"}]})
        res["seg"] = time.time() - t0
    h = threading.Thread(target=run, daemon=True)
    h.start()
    return h, res


def _medir(L, metodo, ruta, **kw):
    t0 = time.time()
    st, js, hd = L["req"](metodo, ruta, **kw)
    return st, js, time.time() - t0


# (a) un chat lento no retrasa las demas rutas -------------------------------------------------------

def test_un_chat_lento_no_retrasa_a_las_rutas_rapidas(creador_live, llm_lento, rag_falso):
    L = creador_live
    h, res = _chat_en_hilo(L)
    assert llm_lento["empezo"].wait(15), "el chat no llego al LLM falso"
    for metodo, ruta, token in (("GET", "/health", False), ("GET", "/api/creador/info", False),
                                ("GET", "/api/config/ai-profiles", False), ("GET", "/api/rag/stats", False),
                                ("GET", "/api/ayuda/funciones", False)):
        st, js, seg = _medir(L, metodo, ruta, token_ok=token)
        assert st in (200, 503), (ruta, st, js)
        assert seg < RAPIDO_S, "%s tardo %.2f s con un chat en curso" % (ruta, seg)
    h.join(30)
    st, js, _ = res["resp"]
    assert st == 200 and js["reply"] == "Respuesta lenta."


# (b) un motor, una conversacion a la vez ------------------------------------------------------------

class _MotorGrabador:
    """send_code registra entradas/salidas: detecta conversaciones entrelazadas en la misma pipe."""

    def __init__(self, error, espera=0.15):
        self.error = error
        self.espera = espera
        self.dentro = 0
        self.maximo = 0
        self.eventos = []
        self.candado = threading.Lock()
        self.en_envio = threading.Event()
        self.suelta = None

    def send_code(self, lines, wait=True):
        codigo = "\n".join(lines)
        if "MARCA" not in codigo:
            raise self.error("sondeo")
        with self.candado:
            self.dentro += 1
            self.maximo = max(self.maximo, self.dentro)
            self.eventos.append(("entra", codigo))
        self.en_envio.set()
        if self.suelta is not None:
            self.suelta.wait(10)
        time.sleep(self.espera)
        with self.candado:
            self.dentro -= 1
            self.eventos.append(("sale", codigo))
        raise self.error("eco:" + codigo)

    def close(self):
        pass

    def connect(self):
        pass


def _instalar_motor(L, lang, motor):
    L["srv"]._config["pipe_client_factory"][lang] = lambda: motor


def test_las_llamadas_al_mismo_motor_se_serializan_sin_entrelazar(creador_live):
    L = creador_live
    motor = _MotorGrabador(L["srv"]._PipeClientError)
    _instalar_motor(L, "python", motor)
    n = 6
    resp = _en_hilos([lambda i=i: L["req"]("POST", "/api/python", {"code": "x = %d  # MARCA%d" % (i, i)})
                      for i in range(n)])
    assert motor.maximo == 1, "se entrelazaron %d conversaciones" % motor.maximo
    ev = motor.eventos
    assert len(ev) == 2 * n
    for k in range(0, len(ev), 2):                      # entra/sale del mismo codigo, siempre por pares
        assert ev[k][0] == "entra" and ev[k + 1] == ("sale", ev[k][1])
    for i, (st, js, _) in enumerate(resp):               # cada llamada recibe SU respuesta
        assert st == 200 and js["message"] == "eco:x = %d  # MARCA%d" % (i, i), (i, js)


def test_motores_distintos_no_se_bloquean_entre_si(creador_live):
    L = creador_live
    err = L["srv"]._PipeClientError
    py = _MotorGrabador(err)
    py.suelta = threading.Event()
    r = _MotorGrabador(err, espera=0)
    _instalar_motor(L, "python", py)
    _instalar_motor(L, "r", r)
    h = threading.Thread(target=lambda: L["req"]("POST", "/api/python", {"code": "x = 1  # MARCA"}), daemon=True)
    h.start()
    assert py.en_envio.wait(10)
    st, js, seg = _medir(L, "POST", "/api/r", body={"code": "x <- 1 # MARCA"})
    assert st == 200 and js["message"].startswith("eco:") and seg < RAPIDO_S, (st, js, seg)
    assert not py.suelta.is_set()                        # python seguia ocupado mientras R respondia
    py.suelta.set()
    h.join(20)


# (c) plazo de espera por un motor ocupado ------------------------------------------------------------

def test_motor_ocupado_responde_503_y_el_resto_sigue_vivo(creador_live, monkeypatch):
    L = creador_live
    srv = L["srv"]
    monkeypatch.setattr(srv, "_ESPERA_MOTOR_EXTRA_S", 0)
    tomado, soltar = threading.Event(), threading.Event()

    def ocupar():
        with srv._tomar(["engine:r"], 5):
            tomado.set()
            soltar.wait(20)
    h = threading.Thread(target=ocupar, daemon=True)
    h.start()
    assert tomado.wait(5)
    try:
        t0 = time.time()
        st, js, _ = L["req"]("POST", "/api/r", {"code": "x <- 1", "timeout_ms": 1000})
        assert st == 503 and js["code"] == "motor_ocupado", (st, js)
        assert time.time() - t0 < 6
        st, js, _ = L["req"]("GET", "/health", token_ok=False)
        assert st == 200
    finally:
        soltar.set()
        h.join(10)
    # el lock se libero: ahora R vuelve a responder (el motor falso del fixture contesta con error 200)
    st, js, _ = L["req"]("POST", "/api/r", {"code": "x <- 1", "timeout_ms": 1000})
    assert st != 503


def test_tomar_respeta_el_orden_global_y_libera_al_vencer(creador_srv_mod):
    srv = creador_srv_mod
    bloqueado, soltar = threading.Event(), threading.Event()

    def ocupar():
        with srv._tomar(["rag"], 5):
            bloqueado.set()
            soltar.wait(10)
    h = threading.Thread(target=ocupar, daemon=True)
    h.start()
    assert bloqueado.wait(5)
    try:
        with pytest.raises(srv._Ocupado):
            with srv._tomar(["config", "rag"], 0.2):    # config se toma primero y debe soltarse
                pass
        assert srv._LOCKS_RECURSO["config"].acquire(timeout=1)
        srv._LOCKS_RECURSO["config"].release()
    finally:
        soltar.set()
        h.join(10)
    assert srv._RANGO_LOCK["estado"] < srv._RANGO_LOCK["config"] < srv._RANGO_LOCK["rag"] \
        < srv._RANGO_LOCK["engine:r"] < srv._RANGO_LOCK["engine:python"] < srv._RANGO_LOCK["engine:julia"]


# (d) DuckDB / DataLab ---------------------------------------------------------------------------------

def test_get_db_crea_una_sola_conexion_entre_hilos(creador_srv_mod):
    pytest.importorskip("duckdb")
    srv = creador_srv_mod
    srv._db = None
    barrera = threading.Barrier(16)

    def tomar():
        barrera.wait(10)
        return id(srv._get_db())
    ids = _en_hilos([tomar] * 16)
    assert len(set(ids)) == 1


def test_duckdb_carga_y_consulta_concurrentes_son_consistentes(creador_live):
    pytest.importorskip("duckdb")
    L = creador_live
    carga = {"columns": ["a"], "types": {"a": "int"}, "data": [[1], [2], [3]]}
    st, js, _ = L["req"]("POST", "/api/load", carga)
    assert st == 200 and js["rows_loaded"] == 3, js

    def cargar():
        return L["req"]("POST", "/api/load", carga)

    def consultar():
        return L["req"]("POST", "/api/query", {"sql": "SELECT COUNT(*) AS n FROM dataset"})
    resp = _en_hilos([cargar if i % 2 == 0 else consultar for i in range(16)])
    for st, js, _ in resp:
        assert st == 200, js
    consultas = [js for (st, js, _), i in zip(resp, range(16)) if i % 2 == 1]
    assert all("3" in json.dumps(js) for js in consultas), consultas


# (e) RAG: inicializacion unica ------------------------------------------------------------------------

def test_el_motor_rag_se_crea_una_sola_vez_entre_hilos(creador_srv_mod, monkeypatch):
    srv = creador_srv_mod
    estado = {"motor": None, "creaciones": 0}

    def get_perezoso():
        if estado["motor"] is None:
            time.sleep(0.2)                              # ventana para la carrera
            estado["creaciones"] += 1
            estado["motor"] = object()
        return estado["motor"]
    monkeypatch.setattr(srv, "_get_rag_engine", get_perezoso)
    barrera = threading.Barrier(8)

    def pedir():
        barrera.wait(10)
        return srv._rag_engine_seguro()
    motores = _en_hilos([pedir] * 8)
    assert estado["creaciones"] == 1 and len({id(m) for m in motores}) == 1


# (f) sesiones del creador -----------------------------------------------------------------------------

def test_una_sesion_del_creador_queda_coherente_bajo_peticiones_simultaneas(creador_live):
    L = creador_live
    sid = L["avanzar"]("pedido")
    barrera = threading.Barrier(8)

    def aprobar(i):
        barrera.wait(10)
        return L["req"]("POST", "/api/creador/aprobar", {"sesion": sid, "paso": "pedido", "texto": "texto %d" % i})
    resp = _en_hilos([lambda i=i: aprobar(i) for i in range(8)])
    estados = sorted(st for st, _, _ in resp)
    assert estados == [200] + [409] * 7, estados          # solo una aprobacion gana
    st, js, _ = L["req"]("POST", "/api/creador/archivos", {"sesion": sid})
    assert js.get("code") != "error_interno"
    import creador_funciones
    s = creador_funciones.obtener(sid)
    assert s.paso == "nombre" and s.aprobados.count("pedido") == 1
    assert s.pedido in {"texto %d" % i for i in range(8)}


def test_sesiones_distintas_del_creador_no_mezclan_datos_y_respetan_el_tope(creador_live):
    L = creador_live
    import creador_funciones
    tope = creador_funciones.MAX_SESIONES

    def flujo(i):
        st, js, _ = L["req"]("POST", "/api/creador/iniciar", {"acepta_nube": True})
        if st == 409:
            assert js["code"] == "demasiadas_sesiones", js
            return None
        assert st == 200, js
        sid = js["estado"]["sesion"]
        st, js, _ = L["req"]("POST", "/api/creador/aprobar", {"sesion": sid, "paso": "pedido", "texto": "pedido-%d" % i})
        assert st == 200, js
        return sid, i
    pares = [p for p in _en_hilos([lambda i=i: flujo(i) for i in range(tope + 3)]) if p]
    assert len(pares) == tope, "el tope de sesiones debe sostenerse bajo carga"
    assert len({sid for sid, _ in pares}) == tope
    for sid, i in pares:
        assert creador_funciones.obtener(sid).pedido == "pedido-%d" % i


# (g) seguridad bajo carga -----------------------------------------------------------------------------

def test_los_chequeos_de_seguridad_siguen_activos_con_un_chat_lento(creador_live, llm_lento, rag_falso):
    L = creador_live
    h, res = _chat_en_hilo(L)
    assert llm_lento["empezo"].wait(15)
    cuerpo = {"code": "x = 1"}
    pedidos = []
    for i in range(20):
        if i % 2:
            pedidos.append(lambda: L["req"]("POST", "/api/python", cuerpo, token_ok=False))
        else:
            pedidos.append(lambda: L["req"]("POST", "/api/python", cuerpo, token_ok=False,
                                            headers={"X-NEVEN-Token": "token-equivocado"}))
    pedidos.append(lambda: L["req"]("POST", "/api/creador/iniciar", {"acepta_nube": True},
                                    headers={"Origin": "https://evil.example.com"}))
    pedidos.append(lambda: L["req"]("POST", "/api/creador/iniciar", {"acepta_nube": True}, host="evil.example.com"))
    pedidos.append(lambda: L["req"]("POST", "/api/creador/iniciar", {"acepta_nube": True}))   # valida
    resp = _en_hilos(pedidos)
    assert [r[0] for r in resp[:20]] == [401] * 20
    assert resp[20][0] == 403 and resp[21][0] == 403
    assert resp[22][0] == 200
    h.join(30)
    assert res["resp"][0] == 200


# (h) tope de conexiones -------------------------------------------------------------------------------

def test_el_tope_de_conexiones_rechaza_rapido_y_se_recupera(creador_live, monkeypatch):
    L = creador_live
    srv = L["srv"]
    servidor = srv._server_instance
    monkeypatch.setattr(servidor, "_cupo", threading.BoundedSemaphore(2))
    entraron, soltar = [], threading.Event()

    def bloqueada(self):
        entraron.append(1)
        soltar.wait(20)
        self._send_json({"status": "ok"})
    monkeypatch.setattr(srv.NEVENHandler, "_handle_ayuda_funciones", bloqueada)
    hilos = [threading.Thread(target=lambda: L["req"]("GET", "/api/ayuda/funciones", token_ok=False), daemon=True)
             for _ in range(2)]
    for h in hilos:
        h.start()
    t0 = time.time()
    while len(entraron) < 1 and time.time() - t0 < 10:
        time.sleep(0.02)
    time.sleep(0.2)
    try:
        t0 = time.time()
        s = socket.create_connection(("127.0.0.1", L["port"]), timeout=5)
        s.sendall(b"GET /health HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
        datos = s.recv(200)
        s.close()
        assert datos.startswith(b"HTTP/1.1 503"), datos
        assert time.time() - t0 < 2
    finally:
        soltar.set()
        for h in hilos:
            h.join(20)
    st, js, _ = L["req"]("GET", "/health", token_ok=False)
    assert st == 200


# (i) un cliente que conecta y calla no bloquea a los demas ---------------------------------------------

def test_un_socket_mudo_no_bloquea_al_resto(creador_live):
    L = creador_live
    mudo = socket.create_connection(("127.0.0.1", L["port"]), timeout=5)
    try:
        st, js, seg = _medir(L, "GET", "/health", token_ok=False)
        assert st == 200 and seg < 1.0, seg
    finally:
        mudo.close()


# (j) escrituras atomicas de configuracion -------------------------------------------------------------

def test_guardados_concurrentes_de_configuracion_dejan_json_valido(creador_live, monkeypatch):
    L = creador_live
    srv = L["srv"]
    cfg = L["tmp"] / "neven-motores.json"
    cfg.write_text(json.dumps({"NEVEN": {"R": {"enabled": True}}}), encoding="utf-8")
    monkeypatch.setattr(srv, "_CONFIG_JSON_PATH", str(cfg))
    monkeypatch.setattr(srv, "_detect_engine_installations", lambda *a, **k: {})   # solo se prueba el guardado
    cuerpos = [{"r": i % 2 == 0, "julia": i % 3 == 0, "python": i % 5 != 0} for i in range(12)]
    resp = _en_hilos([lambda c=c: L["req"]("POST", "/api/engines/config", c) for c in cuerpos])
    assert all(st == 200 for st, _, _ in resp), resp
    datos = json.loads(cfg.read_text(encoding="utf-8"))          # no truncado ni mezclado
    assert set(datos["NEVEN"]) >= {"R", "Julia", "Python"}
    assert not [p for p in L["tmp"].iterdir() if p.name.endswith(".tmp")]


def test_bridge_concurrente_no_deja_archivos_a_medias(creador_live):
    L = creador_live
    datos = {"key": "k1", "data": {"v": list(range(2000))}}
    resp = _en_hilos([lambda: L["req"]("POST", "/api/bridge/write", datos) for _ in range(10)])
    assert all(st == 200 for st, _, _ in resp), resp
    archivo = L["bridge"] / "k1.json"
    assert json.loads(archivo.read_text(encoding="utf-8"))["data"]["v"][-1] == 1999
    assert not list(L["bridge"].glob("*.tmp"))


# TLS: el handshake va al hilo de la conexion --------------------------------------------------------

@pytest.fixture
def servidor_tls(creador_srv_mod, tmp_path):
    crypto = pytest.importorskip("cryptography")
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    import datetime
    import ipaddress
    srv = creador_srv_mod
    clave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nombre = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    ahora = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(nombre).issuer_name(nombre).public_key(clave.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(ahora - datetime.timedelta(days=1))
            .not_valid_after(ahora + datetime.timedelta(days=1))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost"),
                                                        x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),
                           critical=False)
            .sign(clave, hashes.SHA256()))
    cert_p, key_p = tmp_path / "c.pem", tmp_path / "k.pem"
    cert_p.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_p.write_bytes(clave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
                                          serialization.NoEncryption()))
    static = tmp_path / "static"
    static.mkdir()
    (static / "taskpane.html").write_text("<html><head></head><body>x</body></html>", encoding="utf-8")
    token_file = tmp_path / "t.token"
    cfg = srv.DEFAULT_CONFIG.copy()
    cfg.update({"port": _free_port(), "fallbackPort": _free_port(), "staticDir": str(static),
                "tokenFile": str(token_file), "certPath": str(cert_p), "keyPath": str(key_p),
                "pipe_client_factory": {}})
    res = srv.start_server(cfg)
    assert res is not None
    yield {"port": res[1], "token": token_file.read_text(encoding="utf-8"), "srv": srv}
    srv.stop_server()


def _https(port, metodo, ruta, token=None, host=None, timeout=10):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    c = http.client.HTTPSConnection("127.0.0.1", port, timeout=timeout, context=ctx)
    c.putrequest(metodo, ruta, skip_host=host is not None)
    if host is not None:
        c.putheader("Host", host)
    if token:
        c.putheader("X-NEVEN-Token", token)
    cuerpo = b"{}" if metodo == "POST" else None
    if cuerpo:
        c.putheader("Content-Type", "application/json")
        c.putheader("Content-Length", str(len(cuerpo)))
    c.endheaders(cuerpo)
    r = c.getresponse()
    r.read()
    c.close()
    return r.status


def test_tls_un_cliente_que_calla_no_bloquea_y_los_chequeos_siguen(servidor_tls, caplog):
    S = servidor_tls
    mudos = [socket.create_connection(("127.0.0.1", S["port"]), timeout=5) for _ in range(3)]
    try:
        t0 = time.time()
        assert _https(S["port"], "GET", "/health") == 200
        assert time.time() - t0 < 3
        assert _https(S["port"], "POST", "/api/query") == 401                       # sin token
        assert _https(S["port"], "POST", "/api/query", token="malo") == 401
        assert _https(S["port"], "GET", "/health", host="evil.example.com") == 403   # Host no local
        assert _https(S["port"], "POST", "/api/query", token=S["token"]) != 401      # con token pasa el guardia
    finally:
        for m in mudos:
            m.close()


def test_el_arranque_registra_una_linea_con_modo_y_limites(creador_srv_mod, tmp_path, caplog):
    import logging
    srv = creador_srv_mod
    cfg = srv.DEFAULT_CONFIG.copy()
    cfg.update({"port": _free_port(), "fallbackPort": _free_port(), "staticDir": str(tmp_path),
                "tokenFile": str(tmp_path / "t.token"), "pipe_client_factory": {}})
    with caplog.at_level(logging.INFO, logger="NEVEN.HTTP"):
        assert srv.start_server(cfg) is not None
    srv.stop_server()
    lineas = [r.getMessage() for r in caplog.records if "Server mode:" in r.getMessage()]
    assert len(lineas) == 1
    assert "threaded" in lineas[0] and "max_handlers=32" in lineas[0] and "tls=off" in lineas[0]
