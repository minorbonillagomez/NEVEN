"""Relanzamiento del motor propio de Studio tras el Zombie cleanup del XLL.

Caso real: Studio lanzo ControlR en neven_r; al abrir Excel el XLL lo mata y solo
queda el ControlR del XLL (RJ2XCL2-PIPE-R-<pid>), al que Studio no consigue conectar
(231, instancias ocupadas). La peticion de DataLab debe pedir el relanzamiento al
supervisor, responder "Reiniciando motor" y, una vez listo el motor, devolver slots.
Sin R, Excel ni procesos reales.
"""
import os
import sys
import tempfile
import threading
import types
from unittest.mock import MagicMock

import pytest

os.environ.setdefault("NEVEN_LOG_DIR", tempfile.mkdtemp(prefix="neven_test_log_"))

import neven_http_server as srv  # noqa: E402
from datalab_handler import DataLabHandler  # noqa: E402

import importlib.util  # noqa: E402

# Por ruta: neven_http_server agrega C:\NEVEN\taskpane a sys.path y "import start_studio"
# cargaria la copia de produccion.
_SS_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "TaskPane", "start_studio.py"))
_spec = importlib.util.spec_from_file_location("start_studio_worktree", _SS_PATH)
start_studio = importlib.util.module_from_spec(_spec)
sys.modules["start_studio_worktree"] = start_studio
_spec.loader.exec_module(start_studio)


class _Win32Error(Exception):
    """Imita pywintypes.error: args[0] es el codigo Win32."""


class _Client:
    def __init__(self, error=None):
        self.error = error
        self.calls = 0

    def send_code(self, lines, wait=True):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return "VAR"

    def connect(self):
        pass

    def close(self):
        pass


_SLOTS = [{"name": "ok", "label": "ok", "type": "scalar", "value": "1", "tier": 1}]
_BODY = {"function_id": "AD_ACP", "language": "r",
         "column_roles": {"X": ["col1"]}, "filter_clause": ""}
_XLL = {"r": r"\\.\pipe\RJ2XCL2-PIPE-R-240776", "julia": r"\\.\pipe\RJ2XCL2-PIPE-JULIA-240776",
        "python": r"\\.\pipe\RJ2XCL2-PIPE-PYTHON-240776"}


def _db():
    db = MagicMock()
    res = MagicMock()
    res.description = [("col1",)]
    res.fetchall.return_value = [(1,), (2,)]
    db.execute.return_value = res
    return db


def _get_client(lang, reconnect=False):
    return srv.NEVENHandler._get_pipe_client(None, lang, reconnect=reconnect)


class _World:
    """Motor propio muerto + pipe del XLL ocupado; el supervisor falso lo relanza."""

    def __init__(self, monkeypatch, lang="r"):
        self.lang = lang
        self.dead = _Client(_Win32Error(232, "WriteFile", "x"))
        self.healthy = _Client()
        self.factory = {lang: lambda: self.dead}
        self.own_up = False
        self.ensure_calls = 0
        mod = types.ModuleType("pipe_client")
        mod.variable_to_python = lambda var: {"slots": var}

        def make_client(path, **kw):
            if path != r"\\.\pipe\neven_" + lang:
                busy = _Client()
                busy.connect = lambda: (_ for _ in ()).throw(
                    _Win32Error(231, "CreateFile", "Todas las instancias en uso"))
                return busy
            return self.healthy
        mod.PipeClient = make_client
        monkeypatch.setitem(sys.modules, "pipe_client", mod)
        monkeypatch.setitem(srv._config, "pipe_client_factory", self.factory)
        monkeypatch.setitem(srv._config, "engine_relauncher", self.ensure)
        monkeypatch.setattr(srv, "_PIPE_CLIENT_AVAILABLE", True)
        monkeypatch.setattr(srv, "_variable_to_python", lambda var: var)
        srv._discovered_pipes.clear()
        monkeypatch.setattr(srv, "_discover_pipe", self.discover)

    def discover(self, lang):
        return r"\\.\pipe\neven_" + lang if self.own_up else _XLL[lang]

    def ensure(self, lang):
        self.ensure_calls += 1
        return "ready" if self.own_up else "starting"

    def engine_comes_up(self):
        self.own_up = True
        self.factory[self.lang] = lambda: self.healthy


def test_r_dead_engine_busy_xll_pipe_restarts_then_returns_slots(monkeypatch):
    w = _World(monkeypatch)
    h = DataLabHandler()
    monkeypatch.setattr(h, "_parse_slots_from_variable", lambda raw: list(_SLOTS))

    def run():
        return h.handle_run(dict(_BODY), {}, _db(), threading.Lock(), _get_client)

    first = run()
    assert first["status"] == "error"
    assert first["code"] == "ENGINE_STARTING", first
    assert "Reiniciando" in first["message"]
    assert w.ensure_calls == 1
    assert "r" not in w.factory                     # no conserva el cliente muerto
    w.engine_comes_up()
    second = run()
    assert second["status"] == "ok", second
    assert second["slots"] == _SLOTS
    assert w.healthy.calls == 1


def test_r_no_cached_client_asks_supervisor_instead_of_xll_pipe(monkeypatch):
    w = _World(monkeypatch)
    w.factory.clear()
    with pytest.raises(KeyError) as ei:
        _get_client("r")
    assert getattr(ei.value, "engine_starting", False)
    assert w.ensure_calls == 1


def test_julia_dead_engine_restarts_then_returns_slots(monkeypatch, tmp_path):
    w = _World(monkeypatch, lang="julia")
    (tmp_path / "AD_ACP.Studio.jl").write_text("# stub", encoding="utf-8")
    h = DataLabHandler()
    monkeypatch.setattr(h, "_parse_slots_from_variable", lambda raw: list(_SLOTS))

    def run():
        return h._handle_julia_function("AD_ACP", {}, {}, "", _db(), threading.Lock(),
                                        str(tmp_path), _get_client)

    first = run()
    assert first["code"] == "ENGINE_STARTING", first
    assert "Reiniciando" in first["message"] and "Julia" in first["message"]
    w.engine_comes_up()
    second = run()
    assert second["status"] == "ok", second
    assert second["slots"] == _SLOTS


def test_api_python_503_restarting_then_200(monkeypatch):
    w = _World(monkeypatch, lang="python")
    handler = srv.NEVENHandler.__new__(srv.NEVENHandler)
    out = {}
    handler._send_json = lambda data, status=200: out.update(data=data, status=status)
    handler._send_script_result = lambda result: out.update(data=result, status=200)
    handler._handle_script("python", {"code": "1+1"})
    assert out["status"] == 503
    assert "restarting" in out["data"]["message"], out
    w.engine_comes_up()
    handler._handle_script("python", {"code": "1+1"})
    assert out["status"] == 200 and out["data"] == "VAR", out


def test_without_supervisor_behaviour_is_unchanged(monkeypatch):
    w = _World(monkeypatch)
    monkeypatch.delitem(srv._config, "engine_relauncher")
    h = DataLabHandler()
    res = h.handle_run(dict(_BODY), {}, _db(), threading.Lock(), _get_client)
    assert res["code"] != "ENGINE_STARTING"
    assert w.ensure_calls == 0


# --- _probe_pipe nunca abre el pipe ------------------------------------------

class _Err(Exception):
    def __init__(self, winerror):
        super().__init__(winerror)
        self.winerror = winerror


@pytest.mark.parametrize("winerror,expected", [(None, True), (121, True), (2, False)])
def test_probe_pipe_uses_wait_named_pipe_and_never_opens(monkeypatch, winerror, expected):
    created = []
    fwin = types.SimpleNamespace(
        CreateFile=lambda *a, **k: created.append(a))

    def wait(name, ms):
        if winerror is not None:
            raise _Err(winerror)

    monkeypatch.setattr(srv, "_WIN32_AVAILABLE", True)
    monkeypatch.setattr(srv, "win32file", fwin)
    monkeypatch.setattr(srv, "win32pipe", types.SimpleNamespace(WaitNamedPipe=wait))
    monkeypatch.setattr(srv, "pywintypes", types.SimpleNamespace(error=_Err))
    assert srv._probe_pipe(r"\\.\pipe\neven_r") is expected
    assert created == []


# --- EngineSupervisor ---------------------------------------------------------

class _Proc:
    def __init__(self, alive=True, pid=1):
        self.alive = alive
        self.pid = pid

    def poll(self):
        return None if self.alive else 1


class _Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


@pytest.fixture
def sup_env(monkeypatch):
    monkeypatch.setattr(start_studio, "_IS_WINDOWS", True)
    launches = []
    procs = []

    def fake_launch(exe, lang, config):
        p = _Proc()
        procs.append(p)
        launches.append((exe, lang))
        return p
    monkeypatch.setattr(start_studio, "launch_control", fake_launch)
    mod = types.ModuleType("pipe_client")
    state = {"ok": True}

    class PC:
        def __init__(self, name, **kw):
            self.name = name

        def connect(self):
            if not state["ok"]:
                raise OSError("no pipe")
    mod.PipeClient = PC
    monkeypatch.setitem(sys.modules, "pipe_client", mod)
    return types.SimpleNamespace(launches=launches, procs=procs, state=state)


def _make(sup_env, exists=False, exes=None, clock=None):
    clock = clock or _Clock()
    factory, processes = {}, {}
    sup = start_studio.EngineSupervisor(
        {}, exes if exes is not None else {"r": "ControlR.exe"}, processes, factory,
        pipe_exists=lambda name: exists or bool(factory), clock=clock, sleep=clock.sleep)
    return sup, factory, processes, clock


def _join(sup, lang):
    t = sup._state[lang]["thread"]
    t.join(5)
    assert not t.is_alive()


def test_supervisor_launches_once_and_registers_factory(sup_env):
    sup, factory, processes, _ = _make(sup_env)
    results = []
    ts = [threading.Thread(target=lambda: results.append(sup.ensure("r"))) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    # el 2o ve "starting" (hilo vivo) o "ready" (ya conecto); nunca relanza
    assert sorted(results)[-1] == "starting" and set(results) <= {"starting", "ready"}
    assert sup_env.launches == [("ControlR.exe", "r")]
    _join(sup, "r")
    assert factory["r"]().name == r"\\.\pipe\neven_r"
    assert processes["r"] is sup_env.procs[0]


def test_supervisor_ready_when_own_pipe_exists(sup_env):
    sup, *_ = _make(sup_env, exists=True)
    assert sup.ensure("r") == "ready"
    assert sup_env.launches == []


def test_supervisor_missing_executable_is_unavailable(sup_env):
    sup, *_ = _make(sup_env, exes={})
    assert sup.ensure("r") == "unavailable"
    assert sup_env.launches == []


def test_supervisor_backoff_after_three_quick_exits(sup_env):
    sup_env.state["ok"] = False
    sup, factory, _, clock = _make(sup_env)
    orig = start_studio.launch_control

    def dying(exe, lang, config):
        p = orig(exe, lang, config)
        p.alive = False
        return p
    start_studio.launch_control = dying
    try:
        for _ in range(3):
            assert sup.ensure("r") == "starting"
            _join(sup, "r")
        assert len(sup_env.launches) == 3
        assert sup.ensure("r") == "unavailable"
        assert len(sup_env.launches) == 3
        clock.t += 61
        assert sup.ensure("r") == "starting"
        _join(sup, "r")
    finally:
        start_studio.launch_control = orig
    assert "r" not in factory
