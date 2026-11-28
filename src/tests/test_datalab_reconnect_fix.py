"""Reconexion de DataLab con error 6 (ERROR_INVALID_HANDLE) y la factory de start_studio.

Caso real: el Zombie cleanup del XLL mata el motor de Studio, el PipeClient
cacheado queda muerto o cerrado y WriteFile lanza (6, 'WriteFile', ...). La factory
de start_studio.py devuelve siempre el mismo cliente. Sin R ni Excel.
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
from datalab_handler import DataLabHandler, _is_broken_pipe_error  # noqa: E402


class _Win32Error(Exception):
    """Imita pywintypes.error: no es OSError y args[0] es el codigo Win32."""


class _Client:
    def __init__(self, error=None):
        self.error = error
        self.calls = 0
        self.closed = False

    def send_code(self, lines, wait=True):
        self.calls += 1
        if self.closed and self.error is not None:
            raise self.error
        if self.error is not None:
            raise self.error
        return "VAR"

    def connect(self):
        pass

    def close(self):
        self.closed = True


_SLOTS = [{"name": "ok", "label": "ok", "type": "scalar", "value": "1", "tier": 1}]
_BODY = {"function_id": "AD_ACP", "language": "r",
         "column_roles": {"X": ["col1"]}, "filter_clause": ""}
_CODES = [6, 109, 232, 233]


def _db():
    db = MagicMock()
    res = MagicMock()
    res.description = [("col1",)]
    res.fetchall.return_value = [(1,), (2,)]
    db.execute.return_value = res
    return db


@pytest.fixture
def handler(monkeypatch):
    mod = types.ModuleType("pipe_client")
    mod.variable_to_python = lambda var: {"slots": var}
    monkeypatch.setitem(sys.modules, "pipe_client", mod)
    h = DataLabHandler()
    monkeypatch.setattr(h, "_parse_slots_from_variable", lambda raw: list(_SLOTS))
    return h, mod


@pytest.mark.parametrize("code", _CODES)
@pytest.mark.parametrize("kind", ["win32", "oserror"])
def test_datalab_recovers_with_server_reconnect_and_same_dead_factory(handler, monkeypatch, code, kind):
    h, mod = handler
    err = _Win32Error(code, "WriteFile", "x") if kind == "win32" else OSError(code, "WriteFile")
    dead, healthy = _Client(err), _Client()
    # start_studio.py: la factory devuelve siempre el mismo cliente
    factory = {"r": (lambda c: lambda: c)(dead)}
    monkeypatch.setitem(srv._config, "pipe_client_factory", factory)
    monkeypatch.setattr(srv, "_PIPE_CLIENT_AVAILABLE", True)
    monkeypatch.setattr(srv, "_discover_pipe", lambda lang: r"\\.\pipe\RJ2XCL2-PIPE-R-167564")
    mod.PipeClient = lambda path, **kw: healthy

    def get_pipe_client(lang, reconnect=False):
        return srv.NEVENHandler._get_pipe_client(None, lang, reconnect=reconnect)

    result = h.handle_run(dict(_BODY), {}, _db(), threading.Lock(), get_pipe_client)
    assert result["status"] == "ok", result
    assert result["slots"] == _SLOTS
    assert dead.calls == 1 and healthy.calls == 1
    assert factory["r"]() is healthy


@pytest.mark.parametrize("code", _CODES)
def test_classifiers_accept_code(code):
    exc = _Win32Error(code, "WriteFile", "x")
    assert _is_broken_pipe_error(exc)
    assert srv._is_broken_pipe(exc, str(exc))
    msg = RuntimeError(f"WriteFile failed with Win32 error {code}")
    assert _is_broken_pipe_error(msg) and srv._is_broken_pipe(msg, str(msg))


def test_classifiers_reject_similar_codes():
    exc = RuntimeError("WriteFile failed with Win32 error 64")
    assert not _is_broken_pipe_error(exc)
    assert not srv._is_broken_pipe(exc, str(exc))
