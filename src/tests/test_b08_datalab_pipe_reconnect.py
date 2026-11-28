"""B-08: DataLab y /api/{lang} se recuperan cuando el pipe cacheado esta muerto.

El Zombie cleanup del XLL mata el ControlR del Studio. El PipeClient cacheado en
``pipe_client_factory`` queda apuntando a un motor muerto y ``send_code`` falla con
(232, 'WriteFile', ...). El arreglo descarta el cliente, redescubre el pipe y
reintenta UNA vez. Sin R, Julia ni Excel: todo con clientes falsos.
"""
import os
import sys
import tempfile
import threading
import types
from unittest.mock import MagicMock

import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("NEVEN_LOG_DIR", tempfile.mkdtemp(prefix="neven_test_log_"))

import neven_http_server as srv  # noqa: E402  (resuelve a src/startup)
from datalab_handler import DataLabHandler, _is_broken_pipe_error  # noqa: E402


class _Win32Error(Exception):
    """Imita pywintypes.error: no es OSError y args[0] es el codigo Win32."""


class _FakeClient:
    def __init__(self, fail_with=None, name="fake"):
        self.fail_with = fail_with
        self.calls = 0
        self.closed = False
        self.name = name

    def send_code(self, lines, wait=True):
        self.calls += 1
        if self.fail_with is not None:
            raise self.fail_with
        return "VAR"

    def close(self):
        self.closed = True


def _db():
    db = MagicMock()
    result = MagicMock()
    result.description = [("col1",)]
    result.fetchall.return_value = [(1,), (2,)]
    db.execute.return_value = result
    return db


_BODY = {"function_id": "AD_ACP", "language": "r",
         "column_roles": {"X": ["col1"]}, "filter_clause": ""}
_SLOTS = [{"name": "ok", "label": "ok", "type": "scalar", "value": "1", "tier": 1}]


@pytest.fixture
def handler(monkeypatch):
    fake_mod = types.ModuleType("pipe_client")
    fake_mod.variable_to_python = lambda var: {"slots": var}
    monkeypatch.setitem(sys.modules, "pipe_client", fake_mod)
    h = DataLabHandler()
    monkeypatch.setattr(h, "_parse_slots_from_variable", lambda raw: list(_SLOTS))
    return h


@pytest.mark.parametrize("error", [OSError(232, "WriteFile"), _Win32Error(232, "WriteFile", "x")])
def test_datalab_reconnects_once_and_returns_slots(handler, error):
    dead, healthy = _FakeClient(error), _FakeClient()
    asked = []

    def get_pipe_client(lang, reconnect=False):
        asked.append(reconnect)
        return healthy if reconnect else dead

    result = handler.handle_run(dict(_BODY), {}, _db(), threading.Lock(), get_pipe_client)
    assert result["status"] == "ok", result
    assert result["slots"] == _SLOTS
    assert asked == [False, True]
    assert dead.calls == 1 and healthy.calls == 1


def test_datalab_does_not_loop_when_the_retry_also_fails(handler):
    dead = _FakeClient(OSError(232, "WriteFile"))
    also_dead = _FakeClient(OSError(232, "WriteFile"))

    def get_pipe_client(lang, reconnect=False):
        return also_dead if reconnect else dead

    result = handler.handle_run(dict(_BODY), {}, _db(), threading.Lock(), get_pipe_client)
    assert result["status"] == "error" and result["code"] == "R_ERROR"
    assert dead.calls == 1 and also_dead.calls == 1


def test_datalab_does_not_reconnect_on_a_script_error(handler):
    failing = _FakeClient(RuntimeError("R script failed"))
    asked = []

    def get_pipe_client(lang, reconnect=False):
        asked.append(reconnect)
        return failing

    result = handler.handle_run(dict(_BODY), {}, _db(), threading.Lock(), get_pipe_client)
    assert result["code"] == "R_ERROR"
    assert asked == [False] and failing.calls == 1


def test_broken_pipe_classification():
    assert _is_broken_pipe_error(OSError(232, "x"))
    assert _is_broken_pipe_error(_Win32Error(232, "WriteFile", "x"))
    assert _is_broken_pipe_error(_Win32Error(109, "ReadFile", "x"))
    assert _is_broken_pipe_error(RuntimeError("WriteFile failed with Win32 error 232"))
    assert not _is_broken_pipe_error(RuntimeError("Timed out waiting for response"))
    assert not _is_broken_pipe_error(ValueError("bad value"))
    # el servidor y el handler clasifican igual
    for exc in (OSError(232, "x"), _Win32Error(232, "w", "x"), RuntimeError("broken pipe"),
                RuntimeError("Win32 error 109"), ValueError("bad value")):
        assert srv._is_broken_pipe(exc, str(exc)) == _is_broken_pipe_error(exc)


def test_get_pipe_client_reconnect_replaces_the_cached_client(monkeypatch):
    dead = _FakeClient(OSError(232, "x"))
    created = []

    class _Client(_FakeClient):
        def __init__(self, path, *a, **k):
            super().__init__(name=path)
            created.append(path)

        def connect(self):
            pass

    fake_mod = types.ModuleType("pipe_client")
    fake_mod.PipeClient = _Client
    monkeypatch.setitem(sys.modules, "pipe_client", fake_mod)
    monkeypatch.setattr(srv, "_PIPE_CLIENT_AVAILABLE", True)
    paths = iter([r"\\.\pipe\RJ2XCL2-PIPE-R-1234"])
    monkeypatch.setattr(srv, "_discover_pipe", lambda lang: next(paths))
    factory = {"r": lambda: dead}
    monkeypatch.setitem(srv._config, "pipe_client_factory", factory)

    handler = srv.NEVENHandler.__new__(srv.NEVENHandler)
    fresh = handler._get_pipe_client("r", reconnect=True)
    assert fresh is not dead and created == [r"\\.\pipe\RJ2XCL2-PIPE-R-1234"]
    assert dead.closed
    assert factory["r"]() is fresh          # los siguientes usos reciben el cliente sano
    assert handler._get_pipe_client("r") is fresh


def test_get_pipe_client_reconnect_without_a_pipe_raises_keyerror(monkeypatch):
    monkeypatch.setattr(srv, "_discover_pipe", lambda lang: None)
    monkeypatch.setitem(srv._config, "pipe_client_factory", {"r": lambda: _FakeClient()})
    handler = srv.NEVENHandler.__new__(srv.NEVENHandler)
    with pytest.raises(KeyError):
        handler._get_pipe_client("r", reconnect=True)
