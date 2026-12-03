

# --- Secuencia real con el PipeClient real (win32file simulado) -----------------
import importlib.util  # noqa: E402
import struct  # noqa: E402


def _load_real_pipe_client():
    path = os.path.join(os.path.dirname(__file__), "..", "TaskPane", "pipe_client.py")
    spec = importlib.util.spec_from_file_location("pipe_client_real", os.path.abspath(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _FakeWin32:
    """win32file/win32api minimos. Un handle muerto da 232 (motor matado); un handle
    ya cerrado (None) da 6 como win32file.WriteFile(None, ...)."""
    GENERIC_READ, GENERIC_WRITE, OPEN_EXISTING = 1, 2, 3

    def __init__(self, pc):
        self.pc = pc
        self.live = set()      # pipes con un motor vivo
        self.handles = []
        self.err = pc.pywintypes.error

    def CreateFile(self, name, *a):
        if name not in self.live:
            raise self.err(2, "CreateFile", "pipe no existe")
        h = types.SimpleNamespace(name=name, dead=False, buf=b"")
        self.handles.append(h)
        return h

    def CloseHandle(self, h):
        pass

    def WriteFile(self, h, data):
        if h is None:
            raise self.err(6, "WriteFile", "Controlador no valido.")
        if h.dead:
            raise self.err(232, "WriteFile", "Se esta cerrando la canalizacion.")
        resp = self.pc.variable_pb2.CallResponse()
        resp.result.name = "ok"
        payload = resp.SerializeToString()
        h.buf = struct.pack("<i", len(payload)) + payload
        return 0, len(data)

    def ReadFile(self, h, n):
        chunk, h.buf = h.buf[:n], h.buf[n:]
        return 0, chunk


def test_real_pipeclient_232_then_failed_reconnect_then_6_recovers(monkeypatch):
    pc = _load_real_pipe_client()
    fake = _FakeWin32(pc)
    monkeypatch.setattr(pc, "_WIN32_BACKEND", "pywin32")
    monkeypatch.setattr(pc, "win32file", fake)
    monkeypatch.setattr(pc, "win32api", fake)
    monkeypatch.setitem(sys.modules, "pipe_client", pc)
    own, xll = r"\\.\pipe\neven_r", r"\\.\pipe\RJ2XCL2-PIPE-R-167564"
    # Studio lanzo su motor en neven_r y la factory cachea ese unico cliente
    fake.live.add(own)
    studio = pc.PipeClient(own)
    studio.connect()
    factory = {"r": lambda: studio}
    monkeypatch.setitem(srv._config, "pipe_client_factory", factory)
    monkeypatch.setattr(srv, "_PIPE_CLIENT_AVAILABLE", True)
    monkeypatch.setattr(srv, "_discover_pipe",
                        lambda lang: next(iter(sorted(fake.live)), None))
    h = DataLabHandler()
    monkeypatch.setattr(h, "_parse_slots_from_variable", lambda raw: list(_SLOTS))
    monkeypatch.setattr(pc, "variable_to_python", lambda var: {"slots": 1})

    def get_pipe_client(lang, reconnect=False):
        return srv.NEVENHandler._get_pipe_client(None, lang, reconnect=reconnect)

    def run():
        return h.handle_run(dict(_BODY), {}, _db(), threading.Lock(), get_pipe_client)

    # Zombie cleanup: el motor propio muere, aun no hay otro
    studio._handle.dead = True
    fake.live.clear()
    first = run()                      # 232 -> reconexion sin pipe vivo (KeyError)
    assert first["status"] == "error"
    assert factory["r"]() is studio and studio._handle is None   # cliente cerrado
    # Excel nuevo arranca su ControlR
    fake.live.add(xll)
    second = run()                     # 6 con el cliente cerrado -> reconecta al XLL
    assert second["status"] == "ok", second
    assert second["slots"] == _SLOTS
    assert factory["r"]() is not studio
    assert factory["r"]()._pipe_name == xll

# --- La factory no conserva un cliente cerrado tras un fallo de reconexion ------

def _datalab_get_client(lang, reconnect=False):
    return srv.NEVENHandler._get_pipe_client(None, lang, reconnect=reconnect)


def test_failed_reconnect_drops_dead_client_from_factory(handler, monkeypatch):
    """El error de la 2a peticion (codigo 5, no listado) no activa la reconexion, asi
    que solo funciona si la factory dejo de devolver el cliente cerrado."""
    h, mod = handler
    dead = _Client(_Win32Error(232, "WriteFile", "x"))
    healthy = _Client()
    factory = {"r": lambda: dead}
    live = {"path": None}
    monkeypatch.setitem(srv._config, "pipe_client_factory", factory)
    monkeypatch.setattr(srv, "_PIPE_CLIENT_AVAILABLE", True)
    monkeypatch.setattr(srv, "_discover_pipe", lambda lang: live["path"])
    mod.PipeClient = lambda path, **kw: healthy

    def run():
        return h.handle_run(dict(_BODY), {}, _db(), threading.Lock(), _datalab_get_client)

    assert run()["status"] == "error"          # 232 y no hay pipe vivo (KeyError)
    assert "r" not in factory                  # entrada invalidada
    dead.error = _Win32Error(5, "WriteFile", "no listado")   # por si se reutilizara
    live["path"] = r"\\.\pipe\RJ2XCL2-PIPE-R-167564"
    second = run()                             # redescubre sin depender del codigo
    assert second["status"] == "ok", second
    assert healthy.calls == 1 and dead.calls == 1
    assert factory["r"]() is healthy           # el nuevo cliente vuelve a cachearse


def _script_handler(monkeypatch, factory):
    monkeypatch.setitem(srv._config, "pipe_client_factory", factory)
    monkeypatch.setattr(srv, "_PIPE_CLIENT_AVAILABLE", True)
    handler = srv.NEVENHandler.__new__(srv.NEVENHandler)
    out = {}
    handler._send_json = lambda data, status=200: out.update(data=data, status=status)
    handler._send_script_result = lambda result: out.update(data=result, status=200)
    return handler, out


@pytest.mark.parametrize("code", _CODES)
def test_api_lang_endpoint_reconnects_on_broken_pipe(monkeypatch, code):
    mod = types.ModuleType("pipe_client")
    mod.PipeClient = lambda path, **kw: healthy
    monkeypatch.setitem(sys.modules, "pipe_client", mod)
    monkeypatch.setattr(srv, "_variable_to_python", lambda var: var)
    dead, healthy = _Client(_Win32Error(code, "WriteFile", "x")), _Client()
    factory = {"r": lambda: dead}
    handler, out = _script_handler(monkeypatch, factory)
    monkeypatch.setattr(srv, "_discover_pipe", lambda lang: r"\\.\pipe\RJ2XCL2-PIPE-R-1")
    handler._handle_script("r", {"code": "1+1"})
    assert out["status"] == 200 and out["data"] == "VAR", out
    assert factory["r"]() is healthy


def test_api_lang_failed_reconnect_returns_503_and_drops_dead_client(monkeypatch):
    dead = _Client(_Win32Error(232, "WriteFile", "x"))
    factory = {"r": lambda: dead}
    handler, out = _script_handler(monkeypatch, factory)
    monkeypatch.setattr(srv, "_discover_pipe", lambda lang: None)
    handler._handle_script("r", {"code": "1+1"})
    assert out["status"] == 503
    assert "r" not in factory
