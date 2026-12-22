"""Configuracion comun de pytest para los tests de Python de NEVEN (B-02).

ControlPython carga las funciones con ``register_function``, que el host
inyecta como builtin. Fuera del host no existe, asi que se define aqui un
registro vacio para poder importar los modulos. Solo afecta a pytest.
"""
import atexit
import builtins
import os
import shutil
import sys
import tempfile

_SRC = os.path.dirname(os.path.abspath(__file__))
for _p in (
    os.path.join(_SRC, "ControlPython", "startup"),
    os.path.join(_SRC, "libreria", "PYTHON"),
    os.path.join(_SRC, "startup"),  # B-08: copia unica de neven_http_server.py
    os.path.join(_SRC, "tests"),  # imports entre tests (from test_creador_seguridad_f1 import ...) en modo importlib
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

if not hasattr(builtins, "register_function"):
    def _register_function(*args, **kwargs):
        return None
    builtins.register_function = _register_function

# A-03: los logs de la suite van a un directorio temporal, nunca a C:\NEVEN.
# El logger "NEVEN.HTTP" es global del proceso y neven_http_server.py le engancha su
# RotatingFileHandler en el primer import (con NEVEN_LOG_DIR por defecto C:\NEVEN).
# Varios tests de TaskPane\tests lo importan al recolectar sin fijar la variable, y
# ese handler lo heredan despues todos los servidores de prueba. Se fija aqui,
# incondicionalmente, antes de recolectar nada. Los subprocesos la heredan.
_TEST_LOG_DIR = tempfile.mkdtemp(prefix="neven_test_log_")
os.environ["NEVEN_LOG_DIR"] = _TEST_LOG_DIR
atexit.register(shutil.rmtree, _TEST_LOG_DIR, ignore_errors=True)

# ---------------------------------------------------------------------------
# D8: lo que no es un test, lo que depende de produccion y el limite de tiempo
# ---------------------------------------------------------------------------
import ctypes
import faulthandler
import threading
import time

import pytest

# Scripts con nombre test_*.py que no son tests de pytest (consultas RAG con un
# parametro `rag` sin fixture, utilidades de ontologia sin tests). Las copias de
# test_rag_queries.py son identicas entre si.
collect_ignore = [
    os.path.join("Install", "scripts", "test_rag_queries.py"),
    os.path.join("startup", "test_rag_queries.py"),
    os.path.join("scripts", "ontology", "test_wiley_search.py"),
    os.path.join("scripts", "ontology", "test_forensic_enrichment.py"),
]

_ENGINE_PIPES = ("neven_r", "neven_python", "neven_julia")


def _studio_launcher_running():
    """True si el mutex del lanzador de Studio (start_studio.py) esta tomado."""
    if os.name != "nt":
        return False
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenMutexW.restype = ctypes.c_void_p
    k32.OpenMutexW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
    handle = k32.OpenMutexW(0x00100000, 0, "Global\\NEVEN_Studio_Launcher")  # SYNCHRONIZE
    if handle:
        k32.CloseHandle.argtypes = [ctypes.c_void_p]
        k32.CloseHandle(handle)
        return True
    return False


def _engine_pipes_present():
    """True si hay pipes de motores reales (neven_<lang> o RJ2XCL2-PIPE-*)."""
    if os.name != "nt":
        return False
    try:
        names = os.listdir("\\\\.\\pipe\\")
    except OSError:
        return False
    return any(n in _ENGINE_PIPES or n.startswith("RJ2XCL2-PIPE-") for n in names)


# Tests que solo son validos sin produccion en marcha. Cada entrada es un trozo de
# node id. Los de 6_x y 7_x llaman a _get_pipe_client sin fabrica de pipes y el
# servidor descubre y usa los pipes reales; los de 4_4 llaman a start_studio.main(),
# que toma el mutex global del lanzador. Reparacion real pendiente (grupos E a G).
_NEEDS_NO_ENGINE_PIPES = (
    "test_http_server_6_1.py::TestGetPipeClient::test_raises_key_error_for_unregistered_language",
    "test_http_server_6_1.py::TestScriptEndpoint503WhenNoFactory::test_503_body_contains_language_in_message",
    "test_http_server_6_1.py::TestScriptEndpoint503WhenNoFactory::test_503_body_status_is_error",
    "test_http_server_6_1.py::TestScriptEndpoint503WhenNoFactory::test_r_returns_503",
    "test_http_server_6_1.py::TestGetFunctionsPlaceholder::",
    "test_http_server_6_3.py::TestEmptyCodeRejected400::test_non_empty_code_does_not_return_400_for_missing_code_reason",
    "test_http_server_6_5.py::TestNoPipeClientReturns503::test_503_message_contains_engine_not_available",
    "test_http_server_6_5.py::TestNoPipeClientReturns503::test_r_no_factory_503",
    "test_http_server_6_5.py::TestBrokenPipeReconnect::test_broken_pipe_triggers_reconnect_then_503",
    "test_http_server_6_5.py::TestBrokenPipeReconnect::test_pipe_client_error_on_broken_pipe_message_triggers_reconnect",
    "test_http_server_7_5.py::TestFunctionsEmptyForStoppedEngines::test_no_engines_all_empty",
    "test_http_server_7_5.py::TestFunctionsEmptyForStoppedEngines::test_response_always_has_all_three_keys",
    "test_http_server_7_5.py::TestFunctionsEmptyForStoppedEngines::test_response_status_is_ok",
    "test_http_server_7_5.py::TestFunctionsEmptyForStoppedEngines::test_running_engines_return_list_type",
    "test_http_server_7_6.py::TestFunctionsNoEngineAllEmpty::test_no_factory_all_lists_empty",
    "test_http_server_7_6.py::TestFunctionsNoEngineAllEmpty::test_no_factory_all_three_keys_present",
    "test_http_server_7_6.py::TestFunctionsNoEngineAllEmpty::test_no_factory_response_status_is_ok",
)
_NEEDS_NO_LAUNCHER = (
    "test_start_studio_4_4.py::TestEnabledLanguagesControlProcessLaunch::test_each_process_has_correct_pipe_name_arg",
    "test_start_studio_4_4.py::TestEnabledLanguagesControlProcessLaunch::test_each_process_has_rj2xcl_home_in_env",
    "test_start_studio_4_4.py::TestEnabledLanguagesControlProcessLaunch::test_exactly_enabled_languages_are_launched",
    "test_start_studio_4_4.py::TestEnabledLanguagesControlProcessLaunch::test_no_binary_in_control_dir_launches_nothing",
    "test_start_studio_4_4.py::TestEnabledLanguagesControlProcessLaunch::test_only_enabled_subsets_are_launched",
)


def pytest_collection_modifyitems(config, items):
    pipes = _engine_pipes_present()
    launcher = _studio_launcher_running()
    for item in items:
        nid = item.nodeid.replace("\\", "/")
        if pipes and any(e in nid for e in _NEEDS_NO_ENGINE_PIPES):
            item.add_marker(pytest.mark.skip(
                reason="requiere los motores de produccion detenidos: hay pipes neven_* reales "
                       "y el servidor los usa en vez de un cliente simulado"))
        elif launcher and any(e in nid for e in _NEEDS_NO_LAUNCHER):
            item.add_marker(pytest.mark.skip(
                reason="requiere Studio de produccion detenido: el mutex Global\\NEVEN_Studio_Launcher "
                       "esta tomado y start_studio.main() termina con SystemExit(1)"))


# Limite de tiempo por test. Si esta instalado pytest-timeout se usa ese plugin
# (opcion --timeout). Si no, un vigilante propio: al vencer el plazo vuelca las
# pilas, lanza una excepcion en el hilo del test y, si el test sigue bloqueado
# tras un margen, aborta el proceso con codigo 3 en vez de colgarse.
_TIMEOUT_S = int(os.environ.get("NEVEN_TEST_TIMEOUT", "120"))
_GRACE_S = 10


class NevenTestTimeout(Exception):
    pass


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    if _TIMEOUT_S <= 0 or item.config.pluginmanager.hasplugin("timeout"):
        yield
        return
    main_id = threading.get_ident()
    done = threading.Event()

    def _watch():
        if done.wait(_TIMEOUT_S):
            return
        sys.__stderr__.write("\n[NEVEN] %s supero %d s; pilas de los hilos:\n" % (item.nodeid, _TIMEOUT_S))
        faulthandler.dump_traceback(file=sys.__stderr__, all_threads=True)
        ctypes.pythonapi.PyThreadState_SetAsyncExc(
            ctypes.c_ulong(main_id), ctypes.py_object(NevenTestTimeout))
        if not done.wait(_GRACE_S):
            sys.__stderr__.write("[NEVEN] %s sigue bloqueado; se aborta la suite (codigo 3)\n" % item.nodeid)
            sys.__stderr__.flush()
            os._exit(3)

    watcher = threading.Thread(target=_watch, daemon=True)
    watcher.start()
    try:
        yield
    finally:
        done.set()
