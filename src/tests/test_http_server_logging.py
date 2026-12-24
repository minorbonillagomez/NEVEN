"""Nivel de log y rotacion del servidor HTTP de Studio (no abre el puerto 5555)."""
import importlib.util
import logging
import os
import sys

import pytest

_SRC = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "startup", "neven_http_server.py"))


@pytest.fixture
def cargar_servidor(tmp_path, monkeypatch):
    """Importa una copia fresca del modulo con NEVEN_LOG_DIR en tmp_path."""
    log = logging.getLogger("NEVEN.HTTP")
    previos = list(log.handlers)
    nivel_previo = log.level

    def _cargar(nivel=None):
        monkeypatch.setenv("NEVEN_LOG_DIR", str(tmp_path))
        if nivel is None:
            monkeypatch.delenv("NEVEN_LOG_LEVEL", raising=False)
        else:
            monkeypatch.setenv("NEVEN_LOG_LEVEL", nivel)
        for h in list(log.handlers):
            log.removeHandler(h)
        spec = importlib.util.spec_from_file_location("neven_http_server_logtest", _SRC)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod, log

    yield _cargar
    for h in list(log.handlers):
        h.close()
        log.removeHandler(h)
    for h in previos:
        log.addHandler(h)
    log.setLevel(nivel_previo)


def _file_handler(log):
    return next(h for h in log.handlers if hasattr(h, "maxBytes"))


def test_http_server_nivel_por_defecto_info(cargar_servidor):
    _, log = cargar_servidor()
    assert log.level == logging.INFO
    assert _file_handler(log).level == logging.INFO


def test_http_server_neven_log_level_debug(cargar_servidor):
    _, log = cargar_servidor("DEBUG")
    assert log.level == logging.DEBUG
    assert _file_handler(log).level == logging.DEBUG


def test_http_server_nivel_invalido_cae_en_info(cargar_servidor):
    _, log = cargar_servidor("NO_ES_UN_NIVEL")
    assert log.level == logging.INFO


def test_http_server_rotacion_10mb_x3_y_consola_info(cargar_servidor):
    _, log = cargar_servidor("DEBUG")
    fh = _file_handler(log)
    assert fh.maxBytes == 10 * 1024 * 1024
    assert fh.backupCount == 3
    consola = next(h for h in log.handlers if not hasattr(h, "maxBytes"))
    assert consola.level == logging.INFO