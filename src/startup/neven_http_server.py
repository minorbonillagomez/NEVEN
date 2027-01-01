# ═══════════════════════════════════════════════════════════════════════════════
# NEVEN v3.0 — HTTP Server for Task Pane
# ═══════════════════════════════════════════════════════════════════════════════
# Serves the Task Pane HTML/JS and exposes REST API endpoints for DuckDB queries.
# Runs on a dedicated daemon thread inside ControlPython.exe.
# Binds to localhost:5555 (HTTPS) with fallback to 5556.
#
# Endpoints:
#   GET  /health           → Server status
#   GET  /taskpane.html    → Main Task Pane UI
#   GET  /assets/*         → Static assets (CSS, JS, icons)
#   GET  /viewers/*        → Existing viewer HTML files
#   POST /api/analyze      → Descriptive statistics via DuckDB
#   POST /api/groupby      → Live GROUP BY aggregation
#   POST /api/query        → Arbitrary SQL execution (SELECT only)
#   POST /api/r            → Execute R code via PipeClient (task 6.2)
#   POST /api/python       → Execute Python code via PipeClient (task 6.2)
#   POST /api/julia        → Execute Julia code via PipeClient (task 6.2)
#   POST /api/rpivot       → RPivot table generation via R (task 7.3)
#   GET  /api/engines      → Pipe-probe each language engine (task 7.1)
#   GET  /api/functions    → List registered functions per language (task 7.2)
#   POST /api/sheet/analyze→ Extract formula metadata for AI (hybrid JS+Python)
#   POST /api/workbook/analyze → Analyze entire workbook with cross-sheet refs
#   GET  /api/ontology/domains → List available ontology domains
#   GET  /api/ontology/domain/{id}/stats → Get domain statistics
#   GET  /api/ontology/search?q=term&domain=excel → Search knowledge graph
#   GET  /api/ontology/graph?domain=X&format=vis|3d → Graph data for visualizer
#   GET  /api/charts                → List all chart types (anyplot ontology)
#   GET  /api/charts/search?q=...&lang=es → Search charts by text
#   GET  /api/charts/recommend?types=...  → Recommend charts by data types
#   GET  /api/charts/stats          → Chart catalog statistics
#   GET  /api/charts/{id}           → Get chart details
#   GET  /api/charts/{id}/code      → Get implementation code
#   GET  /api/ayuda/funciones → Diccionario dinámico de funciones NevenX

import os
import re
import sys
import json
import ssl
import shutil
import time
import threading
import logging
import contextlib
import socket as _socket
from http.server import HTTPServer, ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote, parse_qs
from urllib.parse import parse_qs as _parse_qs  # do_GET importa parse_qs localmente

# ═══════════════════════════════════════════════════════════════════════════════
# Logging Configuration
# ═══════════════════════════════════════════════════════════════════════════════
_log = logging.getLogger("NEVEN.HTTP")
# Default INFO; set NEVEN_LOG_LEVEL=DEBUG to opt in to verbose logging.
_LOG_LEVEL = getattr(logging, os.environ.get("NEVEN_LOG_LEVEL", "INFO").strip().upper(), logging.INFO)
if not isinstance(_LOG_LEVEL, int):
    _LOG_LEVEL = logging.INFO
_log.setLevel(_LOG_LEVEL)

# Console handler with format
if not _log.handlers:
    _console = logging.StreamHandler(sys.stderr)
    _console.setLevel(logging.INFO)
    _console.setFormatter(logging.Formatter(
        "[%(name)s] %(levelname)s: %(message)s"
    ))
    _log.addHandler(_console)

    # File handler (optional, rotates at 10MB x 3 backups)
    _log_dir = os.environ.get("NEVEN_LOG_DIR", r"C:\NEVEN")
    _log_file = os.path.join(_log_dir, "neven_http.log")
    try:
        from logging.handlers import RotatingFileHandler
        _file_handler = RotatingFileHandler(
            _log_file, maxBytes=10*1024*1024, backupCount=3, encoding="utf-8"
        )
        _file_handler.setLevel(_LOG_LEVEL)
        _file_handler.setFormatter(logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s"
        ))
        _log.addHandler(_file_handler)
    except Exception:
        pass  # File logging optional

# ─── pipe_client imports (optional — only needed for Script endpoints) ────────
# pipe_client.py lives in TaskPane/, which is one level up from ControlPython/startup/.
# We add TaskPane to sys.path lazily so the server can still start without it.
try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
    # TaskPane is at C:\NEVEN\TaskPane, startup is at C:\NEVEN\startup
    # So we need to go up one level then into TaskPane
    _TASKPANE = os.path.normpath(os.path.join(_HERE, "..", "TaskPane"))
    if _TASKPANE not in sys.path and os.path.isdir(_TASKPANE):
        sys.path.insert(0, _TASKPANE)
    from pipe_client import (  # type: ignore[import]
        PipeClientError as _PipeClientError,
        PipeTimeoutError as _PipeTimeoutError,
        variable_to_python as _variable_to_python,
    )
    _PIPE_CLIENT_AVAILABLE = True
except ImportError:
    # In environments without pipe_client (e.g. production before TaskPane is
    # installed) the Script endpoints return 503 anyway because no factory is
    # registered, so these stubs are only reached in unit tests that mock
    # _handle_script directly.
    class _PipeClientError(Exception):  # type: ignore[no-redef]
        pass

    class _PipeTimeoutError(_PipeClientError):  # type: ignore[no-redef]
        pass

    def _variable_to_python(var):  # type: ignore[misc]
        return None

    _PIPE_CLIENT_AVAILABLE = False

# Data Lab handler (nuevo en Data Lab V1)
try:
    from datalab_handler import DataLabHandler as _DataLabHandler  # type: ignore
    _datalab_handler = _DataLabHandler()
    _DATALAB_AVAILABLE = True
except ImportError:
    _DATALAB_AVAILABLE = False

# Sheet Analyzer — extrae metadatos de fórmulas Excel para el agente IA
try:
    from sheet_analyzer import analyze_sheet as _analyze_sheet  # type: ignore
    from sheet_analyzer import analyze_workbook as _analyze_workbook  # type: ignore
    _SHEET_ANALYZER_AVAILABLE = True
except ImportError:
    _SHEET_ANALYZER_AVAILABLE = False

    def _analyze_sheet(body):  # type: ignore[misc]
        return {"status": "error", "message": "Sheet analyzer not available"}

    def _analyze_workbook(body):  # type: ignore[misc]
        return {"status": "error", "message": "Workbook analyzer not available"}

# Package Manager Service
try:
    from package_manager_service import (  # type: ignore
        init_pkg_service as _init_pkg_service,
        PackageManagerService as _PackageManagerService,
    )
    _PKG_IMPORT_OK = True
except ImportError:
    _PKG_IMPORT_OK = False

_pkg_service: object = None
_PKG_SERVICE_AVAILABLE = False

# Config Manager — perfiles AI/DB con credenciales seguras (v2.0)
try:
    from config_manager import (  # type: ignore
        get_config_manager as _get_config_manager,
        reload_config as _reload_config,
        ConfigManager as _ConfigManager,
        AI_PROVIDERS, AI_MODELS, DB_TYPES, DB_DEFAULT_PORTS,
    )
    _CONFIG_MANAGER_AVAILABLE = True
except ImportError:
    _CONFIG_MANAGER_AVAILABLE = False
    _get_config_manager = None
    _reload_config = None
    AI_PROVIDERS = []
    AI_MODELS = {}
    DB_TYPES = []
    DB_DEFAULT_PORTS = {}


# RAG Engine — Ontology-Guided Retrieval Augmented Generation
try:
    from rag_engine import (  # type: ignore
        get_rag_engine as _get_rag_engine,
        RAGEngine as _RAGEngine,
    )
    _RAG_AVAILABLE = True
except ImportError as e:
    _RAG_AVAILABLE = False
    _get_rag_engine = None
    _RAGEngine = None

# Skill Loader — carga skills de C:\NEVEN\skills\ para system prompts
try:
    from skill_loader import (  # type: ignore
        get_skill_system_prompt as _get_skill_system_prompt,
        load_skills_for_agent as _load_skills_for_agent,
        build_skill_catalog_line as _build_skill_catalog_line,
    )
    _SKILL_LOADER_AVAILABLE = True
except ImportError:
    _SKILL_LOADER_AVAILABLE = False
    _get_skill_system_prompt = None
    _load_skills_for_agent = None
    _build_skill_catalog_line = None
# Verificacion de sandbox (A-10): puerto de SandboxVerifier.cc. Sin ella los endpoints de
# ejecucion de codigo responden 503 (falla cerrado).
try:
    import sandbox_guard as _sandbox_guard  # type: ignore
except Exception as _e_sg:  # pragma: no cover
    _sandbox_guard = None
    logging.getLogger("neven.http").error("sandbox_guard no disponible: %s", _e_sg)
# Creador de funciones (SKILL neven-crear-funcion en el agente de Studio)
try:
    import creador_funciones as _creador  # type: ignore
except Exception as _e_creador:  # pragma: no cover - los endpoints responden 503
    _creador = None
    logging.getLogger("neven.http").warning("creador_funciones no disponible: %s", _e_creador)


# Chart Ontology — catálogo de gráficos para el agente agnóstico
try:
    _SCRIPTS_ONTOLOGY = r"C:\NEVEN\scripts\ontology"
    if _SCRIPTS_ONTOLOGY not in sys.path and os.path.isdir(_SCRIPTS_ONTOLOGY):
        sys.path.insert(0, _SCRIPTS_ONTOLOGY)
    from chart_handlers import handle_charts_request as _handle_charts_request  # type: ignore
    _CHART_ONTOLOGY_AVAILABLE = True
    _CHART_ONTOLOGY_ERROR = ""
except ImportError as _e_chart:
    _CHART_ONTOLOGY_AVAILABLE = False
    _CHART_ONTOLOGY_ERROR = str(_e_chart)
    _handle_charts_request = None


# 6 ERROR_INVALID_HANDLE: the cached client was already closed (handle None);
# 109 ERROR_BROKEN_PIPE; 232 ERROR_NO_DATA; 233 ERROR_PIPE_NOT_CONNECTED.
_BROKEN_PIPE_CODES = (6, 109, 232, 233)
_WIN32_BROKEN_RE = re.compile(r"win32 error (?:6|109|232|233)\b")


def _is_broken_pipe(exc: Exception, msg: str) -> bool:
    """Return True when *exc* indicates the Named Pipe connection was lost.

    Req 8.4: triggers the single reconnect attempt inside ``_handle_script``.
    """
    if isinstance(exc, OSError):
        return True
    # pywintypes.error is not an OSError: its args[0] is the Win32 code
    # (232 ERROR_NO_DATA, 109 ERROR_BROKEN_PIPE, 233 ERROR_PIPE_NOT_CONNECTED).
    code = getattr(exc, "winerror", None)
    args = getattr(exc, "args", ())
    if code is None and args and isinstance(args[0], int):
        code = args[0]
    if code in _BROKEN_PIPE_CODES:
        return True
    lowered = msg.lower()
    if "pipe closed" in lowered or "broken pipe" in lowered:
        return True
    return _WIN32_BROKEN_RE.search(lowered) is not None

# ─── Win32 pipe-probe imports (Windows only) ──────────────────────────────────
try:
    import win32file  # type: ignore
    import win32con   # type: ignore
    import win32pipe  # type: ignore
    import pywintypes  # type: ignore
    _WIN32_AVAILABLE = True
except ImportError:
    win32file = None   # type: ignore
    win32pipe = None   # type: ignore
    win32con = None    # type: ignore
    pywintypes = None  # type: ignore
    _WIN32_AVAILABLE = False


# ─── Pipe probe helper ────────────────────────────────────────────────────────

def _probe_pipe(pipe_name: str) -> bool:
    """Return True if the named pipe exists, False otherwise.

    Uses ``WaitNamedPipe`` and never opens the pipe: closing a client on the
    primary instance of a ControlR makes that engine exit (controlr.cc), so a
    connect-and-close probe could kill a freshly relaunched engine.
    On non-Windows (or when pywin32 is unavailable) always returns False.

    Args:
        pipe_name: Full pipe path, e.g. ``\\\\.\\pipe\\neven_r``.

    Returns:
        True if the pipe exists (free or busy); False otherwise.
    """
    if not _WIN32_AVAILABLE:
        return False
    try:
        win32pipe.WaitNamedPipe(pipe_name, 1)
        return True
    except pywintypes.error as e:
        # 121 = ERROR_SEM_TIMEOUT: the pipe exists but every instance is busy
        return e.winerror == 121
    except Exception:
        return False


# ─── Dynamic pipe discovery ───────────────────────────────────────────────────

# Cache for discovered pipe names: {"r": "\\.\pipe\RJ2XCL2-PIPE-R-12345", ...}
_discovered_pipes: dict = {}
_discovered_pipes_lock = threading.Lock()
_invalidated_pipe_langs: set = set()  # langs whose factory entry was dropped after a failed reconnect


class EngineStartingError(KeyError):
    """The Studio supervisor is (re)launching the engine of *lang*."""
    engine_starting = True

    def __init__(self, lang: str):
        super().__init__(f"{lang} engine is restarting")
        self.lang = lang


def _engine_gate(lang: str, pipe_path: str | None) -> str | None:
    """Ask the Studio supervisor for an own engine when only the XLL's (or none) is found.

    Returns the pipe path to use (rediscovered when the supervisor reports the
    engine ready). Raises ``EngineStartingError`` while it is being relaunched.
    Without a supervisor in ``_config`` the path is returned unchanged.
    """
    relauncher = _config.get("engine_relauncher")
    if relauncher is None:
        return pipe_path
    if pipe_path is not None and pipe_path.lower().endswith("\\neven_" + lang.lower()):
        return pipe_path
    try:
        state = relauncher(lang)
    except Exception as exc:
        _log.warning(f"engine_relauncher failed for {lang}: {exc}")
        return pipe_path
    if state == "starting":
        raise EngineStartingError(lang)
    if state == "ready":
        with _discovered_pipes_lock:
            _discovered_pipes.pop(lang, None)
        return _discover_pipe(lang)
    return pipe_path


def _discover_pipe(lang: str) -> str | None:
    """Discover the Named Pipe for a language engine dynamically.

    Searches for pipes in two patterns:
    1. Fixed names from start_studio.py: ``neven_r``, ``neven_python``, ``neven_julia``
    2. Dynamic names from XLL: ``RJ2XCL2-PIPE-{LANG}-{PID}`` (e.g., ``RJ2XCL2-PIPE-R-214888``)

    Args:
        lang: Language identifier ("r", "python", "julia").

    Returns:
        Full pipe path if found, or ``None`` if no matching pipe exists.
    """
    lang_upper = lang.upper()
    lang_lower = lang.lower()
    
    # Check cache first
    with _discovered_pipes_lock:
        if lang in _discovered_pipes:
            cached = _discovered_pipes[lang]
            # Verify cached pipe still exists
            if _probe_pipe(cached):
                return cached
            # Cache invalid, clear it
            del _discovered_pipes[lang]
    
    pipe_dir = r"\\.\pipe"
    
    # Strategy 1: Check fixed pipe name (start_studio.py style)
    fixed_name = f"neven_{lang_lower}"
    fixed_path = f"{pipe_dir}\\{fixed_name}"
    if _probe_pipe(fixed_path):
        with _discovered_pipes_lock:
            _discovered_pipes[lang] = fixed_path
        return fixed_path
    
    # Strategy 2: Enumerate dynamic pipes (XLL style)
    pattern_prefix = f"RJ2XCL2-PIPE-{lang_upper}-"
    
    try:
        import os
        for name in os.listdir(pipe_dir):
            # Match pattern: RJ2XCL2-PIPE-R-{PID} (without -CB or -M suffix)
            if name.startswith(pattern_prefix) and not name.endswith(("-CB", "-M", "-STDOUT", "-STDERR")):
                full_path = f"{pipe_dir}\\{name}"
                if _probe_pipe(full_path):
                    # Cache and return
                    with _discovered_pipes_lock:
                        _discovered_pipes[lang] = full_path
                    return full_path
    except OSError:
        # Pipe directory enumeration failed
        pass
    
    return None


def _get_engine_status() -> dict:
    """Get availability status of all language engines.

    ALWAYS uses dynamic pipe discovery to verify engines are actually running.
    Does not trust factory registration alone - the pipe must exist and respond.

    Returns:
        Dict with keys "r", "python", "julia" and boolean values indicating
        whether each engine is available (pipe exists and is responsive).
    """
    result = {}
    for lang in ("r", "python", "julia"):
        # Always verify via dynamic discovery - don't trust factory alone
        # This handles Excel restarts, PID changes, and stale pipes
        pipe_path = _discover_pipe(lang)
        result[lang] = pipe_path is not None
    return result


# ─── Engine availability (motores opcionales) ─────────────────────────────────
# NEVEN nunca instala un motor: solo informa y enlaza al sitio oficial.
# Las URLs son las del catalogo de Common/engine_availability.h y de
# Get-EngineStatus en Install/Install-NEVEN.ps1; las tres son HTTPS y fijas.

_ENGINE_DOWNLOAD_URLS = {
    "r":      "https://cran.r-project.org/bin/windows/base/",
    "julia":  "https://julialang.org/downloads/",
    "python": "https://www.python.org/downloads/",
}

#: Seccion NEVEN.<Lang> de neven-config.json que corresponde a cada motor.
_ENGINE_CONFIG_SECTIONS = {"r": "R", "julia": "Julia", "python": "Python"}

#: Fichero que debe existir bajo <home> para considerar el motor instalado.
_ENGINE_HOME_MARKERS = {
    "r":      os.path.join("bin", "x64", "R.dll"),
    "julia":  os.path.join("bin", "julia.exe"),
    "python": "python.exe",
}

#: Ejecutable buscado en el PATH cuando el config no declara un home valido.
_ENGINE_PATH_EXECUTABLES = {"r": "R", "julia": "julia", "python": "python"}

#: Config que escribe el instalador y que lee el XLL.
_CONFIG_JSON_PATH = r"C:\NEVEN\neven-config.json"


def _engine_home_is_installed(lang: str, home: str) -> bool:
    """Return True when *home* holds a real installation of *lang*."""
    marker = _ENGINE_HOME_MARKERS.get(lang)
    if not home or marker is None:
        return False
    return os.path.isfile(os.path.join(home, marker))


def _engine_home_from_executable(lang: str, exe_path: str) -> str:
    """Walk up from *exe_path* to the directory that holds the engine marker."""
    exe_dir = os.path.dirname(os.path.abspath(exe_path))
    candidate = exe_dir
    for _ in range(3):
        if _engine_home_is_installed(lang, candidate):
            return candidate
        parent = os.path.dirname(candidate)
        if parent == candidate:
            break
        candidate = parent
    return exe_dir


def _detect_engine_installations(config_path=None) -> dict:
    r"""Describe every language engine without installing or downloading anything.

    Combines the user's decision (``NEVEN.<Lang>.enabled`` and ``home`` in
    neven-config.json) with a check of that home on disk, ``shutil.which`` as a
    fallback when no home is declared, and the live pipe probe of
    :func:`_get_engine_status`.

    Args:
        config_path: neven-config.json to read.  Defaults to
            ``C:\NEVEN\neven-config.json``.  A missing or malformed file is not
            an error: every engine is reported as not enabled.

    Returns:
        Dict keyed by ``"r"``, ``"julia"`` and ``"python"``; each value is
        ``{"enabled": bool, "installed": bool, "home": str, "running": bool,
        "url": str}``.  ``enabled`` mirrors the config exactly as the XLL reads
        it (``language_service.cc``): a section without the ``enabled`` key is
        enabled, a section that is absent altogether is not declared and
        therefore not enabled.  ``installed`` is True when an installation was
        found on this machine, ``running`` when the engine pipe answers, and
        ``url`` is the official download page — informational only, NEVEN does
        not install engines.
    """
    if config_path is None:
        config_path = _CONFIG_JSON_PATH

    config = {}
    try:
        with open(config_path, 'r', encoding='utf-8-sig') as f:
            config = json.load(f)
    except (OSError, ValueError) as exc:
        _log.warning(f"[Engines] No se pudo leer {config_path}: {exc}")
    if not isinstance(config, dict):
        config = {}

    neven = config.get('NEVEN')
    if not isinstance(neven, dict):
        neven = {}

    running = _get_engine_status()
    result = {}

    for lang, url in _ENGINE_DOWNLOAD_URLS.items():
        section = neven.get(_ENGINE_CONFIG_SECTIONS[lang])
        declared = isinstance(section, dict)
        if not declared:
            section = {}

        enabled = declared and section.get('enabled', True) is not False

        home = section.get('home')
        home = home.strip() if isinstance(home, str) else ''

        installed = _engine_home_is_installed(lang, home)
        if not installed and not home:
            # Sin home declarado, el PATH es el ultimo recurso. Con un home
            # declarado se respeta la decision del usuario: si ese home no
            # contiene el motor, se informa como no instalado.
            found = shutil.which(_ENGINE_PATH_EXECUTABLES[lang])
            if found:
                installed = True
                home = _engine_home_from_executable(lang, found)

        result[lang] = {
            "enabled": enabled,
            "installed": installed,
            "home": home,
            "running": bool(running.get(lang)),
            "url": url,
        }

    return result


# ─── Configuration ────────────────────────────────────────────────────────────

_server_instance = None
_server_port = None
_config = {}

# ─── Session security (SEC-01 / SEC-03) ───────────────────────────────────────
# A random secret is generated each time the server starts. Clients (TaskPane,
# Ribbon, Core) send it in the X-NEVEN-Token header on every POST. The TaskPane
# receives it as a <meta> tag injected into the HTML it is served; native
# clients read it from the per-user token file.
import hmac as _hmac
import secrets as _secrets

TOKEN_HEADER = "X-NEVEN-Token"
_session_token = None
_LOCAL_HOSTNAMES = ("localhost", "127.0.0.1", "::1")


def _token_file_path():
    """Per-user file where native clients read the session secret."""
    custom = _config.get("tokenFile")
    if custom:
        return custom
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "NEVEN", "session.token")


def _init_session_token():
    """Generate a new secret and publish it to the per-user token file."""
    global _session_token
    _session_token = _secrets.token_urlsafe(32)
    path = _token_file_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(_session_token)
    except OSError as e:
        _log.error(f"Cannot write session token file {path}: {e}. "
                   "Ribbon and native clients will be rejected (HTTP 401).")
    return _session_token


def _port_is_ours(port):
    """True only if port is the port this server listens on (None = not started: reject)."""
    return _server_port is not None and port == _server_port
def _host_is_local(host_header):
    """True if a Host header names this machine on this server's exact port."""
    h = (host_header or "").strip().lower()
    if h.startswith("["):
        h, _, rest = h[1:].partition("]")
        port_s = rest[1:] if rest.startswith(":") else ""
    else:
        h, _, port_s = h.partition(":")
    return h in _LOCAL_HOSTNAMES and port_s.isascii() and port_s.isdigit() and _port_is_ours(int(port_s))


def _origin_is_local(origin):
    """True if an Origin is http(s) on a local hostname AND this server's exact port."""
    try:
        u = urlparse(origin)
        return (u.scheme in ("http", "https") and (u.hostname or "").lower() in _LOCAL_HOSTNAMES
                and u.port is not None and _port_is_ours(u.port))
    except ValueError:
        return False


def _token_matches(supplied):
    """Constant-time comparison against the session secret."""
    if not _session_token or not supplied:
        return False
    return _hmac.compare_digest(supplied.encode("utf-8"), _session_token.encode("utf-8"))


# ─── Audiobook server (PROD-01 / A-02) ───────────────────────────────────────
AUDIOBOOK_DEFAULT_PORT = 5557
AUDIOBOOK_SERVICE_NAME = "neven-audiobook"
_audiobook_proc = None
_audiobook_log_path = None


def _full_config_path():
    """neven-config.json completo (el _config del servidor es solo la seccion TaskPane)."""
    static_dir = _config.get("staticDir", r"C:\NEVEN\taskpane").rstrip('/\\')
    return os.path.join(os.path.dirname(static_dir), "neven-config.json")


#: Interruptor del asistente "Crear funcion NEVEN": TaskPane.creadorFunciones en neven-config.json.
CREADOR_FEATURE_KEY = "creadorFunciones"


def _creador_habilitado():
    """True solo si TaskPane.creadorFunciones es el booleano true (congelado por defecto).

    Una clave presente en el _config del servidor manda (pruebas, start_studio); si no esta, se lee la seccion
    TaskPane de neven-config.json. Falta, null, texto u otro valor dejan el asistente congelado."""
    if CREADOR_FEATURE_KEY in _config:
        return _config[CREADOR_FEATURE_KEY] is True
    try:
        with open(_full_config_path(), "r", encoding="utf-8-sig") as fh:
            section = json.load(fh).get("TaskPane")
        return isinstance(section, dict) and section.get(CREADOR_FEATURE_KEY) is True
    except (OSError, ValueError, AttributeError):
        return False


def _audiobook_config():
    """Seccion Audiobook de neven-config.json ({} si falta o no se puede leer)."""
    path = _full_config_path()
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            section = json.load(fh).get("Audiobook")
        return section if isinstance(section, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def _audiobook_port():
    """Puerto del servidor de audiolibros: Audiobook.port o 5557 (el hijo valida el valor)."""
    port = _audiobook_config().get("port", AUDIOBOOK_DEFAULT_PORT)
    if isinstance(port, int) and not isinstance(port, bool) and 1 <= port <= 65535:
        return port
    return AUDIOBOOK_DEFAULT_PORT


def _audiobook_probe(port):
    """Que hay en 127.0.0.1:<port>. Devuelve (kind, health) con kind en
    'free' (nadie escucha), 'ours' (servidor de audiolibros de NEVEN) o 'foreign'."""
    import http.client
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", "/api/health")
        resp = conn.getresponse()
        raw = resp.read(65536)
    except ConnectionRefusedError:
        return "free", None
    except TimeoutError:
        # Sin respuesta a tiempo: si nuestro hijo sigue vivo, esta arrancando lento.
        proc = _audiobook_proc
        if proc is not None and proc.poll() is None:
            return "starting", None
        return _audiobook_port_listening(port), None
    except OSError:
        # Conecto o hubo timeout sin respuesta HTTP valida: algo ocupa el puerto.
        return _audiobook_port_listening(port), None
    except http.client.HTTPException:
        return "foreign", None
    finally:
        conn.close()
    try:
        health = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError:
        return "foreign", None
    if isinstance(health, dict) and health.get("service") == AUDIOBOOK_SERVICE_NAME:
        return "ours", health
    return "foreign", None


def _audiobook_port_listening(port):
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1)
    try:
        return "foreign" if s.connect_ex(("127.0.0.1", port)) == 0 else "free"
    finally:
        s.close()


def _audiobook_log_tail(max_lines=10):
    path = _audiobook_log_path
    if not path:
        return ""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - 4096))
            data = fh.read()
    except OSError:
        return ""
    lines = [ln for ln in data.decode("utf-8", errors="replace").splitlines() if ln.strip()]
    return "\n".join(lines[-max_lines:])


# Paquetes de Python que el servidor de audiolibros importa al arrancar: (modulo de import, nombre en pip).
# Se comprobo que `import api.routes` falla si falta cualquiera de ellos. Los opcionales (qrcode, piper,
# argostranslate, deepl, marker) se importan solo al usarse y no estan aqui.
_AUDIOBOOK_REQUIRED_MODULES = [
    ("flask", "flask"),
    ("ebooklib", "ebooklib"),
    ("lxml", "lxml"),
    ("fitz", "PyMuPDF"),
    ("markitdown", "markitdown"),
    ("pyttsx3", "pyttsx3"),
    ("edge_tts", "edge-tts"),
]
def _audiobook_missing_packages():
    """Nombres pip de los paquetes obligatorios que faltan en el interprete (sys.executable) que lanzara el hijo."""
    import importlib.util
    missing = []
    for module, pip_name in _AUDIOBOOK_REQUIRED_MODULES:
        try:
            found = importlib.util.find_spec(module) is not None
        except (ImportError, ValueError):
            found = False
        if not found:
            missing.append(pip_name)
    return missing
def _audiobook_server_path():
    audiobook_dir = _config.get("audiobookDir", r"C:\NEVEN\Audiobook")
    return audiobook_dir, os.path.join(audiobook_dir, "neven_audiobook_server.py")
def _audiobook_not_installed_message(audiobook_server):
    return (f"El servidor de audiolibros no esta instalado: falta {audiobook_server}. "
            "Reinstale NEVEN o copie la carpeta Audiobook a esa ruta.")
def _audiobook_missing_packages_message(missing):
    names = " ".join(missing)
    return (f"Faltan paquetes de Python para el audiolibro: {', '.join(missing)}. "
            f"Ejecute en una celda: =P.Instalar(\"{names}\") o en una consola: "
            f"\"{sys.executable}\" -m pip install {names}")
def _audiobook_state():
    """Estado en vivo del servidor de audiolibros: (state, port, detail)."""
    port = _audiobook_port()
    kind, health = _audiobook_probe(port)
    if kind == "ours":
        studio = health.get("studio_port")
        if studio is not None and studio != _server_port:
            return "port_in_use", port, (
                f"El servidor de audiolibros del puerto {port} fue iniciado para NEVEN Studio "
                f"en el puerto {studio}, no en el {_server_port}. Cierrelo y pulse Iniciar.")
        return "running", port, ""
    if kind == "starting":
        return "starting", port, ""
    if kind == "foreign":
        return "port_in_use", port, (
            f"El puerto {port} esta ocupado por otro programa. Cierrelo o cambie "
            "Audiobook.port en neven-config.json.")
    proc = _audiobook_proc
    if proc is None:
        return "not_running", port, ""
    rc = proc.poll()
    if rc is None:
        return "starting", port, ""
    tail = _audiobook_log_tail()
    return "failed", port, (f"El servidor de audiolibros termino con codigo {rc}."
                            + (f" Ultimas lineas del registro:\n{tail}" if tail else ""))


def _resolve_save_path(path, allowed_dirs):
    """Resolve *path* (relative paths are taken inside allowed_dirs[0]).

    Returns the real absolute path if it lies inside one of *allowed_dirs*
    (after resolving '..' and symlinks), otherwise None.
    """
    candidate = path if os.path.isabs(path) else os.path.join(allowed_dirs[0], path)
    real = os.path.realpath(candidate)
    for d in allowed_dirs:
        base = os.path.realpath(d)
        try:
            if os.path.commonpath([real, base]) == base and real != base:
                return real
        except ValueError:
            continue
    return None

# ── Estado global del contexto Excel → Tab IA ─────────────────────────────
# Almacena el último contexto publicado por =NEVEN.IA.Contexto()
# Se consume al ser leído por GET /api/ai/context/pending
_excel_context_lock    = threading.Lock()
_excel_context_pending = None   # {text, timestamp, source, columns, n_rows}

# ── Señal de show-taskpane (desde Ribbon) ─────────────────────────────────
# Se activa via POST /api/show-taskpane y se consume via GET /api/show-taskpane/poll
_show_taskpane_lock    = threading.Lock()
_show_taskpane_signal  = False   # True cuando el Ribbon solicita mostrar el TaskPane

DEFAULT_CONFIG = {
    "enabled": True,
    "port": 5555,
    "fallbackPort": 5556,
    "certPath": "",
    "keyPath": "",
    "staticDir": "C:\\NEVEN\\taskpane",
    "viewersDir": "C:\\NEVEN\\workspace",
    "queryTimeoutSec": 30,
    "maxPayloadMB": 50,
    # pipe_client_factory: dict[str, Callable[[], PipeClient]]
    # Maps language name ("r", "python", "julia") to a zero-argument callable
    # that returns a connected PipeClient instance.  Injected by start_studio.py
    # (task 4.3) or by unit tests.  When absent, all Script endpoints return 503.
    "pipe_client_factory": {},
    "functions_dir": r"C:\NEVEN\functions",  # Directorio de sidecar JSONs
    # creadorFunciones no va aqui a proposito: sin la clave se lee TaskPane.creadorFunciones de neven-config.json
    # (default false = asistente "Crear funcion NEVEN" congelado).
}


# ─── Rate Limiter ─────────────────────────────────────────────────────────────

class RateLimiter:
    """Token-bucket rate limiter: max_requests per window_sec."""
    def __init__(self, max_requests=60, window_sec=60):
        self.max_requests = max_requests
        self.window_sec = window_sec
        self.requests = []
        self.lock = threading.Lock()

    def allow(self):
        now = time.time()
        with self.lock:
            self.requests = [t for t in self.requests if now - t < self.window_sec]
            if len(self.requests) >= self.max_requests:
                return False
            self.requests.append(now)
            return True


_rate_limiter = RateLimiter(max_requests=300, window_sec=60)

# --- Concurrencia del servidor ---------------------------------------------------------------
# El servidor atiende cada conexion en su propio hilo (_StudioServer, ThreadingHTTPServer con
# tope de hilos). El estado compartido se protege con un registro de locks por recurso
# (_LOCKS_RECURSO) que siempre se toman en el orden fijo de _RANGO_LOCK (sin interbloqueos):
#   estado    candado global: toda ruta que NO este en la tabla _RUTAS_RECURSOS lo toma (se atiende
#             de a una, como antes). Es el valor por defecto seguro para rutas sin auditar.
#   creador   instalacion/reversion de funciones del creador (escriben en la carpeta de funciones)
#   config    neven-config.json, perfiles, prompts, graficos del usuario, scripts guardados
#   rag       motor RAG y ontologias (el motor no es seguro entre hilos)
#   pkg       servicio de paquetes
#   bridge    archivos del bridge Excel <-> Studio
#   audiobook proceso del servidor de audiolibros
#   engine:*  una pipe nombrada por motor: una sola conversacion a la vez
# Las rutas de la tabla no toman 'estado': solo sus recursos. Lo que una ruta toca fuera de su
# tupla debe tener su propio lock (RateLimiter, _db_lock, s.lock del creador, etc.).
# Ver informe.md (inventario de estado compartido).
_ESTADO_LOCK = threading.RLock()
_ESPERA_CANDADO_S = 300          # espera maxima por el candado global (como antes)
_ESPERA_RECURSO_S = 60           # espera maxima por un lock de recurso (config, rag, pkg...)
_ESPERA_MOTOR_EXTRA_S = 30       # margen sobre timeout_ms al esperar el turno de un motor
_ESPERA_MOTOR_CORTA_S = 30       # rutas cortas (lista de funciones, paquetes)
_ESPERA_RAG_CHAT_S = 15          # el chat espera el turno del RAG; si no llega, responde sin contexto RAG

_LOCKS_RECURSO = {
    'estado': _ESTADO_LOCK,
    'creador': threading.RLock(),
    'config': threading.RLock(),
    'rag': threading.RLock(),
    'pkg': threading.RLock(),
    'bridge': threading.RLock(),
    'audiobook': threading.RLock(),
    'engine:r': threading.RLock(),
    'engine:python': threading.RLock(),
    'engine:julia': threading.RLock(),
}
_RANGO_LOCK = {n: i for i, n in enumerate(_LOCKS_RECURSO)}   # orden de insercion = orden de toma
_META_PIPES_LOCK = threading.RLock()   # factory de pipes, _invalidated_pipe_langs, _discovered_pipes
_DB_INIT_LOCK = threading.Lock()
_RAG_INIT_LOCK = threading.Lock()

# Rutas auditadas: recursos que toma cada una (() = ninguno; usan solo locks propios).
_RUTAS_RECURSOS = {
    'health': (),
    'api/ai/chat': (),                 # llama al LLM hasta 180 s: no toma nada durante la llamada
    'api/ai/context': (), 'api/ai/context/pending': (),          # _excel_context_lock
    'api/show-taskpane': (), 'api/show-taskpane/poll': (),       # _show_taskpane_lock
    'api/creador/info': (),
    'api/creador/install': ('creador',), 'api/creador/rollback': ('creador',),
    'api/r': (), 'api/python': (), 'api/julia': (), 'api/rpivot': (),   # lock del motor dentro
    'api/functions': (), 'api/datalab/run': (),                          # lock del motor dentro
    'api/load': (), 'api/load_file': (), 'api/query': (),                # _db_lock dentro
    'api/analyze': (), 'api/groupby': (),
    'api/ai/config': ('config',), 'api/engines': ('config',), 'api/engines/config': ('config',),
    'api/save_script': ('config',),
    'api/bridge/push': ('bridge',), 'api/bridge/write': ('bridge',),
    'api/bridge/pull': ('bridge',), 'api/bridge/status': ('bridge',),
    'api/audiobook/start': ('audiobook',), 'api/audiobook/status': ('audiobook',),
}
_PREFIJOS_RECURSOS = (
    ('api/creador/', ()),              # sesiones con _SESIONES_LOCK y s.lock; sin pipes ni DB
    ('api/config/', ('config',)),
    ('api/user-charts', ('config',)), ('api/charts', ('config',)),
    ('api/rag/', ('rag',)),
    ('api/ontology/', ('config', 'rag')),
    ('api/packages/', ('pkg',)),
)


class _Ocupado(Exception):
    """No hubo turno para un recurso dentro del plazo (se responde 503, nunca se cuelga)."""

    def __init__(self, recurso):
        super().__init__(f"recurso ocupado: {recurso}")
        self.recurso = recurso


@contextlib.contextmanager
def _tomar(nombres, espera_s):
    """Toma los locks de recurso *nombres* en el orden global fijo, con plazo total *espera_s*.

    Lanza _Ocupado si vence el plazo (los ya tomados se sueltan). Los locks son reentrantes."""
    orden = sorted(set(nombres), key=lambda n: _RANGO_LOCK[n])
    limite = time.monotonic() + max(0.0, float(espera_s))
    tomados = []
    try:
        for n in orden:
            if not _LOCKS_RECURSO[n].acquire(timeout=max(0.0, limite - time.monotonic())):
                raise _Ocupado(n)
            tomados.append(n)
        yield
    finally:
        for n in reversed(tomados):
            _LOCKS_RECURSO[n].release()


def _recursos_de_ruta(ruta):
    """Recursos de una ruta, o None si no esta auditada (entonces toma el candado global)."""
    if ruta in _RUTAS_RECURSOS:
        return _RUTAS_RECURSOS[ruta]
    for prefijo, recursos in _PREFIJOS_RECURSOS:
        if ruta.startswith(prefijo):
            return recursos
    if not ruta.startswith('api/'):
        return ()          # archivos estaticos de solo lectura
    return None


def _espera_motor(timeout_ms=None):
    """Segundos a esperar el turno de un motor: timeout_ms del script (60 s por defecto) + margen."""
    try:
        seg = float(timeout_ms) / 1000.0 if timeout_ms is not None else 60.0
    except (TypeError, ValueError):
        seg = 60.0
    return min(max(seg, 1.0), 600.0) + _ESPERA_MOTOR_EXTRA_S


class _ClienteSerializado:
    """Proxy de un PipeClient: cada llamada toma el lock de su motor (para hilos de fondo)."""

    def __init__(self, cliente, lang):
        self._cliente = cliente
        self._lang = lang

    def __getattr__(self, nombre):
        attr = getattr(self._cliente, nombre)
        if not callable(attr):
            return attr

        def _llamar(*args, **kwargs):
            with _tomar([f"engine:{self._lang}"], _ESPERA_MOTOR_CORTA_S):
                return attr(*args, **kwargs)
        return _llamar


def _escribir_atomico(ruta, texto):
    """Escribe *texto* (UTF-8 sin BOM) en *ruta* de forma atomica: archivo temporal + os.replace."""
    tmp = f"{ruta}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(tmp, 'w', encoding='utf-8', newline='') as f:
            f.write(texto)
        os.replace(tmp, ruta)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _json_atomico(ruta, datos, **kw):
    _escribir_atomico(ruta, json.dumps(datos, **kw))


# ─── DuckDB Engine ────────────────────────────────────────────────────────────

_db = None
_db_lock = threading.Lock()


def _get_db():
    """Get or create the DuckDB in-memory connection."""
    global _db
    if _db is None:
        with _DB_INIT_LOCK:
            if _db is None:
                import duckdb
                _db = duckdb.connect(database=':memory:')
    return _db


def _rag_engine_seguro():
    """_get_rag_engine() con la creacion perezosa (~5 s la primera vez) protegida contra dos hilos."""
    with _RAG_INIT_LOCK:
        return _get_rag_engine()


def load_data(columns, types, rows):
    """Create/replace the 'dataset' table from received data."""
    # Validar ANTES del DROP: una carga rechazada no debe destruir el dataset anterior.
    vistos = {}
    repetidos = []
    for c in columns:
        clave = str(c).lower()
        if clave in vistos and str(c) not in repetidos:
            repetidos.append(str(c))
        vistos[clave] = True
    if repetidos:
        raise ValueError(
            "Encabezados repetidos: " + ", ".join(repr(c) for c in repetidos)
            + ". Renombre las columnas en la hoja para que cada una tenga un nombre distinto "
            + "(DuckDB no distingue mayusculas) y vuelva a leer. El dataset anterior se conserva.")
    db = _get_db()
    with _db_lock:
        db.execute("DROP TABLE IF EXISTS dataset")
        # Map types
        type_map = {"numeric": "DOUBLE", "text": "VARCHAR", "date": "VARCHAR"}
        col_defs = ", ".join(
            f'"{c}" {type_map.get(types.get(c, "text"), "VARCHAR")}'
            for c in columns
        )
        db.execute(f"CREATE TABLE dataset ({col_defs})")
        if rows:
            placeholders = ", ".join(["?"] * len(columns))
            db.executemany(f"INSERT INTO dataset VALUES ({placeholders})", rows)
    return len(rows)


def execute_analyze():
    """Compute descriptive statistics for all columns in dataset."""
    db = _get_db()
    with _db_lock:
        cols_info = db.execute("DESCRIBE dataset").fetchall()
        row_count = db.execute("SELECT COUNT(*) FROM dataset").fetchone()[0]

    statistics = []
    for col_name, col_type, *_ in cols_info:
        dtype = col_type.upper()
        is_numeric = any(t in dtype for t in ['INT', 'FLOAT', 'DOUBLE', 'DECIMAL', 'NUMERIC', 'BIGINT', 'REAL'])

        stat = {"column": col_name, "type": col_type, "numeric": is_numeric}

        with _db_lock:
            na_count = db.execute(f'SELECT COUNT(*) - COUNT("{col_name}") FROM dataset').fetchone()[0]

        stat["na_count"] = int(na_count)
        stat["na_pct"] = round(na_count / max(row_count, 1) * 100, 2)

        if is_numeric:
            with _db_lock:
                r = db.execute(f'''SELECT
                    COUNT("{col_name}"), MIN("{col_name}"), MAX("{col_name}"),
                    AVG("{col_name}"), MEDIAN("{col_name}"), STDDEV("{col_name}"),
                    PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY "{col_name}"),
                    PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY "{col_name}"),
                    PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY "{col_name}"),
                    PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY "{col_name}"),
                    PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY "{col_name}"),
                    MODE() WITHIN GROUP (ORDER BY "{col_name}")
                    FROM dataset WHERE "{col_name}" IS NOT NULL''').fetchone()
            stat.update({
                "count": int(r[0] or 0), "min": float(r[1] or 0), "max": float(r[2] or 0),
                "mean": float(r[3] or 0), "median": float(r[4] or 0), "std": float(r[5] or 0),
                "q25": float(r[6] or 0), "q50": float(r[7] or 0), "q75": float(r[8] or 0),
                "q90": float(r[9] or 0), "q99": float(r[10] or 0), "mode": float(r[11] or 0)
            })
        else:
            with _db_lock:
                r = db.execute(f'SELECT COUNT(DISTINCT "{col_name}"), MODE("{col_name}") FROM dataset WHERE "{col_name}" IS NOT NULL').fetchone()
            stat.update({"unique": int(r[0] or 0), "mode": str(r[1] or "")})

        statistics.append(stat)

    return {"status": "ok", "statistics": statistics, "row_count": row_count, "col_count": len(cols_info)}


VALID_METRICS = {'SUM', 'AVG', 'COUNT', 'MIN', 'MAX', 'MEDIAN'}


def _is_numeric(v):
    """Return True if string v looks like a number."""
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def execute_groupby(group_column, value_column, metric):
    """Execute GROUP BY with validated metric on full dataset."""
    metric_upper = metric.upper()
    if metric_upper not in VALID_METRICS:
        raise ValueError(f"Invalid metric: {metric}. Valid: {', '.join(VALID_METRICS)}")

    if metric_upper == 'MEDIAN':
        agg_expr = f'MEDIAN("{value_column}")'
    else:
        agg_expr = f'{metric_upper}("{value_column}")'

    sql = f'SELECT "{group_column}" as grp, {agg_expr} as val FROM dataset GROUP BY "{group_column}" ORDER BY val DESC'

    db = _get_db()
    with _db_lock:
        result = db.execute(sql).fetchall()

    return {
        "status": "ok",
        "results": [{"group": str(r[0]) if r[0] is not None else "NULL", "value": float(r[1] or 0)} for r in result],
        "metric": metric_upper,
        "row_count": len(result)
    }


def execute_query(sql, page=1, page_size=100):
    """Execute SQL with timeout and pagination. SELECT only."""
    # Ignorar comentarios -- al validar el tipo de sentencia
    sql_clean = '\n'.join(
        line for line in sql.splitlines()
        if not line.strip().startswith('--')
    ).strip()
    sql_stripped = sql_clean.upper()
    if not sql_stripped.startswith(("SELECT", "WITH", "SHOW", "DESCRIBE")):
        raise ValueError("Only SELECT/WITH statements are allowed")

    timeout_sec = _config.get("queryTimeoutSec", 30)
    result_holder = {}
    error_holder = {}

    def run_query():
        try:
            db = _get_db()
            with _db_lock:
                res = db.execute(sql)
                result_holder["columns"] = [desc[0] for desc in res.description]
                result_holder["data"] = res.fetchall()
        except Exception as e:
            error_holder["message"] = str(e)

    thread = threading.Thread(target=run_query)
    thread.start()
    thread.join(timeout=timeout_sec)

    if thread.is_alive():
        return None, "Query exceeded 30 second timeout"

    if "message" in error_holder:
        return None, error_holder["message"]

    all_rows = result_holder["data"]
    total = len(all_rows)
    start = (page - 1) * page_size
    end = min(start + page_size, total)

    return {
        "status": "ok",
        "columns": result_holder["columns"],
        "rows": [[str(v) if v is not None else None for v in row] for row in all_rows[start:end]],
        "total_rows": total,
        "page": page,
        "total_pages": (total + page_size - 1) // page_size
    }, None


# ─── HTTP Request Handler ─────────────────────────────────────────────────────

# -- Visor de graficos (D11) ----------------------------------------------------
_VISOR_CLAVE_RE = re.compile(r'^[A-Za-z0-9_.-]{1,120}$')
_VISOR_FILE_TYPES = {'.pdf': 'application/pdf', '.png': 'image/png', '.jpg': 'image/jpeg',
                     '.gif': 'image/gif', '.svg': 'image/svg+xml'}


def _visor_dir():
    """bridge/visor junto al directorio del TaskPane (mismo criterio que bridge/)."""
    static_dir = _config.get("staticDir", "C:\\NEVEN\\taskpane").rstrip('/\\')
    return os.path.join(os.path.dirname(static_dir), "bridge", "visor")


_BRIDGE_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_PROMPT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _clave_bridge_valida(key):
    """True si *key* es un nombre de buffer del bridge seguro (sin rutas ni '..')."""
    return (isinstance(key, str) and bool(_BRIDGE_KEY_RE.match(key))
            and ".." not in key)


def _prompt_id_valido(pid):
    """True si *pid* es un id de prompt seguro (sin rutas, sin extension)."""
    return isinstance(pid, str) and bool(_PROMPT_ID_RE.match(pid))


def _ruta_dentro_de(base, ruta):
    """True si *ruta* resuelta queda dentro de *base* resuelta."""
    try:
        b = os.path.realpath(base)
        r = os.path.realpath(ruta)
        return os.path.commonpath([b, r]) == b
    except (ValueError, OSError):
        return False


class NEVENHandler(BaseHTTPRequestHandler):
    # Un cliente que no envia nada no puede retener un hilo mas de 30 s (lectura/escritura del socket).
    timeout = 30

    def setup(self):
        # El handshake TLS se hace aqui, en el hilo de la conexion, y no en accept(): un cliente
        # que conecta y calla no puede bloquear el bucle de aceptacion. Los chequeos de
        # Host/Origin/token corren despues, en do_GET/do_POST, igual que antes.
        sock = self.request
        if isinstance(sock, ssl.SSLSocket):
            sock.settimeout(_TIMEOUT_HANDSHAKE_S)
            sock.do_handshake()
        super().setup()
    """HTTP handler for NEVEN Task Pane server."""

    def log_message(self, format, *args):
        """Suppress default stderr logging."""
        pass

    def _get_pipe_client(self, lang: str, reconnect: bool = False):
        """Devuelve el PipeClient de *lang* (ver _get_pipe_client_impl). Atomico respecto de
        la factory, _invalidated_pipe_langs y _discovered_pipes. La conversacion con la pipe se
        serializa aparte con el lock engine:<lang> (_tomar)."""
        with _META_PIPES_LOCK:
            return NEVENHandler._get_pipe_client_impl(self, lang, reconnect)   # self puede ser None (pruebas)

    def _get_pipe_client_impl(self, lang: str, reconnect: bool = False):
        """Return a PipeClient for *lang* by calling the injected factory.
        With ``reconnect=True`` the cached client is discarded and the pipe is
        discovered again (``neven_<lang>`` first, then ``RJ2XCL2-PIPE-<L>-<pid>``),
        so an engine killed by the XLL zombie cleanup is replaced by a live one.
        The new client is stored in the factory. Raises ``KeyError`` when no
        pipe can be found or connected.

        If no factory is registered, attempts to discover the pipe dynamically
        by searching for pipes matching the pattern ``RJ2XCL2-PIPE-{LANG}-{PID}``.

        Args:
            lang: Language key — "r", "python", or "julia".

        Returns:
            A PipeClient instance produced by the registered factory callable,
            or a dynamically created PipeClient using the discovered pipe.

        Raises:
            KeyError: If *lang* has no factory registered and no pipe could be
                      discovered. Callers should map this to an HTTP 503 response.
        """
        factory = _config.get("pipe_client_factory", {})
        if reconnect:
            if lang in factory:
                try:
                    factory[lang]().close()
                except Exception:
                    pass
            with _discovered_pipes_lock:
                _discovered_pipes.pop(lang, None)
            pipe_path = _discover_pipe(lang)
            try:
                pipe_path = _engine_gate(lang, pipe_path)
            except EngineStartingError:
                factory.pop(lang, None)
                _invalidated_pipe_langs.add(lang)
                raise
            # A failed reconnect drops the closed cached client so the next
            # request rediscovers the pipe whatever error code it hits.
            if pipe_path is None or not _PIPE_CLIENT_AVAILABLE:
                factory.pop(lang, None)
                _invalidated_pipe_langs.add(lang)
                raise KeyError(f"No pipe discovered to reconnect for language: {lang!r}")
            try:
                from pipe_client import PipeClient  # type: ignore[import]
                fresh = PipeClient(pipe_path)
                fresh.connect()
            except Exception as exc:
                factory.pop(lang, None)
                _invalidated_pipe_langs.add(lang)
                raise KeyError(f"Failed to reconnect to pipe for {lang!r}: {exc}") from exc
            if lang in factory:
                factory[lang] = lambda _c=fresh: _c
            return fresh
        if lang in factory:
            return factory[lang]()
        
        # No factory registered — try dynamic discovery
        pipe_path = _engine_gate(lang, _discover_pipe(lang))
        if pipe_path is None:
            raise KeyError(f"No pipe_client_factory registered and no pipe discovered for language: {lang!r}")
        
        # Import PipeClient and create instance with discovered pipe
        if not _PIPE_CLIENT_AVAILABLE:
            raise KeyError(f"pipe_client module not available for language: {lang!r}")
        
        # Import at call time to avoid circular imports
        try:
            from pipe_client import PipeClient  # type: ignore[import]
            client = PipeClient(pipe_path)
            client.connect()
            if lang in _invalidated_pipe_langs:
                # Entry dropped after a failed reconnect: cache the new client again
                _invalidated_pipe_langs.discard(lang)
                factory[lang] = lambda _c=client: _c
            return client
        except Exception as exc:
            raise KeyError(f"Failed to connect to discovered pipe for {lang!r}: {exc}") from exc

    def _send_json(self, data, status=200):
        body = json.dumps(data).encode('utf-8')
        self.send_response(status)
        self._add_cors_headers()
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, message, status=400):
        self._send_json({"status": "error", "message": message}, status)

    def _add_cors_headers(self):
        # No wildcard: only a local Origin is echoed back.
        origin = self.headers.get('Origin')
        if origin and _origin_is_local(origin):
            self.send_header('Access-Control-Allow-Origin', origin)
            self.send_header('Vary', 'Origin')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type, ' + TOKEN_HEADER)
            self.send_header('Access-Control-Max-Age', '600')

    def _guard_local(self):
        """Reject requests whose Host or Origin is not local (DNS rebinding / web pages)."""
        host = self.headers.get('Host')
        origin = self.headers.get('Origin')
        if (not host or not _host_is_local(host)) or (origin and not _origin_is_local(origin)):
            _log.warning(f"Rejected non-local request (Host={host!r}, Origin={origin!r})")
            self._send_json({"status": "error", "code": "forbidden_origin",
                             "message": "Peticion rechazada: Host u Origin no son locales."}, 403)
            return False
        return True

    def _guard_token(self):
        """Require the per-session secret on state-changing (POST) requests."""
        if _token_matches(self.headers.get(TOKEN_HEADER)):
            return True
        _log.warning("Rejected POST without a valid session token")
        self._send_json({"status": "error", "code": "auth_required",
                         "message": "Peticion rechazada: falta o es invalido el secreto de sesion "
                                    "(X-NEVEN-Token). Recargue NEVEN Studio o reinicie el servidor."}, 401)
        return False

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        if not self._guard_local():
            return
        self.send_response(204)
        self._add_cors_headers()
        self.end_headers()

    def _con_candado(self, atender):
        """Ejecuta atender() tomando los recursos de su ruta (_RUTAS_RECURSOS) o, si la ruta no esta
        auditada, el candado global. Sin turno a tiempo responde 503 en vez de colgarse."""
        ruta = unquote(urlparse(self.path).path).lstrip('/')
        recursos = _recursos_de_ruta(ruta)
        if recursos is None:
            recursos, espera = ('estado',), _ESPERA_CANDADO_S
        else:
            espera = _ESPERA_RECURSO_S
        try:
            with _tomar(recursos, espera):
                atender()
        except _Ocupado as exc:
            _log.error("Peticion %s %s sin turno (recurso %s)", self.command, ruta, exc.recurso)
            self._send_json({"status": "error", "code": "motor_ocupado" if exc.recurso.startswith("engine:")
                             else "servidor_ocupado",
                             "message": "El servidor sigue ocupado con otra peticion. Intente de nuevo."},
                            503)

    def do_GET(self):
        self._con_candado(self._atender_get)

    def do_POST(self):
        self._con_candado(self._atender_post)

    def _atender_get(self):
        """Serve static files and health endpoint."""
        if not _rate_limiter.allow():
            self._send_error_json("Rate limit exceeded (300 req/min)", 429)
            return
        if not self._guard_local():
            return

        parsed = urlparse(self.path)
        path = unquote(parsed.path).lstrip('/')

        # Health check
        if path == 'health':
            self._send_json({"status": "ok", "version": "3.0.0", "port": _server_port})
            return

        if path == 'api/audiobook/status':
            self._handle_audiobook_status()
            return
        # ── Script engine endpoints (implemented in tasks 7.1 and 7.2) ──────
        if path == 'api/engines':
            self._handle_engines()
            return

        if path == 'api/engines/config':
            self._handle_engines_config_get()
            return

        if path == 'api/functions':
            self._handle_functions()
            return

        if path == 'api/features':
            self._send_json({"status": "ok", CREADOR_FEATURE_KEY: _creador_habilitado()})
            return

        if path == 'api/creador/info':
            self._handle_creador_info()
            return

        # Bridge pull (TaskPane reads data that Excel pushed)
        if path == 'api/bridge/pull':
            key = (_parse_qs(parsed.query or '').get('key') or ['default'])[0]
            if not _clave_bridge_valida(key):
                self._send_json({"status": "error", "code": "clave_invalida",
                                 "message": "Clave de bridge invalida."}, 400)
                return
            static_dir = _config.get("staticDir", "C:\\NEVEN\\taskpane").rstrip('/\\')
            bridge_dir = os.path.join(os.path.dirname(static_dir), "bridge")
            filepath = os.path.join(bridge_dir, f"{key}.json")
            if not _ruta_dentro_de(bridge_dir, filepath):
                self._send_json({"status": "error", "code": "clave_invalida",
                                 "message": "Clave de bridge invalida."}, 400)
                return
            if os.path.isfile(filepath):
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self._send_json({"status": "ok", "key": key, "data": data})
            else:
                self._send_json({"status": "empty", "key": key, "data": None})
            return

        # Visor de graficos: las funciones publican en bridge/visor y la pestana Visor lo lee
        if path == 'api/visor/list':
            self._handle_visor_list()
            return
        if path == 'api/visor/get':
            self._handle_visor_get(parsed.query)
            return
        if path == 'api/visor/file':
            self._handle_visor_file(parsed.query)
            return

        # Bridge status (list all keys in buffer)
        if path == 'api/bridge/status':
            static_dir = _config.get("staticDir", "C:\\NEVEN\\taskpane").rstrip('/\\')
            bridge_dir = os.path.join(os.path.dirname(static_dir), "bridge")
            keys = []
            if os.path.isdir(bridge_dir):
                keys = [f[:-5] for f in os.listdir(bridge_dir) if f.endswith('.json')]
            self._send_json({"status": "ok", "keys": keys})
            return

        # ── Data Lab catalog ──────────────────────────────────────────────────
        if path == 'api/datalab/catalog':
            if not _DATALAB_AVAILABLE:
                self._send_error_json("DataLab no disponible", 503)
                return
            result = _datalab_handler.handle_catalog(_config)
            self._send_json(result)
            return

        # ── Package Manager endpoints ─────────────────────────────────────────
        if path == 'api/packages/status':
            self._handle_pkg_status(None)
            return

        if path.startswith('api/packages/status/'):
            motor = path.split('api/packages/status/', 1)[1]
            self._handle_pkg_status(motor)
            return

        if path == 'api/packages/progress':
            if not _PKG_SERVICE_AVAILABLE:
                self._send_json({"status": "unavailable"})
            else:
                self._send_json(_pkg_service.get_progress())
            return

        if path.startswith('api/packages/function/'):
            fn_id = path.split('api/packages/function/', 1)[1]
            self._handle_pkg_function(fn_id)
            return

        # ══════════════════════════════════════════════════════════════════════
        # Config Manager v2.0 — Perfiles AI/DB con credenciales seguras
        # ══════════════════════════════════════════════════════════════════════
        
        # GET /api/config/ai-profiles — Lista todos los perfiles de IA
        if path == 'api/config/ai-profiles':
            self._handle_config_ai_list()
            return
        
        # GET /api/config/ai-profiles/{id} — Obtener perfil específico
        if path.startswith('api/config/ai-profiles/') and '/test' not in path:
            profile_id = path.split('api/config/ai-profiles/', 1)[1]
            self._handle_config_ai_get(profile_id)
            return
        
        # GET /api/config/db-connections — Lista todas las conexiones DB
        if path == 'api/config/db-connections':
            self._handle_config_db_list()
            return
        
        # GET /api/config/db-connections/{id} — Obtener conexión específica
        if path.startswith('api/config/db-connections/') and '/test' not in path:
            conn_id = path.split('api/config/db-connections/', 1)[1]
            self._handle_config_db_get(conn_id)
            return
        
        # GET /api/config/providers — Lista proveedores AI disponibles
        if path == 'api/config/providers':
            self._handle_config_providers()
            return
        
        # GET /api/config/db-types — Lista tipos de DB disponibles
        if path == 'api/config/db-types':
            self._handle_config_db_types()
            return
        
        # GET /api/config/prompts — Lista prompts disponibles
        if path == 'api/config/prompts':
            self._handle_config_prompts_list()
            return
        
        # GET /api/config/prompts/{id} — Obtener contenido de prompt
        if path.startswith('api/config/prompts/'):
            prompt_id = path.split('api/config/prompts/', 1)[1]
            self._handle_config_prompt_get(prompt_id)
            return

        # ══════════════════════════════════════════════════════════════════════
        # GET /api/latest-png — Devuelve el PNG más reciente del dir de gráficos
        # Usado por Chart Gallery cuando Python/Julia devuelven boolean true
        # ══════════════════════════════════════════════════════════════════════
        if path == 'api/latest-png':
            import glob
            graphics_dir = os.path.expanduser("~/Documents/NEVEN/graphics")
            if os.path.isdir(graphics_dir):
                pngs = glob.glob(os.path.join(graphics_dir, "*.png"))
                if pngs:
                    newest = max(pngs, key=os.path.getmtime)
                    self._send_json({
                        "status": "ok",
                        "path": newest.replace("\\", "/"),
                        "mtime": os.path.getmtime(newest)
                    })
                    return
            self._send_json({"status": "ok", "path": None, "message": "No PNG found"})
            return

        # ══════════════════════════════════════════════════════════════════════

        # ── AI config ─────────────────────────────────────────────────────────
        if path == 'api/ai/config':
            # Usar config_manager para obtener perfil activo
            if _CONFIG_MANAGER_AVAILABLE:
                try:
                    mgr = _get_config_manager()
                    active_profile = mgr.get_active_ai_profile()
                    prompts_dir = mgr.prompts.prompts_directory
                    prompt_ids = []
                    if os.path.isdir(prompts_dir):
                        prompt_ids = [
                            os.path.splitext(f)[0]
                            for f in sorted(os.listdir(prompts_dir))
                            if f.endswith(".txt")
                        ]
                    
                    if active_profile:
                        self._send_json({
                            "status":    "ok",
                            "enabled":   True,
                            "provider":  active_profile.get("provider", ""),
                            "model":     active_profile.get("model", ""),
                            "endpoint":  active_profile.get("endpoint", ""),
                            "prompts":   prompt_ids,
                        })
                    else:
                        self._send_json({
                            "status":    "ok",
                            "enabled":   False,
                            "provider":  "",
                            "model":     "",
                            "endpoint":  "",
                            "prompts":   prompt_ids,
                        })
                    return
                except Exception as exc:
                    _log.warning(f"Error con config_manager: {exc}")
            
            # Fallback a config legacy
            static_dir = _config.get("staticDir", r"C:\NEVEN\taskpane").rstrip('/\\')
            config_path = os.path.join(
                os.path.dirname(static_dir), "..",
                "neven-config.json"
            )
            if not os.path.isfile(config_path):
                config_path = r"C:\NEVEN\neven-config.json"
            try:
                with open(config_path, "r", encoding="utf-8") as _f:
                    full_cfg = json.load(_f)
                ai = full_cfg.get("AI", {})
                prompts_dir = ai.get("promptsDirectory", r"C:\NEVEN\prompts")
                prompt_ids = []
                if os.path.isdir(prompts_dir):
                    prompt_ids = [
                        os.path.splitext(f)[0]
                        for f in sorted(os.listdir(prompts_dir))
                        if f.endswith(".txt")
                    ]
                self._send_json({
                    "status":    "ok",
                    "enabled":   ai.get("enabled", False),
                    "provider":  ai.get("provider", "lmstudio"),
                    "model":     ai.get("model", ""),
                    "endpoint":  ai.get("endpoint", ""),
                    "prompts":   prompt_ids,
                })
            except Exception as exc:
                self._send_error_json(f"Error leyendo config AI: {exc}", 500)
            return

        # ── AI context/pending — GET consume el contexto pendiente de Excel ──
        if path == 'api/ai/context/pending':
            global _excel_context_pending
            with _excel_context_lock:
                ctx = _excel_context_pending
                _excel_context_pending = None   # consumible — se borra al leerse
            if ctx:
                self._send_json({"status": "ok", "context": ctx})
            else:
                self._send_json({"status": "empty"})
            return

        # ── Ontology endpoints — Multi-domain knowledge graph ─────────────────
        if path == 'api/ontology/domains':
            self._handle_ontology_domains()
            return
        
        if path.startswith('api/ontology/domain/'):
            # GET /api/ontology/domain/{domain_id}/stats
            parts = path.split('/')
            if len(parts) >= 5 and parts[4] == 'stats':
                domain_id = parts[3]
                self._handle_ontology_stats(domain_id)
                return

        if path.startswith('api/ontology/search'):
            # GET /api/ontology/search?q=VLOOKUP&domain=excel
            self._handle_ontology_search()
            return

        if path.startswith('api/ontology/books'):
            # GET /api/ontology/books?domain=econometrics
            self._handle_ontology_books()
            return

        if path.startswith('api/ontology/progress'):
            # GET /api/ontology/progress?file=path&domain=id
            self._handle_ontology_progress()
            return

        if path.startswith('api/ontology/graph'):
            # GET /api/ontology/graph?domain=econometria&format=vis
            self._handle_ontology_graph()
            return

        # ── User Charts — Gráficos personalizados del usuario ─────────────────
        if path.startswith('api/user-charts'):
            self._handle_user_charts_api()
            return

        # ── Chart Ontology endpoints — Catálogo de gráficos anyplot ───────────
        if path.startswith('api/charts'):
            self._handle_charts_api()
            return

        # ── Ayuda / Diccionario de Funciones NevenX ───────────────────────────
        if path == 'api/ayuda/funciones':
            self._handle_ayuda_funciones()
            return

        # ── Show TaskPane polling — GET consume la señal del Ribbon ───────────
        if path == 'api/show-taskpane/poll':
            global _show_taskpane_signal
            with _show_taskpane_lock:
                should_show = _show_taskpane_signal
                _show_taskpane_signal = False   # consumible — se borra al leerse
            self._send_json({"shouldShow": should_show})
            return

        # Serve viewers
        if path.startswith('viewers/'):
            viewers_dir = _config.get("viewersDir", "C:\\NEVEN\\workspace")
            file_path = os.path.join(viewers_dir, path[8:])
            self._serve_file(file_path)
            return

        # ── Office Add-in Catalog ─────────────────────────────────────────────
        # Serve manifest.xml for Office Add-in registration
        # Users can add http://localhost:5555/catalog/ as trusted catalog in Excel
        if path == 'catalog/' or path == 'catalog':
            # Return catalog listing (for Office to discover add-ins)
            catalog_dir = _config.get("catalogDir", r"C:\NEVEN\catalog")
            manifests = []
            if os.path.isdir(catalog_dir):
                for f in os.listdir(catalog_dir):
                    if f.endswith('.xml'):
                        manifests.append(f)
            # Return simple HTML listing
            html = '<!DOCTYPE html><html><head><title>NEVEN Add-in Catalog</title></head><body>'
            html += '<h1>NEVEN Office Add-in Catalog</h1><ul>'
            for m in manifests:
                html += f'<li><a href="/catalog/{m}">{m}</a></li>'
            html += '</ul></body></html>'
            self.send_response(200)
            self._add_cors_headers()
            self.send_header('Content-Type', 'text/html')
            self.send_header('Content-Length', str(len(html)))
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
            return

        if path.startswith('catalog/'):
            catalog_dir = _config.get("catalogDir", r"C:\NEVEN\catalog")
            manifest_name = path[8:]  # Remove 'catalog/' prefix
            file_path = os.path.join(catalog_dir, manifest_name)
            if os.path.isfile(file_path):
                self._serve_file(file_path, content_type='application/xml')
            else:
                self.send_response(404)
                self._add_cors_headers()
                self.send_header('Content-Type', 'text/plain')
                self.end_headers()
                self.wfile.write(b'Manifest not found')
            return

        # ── Serve /docs/* for NEVEN documentation ─────────────────────────────
        if path.startswith('docs/'):
            docs_dir = _config.get("docsDir", r"C:\NEVEN\docs")
            doc_file = path[5:]  # Remove 'docs/' prefix
            file_path = os.path.join(docs_dir, doc_file)
            self._serve_file(file_path)
            return

        # ── Serve /file — Archivos desde rutas absolutas (Chart Gallery) ──────
        # GET /file?path=C:\Users\...\graphics\plot.png
        # Restringido a directorios seguros: graphics/, NEVEN/workspace/
        if path == 'file' or path.startswith('file?'):
            from urllib.parse import parse_qs
            query_params = parse_qs(parsed.query)
            file_path = query_params.get('path', [''])[0]
            
            if not file_path:
                self._send_error_json("Missing 'path' parameter", 400)
                return
            
            # Security: Solo permitir rutas en directorios seguros
            allowed_dirs = [
                os.path.normpath(os.path.expanduser("~/Documents/NEVEN/graphics")),
                os.path.normpath(r"C:\NEVEN\workspace"),
                os.path.normpath(r"C:\NEVEN\graphics"),
            ]
            
            norm_path = os.path.normpath(file_path)
            is_allowed = any(norm_path.startswith(d) for d in allowed_dirs)
            
            if not is_allowed:
                _log.warning(f"File access denied (security): {file_path}")
                self._send_error_json(f"Access denied: path not in allowed directories", 403)
                return
            
            if not os.path.isfile(norm_path):
                self._send_error_json(f"File not found: {file_path}", 404)
                return
            
            self._serve_file(norm_path)
            return

        # ══════════════════════════════════════════════════════════════════════
        # RAG Engine — GET endpoints
        # ══════════════════════════════════════════════════════════════════════
        if path == 'api/rag/documents':
            self._handle_rag_documents()
            return
        
        if path == 'api/rag/stats':
            self._handle_rag_stats()
            return
        
        if path == 'api/rag/graph' or path.startswith('api/rag/graph?'):
            self._handle_rag_graph()
            return
        
        if path == 'api/rag/browse':
            self._handle_rag_browse()
            return

        # Serve static files (taskpane, assets)
        static_dir = _config.get("staticDir", "C:\\NEVEN\\taskpane")
        if path == '' or path == 'taskpane.html':
            path = 'taskpane.html'
        file_path = os.path.join(static_dir, path)
        self._serve_file(file_path)

    def _serve_file(self, file_path, content_type=None):
        """Serve a file from disk."""
        if not os.path.isfile(file_path):
            self.send_response(404)
            self._add_cors_headers()
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'Not Found')
            return

        # Detect content type
        ext = os.path.splitext(file_path)[1].lower()
        content_types = {
            '.html': 'text/html', '.css': 'text/css', '.js': 'application/javascript',
            '.json': 'application/json', '.png': 'image/png', '.svg': 'image/svg+xml',
            '.ico': 'image/x-icon', '.xml': 'application/xml',
            '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif'
        }
        ctype = content_type or content_types.get(ext, 'application/octet-stream')

        with open(file_path, 'rb') as f:
            content = f.read()

        if ext == '.html' and _session_token and self.headers.get('Sec-Fetch-Site') != 'cross-site':
            # Hand the session secret to pages served by this server (TaskPane).
            meta = ('<meta name="neven-token" content="%s">' % _session_token).encode('ascii')
            idx = content.lower().find(b'<head>')
            content = (meta + content) if idx < 0 else (content[:idx + 6] + meta + content[idx + 6:])
            self.send_response(200)
            self.send_header('Cache-Control', 'no-store')
        else:
            self.send_response(200)
        self._add_cors_headers()
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _atender_post(self):
        """Handle API endpoints."""
        if not _rate_limiter.allow():
            self._send_error_json("Rate limit exceeded (300 req/min)", 429)
            return

        # Check payload size
        content_length = int(self.headers.get('Content-Length', 0))
        max_bytes = _config.get("maxPayloadMB", 50) * 1024 * 1024
        if content_length > max_bytes:
            self._send_error_json(f"Payload exceeds {_config.get('maxPayloadMB', 50)} MB limit", 413)
            return

        # Read the body first so a rejected request does not reset the connection.
        raw_body = self.rfile.read(content_length) if content_length > 0 else b''

        # Every POST can execute code, write files or change state: it needs a
        # local Host/Origin and the per-session secret.
        if not self._guard_local() or not self._guard_token():
            return

        parsed = urlparse(self.path)
        path = parsed.path.lstrip('/')

        try:
            body = json.loads(raw_body) if raw_body else {}
        except json.JSONDecodeError:
            self._send_error_json("Invalid JSON body")
            return

        # Route to endpoint
        if path == 'api/analyze':
            self._handle_analyze(body)
        elif path == 'api/groupby':
            self._handle_groupby(body)
        elif path == 'api/query':
            self._handle_query(body)
        elif path == 'api/load' or path == 'api/load_file':
            self._handle_load(body)
        elif path == 'api/bridge/push':
            self._handle_bridge_push(body)
        elif path == 'api/bridge/write':
            self._handle_bridge_write(body)
        elif path == 'api/visor/quitar':
            self._handle_visor_quitar(body)
        # ── Script execution endpoints (implemented in task 6.2) ─────────────
        elif path in ('api/r', 'api/python', 'api/julia'):
            self._handle_script(path.split('/')[1], body)
        elif path == 'api/rpivot':
            self._handle_rpivot(body)
        elif path == 'api/datalab/run':
            if not _DATALAB_AVAILABLE:
                self._send_error_json("DataLab no disponible", 503)
                return
            _lang_dl = str(body.get("language", "r")).strip().lower() if isinstance(body, dict) else "r"
            _rec_dl = [f"engine:{_lang_dl}"] if _lang_dl in ("r", "python", "julia") else []
            with _tomar(_rec_dl, _espera_motor(None)):
                result = _datalab_handler.handle_run(
                    body, _config,
                    _get_db(), _db_lock,
                    self._get_pipe_client
                )
            status_code = 200 if result.get("status") == "ok" else 400
            self._send_json(result, status_code)
        elif path == 'api/db_connect':
            self._handle_db_connect(body)
        elif path == 'api/save_script':
            self._handle_save_script(body)
        elif path == 'api/sheet/analyze':
            self._handle_sheet_analyze(body)
        elif path == 'api/workbook/analyze':
            self._handle_workbook_analyze(body)
        elif path == 'api/ai/chat':
            self._handle_ai_chat(body)
        elif path == 'api/ai/context':
            self._handle_ai_context(body)
        elif path == 'api/ai/chart':
            self._handle_ai_chart(body)
        elif path.startswith('api/creador/'):
            self._handle_creador(path[len('api/creador/'):], body)
        elif path == 'api/packages/install':
            self._handle_pkg_install(body)
        elif path == 'api/engines/config':
            # Save engine startup configuration
            self._handle_engines_config(body)
        elif path == 'api/show-taskpane':
            # Signal from Ribbon to show TaskPane (client polls this via GET)
            self._handle_show_taskpane()
        # ── User Charts — Guardar/Eliminar gráficos personalizados ────────────
        elif path == 'api/user-charts/save':
            self._handle_user_chart_save(body)
        elif path == 'api/user-charts/delete':
            self._handle_user_chart_delete(body)
        elif path == 'api/shutdown':
            # Graceful shutdown requested from Ribbon "Detener Servidor" button
            self._handle_shutdown()
        # ══════════════════════════════════════════════════════════════════════
        # Config Manager v2.0 — POST endpoints
        # ══════════════════════════════════════════════════════════════════════
        elif path == 'api/config/ai-profiles':
            self._handle_config_ai_create(body)
        elif path.startswith('api/config/ai-profiles/') and path.endswith('/test'):
            profile_id = path.replace('api/config/ai-profiles/', '').replace('/test', '')
            self._handle_config_ai_test(profile_id)
        elif path.startswith('api/config/ai-profiles/') and path.endswith('/activate'):
            profile_id = path.replace('api/config/ai-profiles/', '').replace('/activate', '')
            self._handle_config_ai_activate(profile_id)
        elif path.startswith('api/config/ai-profiles/') and path.endswith('/delete'):
            profile_id = path.replace('api/config/ai-profiles/', '').replace('/delete', '')
            self._handle_config_ai_delete(profile_id)
        elif path.startswith('api/config/ai-profiles/'):
            profile_id = path.split('api/config/ai-profiles/', 1)[1]
            self._handle_config_ai_update(profile_id, body)
        elif path == 'api/config/db-connections':
            self._handle_config_db_create(body)
        elif path.startswith('api/config/db-connections/') and path.endswith('/test'):
            conn_id = path.replace('api/config/db-connections/', '').replace('/test', '')
            self._handle_config_db_test(conn_id)
        elif path.startswith('api/config/db-connections/') and path.endswith('/activate'):
            conn_id = path.replace('api/config/db-connections/', '').replace('/activate', '')
            self._handle_config_db_activate(conn_id)
        elif path.startswith('api/config/db-connections/') and path.endswith('/delete'):
            conn_id = path.replace('api/config/db-connections/', '').replace('/delete', '')
            self._handle_config_db_delete(conn_id)
        elif path.startswith('api/config/db-connections/'):
            conn_id = path.split('api/config/db-connections/', 1)[1]
            self._handle_config_db_update(conn_id, body)
        elif path == 'api/config/prompts':
            self._handle_config_prompt_save(body)
        elif path == 'api/config/reload':
            self._handle_config_reload()
        # ══════════════════════════════════════════════════════════════════════
        # RAG Engine — Ontology-Guided Retrieval Augmented Generation
        # ══════════════════════════════════════════════════════════════════════
        elif path == 'api/rag/upload':
            self._handle_rag_upload(body)
        elif path == 'api/rag/upload-text':
            self._handle_rag_upload_text(body)
        elif path == 'api/rag/query':
            self._handle_rag_query(body)
        elif path == 'api/rag/delete':
            self._handle_rag_delete(body)
        # ══════════════════════════════════════════════════════════════════════
        # Ontology — Book Processing
        # ══════════════════════════════════════════════════════════════════════
        elif path == 'api/ontology/process-book':
            self._handle_ontology_process_book(body)
        elif path == 'api/ontology/process-incremental':
            self._handle_ontology_process_incremental(body)
        elif path == 'api/ontology/reset-progress':
            self._handle_ontology_reset_progress(body)
        elif path == 'api/ontology/delete-book':
            self._handle_ontology_delete_book(body)
        # ══════════════════════════════════════════════════════════════════════
        # Audiobook Server — start the external server (port: Audiobook.port, default 5557)
        # ══════════════════════════════════════════════════════════════════════
        elif path == 'api/audiobook/start':
            self._handle_audiobook_start()
        # ══════════════════════════════════════════════════════════════════════
        else:
            self._send_error_json(f"Unknown endpoint: /{path}", 404)

    # ── Package Manager endpoints ──────────────────────────────────────────────

    def _handle_pkg_status(self, motor: str = None):
        """GET /api/packages/status[/{motor}][?refresh=true]"""
        if not _PKG_SERVICE_AVAILABLE:
            self._send_json({"status": "ok", "fuente": "unavailable", "paquetes": []})
            return

        # ?refresh=true fuerza re-verificación en vivo (no usa caché)
        from urllib.parse import urlparse, parse_qs
        query = parse_qs(urlparse(self.path).query)
        force_refresh = query.get("refresh", ["false"])[0].lower() == "true"

        if force_refresh:
            # Verificación en vivo — actualiza el caché al terminar
            try:
                results = _pkg_service.verificar_todos(timeout_s=60)
                _pkg_service.save_cache(results)
                estado = results
                fuente = "live"
            except Exception as e:
                self._send_json({"status": "error", "message": str(e)})
                return
        else:
            cache = _pkg_service.load_cache()
            estado = cache.get("estado", [])
            fuente = "cache"

        if motor:
            estado = [e for e in estado if e.get("motor", "").lower() == motor.lower()]
            if not estado:
                estado = [{"motor": motor, "motor_disponible": False,
                           "paquete": None, "instalado": None,
                           "version_instalada": None, "version_requerida": None,
                           "funciones_afectadas": []}]
        ts = _pkg_service.load_cache().get("ultima_verificacion", {})
        self._send_json({"status": "ok", "fuente": fuente,
                         "timestamp_cache": ts, "paquetes": estado})

    def _handle_pkg_function(self, function_id: str):
        """GET /api/packages/function/{id}"""
        if not _PKG_SERVICE_AVAILABLE:
            self._send_json({"status": "ok", "function_id": function_id, "paquetes": []})
            return
        try:
            results = _pkg_service.verificar_funcion(function_id)
            self._send_json({"status": "ok", "function_id": function_id, "paquetes": results})
        except Exception as e:
            self._send_json({"status": "ok", "function_id": function_id,
                             "paquetes": [], "error": str(e)})

    def _handle_pkg_install(self, body: dict):
        """POST /api/packages/install"""
        if not _PKG_SERVICE_AVAILABLE:
            self._send_error_json("Package Manager no disponible", 503)
            return
        items = body.get("paquetes", [])
        if not items or not isinstance(items, list):
            self._send_error_json("Se requiere 'paquetes': [{motor, nombre}, ...]", 400)
            return
        # Validar estructura mínima
        valid = [i for i in items if isinstance(i, dict) and "motor" in i and "nombre" in i]
        if not valid:
            self._send_error_json("Cada paquete debe tener 'motor' y 'nombre'", 400)
            return
        _pkg_service.encolar_instalacion(valid)
        self._send_json({"status": "ok", "encolados": len(valid)})

    # ══════════════════════════════════════════════════════════════════════════
    # Config Manager v2.0 — Handlers para perfiles AI/DB
    # ══════════════════════════════════════════════════════════════════════════

    def _handle_config_ai_list(self):
        """GET /api/config/ai-profiles — Lista todos los perfiles de IA."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            profiles = mgr.list_ai_profiles()
            self._send_json({
                "status": "ok",
                "profiles": profiles,
                "active_id": mgr.active_ai_profile,
            })
        except Exception as e:
            self._send_error_json(f"Error listando perfiles AI: {e}", 500)

    def _handle_config_ai_get(self, profile_id: str):
        """GET /api/config/ai-profiles/{id} — Obtener perfil específico."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            profile = mgr.get_ai_profile(profile_id)
            if profile:
                self._send_json({"status": "ok", "profile": profile})
            else:
                self._send_error_json(f"Perfil no encontrado: {profile_id}", 404)
        except Exception as e:
            self._send_error_json(f"Error obteniendo perfil AI: {e}", 500)

    def _handle_config_ai_create(self, body: dict):
        """POST /api/config/ai-profiles — Crear nuevo perfil de IA."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            profile_id = mgr.add_ai_profile(
                name=body.get("name", "Nuevo Perfil"),
                provider=body.get("provider", "openai"),
                model=body.get("model", "gpt-4o"),
                api_key=body.get("api_key"),
                endpoint=body.get("endpoint"),
                api_version=body.get("api_version"),
                temperature=body.get("temperature", 0.7),
                max_tokens=body.get("max_tokens", 4096),
                timeout=body.get("timeout", 120),
                set_active=body.get("set_active", False),
            )
            mgr.save()
            self._send_json({
                "status": "ok",
                "message": "Perfil creado",
                "profile_id": profile_id,
            })
        except Exception as e:
            self._send_error_json(f"Error creando perfil AI: {e}", 500)

    def _handle_config_ai_update(self, profile_id: str, body: dict):
        """POST /api/config/ai-profiles/{id} — Actualizar perfil existente."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            success = mgr.update_ai_profile(
                profile_id=profile_id,
                name=body.get("name"),
                provider=body.get("provider"),
                model=body.get("model"),
                api_key=body.get("api_key"),
                endpoint=body.get("endpoint"),
                api_version=body.get("api_version"),
                temperature=body.get("temperature"),
                max_tokens=body.get("max_tokens"),
                timeout=body.get("timeout"),
            )
            if success:
                mgr.save()
                self._send_json({"status": "ok", "message": "Perfil actualizado"})
            else:
                self._send_error_json(f"Perfil no encontrado: {profile_id}", 404)
        except Exception as e:
            self._send_error_json(f"Error actualizando perfil AI: {e}", 500)

    def _handle_config_ai_delete(self, profile_id: str):
        """POST /api/config/ai-profiles/{id}/delete — Eliminar perfil."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            success = mgr.delete_ai_profile(profile_id)
            if success:
                mgr.save()
                self._send_json({"status": "ok", "message": "Perfil eliminado"})
            else:
                self._send_error_json(f"Perfil no encontrado: {profile_id}", 404)
        except Exception as e:
            self._send_error_json(f"Error eliminando perfil AI: {e}", 500)

    def _handle_config_ai_activate(self, profile_id: str):
        """POST /api/config/ai-profiles/{id}/activate — Activar perfil."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            success = mgr.set_active_ai_profile(profile_id)
            if success:
                mgr.save()
                self._send_json({"status": "ok", "message": "Perfil activado"})
            else:
                self._send_error_json(f"Perfil no encontrado: {profile_id}", 404)
        except Exception as e:
            self._send_error_json(f"Error activando perfil AI: {e}", 500)

    def _handle_config_ai_test(self, profile_id: str):
        """POST /api/config/ai-profiles/{id}/test — Probar conexión."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            result = mgr.test_ai_connection(profile_id)
            self._send_json(result)
        except Exception as e:
            self._send_error_json(f"Error probando conexión AI: {e}", 500)

    # ── DB Connection handlers ────────────────────────────────────────────────

    def _handle_config_db_list(self):
        """GET /api/config/db-connections — Lista todas las conexiones DB."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            connections = mgr.list_db_connections()
            self._send_json({
                "status": "ok",
                "connections": connections,
                "active_id": mgr.active_db_connection,
            })
        except Exception as e:
            self._send_error_json(f"Error listando conexiones DB: {e}", 500)

    def _handle_config_db_get(self, conn_id: str):
        """GET /api/config/db-connections/{id} — Obtener conexión específica."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            conn = mgr.get_db_connection(conn_id)
            if conn:
                self._send_json({"status": "ok", "connection": conn})
            else:
                self._send_error_json(f"Conexión no encontrada: {conn_id}", 404)
        except Exception as e:
            self._send_error_json(f"Error obteniendo conexión DB: {e}", 500)

    def _handle_config_db_create(self, body: dict):
        """POST /api/config/db-connections — Crear nueva conexión DB."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            conn_id = mgr.add_db_connection(
                name=body.get("name", "Nueva Conexión"),
                db_type=body.get("db_type", "postgresql"),
                database=body.get("database", ""),
                host=body.get("host"),
                port=body.get("port"),
                username=body.get("username"),
                password=body.get("password"),
                use_windows_auth=body.get("use_windows_auth", False),
                extra_params=body.get("extra_params"),
                set_active=body.get("set_active", False),
            )
            mgr.save()
            self._send_json({
                "status": "ok",
                "message": "Conexión creada",
                "connection_id": conn_id,
            })
        except Exception as e:
            self._send_error_json(f"Error creando conexión DB: {e}", 500)

    def _handle_config_db_update(self, conn_id: str, body: dict):
        """POST /api/config/db-connections/{id} — Actualizar conexión existente."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            success = mgr.update_db_connection(
                conn_id=conn_id,
                name=body.get("name"),
                db_type=body.get("db_type"),
                host=body.get("host"),
                port=body.get("port"),
                database=body.get("database"),
                username=body.get("username"),
                password=body.get("password"),
                use_windows_auth=body.get("use_windows_auth"),
                extra_params=body.get("extra_params"),
            )
            if success:
                mgr.save()
                self._send_json({"status": "ok", "message": "Conexión actualizada"})
            else:
                self._send_error_json(f"Conexión no encontrada: {conn_id}", 404)
        except Exception as e:
            self._send_error_json(f"Error actualizando conexión DB: {e}", 500)

    def _handle_config_db_delete(self, conn_id: str):
        """POST /api/config/db-connections/{id}/delete — Eliminar conexión."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            success = mgr.delete_db_connection(conn_id)
            if success:
                mgr.save()
                self._send_json({"status": "ok", "message": "Conexión eliminada"})
            else:
                self._send_error_json(f"Conexión no encontrada: {conn_id}", 404)
        except Exception as e:
            self._send_error_json(f"Error eliminando conexión DB: {e}", 500)

    def _handle_config_db_activate(self, conn_id: str):
        """POST /api/config/db-connections/{id}/activate — Activar conexión."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            success = mgr.set_active_db_connection(conn_id)
            if success:
                mgr.save()
                self._send_json({"status": "ok", "message": "Conexión activada"})
            else:
                self._send_error_json(f"Conexión no encontrada: {conn_id}", 404)
        except Exception as e:
            self._send_error_json(f"Error activando conexión DB: {e}", 500)

    def _handle_config_db_test(self, conn_id: str):
        """POST /api/config/db-connections/{id}/test — Probar conexión."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            result = mgr.test_db_connection(conn_id)
            self._send_json(result)
        except Exception as e:
            self._send_error_json(f"Error probando conexión DB: {e}", 500)

    # ── Providers / Types helpers ─────────────────────────────────────────────

    def _handle_config_providers(self):
        """GET /api/config/providers — Lista proveedores AI y sus modelos."""
        self._send_json({
            "status": "ok",
            "providers": AI_PROVIDERS,
            "models": AI_MODELS,
        })

    def _handle_config_db_types(self):
        """GET /api/config/db-types — Lista tipos de BD y puertos default."""
        self._send_json({
            "status": "ok",
            "db_types": DB_TYPES,
            "default_ports": DB_DEFAULT_PORTS,
        })

    # ── Prompts handlers ──────────────────────────────────────────────────────

    def _handle_config_prompts_list(self):
        """GET /api/config/prompts — Lista prompts disponibles organizados por categoría."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            prompts_dir = mgr.prompts.prompts_directory
            
            # Cargar configuración de categorías
            config_path = os.path.join(prompts_dir, "prompts_config.json")
            categories_config = {}
            if os.path.isfile(config_path):
                with open(config_path, "r", encoding="utf-8") as f:
                    categories_config = json.load(f)
            
            categories = categories_config.get("categories", {})
            default_category = categories_config.get("default_category", "custom")
            
            # Recopilar todos los prompts
            all_prompts = {}  # id -> prompt info
            
            # System prompts
            if os.path.isdir(prompts_dir):
                for f in sorted(os.listdir(prompts_dir)):
                    if f.endswith(".txt"):
                        pid = os.path.splitext(f)[0]
                        all_prompts[pid] = {
                            "id": pid,
                            "name": pid.replace("_", " ").replace("-", " ").title(),
                            "type": "system",
                        }
            
            # Custom prompts
            custom_dir = os.path.join(prompts_dir, "custom")
            if os.path.isdir(custom_dir):
                for f in sorted(os.listdir(custom_dir)):
                    if f.endswith(".txt"):
                        pid = os.path.splitext(f)[0]
                        all_prompts[pid] = {
                            "id": pid,
                            "name": pid.replace("_", " ").replace("-", " ").title(),
                            "type": "custom",
                        }
            
            # Organizar por categorías
            categorized = {}
            assigned_prompts = set()
            
            for cat_id, cat_info in categories.items():
                cat_prompts = []
                for pid in cat_info.get("prompts", []):
                    if pid in all_prompts:
                        cat_prompts.append(all_prompts[pid])
                        assigned_prompts.add(pid)
                
                # Agregar prompts custom a categoría "custom"
                if cat_id == "custom":
                    for pid, pinfo in all_prompts.items():
                        if pinfo["type"] == "custom" and pid not in assigned_prompts:
                            cat_prompts.append(pinfo)
                            assigned_prompts.add(pid)
                
                if cat_prompts or cat_id == "custom":  # Siempre mostrar custom aunque esté vacía
                    categorized[cat_id] = {
                        "label": cat_info.get("label", cat_id.title()),
                        "icon": cat_info.get("icon", "📄"),
                        "prompts": cat_prompts,
                    }
            
            # Prompts no asignados van a default_category
            unassigned = [p for pid, p in all_prompts.items() if pid not in assigned_prompts]
            if unassigned:
                if default_category not in categorized:
                    categorized[default_category] = {
                        "label": "Otros",
                        "icon": "📄",
                        "prompts": [],
                    }
                categorized[default_category]["prompts"].extend(unassigned)
            
            self._send_json({
                "status": "ok",
                "active": mgr.prompts.active_system,
                "categories": categorized,
            })
        except Exception as e:
            self._send_error_json(f"Error listando prompts: {e}", 500)

    def _handle_config_prompt_get(self, prompt_id: str):
        """GET /api/config/prompts/{id} — Obtener contenido de un prompt."""
        if not _prompt_id_valido(prompt_id):
            self._send_json({"status": "error", "code": "prompt_id_invalido",
                             "message": "Id de prompt invalido."}, 400)
            return
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _get_config_manager()
            prompts_dir = mgr.prompts.prompts_directory
            
            # Try system prompt first
            path = os.path.join(prompts_dir, f"{prompt_id}.txt")
            prompt_type = "system"
            
            if not os.path.isfile(path):
                # Try custom
                path = os.path.join(prompts_dir, "custom", f"{prompt_id}.txt")
                prompt_type = "custom"
            
            if not os.path.isfile(path):
                self._send_error_json(f"Prompt no encontrado: {prompt_id}", 404)
                return
            
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            
            self._send_json({
                "status": "ok",
                "id": prompt_id,
                "type": prompt_type,
                "content": content,
                "editable": prompt_type == "custom",
            })
        except Exception as e:
            self._send_error_json(f"Error leyendo prompt: {e}", 500)

    def _handle_config_prompt_save(self, body: dict):
        """POST /api/config/prompts — Guardar prompt (con backup automático)."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            prompt_id = body.get("id", "").strip()
            content = body.get("content", "")
            set_active = body.get("set_active", False)
            
            if not prompt_id:
                self._send_error_json("ID de prompt requerido", 400)
                return
            
            # Sanitize ID
            prompt_id = "".join(c for c in prompt_id if c.isalnum() or c in "-_")
            
            mgr = _get_config_manager()
            prompts_dir = mgr.prompts.prompts_directory
            
            # Determinar si es prompt de sistema o custom existente
            system_path = os.path.join(prompts_dir, f"{prompt_id}.txt")
            custom_path = os.path.join(prompts_dir, "custom", f"{prompt_id}.txt")
            
            if os.path.isfile(system_path):
                # Es prompt de sistema - hacer backup antes de sobrescribir
                backup_dir = os.path.join(prompts_dir, "backup")
                os.makedirs(backup_dir, exist_ok=True)
                
                # Backup con timestamp
                import datetime
                ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = os.path.join(backup_dir, f"{prompt_id}_{ts}.txt")
                
                # Solo hacer backup si no existe uno idéntico reciente
                with open(system_path, "r", encoding="utf-8") as f:
                    original_content = f.read()
                
                if original_content != content:  # Solo backup si hay cambios
                    with open(backup_path, "w", encoding="utf-8") as f:
                        f.write(original_content)
                    _log.info(f"Backup creado: {backup_path}")
                
                # Guardar directamente en el archivo de sistema
                target_path = system_path
            elif os.path.isfile(custom_path):
                # Es prompt custom existente - sobrescribir
                target_path = custom_path
            else:
                # Es nuevo prompt custom
                custom_dir = os.path.join(prompts_dir, "custom")
                os.makedirs(custom_dir, exist_ok=True)
                target_path = os.path.join(custom_dir, f"{prompt_id}.txt")
            
            # Guardar
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(content)
            
            if set_active:
                mgr.prompts.active_system = prompt_id
                mgr.save()
            
            self._send_json({
                "status": "ok",
                "message": "Prompt guardado",
                "id": prompt_id,
                "path": target_path,
            })
        except Exception as e:
            self._send_error_json(f"Error guardando prompt: {e}", 500)

    def _handle_config_reload(self):
        """POST /api/config/reload — Recargar configuración desde archivo."""
        if not _CONFIG_MANAGER_AVAILABLE:
            self._send_error_json("Config Manager no disponible", 503)
            return
        try:
            mgr = _reload_config()
            self._send_json({
                "status": "ok",
                "message": "Configuración recargada",
                "version": mgr.version,
            })
        except Exception as e:
            self._send_error_json(f"Error recargando config: {e}", 500)

    # ══════════════════════════════════════════════════════════════════════════

    # ── AI/Chat endpoint ──────────────────────────────────────────────────────

    def _handle_ai_chat(self, body: dict):
        """POST /api/ai/chat — proxies a conversational message to the LLM.

        Body:
          messages   : list of {role, content} — full conversation history
          context    : optional str — dataset summary injected as system context
          prompt_id  : optional str — load a prompt template from promptsDirectory
          stream     : always False (streaming not supported via this endpoint)

        Returns:
          {status, reply, model, tokens_used}   on success
          {status, message, code}               on error
        """
        import urllib.request as _url_req
        import traceback

        try:
            return self._handle_ai_chat_impl(body, _url_req)
        except Exception as e:
            tb = traceback.format_exc()
            _log.error(f"CRITICAL ERROR in AI Chat:\n{tb}")
            self._send_error_json(f"Error interno en AI Chat: {e}", 500)
            return

    def _ajustes_ai(self):
        """Lee neven-config.json y el perfil activo de IA.

        Devuelve un dict con los ajustes (incluye api_key: no se registra ni se
        devuelve al cliente) o None si ya respondio el error HTTP.
        """
        # ── Load AI config from neven-config.json ────────────────────────────
        static_dir = _config.get("staticDir", r"C:\NEVEN\taskpane").rstrip('/\\')
        config_path = os.path.join(
            os.path.dirname(static_dir), "..",
            "neven-config.json"
        )
        # Fallback to canonical production path
        if not os.path.isfile(config_path):
            config_path = r"C:\NEVEN\neven-config.json"
        try:
            try:
                # lectura coherente con las rutas que reescriben la configuracion; si una
                # operacion larga (ontologias) la tiene tomada, el chat lee igual (los guardados
                # propios son atomicos) en vez de esperar.
                with _tomar(['config'], 2):
                    with open(config_path, "r", encoding="utf-8") as _f:
                        full_cfg = json.load(_f)
            except _Ocupado:
                with open(config_path, "r", encoding="utf-8") as _f:
                    full_cfg = json.load(_f)
        except Exception as exc:
            self._send_error_json(f"No se pudo leer neven-config.json: {exc}", 503)
            return None

        # ═══ Obtener configuración AI del perfil activo (v2) o sección legacy ═══
        endpoint    = ""
        model       = ""
        max_tokens  = 2000
        temperature = 0.3
        timeout_sec = 60
        api_key     = ""
        provider    = "lmstudio"
        prompts_dir = r"C:\NEVEN\prompts"
        api_version = ""
        
        if _CONFIG_MANAGER_AVAILABLE:
            # Usar sistema nuevo de perfiles con credenciales en keyring
            try:
                mgr = _get_config_manager()
                active_profile = mgr.get_active_ai_profile()
                if active_profile:
                    endpoint    = active_profile.get("endpoint", "")
                    model       = active_profile.get("model", "gpt-4")
                    max_tokens  = int(active_profile.get("max_tokens", 2000))
                    temperature = float(active_profile.get("temperature", 0.3))
                    timeout_sec = int(active_profile.get("timeout", 60))
                    provider    = active_profile.get("provider", "azure")
                    api_version = active_profile.get("api_version", "")
                    # API key viene de keyring via config_manager
                    api_key     = active_profile.get("api_key", "")
                    _log.info(f"Usando perfil activo: {active_profile.get('name')} ({provider}/{model})")
            except Exception as e:
                _log.warning(f"Error obteniendo perfil activo: {e}")
        
        # Fallback a sección AI legacy si no hay perfil activo
        if not api_key:
            ai = full_cfg.get("AI", {})
            if not ai.get("enabled", False):
                self._send_error_json(
                    "AI.enabled=false en neven-config.json. Habilite la integración AI primero.",
                    503
                )
                return None
            endpoint    = ai.get("endpoint", "http://localhost:1234/v1/chat/completions")
            model       = ai.get("model", "local-model")
            max_tokens  = int(ai.get("maxTokens", 1000))
            temperature = float(ai.get("temperature", 0.3))
            timeout_sec = int(ai.get("timeout", 60))
            api_key     = ai.get("apiKey", "")
            provider    = ai.get("provider", "lmstudio")
            api_version = ai.get("api_version", "")
        
        prompts_cfg = full_cfg.get("prompts", {})
        prompts_dir = prompts_cfg.get("prompts_directory", r"C:\NEVEN\prompts")
        return {
            "full_cfg": full_cfg, "endpoint": endpoint, "model": model,
            "max_tokens": max_tokens, "temperature": temperature,
            "timeout_sec": timeout_sec, "api_key": api_key, "provider": provider,
            "prompts_dir": prompts_dir, "api_version": api_version,
        }

    def _handle_ai_chat_impl(self, body: dict, _url_req):
        """Implementación interna del chat con AI."""

        _aj = self._ajustes_ai()
        if _aj is None:
            return
        full_cfg    = _aj["full_cfg"]
        endpoint    = _aj["endpoint"]
        model       = _aj["model"]
        max_tokens  = _aj["max_tokens"]
        temperature = _aj["temperature"]
        timeout_sec = _aj["timeout_sec"]
        api_key     = _aj["api_key"]
        provider    = _aj["provider"]
        prompts_dir = _aj["prompts_dir"]
        api_version = _aj["api_version"]

        # ── Build messages array ──────────────────────────────────────────────
        messages = body.get("messages", [])
        context  = body.get("context", "")
        if not isinstance(context, str):
            self._send_json({"status": "error", "code": "contexto_invalido",
                             "message": "El campo 'context' debe ser texto."}, 400)
            return
        context = context.strip()
        if _creador is None:
            self._send_error_json("Modulo creador_funciones no disponible.", 503)
            return
        # El contexto (celdas, resultados) y los fragmentos RAG son contenido no
        # confiable: entran siempre delimitados y con aviso al modelo.
        ctx_d = _creador.delimitar_no_confiable("celdas_y_resultados", context) if context else ""

        # Resolve prompt template if requested
        prompt_id = body.get("prompt_id", "")
        if not isinstance(prompt_id, str):
            prompt_id = ""
        prompt_id = prompt_id.strip()
        if prompt_id and not _prompt_id_valido(prompt_id):
            self._send_json({"status": "error", "code": "prompt_id_invalido",
                             "message": "Id de prompt invalido."}, 400)
            return
        if prompt_id:
            tmpl_path = os.path.join(prompts_dir, f"{prompt_id}.txt")
            if os.path.isfile(tmpl_path) and _ruta_dentro_de(prompts_dir, tmpl_path):
                try:
                    template = open(tmpl_path, "r", encoding="utf-8").read()
                    # Replace {{resultado}} and {{datos}} placeholders with context
                    template = template.replace("{{resultado}}", ctx_d)
                    template = template.replace("{{datos}}", ctx_d)
                    template = template.replace("{{contexto}}", "")
                    # Inject as first user message if messages is empty
                    if not messages:
                        messages = [{"role": "user", "content": template}]
                except Exception:
                    pass  # Fall through to plain messages

        if not messages:
            self._send_error_json("El campo 'messages' no puede estar vacío.", 400)
            return

        # Validate messages structure
        valid_roles = {"user", "assistant", "system"}
        for msg in messages:
            if not isinstance(msg, dict) or "role" not in msg or "content" not in msg:
                self._send_error_json("Cada mensaje debe tener 'role' y 'content'.", 400)
                return
            if msg["role"] not in valid_roles:
                self._send_error_json(f"Rol inválido '{msg['role']}'. Use: user, assistant, system.", 400)
                return

        # ── Modo creacion (SKILL neven-crear-funcion): solo con una sesion del servidor ──
        ses_crea = None
        if body.get("creador_sesion") is not None:
            if not _creador_habilitado():
                self._send_creador_deshabilitado()
                return
            try:
                ses_crea = _creador.obtener(body.get("creador_sesion"))
            except _creador.CreadorError as e:
                self._send_json({"status": "error", "code": e.code, "message": e.message}, e.status)
                return
            if _creador.es_nube(provider, endpoint) and not ses_crea.acepta_nube:
                self._send_json({"status": "error", "code": "nube_sin_aceptar",
                                 "message": "Debe aceptar el aviso de envío a la nube antes de usar el asistente."},
                                409)
                return
            # Solo en modo creacion: respuestas largas (archivos completos)
            max_tokens = max(max_tokens, 8000)
            timeout_sec = max(timeout_sec, 180)

        if ses_crea is None:
            _log.info("[Chat] modo=general (sin creador_sesion); agent_id=%r", str(body.get("agent_id") or ""))
        # Inject dataset context as system message (first in list)
        # Carga el catálogo de funciones para que el agente pueda sugerir análisis concretos
        try:
            from catalog_loader import build_catalog_prompt_section
            catalog_section = build_catalog_prompt_section(creador_habilitado=_creador_habilitado())
        except Exception:
            catalog_section = ""

        # ═══════════════════════════════════════════════════════════════════════
        # RAG: Ontology-Guided Retrieval — Enriquece el contexto con libros indexados
        # ═══════════════════════════════════════════════════════════════════════
        rag_context = ""
        rag_domains = []
        rag_sources = []  # Inicializar fuentes RAG
        _log.info(f"[RAG] _RAG_AVAILABLE={_RAG_AVAILABLE}, _get_rag_engine={_get_rag_engine is not None}")
        if _RAG_AVAILABLE and _get_rag_engine and ses_crea is None:
            try:
                # Extraer la pregunta del último mensaje del usuario
                user_messages = [m for m in messages if m.get("role") == "user"]
                if user_messages:
                    last_question = user_messages[-1].get("content", "")[:500]  # Limitar a 500 chars
                    
                    # Obtener idiomas disponibles y expandir query con traducciones
                    # El motor RAG lo comparten otras rutas: se consulta con el lock 'rag'
                    # (solo la consulta; la llamada al LLM, que es lo lento, queda fuera).
                    with _tomar(['rag'], _ESPERA_RAG_CHAT_S):
                        engine = _rag_engine_seguro()
                        available_languages = engine.get_available_languages()
                        query_for_rag = engine.translate_query_for_languages(
                            last_question, 
                            available_languages if available_languages else ["en", "es"]
                        )
                    
                        _log.info(f"[RAG] Query expandida ({len(available_languages)} idiomas): {query_for_rag[:100]}...")
                    
                        # Consultar RAG con ontología
                        rag_result = engine.query_with_ontology(query_for_rag, top_k=3)
                    
                    if rag_result.get("results"):
                        rag_domains = rag_result.get("detected_domains", [])
                        chunks = rag_result["results"]
                        
                        # Leer umbral mínimo desde config (default 0.50)
                        rag_config = full_cfg.get("RAG", {})
                        MIN_RAG_SCORE = rag_config.get("minScore", 0.50)
                        
                        # Filtrar chunks con score mínimo de relevancia
                        relevant_chunks = [c for c in chunks if c.get("score", 0) >= MIN_RAG_SCORE]
                        
                        if not relevant_chunks:
                            _log.info(f"[RAG] Chunks descartados por bajo score (max: {max(c.get('score',0) for c in chunks):.2f} < {MIN_RAG_SCORE})")
                        else:
                            chunks = relevant_chunks
                            # Construir contexto RAG
                            rag_parts = []
                            for i, chunk in enumerate(chunks, 1):
                                source = chunk.get("filename", "unknown")
                                domain = chunk.get("domain", "general")
                                score = chunk.get("score", 0)
                                content = chunk.get("content", "")[:800]  # Limitar cada chunk
                                rag_parts.append(_creador.delimitar_no_confiable(
                                    "fragmento_libro",
                                    f"[Fuente {i}: {source} ({domain}, relevancia: {score:.2f})]\n{content}"
                                ))
                            
                            if rag_parts:
                                rag_context = (
                                    "\n\n## CONTEXTO DE LIBROS DE REFERENCIA (RAG)\n"
                                    "Los siguientes fragmentos provienen de libros de econometría, "
                                    "estadística y Excel indexados en la base de conocimiento:\n\n"
                                    + "\n\n---\n\n".join(rag_parts)
                                    + "\n\n---\nUsa esta información para fundamentar tu respuesta. "
                                    "NO cites las fuentes en el texto, el sistema las mostrará en un popup.\n"
                                )
                                # Guardar fuentes con chunk de texto para el popup
                                rag_sources = [
                                    {
                                        "filename": c.get("filename"),
                                        "domain": c.get("domain"),
                                        "page": c.get("page"),
                                        "page_end": c.get("page_end"),
                                        "score": round(c.get("score", 0), 2),
                                        "content": c.get("content", "")[:500]  # Limitar a 500 chars
                                    }
                                    for c in chunks
                                ]
                                _log.info(f"[RAG] Contexto enriquecido: {len(chunks)} chunks, dominios: {rag_domains}")
            except Exception as e:
                _log.warning(f"[RAG] Error consultando: {e}")
                # Continuar sin RAG si falla

        has_excel_context   = "=== DATOS DE EXCEL ===" in context
        has_results_context = "=== RESULTADOS DEL ANÁLISIS ===" in context
        has_sheet_analysis  = (
            "=== SHEET ANALYSIS ===" in context or
            "=== ANÁLISIS DE HOJA EXCEL ===" in context or
            "## Estructura de columnas" in context
        )

        _fmt = (
            "Responde siempre en español a menos que el usuario escriba en otro idioma. "
            "Usa Markdown para formatear tu respuesta. "
            "Para fórmulas matemáticas usa SIEMPRE delimitadores Markdown estándar: "
            "$$...$$ para fórmulas en bloque y $...$ para fórmulas inline. "
            "NUNCA uses \\(...\\) ni \\[...\\] ni ninguna otra notación LaTeX."
        )

        _creador_on = _creador_habilitado()
        _run_hint = (
            "Cuando sugieras un nuevo análisis o corrección metodológica, "
            "incluye la fórmula Excel exacta con convención NevenX v4: "
            "=NevenX.R(\"NombreFuncion\", Y, X, TipoOutput) donde TipoOutput es el número en posición 4. "
            "Usa EXACTAMENTE uno de los xll_name del catálogo — no inventes nombres. "
            "Ejemplo: =NevenX.R(\"MR_Lineal\", A1:A100, B1:D100, 1) para OLS, "
            "=NevenX.R(\"MR_Lineal\",,, 0) para ver la ayuda de parámetros. "
            "Convención de posiciones: Pos2=Y, Pos3=X, Pos4=TipoOutput, Pos5=Escala, "
            "Pos6=Filtro, Pos7=Constante, Pos8+=rangos libres (ej: instrumentos Z). "
            "\n\n"
            "No crees funciones ni instales paquetes por tu cuenta ni las propongas como "
            "acciones automaticas. "
            + ("Si el usuario quiere una funcion propia, indicale que "
               "use el boton \"Crear funcion NEVEN\" de la pestana Data IA: alli cada paso "
               "lo aprueba el usuario."
               if _creador_on else
               "La creacion de funciones nuevas no esta disponible en Studio: no ofrezcas "
               "crearlas ni menciones un boton para hacerlo.")
        )

        try:
            _skill_linea = (_build_skill_catalog_line(_creador.SKILL_NOMBRE)
                            if _creador_on and _SKILL_LOADER_AVAILABLE and _build_skill_catalog_line else "")
        except Exception:
            _skill_linea = ""

        if ses_crea is not None:
            sys_content = _creador.componer_prompt_creacion(ses_crea, prompts_dir, context, _config)
            _log.info("[Chat] modo=creacion sesion=%s paso=%s (SKILL %s inyectado por el modo creacion)",
                      str(ses_crea.id)[:8], ses_crea.paso, _creador.SKILL_NOMBRE)
            messages = [{"role": "system", "content": sys_content}] + \
                       [m for m in messages if m.get("role") != "system"]
        elif context or catalog_section:
            if has_sheet_analysis:
                # ═══════════════════════════════════════════════════════════════
                # Excel Forensic Analysis Mode — Usa prompt forense para auditoria
                # ═══════════════════════════════════════════════════════════════
                forense_prompt = ""
                forense_path = os.path.join(prompts_dir, "analisis_forense_libro.txt")
                if os.path.isfile(forense_path):
                    try:
                        with open(forense_path, "r", encoding="utf-8") as f:
                            forense_prompt = f.read()
                    except Exception:
                        pass
                
                if forense_prompt:
                    sys_content = (
                        forense_prompt + "\n\n"
                        f"## DATOS DEL ANALISIS ACTUAL:\n\n{ctx_d}\n\n"
                        + _fmt
                    )
                else:
                    # Fallback si no existe el archivo
                    sys_content = (
                        "Eres un **Consultor Excel experto** integrado en NEVEN.\n\n"
                        "## Tu rol\n"
                        "Actuas como auditor forense, documentador y asesor de hojas de calculo. "
                        "Tienes acceso al analisis estructural de la hoja activa del usuario.\n\n"
                        "## REGLA CRITICA: Usa el contexto para respuestas precisas\n"
                        "Cuando el usuario pregunte sobre una columna por nombre, SIEMPRE:\n"
                        "1. Busca en '## Estructura de columnas' que columna tiene ese nombre\n"
                        "2. Usa el rango exacto mostrado para tu formula\n"
                        "3. NUNCA pidas mas informacion si ya la tienes en el contexto\n\n"
                        f"## Contexto del analisis de la hoja:\n\n{ctx_d}\n\n"
                        "Responde siempre basandote en los datos reales de la hoja del usuario.\n\n"
                        + _fmt
                    )
            elif has_results_context and has_excel_context:
                sys_content = (
                    "Eres NEVEN Assistant, un econometrista experto. "
                    "Tienes acceso a los datos reales y los resultados del análisis del usuario. "
                    "Responde sobre ESTE modelo específico, no en abstracto. "
                    "Si detectas problemas metodológicos (endogeneidad, heterocedasticidad, "
                    "especificación incorrecta), cita el diagnóstico concreto y sugiere "
                    "la función NEVEN que lo corrige.\n\n"
                    + _run_hint + "\n\n"
                    + (f"Contexto del usuario:\n\n{ctx_d}\n\n" if context else "")
                    + (catalog_section + "\n\n" if catalog_section else "")
                    + _fmt
                )
            elif has_results_context:
                sys_content = (
                    "Eres NEVEN Assistant, un econometrista experto. "
                    "Tienes acceso a los resultados del análisis del usuario. "
                    "Responde sobre ESTE modelo específico.\n\n"
                    + _run_hint + "\n\n"
                    + (f"Resultados:\n\n{ctx_d}\n\n" if context else "")
                    + (catalog_section + "\n\n" if catalog_section else "")
                    + _fmt
                )
            elif has_excel_context:
                sys_content = (
                    "Eres NEVEN Assistant, un analista de datos experto. "
                    "El usuario ha enviado datos directamente desde su hoja de cálculo de Excel. "
                    "Responde sobre ESTOS datos específicos. "
                    "Cuando sugieras un análisis, menciona las columnas por su nombre real "
                    "y la función NEVEN exacta que ejecutarlo.\n\n"
                    + _run_hint + "\n\n"
                    + (f"Datos de Excel:\n\n{ctx_d}\n\n" if context else "")
                    + (catalog_section + "\n\n" if catalog_section else "")
                    + _fmt
                )
            else:
                sys_content = (
                    "Eres NEVEN Assistant, un econometrista y analista de datos experto. "
                    "El usuario trabaja con NEVEN, un add-in de Excel con R, Julia y Python.\n\n"
                    + (f"Contexto actual:\n\n{ctx_d}\n\n" if context else "")
                    + (catalog_section + "\n\n" if catalog_section else "")
                    + _fmt
                )

            # ═══ Inyectar contexto RAG si existe ═══
            if rag_context:
                sys_content = sys_content + rag_context
            if context or rag_context:
                sys_content = sys_content + "\n\n" + _creador.AVISO_NO_CONFIABLE

            # ═══ Inyectar Skills si están disponibles ═══
            # El frontend puede especificar agent_id para cargar skills específicos
            agent_id = body.get("agent_id", "").strip()
            if not agent_id:
                # Inferir agent_id del contexto
                # Default: excel-consultant (estamos en Excel, el usuario quiere ayuda con Excel/NEVEN)
                # El Profesor de Economía tiene su propio tab que envía agent_id explícito
                if has_sheet_analysis:
                    agent_id = "excel-consultant"
                elif has_results_context:
                    agent_id = "excel-consultant"
                else:
                    agent_id = "excel-consultant"
            
            if _SKILL_LOADER_AVAILABLE and _get_skill_system_prompt:
                try:
                    skill_prompt = _get_skill_system_prompt(agent_id, include_references=False)
                    if skill_prompt:
                        sys_content = sys_content + "\n\n## SKILLS ACTIVOS\n\n" + skill_prompt
                        _log.info(f"[Skills] Inyectados skills para agent_id='{agent_id}'")
                except Exception as e:
                    _log.warning(f"[Skills] Error cargando skills: {e}")

            if _skill_linea:
                sys_content = sys_content + "\n\n## SKILL DISPONIBLE\n" + _skill_linea
            sys_msg = {"role": "system", "content": sys_content}
            messages = [sys_msg] + [m for m in messages if m.get("role") != "system"]
        else:
            # Sin contexto — system message mínimo
            if not any(m.get("role") == "system" for m in messages):
                messages = [{"role": "system", "content": (
                    "Eres NEVEN Assistant, un econometrista y analista de datos experto. "
                    "Responde siempre en español. Usa Markdown. "
                    "Para fórmulas usa $$...$$ (bloque) y $...$ (inline)."
                    + (("\n\n## SKILL DISPONIBLE\n" + _skill_linea) if _skill_linea else "")
                )}] + messages

        # ── HTTP request to LLM ───────────────────────────────────────────────
        headers = {"Content-Type": "application/json"}

        if provider == "azure":
            # Azure OpenAI usa api-key en header y endpoint con deployment + api-version
            headers["api-key"] = api_key
            # api_version ya viene del perfil activo; fallback solo si está vacía
            if not api_version:
                ai = full_cfg.get("AI", {})
                api_version = ai.get("apiVersion", "2025-01-01-preview")
            azure_base  = endpoint.rstrip("/")
            endpoint = (
                f"{azure_base}/openai/deployments/{model}"
                f"/chat/completions?api-version={api_version}"
            )
            req_body = json.dumps({
                "messages":    messages,
                "max_tokens":  max_tokens,
                "temperature": temperature,
            }, ensure_ascii=False).encode("utf-8")
        else:
            # OpenRouter, LM Studio, Ollama, OpenAI compatible
            if api_key and provider not in ("ollama", "lmstudio"):
                headers["Authorization"] = f"Bearer {api_key}"
            if provider == "openrouter":
                headers["HTTP-Referer"] = "https://neven-studio.app"
                headers["X-Title"]      = "NEVEN Studio"
            req_body = json.dumps({
                "model":       model,
                "messages":    messages,
                "max_tokens":  max_tokens,
                "temperature": temperature,
            }, ensure_ascii=False).encode("utf-8")

        _log.debug(f"AI Chat endpoint: {endpoint}")
        
        # Usar requests en lugar de urllib (más confiable en threading)
        import requests as _requests
        try:
            resp = _requests.post(
                endpoint,
                headers=headers,
                data=req_body,
                timeout=timeout_sec
            )
            
            if resp.status_code != 200:
                detail = resp.text[:300]
                try:
                    err_json = resp.json()
                    detail = (err_json.get("error", {}).get("message")
                              or err_json.get("message") or detail)
                except Exception:
                    pass
                self._send_error_json(
                    f"El LLM ({provider}) retornó HTTP {resp.status_code}: {detail}", 502)
                return
            
            raw_str = resp.text.strip()
            if not raw_str:
                self._send_error_json(
                    f"El LLM ({provider}) retornó respuesta vacía. "
                    f"Verifica el modelo '{model}' y la apiVersion en neven-config.json.",
                    502
                )
                return
            data = resp.json()
        except _requests.exceptions.Timeout:
            self._send_error_json(
                f"Timeout al llamar al LLM ({provider}). "
                f"El servidor no respondió en {timeout_sec} segundos.",
                504
            )
            return
        except _requests.exceptions.RequestException as exc:
            self._send_error_json(
                f"No se pudo conectar al LLM ({provider}). "
                f"Verifique que {endpoint} esté activo. Detalle: {exc}",
                503
            )
            return
        except Exception as exc:
            self._send_error_json(f"Error al llamar al LLM: {exc}", 500)
            return

        # ── Parse response ────────────────────────────────────────────────────
        try:
            reply  = data["choices"][0]["message"]["content"].strip()
            usage  = data.get("usage", {})
            tokens = usage.get("total_tokens", 0)
        except (KeyError, IndexError) as exc:
            self._send_error_json(f"Respuesta inesperada del LLM: {exc}. Raw: {str(data)[:200]}", 500)
            return

        bloque = None
        motivo = ""
        if ses_crea is not None:
            bloque, motivo = _creador.analizar_respuesta_detalle(reply)
            _log.info("[Creador] respuesta del agente: sesion=%s paso=%s chars=%d bloque_paquete=%s motivo=%s",
                      str(ses_crea.id)[:8], ses_crea.paso, len(reply), bloque, motivo or "-")
        self._send_json({
            "status":      "ok",
            "reply":       reply,
            "model":       model,
            "tokens_used": tokens,
            "rag_used":    bool(rag_context),
            "rag_domains": rag_domains if rag_context else [],
            "rag_sources": rag_sources if rag_context else [],
            **({"creador": {"paso": ses_crea.paso, "iteracion": ses_crea.iteraciones,
                            "max_iteraciones": _creador.MAX_ITERACIONES,
                            **({"motivo": motivo} if motivo else {})}}
               if ses_crea is not None else {}),
        })

    # ── Creador de funciones (SKILL neven-crear-funcion) ──────────────────────
    # Handlers delgados: toda la logica y las validaciones viven en creador_funciones.

    def _send_creador_deshabilitado(self):
        """403 uniforme cuando el asistente esta congelado; no toca sesiones, disco ni el modelo."""
        self._send_json({"status": "error", "code": "creador_deshabilitado",
                         "message": "El asistente Crear funcion NEVEN esta deshabilitado. Para activarlo ponga "
                                    "TaskPane.creadorFunciones=true en neven-config.json y reinicie Studio."}, 403)

    def _handle_creador_info(self):
        """GET /api/creador/info - estado del perfil de IA (sin claves) y pasos del flujo."""
        if not _creador_habilitado():
            self._send_creador_deshabilitado()
            return
        if _creador is None:
            self._send_error_json("Creador de funciones no disponible.", 503)
            return
        aj = self._ajustes_ai()
        if aj is None:
            return
        nube = _creador.es_nube(aj["provider"], aj["endpoint"])
        self._send_json(dict({"status": "ok"}, **_creador.info(nube, aj["provider"], aj["model"])))

    def _handle_creador(self, accion, body):
        if not _creador_habilitado():
            self._send_creador_deshabilitado()
            return
        if _creador is None:
            self._send_error_json("Creador de funciones no disponible.", 503)
            return
        sid = str(body.get("sesion") or "")[:8] if isinstance(body, dict) else ""
        t0 = time.time()
        try:
            self._creador_accion(accion, body)
            _log.info("[Creador] %s sesion=%s ok (%d ms)", accion, sid or "-", (time.time() - t0) * 1000)
        except _creador.CreadorError as e:
            _log.warning("[Creador] %s sesion=%s rechazado: %s %s (%d ms)", accion, sid or "-", e.status, e.code,
                         (time.time() - t0) * 1000)
            cuerpo_error = {"status": "error", "code": e.code, "message": e.message}
            if getattr(e, "detalle", None):
                cuerpo_error["detalle"] = e.detalle
            self._send_json(cuerpo_error, e.status)
        except Exception as e:  # no filtrar detalles internos al cliente
            _log.error("Error en /api/creador/%s: %s", accion, e, exc_info=True)
            self._send_json({"status": "error", "code": "error_interno",
                             "message": "Error interno del creador de funciones."}, 500)

    def _creador_home(self, motor):
        if motor not in ("R", "Julia"):
            return ""
        try:
            return _detect_engine_installations().get("r" if motor == "R" else "julia", {}).get("home", "") or ""
        except Exception:
            return ""

    def _creador_accion(self, accion, body):
        C = _creador
        if not isinstance(body, dict):
            raise C.CreadorError(400, "cuerpo_invalido", "Cuerpo inválido.")
        if accion == "iniciar":
            aj = self._ajustes_ai()
            if aj is None:
                return
            nube = C.es_nube(aj["provider"], aj["endpoint"])
            s = C.iniciar(nube, body.get("acepta_nube"))
            self._send_json({"status": "ok", "estado": C.vista(s)})
            return
        if accion == "rollback":
            # no necesita sesion: el respaldo en disco es la fuente (la sesion puede haber vencido)
            r = C.revertir(_config, body.get("id_instalacion"), body.get("confirmo_rollback"))
            _log.info("[Creador] rollback %s", r.get("id_instalacion"))
            self._send_json(dict({"status": "ok"}, **r))
            return
        s = C.obtener(body.get("sesion"))
        if accion == "install/preview":
            self._send_json(dict({"status": "ok"}, **C.preparar_instalacion(s, _config)))
        elif accion == "install":
            r = C.instalar(s, _config, body.get("nonce"), body.get("proc_escrito"))
            _log.info("[Creador] instalada %s (%s)", r.get("proc"), r.get("id_instalacion"))
            self._send_json(dict({"status": "ok", "estado": C.vista(s)}, **r))
        elif accion == "aprobar":
            estado = C.aprobar(s, body.get("paso"), body, _config)
            self._send_json({"status": "ok", "estado": estado})
        elif accion == "nombre":
            out = C.comprobar_nombre(s, body.get("proc"), _config)
            self._send_json({"status": "ok", "libre": s.proc_libre, "resultado": C._resumen_salida(out),
                             "estado": C.vista(s)})
        elif accion == "renombrar":
            C.renombrar(s, body.get("proc"), _config)
            self._send_json({"status": "ok", "libre": s.proc_libre, "estado": C.vista(s)})
        elif accion == "limpiar":
            C.limpiar_huerfanas(s, _config)
            self._send_json({"status": "ok", "estado": C.vista(s)})
        elif accion == "volver":
            C.volver(s, body.get("a"), _config)
            self._send_json({"status": "ok", "estado": C.vista(s)})
        elif accion == "entorno":
            out = C.evaluar_entorno(s, body.get("paquetes"), _config)
            self._send_json({"status": "ok", "resultado": C._resumen_salida(out), "estado": C.vista(s)})
        elif accion == "stage":
            hashes = C.stage(s, body.get("archivos"), _config)
            _log.info("[Creador] stage: %d archivos en %s", len(hashes), s.carpeta)
            self._send_json({"status": "ok", "sha256": hashes, "carpeta": s.carpeta, "estado": C.vista(s)})
        elif accion == "convertir/preview":
            self._send_json(dict({"status": "ok"}, **C.convertir_preview(s, body.get("archivos"), _config)))
        elif accion == "convertir/aprobar":
            hashes = C.convertir_aprobar(s, body.get("token"), _config)
            self._send_json({"status": "ok", "sha256": hashes, "carpeta": s.carpeta, "estado": C.vista(s)})
        elif accion == "archivos":
            r = C.leer_archivos(s, _config)
            self._send_json(dict({"status": "ok", "estado": C.vista(s)}, **r))
        elif accion == "verify":
            out = C.verificar(s, _config)
            informe = None
            try:
                informe = json.loads(out.get("salida", ""))
            except ValueError:
                informe = None
            self._send_json({"status": "ok", "ok": out.get("rc") == 0, "resultado": C._resumen_salida(out),
                             "informe": informe, "estado": C.vista(s)})
        elif accion == "test":
            out = C.probar(s, body.get("confirmo_codigo"), body.get("sha256"),
                           self._creador_home(s.motor), _config)
            self._send_json({"status": "ok", "ok": out.get("rc") == 0, "resultado": C._resumen_salida(out),
                             "estado": C.vista(s)})
        elif accion == "cancelar":
            C.cancelar(s, _config)
            self._send_json({"status": "ok"})
        else:
            raise C.CreadorError(404, "ruta_desconocida", "Ruta desconocida.")

    def _handle_show_taskpane(self):
        """POST /api/show-taskpane — señal del Ribbon para mostrar el TaskPane.

        El Add-in hace polling a GET /api/show-taskpane/poll y cuando recibe
        shouldShow=true, llama a Office.addin.showAsTaskpane().
        """
        global _show_taskpane_signal
        with _show_taskpane_lock:
            _show_taskpane_signal = True
        self._send_json({"status": "ok", "message": "Signal sent"})

    def _handle_shutdown(self):
        """POST /api/shutdown — apagado limpio solicitado desde el Ribbon.

        Responde inmediatamente y luego agenda el shutdown en un thread separado
        para que la respuesta HTTP llegue al cliente antes de cerrar.
        """
        import threading

        def _shutdown_server():
            import time
            time.sleep(0.3)  # Dar tiempo a que la respuesta HTTP se envíe
            log("Shutdown solicitado desde Ribbon — cerrando servidor...")
            # Cerrar el socket directamente sin bloquear
            global _server_instance
            if _server_instance:
                try:
                    _server_instance.server_close()  # Cierra socket sin bloquear
                except:
                    pass
            time.sleep(0.1)
            import os
            os._exit(0)

        self._send_json({"status": "ok", "message": "Shutdown initiated"})
        threading.Thread(target=_shutdown_server, daemon=True).start()

    def _handle_audiobook_status(self):
        """GET /api/audiobook/status — estado en vivo del servidor de audiolibros."""
        state, port, detail = _audiobook_state()
        if state == "not_running":
            _, audiobook_server = _audiobook_server_path()
            if not os.path.exists(audiobook_server):
                state, detail = "not_installed", _audiobook_not_installed_message(audiobook_server)
            else:
                missing = _audiobook_missing_packages()
                if missing:
                    state, detail = "missing_packages", _audiobook_missing_packages_message(missing)
        self._send_json({"state": state, "port": port, "detail": detail})

    def _handle_audiobook_start(self):
        """POST /api/audiobook/start — inicia el servidor de audiolibros.

        No da por vivo cualquier cosa que conteste en el puerto: sondea /api/health y
        comprueba la identidad. Un puerto ocupado por otro programa devuelve 409 y no
        lanza nada. La salida del hijo va a audiobook-server.log (nunca a DEVNULL).
        """
        global _audiobook_proc, _audiobook_log_path
        import subprocess
        audiobook_dir, audiobook_server = _audiobook_server_path()
        if not os.path.exists(audiobook_server):
            _log.error(f"Audiobook server not found: {audiobook_server}")
            self._send_json({
                "status": "error", "code": "audiobook_not_installed",
                "message": _audiobook_not_installed_message(audiobook_server)}, 404)
            return
        missing = _audiobook_missing_packages()
        if missing:
            _log.warning(f"Audiobook server not started, missing Python packages: {', '.join(missing)}")
            self._send_json({
                "status": "error", "code": "audiobook_missing_packages", "missing": missing,
                "message": _audiobook_missing_packages_message(missing)}, 409)
            return
        port = _audiobook_port()
        kind, health = _audiobook_probe(port)
        if kind == "ours":
            studio = health.get("studio_port")
            if studio is not None and studio != _server_port:
                self._send_json({
                    "status": "error", "code": "studio_port_mismatch", "port": port,
                    "message": f"El servidor de audiolibros del puerto {port} fue iniciado para NEVEN "
                               f"Studio en el puerto {studio}, y este Studio usa el {_server_port}. "
                               "Cierre ese servidor y vuelva a pulsar Iniciar."}, 409)
                return
            self._send_json({"status": "ok", "state": "already_running", "port": port})
            return
        if kind == "foreign":
            _log.warning(f"Audiobook port {port} is in use by another program")
            self._send_json({
                "status": "error", "code": "port_in_use", "port": port,
                "message": f"El puerto {port} esta ocupado por otro programa y no es el servidor de "
                           "audiolibros de NEVEN. Cierre ese programa o cambie Audiobook.port en "
                           "neven-config.json."}, 409)
            return
        if _audiobook_proc is not None and _audiobook_proc.poll() is None:
            self._send_json({"status": "ok", "state": "starting", "port": port})
            return
        try:
            log_dir = os.environ.get("NEVEN_LOG_DIR", r"C:\NEVEN")
            os.makedirs(log_dir, exist_ok=True)
            _audiobook_log_path = os.path.join(log_dir, "audiobook-server.log")
            env = dict(os.environ)
            env["NEVEN_STUDIO_PORT"] = str(_server_port)
            env["NEVEN_TOKEN_FILE"] = _token_file_path()
            env["PYTHONUTF8"] = "1"
            cmd = [sys.executable, audiobook_server]
            config_path = _full_config_path()
            if os.path.isfile(config_path):
                cmd += ["--config", config_path]
            DETACHED_PROCESS = 0x00000008
            CREATE_NEW_PROCESS_GROUP = 0x00000200
            flags = (DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else 0
            with open(_audiobook_log_path, "wb") as log_fh:
                _audiobook_proc = subprocess.Popen(
                    cmd, cwd=audiobook_dir, env=env,
                    stdout=log_fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                    creationflags=flags)
            _log.info(f"Audiobook server launched (pid {_audiobook_proc.pid}), port {port}, "
                      f"log {_audiobook_log_path}")
            self._send_json({"status": "ok", "state": "starting", "port": port})
        except Exception as e:
            _log.exception("Cannot launch the audiobook server")
            self._send_error_json(f"Error al iniciar servidor: {str(e)}", 500)

    def _handle_ai_context(self, body: dict):
        """POST /api/ai/context — recibe contexto de Excel para el Tab IA.

        Llamado por =NEVEN.IA.Contexto() desde el XLL.
        Body: { dataset_text, results_text, source, n_rows, n_cols, columns }
        """
        import datetime as _dt
        global _excel_context_pending

        dataset_text  = body.get("dataset_text",  "").strip()
        results_text  = body.get("results_text",  "").strip()
        source        = body.get("source",        "excel_xll")
        n_rows        = body.get("n_rows",        0)
        columns       = body.get("columns",       [])

        if not dataset_text and not results_text:
            self._send_error_json("dataset_text o results_text requerido", 400)
            return

        # Construir texto de contexto con marcadores reconocibles
        parts = ["=== DATOS DE EXCEL ==="]
        if n_rows:
            parts.append(f"Filas: {n_rows}")
        if columns:
            parts.append(f"Variables: {', '.join(str(c) for c in columns)}")
        parts.append("")
        if dataset_text:
            parts.append(dataset_text)
        if results_text:
            parts.append("\n=== RESULTADOS DEL ANÁLISIS ===")
            parts.append(results_text)

        context_text = "\n".join(parts)

        with _excel_context_lock:
            _excel_context_pending = {
                "text":      context_text,
                "timestamp": _dt.datetime.utcnow().isoformat() + "Z",
                "source":    source,
                "columns":   columns,
                "n_rows":    n_rows,
            }

        self._send_json({
            "status":  "ok",
            "message": f"Contexto almacenado ({len(context_text)} chars)",
        })

    def _handle_ai_chart(self, body: dict):
        """POST /api/ai/chart — genera un gráfico HTML interactivo.

        Body:
            range_address : str — dirección del rango (ej: "Sheet1!A1:D50")
            headers       : [str] | null — nombres de columnas
            data          : [[...]] — datos en formato row-major
            prompt        : str — solicitud del usuario (ej: "gráfico de barras")

        Returns:
            {status, html, chart_type, library, tokens_used}
        """
        import urllib.request as _url_req

        # Cargar config de AI
        static_dir = _config.get("staticDir", r"C:\NEVEN\taskpane").rstrip('/\\')
        config_path = os.path.join(os.path.dirname(static_dir), "neven-config.json")

        ai_config = {}
        if os.path.isfile(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    full_config = json.load(f)
                ai_config = full_config.get("AI", {})
            except Exception as e:
                self._send_error_json(f"Error leyendo config: {e}", 500)
                return

        if not ai_config.get("enabled", False):
            self._send_error_json("AI.enabled=false en neven-config.json", 503)
            return

        # Extraer campos del body
        range_address = body.get("range_address", "Desconocido")
        headers = body.get("headers")  # puede ser None o lista
        data = body.get("data", [])
        user_prompt = body.get("prompt", "").strip()

        if not data:
            self._send_error_json("El campo 'data' no puede estar vacío", 400)
            return
        if not user_prompt:
            self._send_error_json("El campo 'prompt' no puede estar vacío", 400)
            return

        # Detectar tipo de gráfico
        chart_type = self._detect_chart_type(user_prompt)

        # Construir prompt para generación de gráfico
        system_prompt = self._build_chart_system_prompt(
            range_address=range_address,
            headers=headers,
            data=data,
            chart_type=chart_type
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # Llamar al LLM
        try:
            provider = ai_config.get("provider", "azure").lower()
            endpoint = ai_config.get("endpoint", "")
            api_key = ai_config.get("apiKey", "")
            model = ai_config.get("model", "gpt-4")
            max_tokens = ai_config.get("maxTokens", 4000)
            temperature = ai_config.get("temperature", 0.3)
            timeout = ai_config.get("timeout", 120)

            if provider == "azure":
                api_version = ai_config.get("apiVersion", "2024-02-15-preview")
                url = f"{endpoint}/openai/deployments/{model}/chat/completions?api-version={api_version}"
                headers_req = {
                    "Content-Type": "application/json",
                    "api-key": api_key
                }
            else:
                url = endpoint if endpoint else "https://api.openai.com/v1/chat/completions"
                headers_req = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}"
                }

            payload = {
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            }
            if provider != "azure":
                payload["model"] = model

            req = _url_req.Request(
                url,
                data=json.dumps(payload).encode('utf-8'),
                headers=headers_req,
                method='POST'
            )

            with _url_req.urlopen(req, timeout=timeout) as resp:
                result = json.loads(resp.read().decode('utf-8'))

            reply = result.get("choices", [{}])[0].get("message", {}).get("content", "")
            tokens_used = result.get("usage", {}).get("total_tokens", 0)

        except Exception as e:
            self._send_error_json(f"Error llamando al LLM: {e}", 502)
            return

        # Limpiar respuesta (quitar bloques de código markdown)
        html_content = reply.strip()
        if html_content.startswith("```html"):
            html_content = html_content[7:]
        if html_content.startswith("```"):
            html_content = html_content[3:]
        if html_content.endswith("```"):
            html_content = html_content[:-3]
        html_content = html_content.strip()

        # Detectar librería usada
        library = "unknown"
        html_lower = html_content.lower()
        if "plotly" in html_lower:
            library = "Plotly"
        elif "chart.js" in html_lower or "new chart(" in html_lower:
            library = "Chart.js"
        elif "echarts" in html_lower:
            library = "ECharts"
        elif "apexcharts" in html_lower:
            library = "ApexCharts"
        elif "leaflet" in html_lower:
            library = "Leaflet"
        elif "d3" in html_lower:
            library = "D3.js"

        self._send_json({
            "status": "ok",
            "html": html_content,
            "chart_type": chart_type,
            "library": library,
            "tokens_used": tokens_used
        })

    def _detect_chart_type(self, prompt: str) -> str:
        """Detecta el tipo de gráfico solicitado en el prompt."""
        prompt_lower = prompt.lower()
        
        chart_patterns = {
            "bar": ["barra", "barras", "bar chart", "bar graph"],
            "line": ["línea", "linea", "line chart", "tendencia", "serie temporal"],
            "pie": ["pastel", "torta", "pie chart", "circular"],
            "scatter": ["dispersión", "dispersion", "scatter", "puntos"],
            "histogram": ["histograma", "histogram", "distribución"],
            "box": ["caja", "boxplot", "box plot", "bigotes"],
            "heatmap": ["calor", "heatmap", "heat map", "mapa de calor"],
            "area": ["área", "area chart", "apilado"],
            "map": ["mapa", "geográfico", "geografico", "ubicación", "lat", "lon"],
        }
        
        for chart_type, patterns in chart_patterns.items():
            for pattern in patterns:
                if pattern in prompt_lower:
                    return chart_type
        
        return "auto"

    def _build_chart_system_prompt(self, range_address: str, headers, data: list, chart_type: str) -> str:
        """Construye el prompt de sistema para generación de gráficos."""
        
        # Limitar datos para el prompt (máximo 50 filas de muestra)
        sample_data = data[:50] if len(data) > 50 else data
        total_rows = len(data)
        
        # Formatear headers
        if headers:
            header_str = ", ".join(str(h) for h in headers)
        else:
            header_str = f"Columna 1 a Columna {len(data[0]) if data else 0}"
        
        # Detectar si hay coordenadas geográficas
        has_geo = False
        if headers:
            headers_lower = [str(h).lower() for h in headers]
            has_geo = any(h in headers_lower for h in ['lat', 'lon', 'latitude', 'longitude', 'latitud', 'longitud'])
        
        prompt = f"""Eres un experto en visualización de datos. Tu tarea es generar código HTML completo y auto-contenido que muestre un gráfico interactivo.

## Datos disponibles
- **Rango:** {range_address}
- **Columnas:** {header_str}
- **Total filas:** {total_rows}
- **Muestra de datos (primeras {len(sample_data)} filas):**

{json.dumps(sample_data[:10], indent=2, ensure_ascii=False)}

## Tipo de gráfico solicitado: {chart_type}

## Instrucciones críticas:

1. **Genera HTML COMPLETO** con todo el código necesario (CSS, JavaScript, datos).
2. **Usa una de estas librerías** (en orden de preferencia):
   - **Plotly.js** (preferido para gráficos interactivos)
   - **Chart.js** (alternativa ligera)
   - **Leaflet** (si hay datos geográficos lat/lon)
   
3. **Incluye los CDN** de las librerías en el HTML.

4. **Incrusta los datos** directamente en el JavaScript (no uses fetch ni archivos externos).

5. **El gráfico debe ser interactivo**: hover, zoom, tooltips.

6. **Tamaño responsivo**: usa width: 100% y height: 400px.

7. **Tema oscuro**: fondo #1e1e1e, texto #e0e0e0, colores vibrantes para datos.

8. **NO incluyas** explicaciones, solo el código HTML completo.

{"IMPORTANTE: Los datos contienen coordenadas geográficas (lat/lon). Usa Leaflet para un mapa interactivo." if has_geo else ""}
"""
        return prompt

    def _handle_sheet_analyze(self, body: dict):
        """POST /api/sheet/analyze — Analiza fórmulas Excel y retorna metadatos estructurados.

        Body:
            sheet_name    : str — Nombre de la hoja
            formulas      : List[{address, formula}] — Celdas con fórmulas desde Office.js
            total_cells   : int — Total de celdas en UsedRange (opcional)
            include_graph : bool — Incluir grafo Mermaid (default: True)

        Returns:
            {
                status, sheet_name, summary, functions, patterns,
                dependencies, critical_cells, complexity, mermaid_graph?
            }

        Usado por el sistema híbrido JS+Python para análisis de hojas:
        1. JavaScript (Office.js) captura range.formulas interactivamente
        2. Python (este endpoint) procesa, normaliza y construye metadatos
        3. El agente IA interpreta los metadatos con la ontología Excel
        """
        if not _SHEET_ANALYZER_AVAILABLE:
            self._send_error_json("Sheet analyzer module not available", 503)
            return

        try:
            result = _analyze_sheet(body)
            status_code = 200 if result.get("status") == "ok" else 400
            self._send_json(result, status_code)
        except Exception as exc:
            self._send_error_json(f"Error analyzing sheet: {exc}", 500)

    def _handle_workbook_analyze(self, body: dict):
        """POST /api/workbook/analyze — Analiza todo el libro de trabajo.

        Body:
            workbook_name : str — Nombre del libro
            sheets        : List[{name, formulas, cell_values, total_cells}] — Hojas capturadas
            total_sheets  : int — Total de hojas en el libro (algunas pueden no capturarse)
            include_graph : bool — Incluir grafo Mermaid de flujo de datos (default: True)

        Returns:
            {
                status, workbook_name, sheet_count, captured_sheets,
                sheets: [análisis por hoja],
                cross_sheet_dependencies: {edges, hub_sheets, orphan_sheets, ...},
                workbook_pattern: {pattern, confidence, characteristics, suggestions},
                data_flow: {nodes, critical_path, mermaid?},
                aggregated_stats: {...},
                recommendations: [...]
            }

        Extiende el análisis de hoja individual a nivel de libro completo:
        1. Analiza cada hoja individualmente (reutiliza _analyze_sheet)
        2. Detecta referencias cruzadas entre hojas (=Sheet1!A1)
        3. Clasifica el patrón arquitectural (financial_model, dashboard, etc.)
        4. Construye grafo de flujo de datos (Input → Processing → Output)
        5. Genera recomendaciones basadas en la estructura
        """
        if not _SHEET_ANALYZER_AVAILABLE:
            self._send_error_json("Workbook analyzer module not available", 503)
            return

        try:
            result = _analyze_workbook(body)
            status_code = 200 if result.get("status") == "ok" else 400
            self._send_json(result, status_code)
        except Exception as exc:
            self._send_error_json(f"Error analyzing workbook: {exc}", 500)

    def _handle_save_script(self, body):
        """POST /api/save_script — guarda contenido en un archivo del filesystem.

        Body: { path, content }
        Seguridad: solo permite extensiones de script (.r, .py, .jl, .R).
        """
        import os as _os
        path    = body.get("path", "").strip()
        content = body.get("content", "")

        if not path:
            self._send_error_json("Falta el campo 'path'")
            return

        ext = _os.path.splitext(path)[1].lower()
        if ext not in (".r", ".py", ".jl", ".R", ".python"):
            self._send_error_json(f"Extensión '{ext}' no permitida. Use .r, .py o .jl")
            return

        # Solo directorios permitidos (functions\\, viewersDir, graphics\\);
        # rutas absolutas externas y '..' se rechazan.
        functions_dir = _config.get("functionsDir",
                        _config.get("Standalone", {}).get("functionsDir", r"C:\NEVEN\functions"))
        allowed_dirs = [
            _os.path.normpath(functions_dir),
            _os.path.normpath(_config.get("viewersDir", "C:\\NEVEN\\workspace")),
            _os.path.normpath(_os.path.expanduser("~/Documents/NEVEN/graphics")),
            _os.path.normpath(r"C:\NEVEN\graphics"),
        ]
        safe_path = _resolve_save_path(path, allowed_dirs)
        if safe_path is None:
            _log.warning(f"save_script denied (security): {path}")
            self._send_error_json(
                "Ruta no permitida: solo se puede guardar dentro de " + ", ".join(allowed_dirs), 403)
            return
        path = safe_path
        # Accion manual del usuario (editor Run Script). Si sobrescribe un archivo de functions\\,
        # primero se guarda una copia con SHA-256 en backup\\ (INV-SB-10). No comprueba Excel.
        respaldo = None
        try:
            respaldo = _creador.respaldar_antes_de_guardar(_config, path)
        except Exception as e:
            _log.error(f"save_script: no se pudo respaldar {path}: {e}")
            self._send_error_json(
                f"No se guardo: no se pudo respaldar el archivo existente ({e}).", 500)
            return
        try:
            # Crear directorio si no existe
            dirpath = _os.path.dirname(path)
            if dirpath:
                _os.makedirs(dirpath, exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
            resp = {"status": "ok", "path": path, "bytes": len(content.encode("utf-8"))}
            if respaldo:
                resp["respaldo"] = respaldo["respaldo"]
                resp["respaldo_sha256"] = respaldo["sha256"]
            self._send_json(resp)
        except PermissionError:
            self._send_error_json(f"Sin permiso para escribir en: {path}")
        except Exception as e:
            self._send_error_json(f"Error al guardar: {e}")

    def _handle_db_connect(self, body):
        """POST /api/db_connect — conectar a DB externa y cargar query en DuckDB.

        Body: { engine, host, port, database, user, password, query, sqlite_path }
        Engines: postgresql, mysql, sqlite, sqlserver
        """
        engine   = body.get("engine", "").lower().strip()
        host     = body.get("host", "localhost").strip()
        database = body.get("database", "").strip()
        user     = body.get("user", "").strip()
        password = body.get("password", "")
        query    = body.get("query", "SELECT 1").strip()
        sqlite_path = body.get("sqlite_path", "").strip()

        try:
            port_default = {"postgresql": 5432, "mysql": 3306,
                            "mariadb": 3306, "sqlserver": 1433}.get(engine, 5432)
            port = int(body.get("port", port_default))
        except (TypeError, ValueError):
            port = 5432

        if not engine:
            self._send_error_json("Falta el campo 'engine'")
            return
        if not query:
            self._send_error_json("Falta el campo 'query'")
            return

        # Solo SELECT permitido
        if not query.strip().upper().startswith(("SELECT", "WITH", "SHOW", "DESCRIBE")):
            self._send_error_json("Solo se permiten consultas SELECT/WITH")
            return

        try:
            conn = None

            if engine == "postgresql":
                import importlib
                pg = importlib.import_module("psycopg2")
                conn = pg.connect(
                    host=host, port=port, dbname=database,
                    user=user, password=password,
                    connect_timeout=10
                )

            elif engine in ("mysql", "mariadb"):
                import importlib
                pymysql = importlib.import_module("pymysql")
                conn = pymysql.connect(
                    host=host, port=port, database=database,
                    user=user, password=password,
                    connect_timeout=10,
                    cursorclass=pymysql.cursors.DictCursor
                )

            elif engine == "sqlite":
                import sqlite3, os
                if not sqlite_path or not os.path.isfile(sqlite_path):
                    self._send_error_json(f"Archivo SQLite no encontrado: {sqlite_path}")
                    return
                conn = sqlite3.connect(sqlite_path)
                conn.row_factory = sqlite3.Row

            elif engine == "sqlserver":
                import importlib
                pyodbc = importlib.import_module("pyodbc")
                cs = (
                    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                    f"SERVER={host},{port};DATABASE={database};"
                    f"UID={user};PWD={password};Timeout=10"
                )
                conn = pyodbc.connect(cs)

            else:
                self._send_error_json(f"Motor '{engine}' no soportado. Use: postgresql, mysql, sqlite, sqlserver")
                return

            # Ejecutar query
            cursor = conn.cursor()
            cursor.execute(query)

            # Obtener columnas
            if hasattr(cursor, 'description') and cursor.description:
                col_names = [d[0] for d in cursor.description]
            else:
                col_names = []

            raw_rows = cursor.fetchall()
            conn.close()

            if not col_names:
                self._send_error_json("La query no retornó columnas")
                return

            # Convertir a lista de listas
            rows_as_lists = []
            for row in raw_rows:
                try:
                    rows_as_lists.append([str(v) if v is not None else None for v in row])
                except Exception:
                    rows_as_lists.append(list(row))

            # Detectar tipos
            types = {}
            for i, col in enumerate(col_names):
                sample = [rows_as_lists[j][i] for j in range(min(50, len(rows_as_lists)))
                          if rows_as_lists[j][i] is not None]
                num_count = sum(1 for v in sample if v is not None and _is_numeric(v))
                types[col] = "numeric" if sample and num_count > len(sample) * 0.7 else "text"

            # Cargar en DuckDB
            n = load_data(col_names, types, rows_as_lists)

            self._send_json({
                "status": "ok",
                "rows_loaded": n,
                "columns": col_names,
                "types": types,
                "engine": engine,
                "database": database,
            })

        except ImportError as e:
            pkg = str(e).replace("No module named ", "").strip("'")
            self._send_json({
                "status": "error",
                "message": f"Paquete '{pkg}' no instalado. Ejecute: pip install {pkg}",
                "code": "MISSING_PACKAGE"
            })
        except Exception as e:
            self._send_error_json(f"Error de conexión ({engine}): {e}")

    def _handle_load(self, body):
        """Load data into DuckDB — from array or file path."""
        # If 'path' provided, load file directly with DuckDB
        if "path" in body:
            return self._handle_load_file(body)
        columns = body.get("columns", [])
        types = body.get("types", {})
        rows = body.get("data", [])
        if not columns or not rows:
            self._send_error_json("Missing 'columns' or 'data'")
            return
        try:
            n = load_data(columns, types, rows)
            self._send_json({"status": "ok", "rows_loaded": n})
        except ValueError as e:
            self._send_error_json(str(e))
        except Exception as e:
            self._send_error_json(f"Load error: {e}")

    def _handle_load_file(self, body):
        """Load a CSV/Parquet/JSON file directly into DuckDB."""
        path = body.get("path", "").strip()
        if not path or not os.path.isfile(path):
            self._send_error_json(f"File not found: {path}")
            return
        try:
            db = _get_db()
            fmt = path.lower()
            with _db_lock:
                db.execute("DROP TABLE IF EXISTS dataset")
                if fmt.endswith('.parquet') or fmt.endswith('.pq'):
                    db.execute(f"CREATE TABLE dataset AS SELECT * FROM read_parquet('{path}')")
                elif fmt.endswith('.json') or fmt.endswith('.jsonl'):
                    db.execute(f"CREATE TABLE dataset AS SELECT * FROM read_json_auto('{path}')")
                elif fmt.endswith('.tsv'):
                    db.execute(f"CREATE TABLE dataset AS SELECT * FROM read_csv_auto('{path}', delim='\\t')")
                else:
                    db.execute(f"CREATE TABLE dataset AS SELECT * FROM read_csv_auto('{path}')")
                n_rows = db.execute("SELECT COUNT(*) FROM dataset").fetchone()[0]
                cols_info = db.execute("DESCRIBE dataset").fetchall()
            columns = [c[0] for c in cols_info]
            types = {}
            for c in cols_info:
                dtype = c[1].upper()
                is_num = any(t in dtype for t in ['INT','FLOAT','DOUBLE','DECIMAL','NUMERIC','BIGINT','REAL'])
                types[c[0]] = 'numeric' if is_num else 'text'
            self._send_json({"status": "ok", "rows_loaded": n_rows, "columns": columns, "types": types})
        except Exception as e:
            self._send_error_json(f"Load file error: {e}")

    # ── Chart Ontology handlers ───────────────────────────────────────────────
    
    def _handle_charts_api(self):
        """Route all /api/charts/* requests to chart_handlers module.
        
        Endpoints:
            GET /api/charts                → Lista todos los tipos de gráficos
            GET /api/charts/search?q=...   → Busca gráficos por texto
            GET /api/charts/recommend      → Recomienda gráficos por tipo de datos
            GET /api/charts/stats          → Estadísticas del catálogo
            GET /api/charts/{id}           → Obtiene datos de un gráfico
            GET /api/charts/{id}/code      → Obtiene código de implementación
        """
        if not _CHART_ONTOLOGY_AVAILABLE:
            warning = "chart_handlers not available"
            if _CHART_ONTOLOGY_ERROR:
                warning += ": " + _CHART_ONTOLOGY_ERROR
                if "yaml" in _CHART_ONTOLOGY_ERROR.lower():
                    warning += ' Ejecute en una celda: =P.Instalar("pyyaml")'
            self._send_json({
                "status": "ok",
                "charts": [],
                "total": 0,
                "warning": warning
            })
            return
        
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(self.path)
        path = parsed.path.lstrip('/')
        query_string = parsed.query
        
        try:
            response, status = _handle_charts_request(path, query_string)
            
            if status == 200:
                self._send_json(response)
            else:
                self._send_error_json(response.get("message", "Unknown error"), status)
        except Exception as e:
            self._send_error_json(f"Chart API error: {e}", 500)

    # ── User Charts API — Gráficos personalizados del usuario ─────────────────
    
    def _handle_user_charts_api(self):
        """Handle user custom charts.
        
        Endpoints:
            GET  /api/user-charts         → Lista gráficos del usuario
            GET  /api/user-charts/{id}    → Obtiene código de un gráfico
        """
        from urllib.parse import urlparse
        parsed = urlparse(self.path)
        path = parsed.path.lstrip('/')
        
        user_charts_dir = "C:\\NEVEN\\user-charts"
        index_file = os.path.join(user_charts_dir, "index.json")
        
        # GET /api/user-charts — Lista todos
        if path == 'api/user-charts':
            try:
                if os.path.isfile(index_file):
                    with open(index_file, 'r', encoding='utf-8') as f:
                        index = json.load(f)
                    self._send_json({
                        "status": "ok",
                        "charts": index.get("charts", []),
                        "total": len(index.get("charts", []))
                    })
                else:
                    self._send_json({"status": "ok", "charts": [], "total": 0})
            except Exception as e:
                self._send_error_json(f"Error loading user charts: {e}", 500)
            return
        
        # GET /api/user-charts/{id} — Obtiene código
        if path.startswith('api/user-charts/'):
            chart_id = path.split('api/user-charts/', 1)[1]
            try:
                # Leer index para obtener metadata
                if not os.path.isfile(index_file):
                    self._send_error_json("No user charts", 404)
                    return
                
                with open(index_file, 'r', encoding='utf-8') as f:
                    index = json.load(f)
                
                chart_meta = None
                for c in index.get("charts", []):
                    if c.get("id") == chart_id:
                        chart_meta = c
                        break
                
                if not chart_meta:
                    self._send_error_json(f"Chart not found: {chart_id}", 404)
                    return
                
                # Leer archivo de código
                code_file = os.path.join(user_charts_dir, f"{chart_id}.js")
                if not os.path.isfile(code_file):
                    self._send_error_json(f"Code file not found: {chart_id}", 404)
                    return
                
                with open(code_file, 'r', encoding='utf-8') as f:
                    code = f.read()
                
                self._send_json({
                    "status": "ok",
                    "chart": chart_meta,
                    "code": code
                })
            except Exception as e:
                self._send_error_json(f"Error loading user chart: {e}", 500)
            return
        
        self._send_error_json("Invalid user-charts endpoint", 400)

    def _handle_user_chart_save(self, body: dict):
        """POST /api/user-charts/save — Guardar gráfico personalizado.
        
        Body:
            id: string (opcional, se genera si no se proporciona)
            name: string (nombre del gráfico)
            library: string (d3, echarts, chartjs)
            code: string (código del gráfico)
            basedOn: string (opcional, id del gráfico original)
        """
        import re
        from datetime import datetime
        
        user_charts_dir = "C:\\NEVEN\\user-charts"
        index_file = os.path.join(user_charts_dir, "index.json")
        
        # Validar campos requeridos
        name = body.get("name", "").strip()
        library = body.get("library", "").strip()
        code = body.get("code", "").strip()
        
        if not name:
            self._send_error_json("Field 'name' is required", 400)
            return
        if not library:
            self._send_error_json("Field 'library' is required", 400)
            return
        if not code:
            self._send_error_json("Field 'code' is required", 400)
            return
        
        # Generar ID a partir del nombre si no se proporciona
        chart_id = body.get("id", "").strip()
        if not chart_id:
            # Convertir nombre a slug
            chart_id = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
        
        # Asegurar que el directorio existe
        os.makedirs(user_charts_dir, exist_ok=True)
        
        # Leer index actual
        if os.path.isfile(index_file):
            with open(index_file, 'r', encoding='utf-8') as f:
                index = json.load(f)
        else:
            index = {"charts": []}
        
        # Buscar si ya existe
        now = datetime.now().isoformat()
        existing_idx = None
        for i, c in enumerate(index.get("charts", [])):
            if c.get("id") == chart_id:
                existing_idx = i
                break
        
        chart_meta = {
            "id": chart_id,
            "name": name,
            "library": library,
            "basedOn": body.get("basedOn", ""),
            "created": index["charts"][existing_idx]["created"] if existing_idx is not None else now,
            "modified": now
        }
        
        if existing_idx is not None:
            index["charts"][existing_idx] = chart_meta
        else:
            index["charts"].append(chart_meta)
        
        # Guardar código
        code_file = os.path.join(user_charts_dir, f"{chart_id}.js")
        _escribir_atomico(code_file, code)
        
        # Guardar index
        _json_atomico(index_file, index, indent=2, ensure_ascii=False)
        
        self._send_json({
            "status": "ok",
            "chart": chart_meta,
            "message": f"Chart '{name}' saved successfully"
        })

    def _handle_user_chart_delete(self, body: dict):
        """POST /api/user-charts/delete — Eliminar gráfico personalizado.
        
        Body:
            id: string (id del gráfico a eliminar)
        """
        user_charts_dir = "C:\\NEVEN\\user-charts"
        index_file = os.path.join(user_charts_dir, "index.json")
        
        chart_id = body.get("id", "").strip()
        if not chart_id:
            self._send_error_json("Field 'id' is required", 400)
            return
        
        if not os.path.isfile(index_file):
            self._send_error_json("No user charts to delete", 404)
            return
        
        with open(index_file, 'r', encoding='utf-8') as f:
            index = json.load(f)
        
        # Buscar y eliminar
        found = False
        new_charts = []
        for c in index.get("charts", []):
            if c.get("id") == chart_id:
                found = True
            else:
                new_charts.append(c)
        
        if not found:
            self._send_error_json(f"Chart not found: {chart_id}", 404)
            return
        
        index["charts"] = new_charts
        
        # Eliminar archivo de código
        code_file = os.path.join(user_charts_dir, f"{chart_id}.js")
        if os.path.isfile(code_file):
            os.remove(code_file)
        
        # Guardar index actualizado
        _json_atomico(index_file, index, indent=2, ensure_ascii=False)
        
        self._send_json({
            "status": "ok",
            "message": f"Chart '{chart_id}' deleted successfully"
        })

    # ── Ontology handlers ─────────────────────────────────────────────────────
    
    def _handle_ontology_domains(self):
        """GET /api/ontology/domains — List available ontology domains."""
        from urllib.parse import urlparse, parse_qs
        query_params = parse_qs(urlparse(self.path).query)
        force_reload = query_params.get("reload", [""])[0].lower() in ("1", "true", "yes")
        
        try:
            from ontology_manager import get_manager
            manager = get_manager()
            
            # Optionally force reload all domains
            if force_reload:
                manager.discover_domains()
                for domain_id in list(manager.domains.keys()):
                    manager.load_domain(domain_id)
            
            domains = manager.list_domains()
            self._send_json({
                "status": "ok",
                "domains": domains,
                "total": len(domains)
            })
        except ImportError:
            self._send_json({
                "status": "ok",
                "domains": [],
                "total": 0,
                "warning": "ontology_manager not available"
            })
        except Exception as e:
            self._send_error_json(f"Ontology error: {e}")
    
    def _handle_ontology_stats(self, domain_id: str):
        """GET /api/ontology/domain/{domain_id}/stats — Get domain statistics."""
        try:
            from ontology_manager import get_manager
            manager = get_manager()
            stats = manager.get_domain_stats(domain_id)
            if "error" in stats:
                self._send_error_json(stats["error"], 404)
            else:
                self._send_json({"status": "ok", **stats})
        except ImportError:
            self._send_error_json("ontology_manager not available", 503)
        except Exception as e:
            self._send_error_json(f"Ontology stats error: {e}")
    
    def _handle_ontology_search(self):
        """GET /api/ontology/search?q=term&domain=excel — Search knowledge graph."""
        from urllib.parse import urlparse, parse_qs
        query_params = parse_qs(urlparse(self.path).query)
        
        q = query_params.get("q", [""])[0]
        domain = query_params.get("domain", [None])[0]
        limit = int(query_params.get("limit", ["50"])[0])
        
        if not q:
            self._send_error_json("Missing 'q' parameter", 400)
            return
        
        try:
            from ontology_manager import search_knowledge
            results = search_knowledge(q, domain=domain)[:limit]
            self._send_json({
                "status": "ok",
                "query": q,
                "domain": domain,
                "results": results,
                "count": len(results)
            })
        except ImportError:
            self._send_json({
                "status": "ok",
                "query": q,
                "results": [],
                "count": 0,
                "warning": "ontology_manager not available"
            })
        except Exception as e:
            self._send_error_json(f"Search error: {e}")

    def _handle_ontology_books(self):
        """GET /api/ontology/books?domain=econometrics — List processed books for a domain."""
        from urllib.parse import urlparse, parse_qs
        query_params = parse_qs(urlparse(self.path).query)
        
        domain = query_params.get("domain", [None])[0]
        
        try:
            from ontology_manager import list_processed_books
            books_raw = list_processed_books(domain_id=domain)
            
            # Transform to UI-expected format
            books = []
            for b in books_raw:
                books.append({
                    "filename": b.get("book_name", "Unknown"),
                    "domain": b.get("domain", domain or "general"),
                    "entities": b.get("entity_count", 0),
                    "pages": b.get("pages"),  # From checkpoint if available
                    "processed_date": None  # Not tracked yet
                })
            
            self._send_json({
                "status": "ok",
                "domain": domain,
                "books": books,
                "count": len(books)
            })
        except ImportError:
            self._send_json({
                "status": "ok",
                "domain": domain,
                "books": [],
                "count": 0,
                "warning": "ontology_manager not available"
            })
        except Exception as e:
            self._send_error_json(f"Books list error: {e}")

    def _handle_ontology_progress(self):
        """GET /api/ontology/progress?file=path&domain=id — Get processing progress for a book."""
        from urllib.parse import urlparse, parse_qs, unquote
        query_params = parse_qs(urlparse(self.path).query)
        
        file_path = query_params.get("file", [None])[0]
        domain_id = query_params.get("domain", ["econometria"])[0]
        
        if not file_path:
            self._send_error_json("Missing 'file' parameter")
            return
        
        # Decode URL-encoded path
        file_path = unquote(file_path)
        
        try:
            from ontology_manager import get_book_progress, get_pdf_page_index
            
            progress = get_book_progress(file_path, domain_id)
            
            # Add PDF info if available
            try:
                idx = get_pdf_page_index(file_path)
                progress["pdf_name"] = idx.get("pdf_name", os.path.basename(file_path))
                progress["estimated_words"] = idx.get("estimated_words", 0)
            except:
                progress["pdf_name"] = os.path.basename(file_path)
            
            self._send_json({
                "status": "ok",
                **progress
            })
        except ImportError:
            self._send_error_json("ontology_manager not available")
        except Exception as e:
            self._send_error_json(f"Progress error: {e}")

    def _handle_ontology_graph(self):
        """GET /api/ontology/graph?domain=econometria&format=vis — Get graph data for visualization.
        
        Returns nodes and edges in a format compatible with vis-network and 3d-force-graph.
        
        Query params:
        - domain: Domain ID (default: econometria)
        - format: Output format - 'vis' (default), '3d', or 'raw'
        - type: Filter by entity type (optional, e.g., 'Model', 'Concept')
        - limit: Max nodes to return (default: 500)
        """
        from urllib.parse import urlparse, parse_qs
        query_params = parse_qs(urlparse(self.path).query)
        
        domain = query_params.get("domain", ["econometria"])[0]
        output_format = query_params.get("format", ["vis"])[0]
        type_filter = query_params.get("type", [None])[0]
        limit = int(query_params.get("limit", [500])[0])
        
        try:
            # Path to graph.jsonl
            graph_path = os.path.join(r"C:\NEVEN\ontology", domain, "graph.jsonl")
            
            if not os.path.isfile(graph_path):
                self._send_json({
                    "status": "ok",
                    "domain": domain,
                    "nodes": [],
                    "edges": [],
                    "stats": {"nodeCount": 0, "edgeCount": 0}
                })
                return
            
            nodes_dict = {}  # Use dict to deduplicate by ID
            edges_list = []
            
            # Parse JSONL file - last occurrence wins for duplicates
            with open(graph_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entry = json.loads(line)
                        op = entry.get("op")
                        
                        if op == "create":
                            entity = entry.get("entity", {})
                            entity_id = entity.get("id", "")
                            entity_type = entity.get("type", "Unknown")
                            props = entity.get("properties", {})
                            
                            # Apply type filter if specified
                            if type_filter and entity_type != type_filter:
                                continue
                            
                            # Add color based on type (vis-network) - NEVEN palette
                            type_colors = {
                                "Concept": {"background": "#d7a538", "border": "#c4922a"},      # Primary accent gold
                                "Model": {"background": "#8b6914", "border": "#6d5210"},        # Dark gold
                                "Estimator": {"background": "#4caf50", "border": "#388e3c"},    # Success green
                                "Test": {"background": "#ff7043", "border": "#e64a19"},         # Warm orange
                                "Technique": {"background": "#7986cb", "border": "#5c6bc0"},    # Soft indigo
                                "Package": {"background": "#81c784", "border": "#66bb6a"},      # Light green
                                "Function": {"background": "#ffb74d", "border": "#ffa726"},     # Amber
                                "Dataset": {"background": "#4dd0e1", "border": "#26c6da"},      # Cyan
                                "BestPractice": {"background": "#a1887f", "border": "#8d6e63"}, # Warm brown
                                "Pattern": {"background": "#ba68c8", "border": "#ab47bc"},      # Purple
                            }
                            
                            # Build node for vis-network format (overwrites if duplicate)
                            nodes_dict[entity_id] = {
                                "id": entity_id,
                                "label": props.get("name", entity_id),
                                "type": entity_type,
                                "group": entity_type,
                                "title": props.get("description", "")[:200] if props.get("description") else "",
                                "properties": props,
                                "color": type_colors.get(entity_type, {"background": "#757575", "border": "#616161"})
                            }
                        
                        elif op == "relate":
                            relation = entry.get("relation", {})
                            from_id = relation.get("from", "")
                            to_id = relation.get("to", "")
                            rel_type = relation.get("type", "related_to")
                            
                            edges_list.append({
                                "from": from_id,
                                "to": to_id,
                                "label": rel_type,
                                "arrows": "to",
                                "title": rel_type
                            })
                    except json.JSONDecodeError:
                        continue
            
            # Calculate connected nodes (for orphan stats)
            connected_ids = set()
            for e in edges_list:
                connected_ids.add(e["from"])
                connected_ids.add(e["to"])
            
            # Calculate orphans BEFORE applying limit
            total_nodes = len(nodes_dict)
            total_edges = len(edges_list)
            orphan_count = sum(1 for nid in nodes_dict if nid not in connected_ids)
            orphan_pct = round(100 * orphan_count / total_nodes, 2) if total_nodes > 0 else 0
            rel_ratio = round(total_edges / total_nodes, 2) if total_nodes > 0 else 0
            
            # ─── SMART NODE SELECTION ───────────────────────────────────────
            # Instead of taking first N nodes (which leaves many visually disconnected),
            # select nodes that are well-connected to each other.
            # Strategy: pick nodes with most connections, prioritizing mutual connections.
            
            # Count connections per node
            node_degree = {}
            for e in edges_list:
                node_degree[e["from"]] = node_degree.get(e["from"], 0) + 1
                node_degree[e["to"]] = node_degree.get(e["to"], 0) + 1
            
            # Sort nodes by degree (most connected first)
            sorted_node_ids = sorted(
                nodes_dict.keys(),
                key=lambda nid: node_degree.get(nid, 0),
                reverse=True
            )
            
            # Select top N nodes by connectivity
            selected_ids = set(sorted_node_ids[:limit])
            nodes = [nodes_dict[nid] for nid in sorted_node_ids[:limit]]
            node_ids = selected_ids
            
            # Filter edges: only include those between visible nodes, deduplicate
            seen_edges = set()
            edges = []
            for e in edges_list:
                if e["from"] in node_ids and e["to"] in node_ids:
                    edge_key = (e["from"], e["to"], e["label"])
                    if edge_key not in seen_edges:
                        seen_edges.add(edge_key)
                        edges.append(e)
            
            # Calculate VISUAL orphans (nodes without edges in the selected subset)
            visual_connected = set()
            for e in edges:
                visual_connected.add(e["from"])
                visual_connected.add(e["to"])
            visual_orphan_count = len(node_ids - visual_connected)
            visual_orphan_pct = round(100 * visual_orphan_count / len(nodes), 2) if nodes else 0
            
            # Build response based on format
            if output_format == "3d":
                # 3d-force-graph format
                response = {
                    "status": "ok",
                    "domain": domain,
                    "nodes": [{
                        "id": n["id"],
                        "name": n["label"],
                        "group": n["type"],
                        "val": 1,  # Node size
                        "desc": n.get("title", "")
                    } for n in nodes],
                    "links": [{
                        "source": e["from"],
                        "target": e["to"],
                        "type": e["label"]
                    } for e in edges],
                    "stats": {
                        "nodeCount": len(nodes),
                        "edgeCount": len(edges)
                    }
                }
            elif output_format == "raw":
                # Raw format (all properties)
                response = {
                    "status": "ok",
                    "domain": domain,
                    "nodes": nodes,
                    "edges": edges,
                    "stats": {
                        "nodeCount": len(nodes),
                        "edgeCount": len(edges)
                    }
                }
            else:
                # Default: vis-network format
                response = {
                    "status": "ok",
                    "domain": domain,
                    "nodes": nodes,
                    "edges": edges,
                    "stats": {
                        "nodeCount": len(nodes),
                        "edgeCount": len(edges),
                        "totalNodes": total_nodes,
                        "totalEdges": total_edges,
                        "orphanCount": orphan_count,
                        "orphanPct": orphan_pct,
                        "visualOrphanCount": visual_orphan_count,
                        "visualOrphanPct": visual_orphan_pct,
                        "relationsPerEntity": rel_ratio
                    }
                }
            
            self._send_json(response)
            
        except Exception as e:
            _log.error(f"Graph endpoint error: {e}")
            self._send_error_json(f"Error reading graph: {e}")

    def _handle_ontology_process_incremental(self, body: dict):
        """POST /api/ontology/process-incremental — Start incremental book processing.
        
        Non-blocking: starts processing in background thread and returns immediately.
        Client should poll /api/ontology/progress to track status.
        """
        if self.command != 'POST':
            self._send_error_json("POST required", 405)
            return
        
        if not body:
            self._send_error_json("Invalid JSON body")
            return
        
        file_path = body.get("file_path") or body.get("file")
        domain_id = body.get("domain_id") or body.get("domain", "econometria")
        batch_size = body.get("batch_size", 20)
        
        print(f"[ONTOLOGY] Processing: {file_path} -> {domain_id} (batch={batch_size})")
        
        if not file_path:
            self._send_error_json("Missing file_path")
            return
        
        if not os.path.isfile(file_path):
            self._send_error_json(f"File not found: {file_path}")
            return
        
        try:
            from ontology_manager import process_book_incremental, get_book_progress
            import threading
            
            # Check current progress first
            progress = get_book_progress(file_path, domain_id)
            print(f"[ONTOLOGY] Progress: {progress}")
            if progress.get("status") == "completed":
                self._send_json({
                    "status": "ok",
                    "message": "Book already fully processed",
                    "is_complete": True,
                    **progress
                })
                return
            
            # Get config manager
            config_mgr = _get_config_manager() if _CONFIG_MANAGER_AVAILABLE else None
            print(f"[ONTOLOGY] Config manager: {config_mgr is not None}")
            
            # Start processing in background thread (non-blocking)
            def run_processing():
                try:
                    result = process_book_incremental(
                        file_path=file_path,
                        domain_id=domain_id,
                        config_manager=config_mgr,
                        batch_size=batch_size
                    )
                    print(f"[ONTOLOGY] Background result: {result}")
                except Exception as e:
                    import traceback
                    print(f"[ONTOLOGY] Background error: {e}")
                    traceback.print_exc()
            
            thread = threading.Thread(target=run_processing, daemon=True)
            thread.start()
            
            # Return immediately — client will poll for progress
            self._send_json({
                **progress,  # Include current progress first
                "status": "processing",  # Override status
                "message": "Processing started in background",
                "file": file_path,
                "domain": domain_id
            })
            
        except ImportError as e:
            print(f"[ONTOLOGY] ImportError: {e}")
            self._send_error_json(f"Module not available: {e}")
        except Exception as e:
            import traceback
            print(f"[ONTOLOGY] Exception: {e}")
            traceback.print_exc()
            self._send_error_json(f"Processing error: {e}")

    def _handle_ontology_reset_progress(self, body: dict):
        """POST /api/ontology/reset-progress — Reset checkpoint for a book."""
        if self.command != 'POST':
            self._send_error_json("POST required", 405)
            return
        
        if not body:
            self._send_error_json("Invalid JSON body")
            return
        
        file_path = body.get("file_path") or body.get("file")
        domain_id = body.get("domain_id") or body.get("domain", "econometria")
        
        if not file_path:
            self._send_error_json("Missing file_path")
            return
        
        try:
            from ontology_manager import reset_book_progress
            
            success = reset_book_progress(file_path, domain_id)
            
            self._send_json({
                "status": "ok" if success else "error",
                "message": "Progress reset" if success else "Could not reset progress",
                "file": file_path,
                "domain": domain_id
            })
        except ImportError:
            self._send_error_json("ontology_manager not available")
        except Exception as e:
            self._send_error_json(f"Reset error: {e}")

    def _handle_ontology_delete_book(self, body: dict):
        """POST /api/ontology/delete-book — Delete all entities from a book."""
        if self.command != 'POST':
            self._send_error_json("POST required", 405)
            return
        
        if not body:
            self._send_error_json("Invalid JSON body")
            return
        
        book_name = body.get("book_name") or body.get("book")
        domain_id = body.get("domain_id") or body.get("domain")
        
        if not book_name:
            self._send_error_json("Missing book_name")
            return
        
        if not domain_id:
            self._send_error_json("Missing domain_id")
            return
        
        try:
            from ontology_manager import delete_book_entities
            
            result = delete_book_entities(domain_id, book_name)
            self._send_json(result)
            
        except ImportError:
            self._send_error_json("ontology_manager not available")
        except Exception as e:
            self._send_error_json(f"Delete error: {e}")

    def _handle_ayuda_funciones(self):
        """GET /api/ayuda/funciones — Diccionario dinámico de funciones NevenX.
        
        Lee todos los archivos JSON de C:\\NEVEN\\functions\\ y filtra solo
        aquellas funciones que tienen 'function_name_xll' (usables desde Excel).
        
        Retorna estructura organizada por familia (categoría) con toda la
        información necesaria para el Diccionario de Funciones del TaskPane.
        """
        functions_dir = r"C:\NEVEN\functions"
        result = {
            "status": "ok",
            "familias": {},   # { "RG": { label, funciones: [...] } }
            "total": 0
        }
        
        # Mapeo de family → label (fallback si no está en el JSON)
        family_labels = {
            "RG": "Regresión",
            "AD": "Análisis de Datos", 
            "GR": "Gráficos",
            "ML": "Machine Learning",
            "DS": "Data Science",
            "ST": "Series de Tiempo",
            "TM": "Text Mining",
            "UC": "Casos de Uso"
        }
        
        # Cargar mapeo de aliases (function_name_xll -> [aliases])
        aliases_map = {}
        aliases_file = os.path.join(functions_dir, "aliases.json")
        if os.path.isfile(aliases_file):
            try:
                with open(aliases_file, 'r', encoding='utf-8') as f:
                    aliases_data = json.load(f)
                    aliases_map = aliases_data.get('function_to_aliases', {})
            except Exception as e:
                _log.warning(f"Error cargando aliases.json: {e}")
        
        try:
            if not os.path.isdir(functions_dir):
                self._send_json(result)
                return
            
            for filename in os.listdir(functions_dir):
                if not filename.endswith('.json') or filename == 'aliases.json':
                    continue
                
                filepath = os.path.join(functions_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        sidecar = json.load(f)
                    
                    # Solo funciones con function_name_xll (usables en Excel)
                    xll_name = sidecar.get('function_name_xll')
                    if not xll_name:
                        continue
                    
                    family = sidecar.get('family', 'UC')
                    family_label = sidecar.get('family_label', family_labels.get(family, family))
                    
                    # Crear familia si no existe
                    if family not in result['familias']:
                        result['familias'][family] = {
                            "label": family_label,
                            "funciones": []
                        }
                    
                    # Extraer información relevante para el diccionario
                    func_info = {
                        "id": sidecar.get('id', filename.replace('.json', '')),
                        "name": sidecar.get('name', xll_name),
                        "description": sidecar.get('description', ''),
                        "function_name_xll": xll_name,
                        "languages": sidecar.get('languages', []),
                        "wikipedia_url": sidecar.get('wikipedia_url'),
                        "nevenx_positions": sidecar.get('nevenx_positions', {}),
                        "tipo_outputs": sidecar.get('tipo_outputs', []),
                        "variable_roles": sidecar.get('variable_roles', {}),
                        "aliases": aliases_map.get(xll_name, [])
                    }
                    
                    result['familias'][family]['funciones'].append(func_info)
                    result['total'] += 1
                    
                except Exception as e:
                    # Log error pero continuar con otros archivos
                    _log.warning(f"Error leyendo {filename}: {e}")
                    continue
            
            # Ordenar funciones dentro de cada familia por nombre
            for fam in result['familias'].values():
                fam['funciones'].sort(key=lambda x: x['name'])
            
            self._send_json(result)
            
        except Exception as e:
            self._send_error_json(f"Error cargando funciones: {e}", 500)

    # ══════════════════════════════════════════════════════════════════════════
    # RAG Engine handlers — Ontology-Guided Retrieval Augmented Generation
    # ══════════════════════════════════════════════════════════════════════════

    def _handle_rag_documents(self):
        """GET /api/rag/documents — List all indexed documents."""
        if not _RAG_AVAILABLE:
            self._send_error_json("RAG Engine no disponible", 503)
            return
        
        try:
            engine = _rag_engine_seguro()
            docs = engine.list_documents()
            self._send_json({
                "status": "ok",
                "documents": docs,
                "count": len(docs)
            })
        except Exception as e:
            self._send_error_json(f"RAG documents error: {e}")

    def _handle_rag_stats(self):
        """GET /api/rag/stats — Get RAG engine statistics."""
        if not _RAG_AVAILABLE:
            self._send_error_json("RAG Engine no disponible", 503)
            return
        
        try:
            engine = _rag_engine_seguro()
            stats = engine.get_stats()
            self._send_json({
                "status": "ok",
                "stats": stats
            })
        except Exception as e:
            self._send_error_json(f"RAG stats error: {e}")

    def _handle_rag_graph(self):
        """GET /api/rag/graph — Inspect ontology graph relationships.
        
        Query params:
            entity_id: ID de entidad para ver sus relaciones (opcional)
            depth: Profundidad de traversal (default 1, max 3)
            limit: Máximo de relaciones a retornar (default 50)
        
        Sin entity_id retorna estadísticas generales del grafo.
        Con entity_id retorna relaciones entrantes y salientes.
        """
        if not _RAG_AVAILABLE:
            self._send_error_json("RAG Engine no disponible", 503)
            return
        
        try:
            from urllib.parse import parse_qs, urlparse
            parsed = urlparse(self.path)
            params = parse_qs(parsed.query)
            
            engine = _rag_engine_seguro()
            
            entity_id = params.get('entity_id', [None])[0]
            depth = min(int(params.get('depth', [1])[0]), 3)  # Max depth 3
            limit = min(int(params.get('limit', [50])[0]), 200)  # Max 200
            
            if not hasattr(engine, 'ontology_graph') or not engine.ontology_graph:
                self._send_json({
                    "status": "ok",
                    "message": "Grafo no cargado",
                    "stats": {"nodes": 0, "edges": 0}
                })
                return
            
            if entity_id:
                # Buscar relaciones de una entidad específica
                if entity_id not in engine.ontology_graph:
                    self._send_error_json(f"Entidad '{entity_id}' no encontrada en el grafo", 404)
                    return
                
                # Obtener entidades relacionadas usando el método existente
                related = engine.get_related_entities(entity_id, max_depth=depth)
                
                # Formatear relaciones salientes
                outgoing = []
                if entity_id in engine.ontology_graph:
                    for rel_type, targets in engine.ontology_graph[entity_id].items():
                        if not rel_type.startswith('inv_'):  # Solo relaciones directas
                            for target in targets[:limit]:
                                outgoing.append({
                                    "type": rel_type,
                                    "target": target
                                })
                
                # Formatear relaciones entrantes (inversas)
                incoming = []
                if entity_id in engine.ontology_graph:
                    for rel_type, sources in engine.ontology_graph[entity_id].items():
                        if rel_type.startswith('inv_'):  # Solo inversas
                            for source in sources[:limit]:
                                incoming.append({
                                    "type": rel_type[4:],  # Quitar 'inv_'
                                    "source": source
                                })
                
                # Buscar metadatos de la entidad
                entity_meta = None
                for ent in engine.ontology_entities:
                    if ent.get('id') == entity_id:
                        entity_meta = {
                            "id": ent.get('id'),
                            "name": ent.get('name'),
                            "type": ent.get('type'),
                            "domain": ent.get('domain'),
                            "keywords": ent.get('keywords', [])[:10]
                        }
                        break
                
                self._send_json({
                    "status": "ok",
                    "entity_id": entity_id,
                    "entity": entity_meta,
                    "outgoing": outgoing[:limit],
                    "incoming": incoming[:limit],
                    "related_entities": related[:limit],
                    "counts": {
                        "outgoing": len(outgoing),
                        "incoming": len(incoming),
                        "related": len(related)
                    }
                })
            else:
                # Estadísticas generales del grafo
                total_nodes = len(engine.ontology_graph)
                total_relations = len(engine.ontology_relations) if hasattr(engine, 'ontology_relations') else 0
                
                # Contar tipos de relaciones
                relation_types = {}
                if hasattr(engine, 'ontology_relations'):
                    for rel in engine.ontology_relations:
                        rt = rel.get('type', 'unknown')
                        relation_types[rt] = relation_types.get(rt, 0) + 1
                
                # Top entidades por conectividad
                connectivity = []
                for node_id, edges in engine.ontology_graph.items():
                    edge_count = sum(len(targets) for targets in edges.values())
                    connectivity.append((node_id, edge_count))
                connectivity.sort(key=lambda x: -x[1])
                top_connected = [{"id": n, "connections": c} for n, c in connectivity[:20]]
                
                self._send_json({
                    "status": "ok",
                    "stats": {
                        "total_nodes": total_nodes,
                        "total_relations": total_relations,
                        "relation_types": relation_types,
                        "top_connected": top_connected
                    }
                })
        except Exception as e:
            self._send_error_json(f"RAG graph error: {e}")

    def _handle_rag_browse(self):
        """GET /api/rag/browse — Open native file dialog and return selected path."""
        try:
            import subprocess
            import sys
            
            # Script inline que abre el diálogo de archivos
            # Debe ejecutarse como proceso separado porque tkinter necesita el hilo principal
            script = '''
import tkinter as tk
from tkinter import filedialog
import json

root = tk.Tk()
root.withdraw()
root.attributes('-topmost', True)
root.focus_force()

filetypes = [
    ("Todos los soportados", "*.pdf *.docx *.pptx *.xlsx *.xls *.epub *.html *.htm *.csv *.json *.xml *.txt *.md"),
    ("PDF", "*.pdf"),
    ("Word", "*.docx"),
    ("PowerPoint", "*.pptx"),
    ("Excel", "*.xlsx *.xls"),
    ("EPUB", "*.epub"),
    ("HTML", "*.html *.htm"),
    ("Texto", "*.txt *.md *.csv *.json *.xml"),
    ("Todos", "*.*")
]

file_path = filedialog.askopenfilename(
    title="Seleccionar documento para indexar",
    filetypes=filetypes
)

root.destroy()

import os
if file_path:
    print(json.dumps({"status": "ok", "path": file_path, "filename": os.path.basename(file_path)}))
else:
    print(json.dumps({"status": "cancelled", "path": "", "filename": ""}))
'''
            
            # Ejecutar como proceso separado
            result = subprocess.run(
                [sys.executable, '-c', script],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0 and result.stdout.strip():
                import json
                data = json.loads(result.stdout.strip())
                self._send_json(data)
            else:
                error_msg = result.stderr.strip() if result.stderr else "Diálogo cancelado o error"
                self._send_json({
                    "status": "cancelled",
                    "path": "",
                    "filename": "",
                    "error": error_msg
                })
                
        except subprocess.TimeoutExpired:
            self._send_error_json("Tiempo agotado esperando selección de archivo")
        except Exception as e:
            self._send_error_json(f"Error al abrir diálogo: {e}")

    def _handle_ontology_process_book(self, body: dict):
        """POST /api/ontology/process-book — Process a document and extract knowledge to ontology."""
        file_path   = body.get("file_path", "").strip()
        domain_id   = body.get("domain_id", "").strip()
        max_pages   = body.get("max_pages")   # None = all pages
        chunk_size  = int(body.get("chunk_size", 4000))

        if not file_path:
            self._send_error_json("Missing 'file_path'", 400)
            return
        if not domain_id:
            self._send_error_json("Missing 'domain_id'", 400)
            return
        if not os.path.isfile(file_path):
            self._send_error_json(f"File not found: {file_path}", 404)
            return

        try:
            from ontology_manager import process_book
            config_mgr = _get_config_manager()

            result = process_book(
                file_path=file_path,
                domain_id=domain_id,
                config_manager=config_mgr,
                max_pages=int(max_pages) if max_pages else None,
                chunk_size=chunk_size
            )
            self._send_json(result)
        except Exception as e:
            _log.error(f"[Ontology] Error processing book: {e}", exc_info=True)
            self._send_error_json(f"Error processing book: {e}")

    def _handle_rag_upload(self, body: dict):
        """POST /api/rag/upload — Upload and index a document file."""
        if not _RAG_AVAILABLE:
            self._send_error_json("RAG Engine no disponible", 503)
            return
        
        file_path = body.get("file_path")
        domain = body.get("domain", "general")
        metadata = body.get("metadata", {})
        
        if not file_path:
            self._send_error_json("Missing 'file_path'", 400)
            return
        
        if not os.path.isfile(file_path):
            self._send_error_json(f"File not found: {file_path}", 404)
            return
        
        try:
            engine = _rag_engine_seguro()
            doc_id = engine.add_document(file_path, domain=domain, metadata=metadata)
            self._send_json({
                "status": "ok",
                "doc_id": doc_id,
                "message": f"Document indexed successfully"
            })
        except Exception as e:
            self._send_error_json(f"RAG upload error: {e}")

    def _handle_rag_upload_text(self, body: dict):
        """POST /api/rag/upload-text — Upload and index text directly."""
        if not _RAG_AVAILABLE:
            self._send_error_json("RAG Engine no disponible", 503)
            return
        
        text = body.get("text")
        doc_name = body.get("name", "untitled")
        domain = body.get("domain", "general")
        metadata = body.get("metadata", {})
        
        if not text:
            self._send_error_json("Missing 'text'", 400)
            return
        
        try:
            engine = _rag_engine_seguro()
            doc_id = engine.add_text(text, doc_name, domain=domain, metadata=metadata)
            self._send_json({
                "status": "ok",
                "doc_id": doc_id,
                "message": f"Text indexed successfully"
            })
        except Exception as e:
            self._send_error_json(f"RAG upload text error: {e}")

    def _handle_rag_query(self, body: dict):
        """POST /api/rag/query — Query the RAG index."""
        if not _RAG_AVAILABLE:
            self._send_error_json("RAG Engine no disponible", 503)
            return
        
        question = body.get("question") or body.get("query")
        domain = body.get("domain")
        top_k = int(body.get("top_k", 5))
        min_score = float(body.get("min_score", 0.0))  # 0 = sin filtro
        use_ontology = body.get("use_ontology", True)
        
        if not question:
            self._send_error_json("Missing 'question' or 'query'", 400)
            return
        
        try:
            engine = _rag_engine_seguro()
            
            # DEBUG: Log estado del engine a stderr
            sys.stderr.write(f"[RAG-DEBUG] Engine entidades: {len(engine.ontology_entities)}\n")
            sys.stderr.flush()
            
            if use_ontology:
                result = engine.query_with_ontology(question, top_k=top_k)
                # DEBUG: Log resultado
                sys.stderr.write(f"[RAG-DEBUG] Query '{question}' -> {len(result.get('matched_entities', []))} matched\n")
                sys.stderr.flush()
            else:
                results = engine.query(question, domain=domain, top_k=top_k)
                result = {
                    "question": question,
                    "detected_domains": [],
                    "ontology_guided": False,
                    "results": results
                }
            
            # Filtrar por score mínimo si se especificó
            if min_score > 0 and result.get("results"):
                filtered = [r for r in result["results"] if r.get("score", 0) >= min_score]
                result["results"] = filtered
                result["filtered_by_score"] = min_score
            
            self._send_json({
                "status": "ok",
                **result
            })
        except Exception as e:
            self._send_error_json(f"RAG query error: {e}")

    def _handle_rag_delete(self, body: dict):
        """POST /api/rag/delete — Delete a document from the index."""
        if not _RAG_AVAILABLE:
            self._send_error_json("RAG Engine no disponible", 503)
            return
        
        doc_id = body.get("doc_id")
        
        if not doc_id:
            self._send_error_json("Missing 'doc_id'", 400)
            return
        
        try:
            engine = _rag_engine_seguro()
            success = engine.delete_document(doc_id)
            if success:
                self._send_json({
                    "status": "ok",
                    "message": f"Document {doc_id} deleted"
                })
            else:
                self._send_error_json(f"Failed to delete document {doc_id}")
        except Exception as e:
            self._send_error_json(f"RAG delete error: {e}")

    def _handle_analyze(self, body):
        """Analyze the loaded dataset."""
        try:
            result = execute_analyze()
            self._send_json(result)
        except Exception as e:
            self._send_error_json(f"Analysis error: {e}")

    def _handle_groupby(self, body):
        """Execute GROUP BY."""
        group_col = body.get("group_column", "")
        value_col = body.get("value_column", "")
        metric = body.get("metric", "COUNT")
        if not group_col or not value_col:
            self._send_error_json("Missing 'group_column' or 'value_column'")
            return
        try:
            result = execute_groupby(group_col, value_col, metric)
            self._send_json(result)
        except Exception as e:
            self._send_error_json(str(e))

    def _handle_query(self, body):
        """Execute SQL query."""
        sql = body.get("sql", "").strip()
        page = int(body.get("page", 1))
        page_size = int(body.get("page_size", 100))
        if not sql:
            self._send_error_json("Missing 'sql' field")
            return
        try:
            result, error = execute_query(sql, page, page_size)
            if error:
                status = 408 if "timeout" in error.lower() else 400
                self._send_error_json(error, status)
            else:
                self._send_json(result)
        except ValueError as e:
            self._send_error_json(str(e), 400)
        except Exception as e:
            self._send_error_json(f"Query error: {e}")

    # -- Visor de graficos (D11): lectura de bridge/visor; POST /api/visor/quitar borra una clave ----
    def _visor_clave(self, query):
        """Devuelve la clave validada del query string o None (ya respondio el error)."""
        clave = (parse_qs(query or '').get('clave') or [''])[0]
        if not clave:
            self._send_error_json("Falta el parametro 'clave'", 400)
            return None
        if not _VISOR_CLAVE_RE.match(clave) or '..' in clave:
            self._send_error_json("Clave invalida", 400)
            return None
        return clave

    def _visor_path_in(self, base, nombre):
        """Ruta de `nombre` dentro de `base` o None si se saldria del directorio."""
        full = os.path.realpath(os.path.join(base, nombre))
        root = os.path.realpath(base)
        try:
            if os.path.commonpath([root, full]) != root:
                return None
        except ValueError:
            return None
        return full

    def _handle_visor_list(self):
        vdir = _visor_dir()
        items = []
        if os.path.isdir(vdir):
            for name in sorted(os.listdir(vdir)):
                if not name.endswith('.json'):
                    continue
                try:
                    with open(os.path.join(vdir, name), 'r', encoding='utf-8') as f:
                        env = json.load(f)
                    meta = {k: v for k, v in env.items() if k != 'valor'}
                    meta['bytes'] = len(env.get('valor') or '')
                    if not isinstance(meta.get('clave'), str):
                        raise ValueError("sin clave")
                    items.append(meta)
                except (OSError, ValueError, AttributeError) as exc:
                    _log.warning(f"Visor: se omite {name}: {exc}")
        items.sort(key=lambda m: str(m.get('actualizado', '')), reverse=True)
        self._send_json({"status": "ok", "items": items})

    def _handle_visor_get(self, query):
        clave = self._visor_clave(query)
        if clave is None:
            return
        full = self._visor_path_in(_visor_dir(), clave + '.json')
        if full is None:
            self._send_error_json("Clave invalida", 400)
            return
        if not os.path.isfile(full):
            self._send_error_json("No existe esa clave", 404)
            return
        try:
            with open(full, 'r', encoding='utf-8') as f:
                env = json.load(f)
        except (OSError, ValueError) as exc:
            _log.warning(f"Visor: JSON corrupto en {clave}: {exc}")
            self._send_error_json("El archivo del grafico esta corrupto", 500)
            return
        self._send_json({"status": "ok", "data": env})

    def _handle_visor_file(self, query):
        clave = self._visor_clave(query)
        if clave is None:
            return
        files_dir = os.path.join(_visor_dir(), 'files')
        for ext, ctype in _VISOR_FILE_TYPES.items():
            full = self._visor_path_in(files_dir, clave + ext)
            if full is not None and os.path.isfile(full):
                with open(full, 'rb') as f:
                    content = f.read()
                self.send_response(200)
                self._add_cors_headers()
                self.send_header('Content-Type', ctype)
                self.send_header('Content-Length', str(len(content)))
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.end_headers()
                self.wfile.write(content)
                return
        self._send_error_json("No existe archivo asociado a esa clave", 404)

    def _handle_visor_quitar(self, body):
        """POST /api/visor/quitar {"clave": "..."}: borra <clave>.json y su archivo auxiliar en files/."""
        clave = body.get('clave') if isinstance(body, dict) else None
        if not isinstance(clave, str) or not clave:
            self._send_error_json("Falta 'clave'", 400)
            return
        if not _VISOR_CLAVE_RE.match(clave) or '..' in clave:
            self._send_error_json("Clave invalida", 400)
            return
        vdir = _visor_dir()
        full = self._visor_path_in(vdir, clave + '.json')
        if full is None:
            self._send_error_json("Clave invalida", 400)
            return
        if not os.path.isfile(full):
            self._send_error_json("No existe esa clave", 404)
            return
        targets = [full]
        files_dir = os.path.join(vdir, 'files')
        for ext in _VISOR_FILE_TYPES:
            aux = self._visor_path_in(files_dir, clave + ext)
            if aux is not None and os.path.isfile(aux):
                targets.append(aux)
        try:
            for t in reversed(targets):
                os.remove(t)
        except OSError as exc:
            _log.warning(f"Visor: no se pudo quitar {clave}: {exc}")
            self._send_error_json("No se pudo borrar el archivo del grafico", 500)
            return
        self._send_json({"status": "ok"})

    def _handle_bridge_push(self, body):
        """Excel pushes data to bridge buffer (Excel → TaskPane) via file."""
        key = body.get("key", "default")
        columns = body.get("columns", [])
        rows = body.get("rows", [])
        if not _clave_bridge_valida(key):
            self._send_json({"status": "error", "code": "clave_invalida",
                             "message": "Clave de bridge invalida."}, 400)
            return
        if not columns:
            self._send_error_json("Missing 'columns'")
            return
        static_dir = _config.get("staticDir", "C:\\NEVEN\\taskpane").rstrip('/\\')
        bridge_dir = os.path.join(os.path.dirname(static_dir), "bridge")
        os.makedirs(bridge_dir, exist_ok=True)
        filepath = os.path.join(bridge_dir, f"{key}.json")
        if not _ruta_dentro_de(bridge_dir, filepath):
            self._send_json({"status": "error", "code": "clave_invalida",
                             "message": "Clave de bridge invalida."}, 400)
            return
        data = {"columns": columns, "rows": rows, "timestamp": time.time(), "source": "excel"}
        _json_atomico(filepath, data)
        self._send_json({"status": "ok", "key": key, "rows_pushed": len(rows)})

    def _handle_bridge_write(self, body):
        """TaskPane writes data to bridge buffer (TaskPane → Excel) via file."""
        key = body.get("key", "result")
        data = body.get("data")
        if not _clave_bridge_valida(key):
            self._send_json({"status": "error", "code": "clave_invalida",
                             "message": "Clave de bridge invalida."}, 400)
            return
        if data is None:
            self._send_error_json("Missing 'data'")
            return
        static_dir = _config.get("staticDir", "C:\\NEVEN\\taskpane").rstrip('/\\')
        bridge_dir = os.path.join(os.path.dirname(static_dir), "bridge")
        os.makedirs(bridge_dir, exist_ok=True)
        filepath = os.path.join(bridge_dir, f"{key}.json")
        if not _ruta_dentro_de(bridge_dir, filepath):
            self._send_json({"status": "error", "code": "clave_invalida",
                             "message": "Clave de bridge invalida."}, 400)
            return
        payload = {"data": data, "timestamp": time.time(), "source": "taskpane"}
        _json_atomico(filepath, payload)
        self._send_json({"status": "ok", "key": key})

    # ── Script endpoint placeholders ─────────────────────────────────────────
    # Full implementations are added in tasks 6.2, 7.1, 7.2, and 7.3.

    def _handle_script(self, lang: str, body: dict):
        """Serializa la conversacion con el motor *lang*: una pipe no admite dos a la vez."""
        timeout_ms = body.get("timeout_ms") if isinstance(body, dict) else None
        with _tomar([f"engine:{lang}"], _espera_motor(timeout_ms)):
            self._handle_script_impl(lang, body)

    def _handle_script_impl(self, lang: str, body: dict):
        """POST /api/{r,python,julia} — execute code via PipeClient.

        Validates the request body, retrieves the PipeClient for *lang*,
        sends the code, converts the Variable result, and returns the
        appropriate JSON response.

        Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10,
                      3.11, 3.12, 8.4
        """
        # Req 3.2, 3.3 — validate 'code' field
        code = body.get("code", "")
        if not isinstance(code, str) or not code.strip():
            self._send_json(
                {"status": "error", "message": "Missing 'code' field"},
                400,
            )
            return

        # A-10: misma verificacion de sandbox que el XLL (lista de bloqueo por lenguaje).
        if _sandbox_guard is None:
            self._send_json({"status": "error", "code": "sandbox_no_disponible",
                             "message": "La verificacion de seguridad no esta disponible."}, 503)
            return
        _ok, _why = _sandbox_guard.check_code(code, lang)
        if not _ok:
            _log.warning("[Sandbox] /api/%s bloqueado: %s", lang, _why)
            self._send_json({"status": "error", "code": "sandbox_bloqueado", "message": _why}, 403)
            return
        # Req 3.2 — optional timeout_ms
        timeout_ms = body.get("timeout_ms", 60_000)

        # Req 3.10 — engine not running → 503
        try:
            client = self._get_pipe_client(lang)
        except KeyError as exc:
            msg503 = (f"{lang} engine restarting"
                      if getattr(exc, "engine_starting", False)
                      else f"{lang} engine not available")
            self._send_json({"status": "error", "message": msg503}, 503)
            return

        # Req 3.4 — send code to PipeClient; Req 8.4 — one reconnect on broken pipe
        lines = code.splitlines()
        try:
            try:
                var = client.send_code(lines, wait=True)
            except Exception as exc:
                # Req 8.4: detect broken pipe — attempt one reconnect
                msg = str(exc)
                if _is_broken_pipe(exc, msg):
                    try:
                        try:
                            # B-08: rediscover the pipe; the cached one may belong to a dead engine
                            client = self._get_pipe_client(lang, reconnect=True)
                        except EngineStartingError:
                            self._send_json(
                                {"status": "error", "message": f"{lang} engine restarting"},
                                503,
                            )
                            return
                        except KeyError:
                            client.close()
                            client.connect()
                        var = client.send_code(lines, wait=True)
                    except Exception:
                        self._send_json(
                            {"status": "error", "message": f"{lang} engine not available"},
                            503,
                        )
                        return
                else:
                    raise
        except _PipeTimeoutError:
            # Req 3.9 — timeout → 408
            self._send_json(
                {"status": "error", "message": "Script execution timed out"},
                408,
            )
            return
        except _PipeClientError as exc:
            # Req 3.8 — PipeClientError → 200 with status: error
            self._send_json(
                {"status": "error", "message": str(exc)},
                200,
            )
            return

        # Convert Variable → JSON response (via variable_to_python)
        self._send_script_result(_variable_to_python(var))

    def _send_script_result(self, result):
        """Dispatch a variable_to_python result to the appropriate JSON response shape.

        Req 3.5 — scalar: {status, type, result, console}
        Req 3.6 — html:   {status, type, html, title, console}
        Req 3.7 — array:  {status, type, columns, rows, console}
        """
        console = ""  # Variable doesn't carry console separately (task spec note)

        if result is None:
            self._send_json({
                "status": "ok",
                "type": "nil",
                "result": None,
                "console": console,
            })
        elif isinstance(result, bool):
            self._send_json({
                "status": "ok",
                "type": "boolean",
                "result": result,
                "console": console,
            })
        elif isinstance(result, int):
            self._send_json({
                "status": "ok",
                "type": "integer",
                "result": result,
                "console": console,
            })
        elif isinstance(result, float):
            self._send_json({
                "status": "ok",
                "type": "real",
                "result": result,
                "console": console,
            })
        elif isinstance(result, str):
            self._send_json({
                "status": "ok",
                "type": "string",
                "result": result,
                "console": console,
            })
        elif isinstance(result, dict) and "html" in result:
            # Req 3.6 — html_content Variable
            self._send_json({
                "status": "ok",
                "type": "html",
                "html": result.get("html", ""),
                "title": result.get("title", ""),
                "console": console,
            })
        elif isinstance(result, dict) and "columns" in result:
            # Req 3.7 — arr Variable
            self._send_json({
                "status": "ok",
                "type": "array",
                "columns": result.get("columns", []),
                "rows": result.get("rows", []),
                "console": console,
            })
        else:
            # Fallback: treat as string
            self._send_json({
                "status": "ok",
                "type": "string",
                "result": str(result),
                "console": console,
            })

    def _handle_rpivot(self, body: dict):
        with _tomar(["engine:r"], _espera_motor(None)):
            self._handle_rpivot_impl(body)

    def _handle_rpivot_impl(self, body: dict):
        """POST /api/rpivot — generate RPivot HTML via R.

        1. Parse optional ``max_rows`` (default 10,000).
        2. Probe R engine via ``_probe_pipe``; return 503 if unavailable.
        3. ``SELECT * FROM dataset LIMIT <max_rows>`` via DuckDB; return 400
           if the ``dataset`` table is missing.
        4. Convert rows to a JSON string; build the R code that loads the
           data, creates an rpivotTable widget, saves it as self-contained
           HTML, and returns the HTML string.
        5. Send via ``PipeClient("neven_r").send_code(lines)``; extract the
           HTML from the returned ``Variable`` via ``variable_to_python``.
        6. Return ``{"status": "ok", "type": "html", "html": "..."}``.

        Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7
        """
        # ── 1. Parse max_rows ────────────────────────────────────────────────
        max_rows = int(body.get("max_rows", 10_000))

        # ── 2. Probe R engine ────────────────────────────────────────────────
        r_pipe = r"\\.\pipe\neven_r"
        if not _probe_pipe(r_pipe):
            self._send_json(
                {"status": "error", "message": "R engine not available for RPivot"},
                503,
            )
            return

        # ── 3. Query DuckDB ──────────────────────────────────────────────────
        try:
            db = _get_db()
            with _db_lock:
                # Verify the table exists first (raises if missing)
                db.execute("SELECT COUNT(*) FROM dataset")
                result = db.execute(
                    f"SELECT * FROM dataset LIMIT {max_rows}"
                )
                col_names = [desc[0] for desc in result.description]
                raw_rows = result.fetchall()
        except Exception as exc:
            err_msg = str(exc)
            # DuckDB raises an error whose message mentions "dataset" when
            # the table is absent.
            if "dataset" in err_msg.lower() or "table" in err_msg.lower():
                self._send_json(
                    {"status": "error", "message": "No dataset loaded — load data first"},
                    400,
                )
                return
            self._send_json({"status": "error", "message": f"DuckDB error: {err_msg}"})
            return

        # ── 4. Build R code ──────────────────────────────────────────────────
        # Convert rows to a list-of-dicts and serialise as JSON.
        rows_as_dicts = [
            {col: (row[i] if row[i] is not None else None)
             for i, col in enumerate(col_names)}
            for row in raw_rows
        ]
        json_str = json.dumps(rows_as_dicts, default=str)
        # Escape single backslashes and single quotes for embedding in R code.
        json_escaped = json_str.replace("\\", "\\\\").replace("'", "\\'")

        r_lines = [
            "if (!requireNamespace('rpivotTable', quietly=TRUE)) stop('rpivotTable required')",
            "if (!requireNamespace('htmlwidgets', quietly=TRUE)) stop('htmlwidgets required')",
            "library(rpivotTable); library(htmlwidgets)",
            f"data <- jsonlite::fromJSON('{json_escaped}')",
            "widget <- rpivotTable(data)",
            "tmp <- tempfile(fileext='.html')",
            "htmlwidgets::saveWidget(widget, tmp, selfcontained=TRUE)",
            "readLines(tmp) |> paste(collapse='\\n')",
        ]

        # ── 5. Send to R engine ──────────────────────────────────────────────
        try:
            client = self._get_pipe_client("r")
        except KeyError:
            self._send_json(
                {"status": "error", "message": "R engine not available for RPivot"},
                503,
            )
            return

        try:
            # Lazily connect if the client supports it
            if hasattr(client, "connect") and getattr(client, "_handle", None) is None:
                client.connect()
            var = client.send_code(r_lines)
        except Exception as exc:
            from pipe_client import PipeClientError, PipeTimeoutError  # noqa: PLC0415
            if isinstance(exc, PipeTimeoutError):
                self._send_json(
                    {"status": "error", "message": "Script execution timed out"},
                    408,
                )
                return
            if isinstance(exc, PipeClientError):
                err_text = str(exc)
                if "rpivotTable required" in err_text or "htmlwidgets required" in err_text:
                    self._send_json(
                        {"status": "error",
                         "message": "R packages rpivotTable and htmlwidgets are required"},
                    )
                    return
                self._send_json({"status": "error", "message": err_text})
                return
            self._send_json({"status": "error", "message": str(exc)})
            return

        # ── 6. Extract HTML and return ───────────────────────────────────────
        try:
            # Import here to avoid circular issues at module load time.
            from pipe_client import variable_to_python, PipeClientError  # noqa: PLC0415
            result_val = variable_to_python(var)
        except Exception as exc:
            self._send_json({"status": "error", "message": str(exc)})
            return

        # variable_to_python returns dict(html=..., title=...) for html_content
        # and a plain str when R returns a character string directly.
        if isinstance(result_val, dict) and "html" in result_val:
            html_content = result_val["html"]
        elif isinstance(result_val, str):
            html_content = result_val
        else:
            self._send_json(
                {"status": "error", "message": "Unexpected result type from R engine"}
            )
            return

        self._send_json({"status": "ok", "type": "html", "html": html_content})

    def _handle_engines(self):
        """GET /api/engines — pipe-probe each language engine.

        Probes each language's Named Pipe using dynamic discovery and returns
        a JSON object reflecting real-time availability.

        The discovery logic searches for pipes matching the pattern
        ``RJ2XCL2-PIPE-{LANG}-{PID}`` created by the XLL, falling back to
        the legacy fixed names ``neven_{lang}`` for compatibility.

        Returns:
            JSON ``{"r": bool, "python": bool, "julia": bool}`` where each value
            is ``True`` iff a matching pipe was found and is accessible.
        """
        self._send_json(_get_engine_status())

    def _handle_engines_config_get(self):
        """GET /api/engines/config — report every engine without installing anything.

        Returns:
            JSON keyed by ``"r"``, ``"julia"`` and ``"python"`` with
            ``{enabled, installed, home, running, url}`` per engine, as built
            by :func:`_detect_engine_installations`.  ``GET /api/engines`` keeps
            its boolean shape for the TaskPane dots and the Ribbon ping.
        """
        self._send_json(_detect_engine_installations())

    def _handle_engines_config(self, body: dict):
        """POST /api/engines/config — save engine startup configuration.

        Updates which engines should auto-start when NEVEN launches.
        The changes are written to neven-config.json and take effect
        on the next restart.

        Body:
            {
                "r": bool,       # Enable/disable R engine
                "julia": bool,   # Enable/disable Julia engine
                "python": bool   # Enable/disable Python engine
            }

        Returns:
            JSON {"status": "ok"} on success
            JSON {"status": "error", "error": "..."} on failure
        """
        try:
            # Load current config. utf-8-sig, el mismo lector que
            # _detect_engine_installations: un config con BOM escrito por
            # cualquier editor no puede dejar el estado visible y el guardado
            # fallando con 500.
            config_path = _CONFIG_JSON_PATH
            with open(config_path, 'r', encoding='utf-8-sig') as f:
                config = json.load(f)
            
            # Update NEVEN.R/Julia/Python.enabled
            if 'NEVEN' not in config:
                config['NEVEN'] = {}
            
            if 'r' in body:
                if 'R' not in config['NEVEN']:
                    config['NEVEN']['R'] = {}
                config['NEVEN']['R']['enabled'] = bool(body['r'])
            
            if 'julia' in body:
                if 'Julia' not in config['NEVEN']:
                    config['NEVEN']['Julia'] = {}
                config['NEVEN']['Julia']['enabled'] = bool(body['julia'])
            
            if 'python' in body:
                if 'Python' not in config['NEVEN']:
                    config['NEVEN']['Python'] = {}
                config['NEVEN']['Python']['enabled'] = bool(body['python'])
            
            # Also update preferences.auto_start_engines for start_studio.py
            if 'preferences' not in config:
                config['preferences'] = {}

            # auto_start sale del enabled YA persistido de cada motor. Los
            # defaults asimetricos anteriores (r/python True, julia False)
            # reactivaban motores que el usuario no habia pedido.
            auto_start = []
            for lang in ('r', 'python', 'julia'):
                section = config['NEVEN'].get(_ENGINE_CONFIG_SECTIONS[lang])
                if isinstance(section, dict) and section.get('enabled', True) is not False:
                    auto_start.append(lang)

            config['preferences']['auto_start_engines'] = auto_start

            # Save config (UTF-8 sin BOM, INV-INS-04)
            _json_atomico(config_path, config, indent=4, ensure_ascii=False)

            # Informar, nunca instalar: un motor habilitado que no esta en
            # este equipo se devuelve como warning con su enlace oficial.
            # El guardado NO se bloquea.
            warnings = []
            for lang, info in _detect_engine_installations(config_path).items():
                if info["enabled"] and not info["installed"]:
                    name = _ENGINE_CONFIG_SECTIONS[lang]
                    warnings.append(
                        f"{name} quedo habilitado pero no se encontro una "
                        f"instalacion en este equipo. NEVEN no instala motores: "
                        f"descargue {name} de {info['url']} y reinicie Excel."
                    )

            _log.info(f"[Engines Config] Saved: R={body.get('r')}, Julia={body.get('julia')}, Python={body.get('python')}")
            for warning in warnings:
                _log.warning(f"[Engines Config] {warning}")
            self._send_json({
                "status": "ok",
                "auto_start_engines": auto_start,
                "warnings": warnings,
            })
            
        except Exception as e:
            _log.error(f"[Engines Config] Error saving: {e}")
            self._send_error_json(f"Error guardando configuración: {e}", 500)

    def _handle_functions(self):
        """GET /api/functions — list registered functions per language.

        For each language in {r, python, julia}:
          - If a PipeClient factory is registered, call
            ``send_function_call("list-functions", [], target=system)`` on a
            fresh client, convert the returned Variable via
            ``variable_to_python``, and build a list of
            ``{name, description, arguments}`` dicts from the arr result.
          - If the language has no factory (KeyError) or a
            ``PipeClientError`` is raised, return ``[]`` for that language.

        Returns
        -------
        JSON: ``{"status": "ok", "languages": {"r": [...], "python": [...],
                 "julia": [...]}}``

        Requirements: 7.3, 7.4
        """
        # Import variable_to_python and the target enum at call time so that
        # the module is importable even when variable_pb2 is not on PYTHONPATH.
        try:
            from pipe_client import variable_to_python, PipeClientError  # type: ignore[import]
            import variable_pb2  # type: ignore[import]
            _system_target = variable_pb2.CallTarget.Value("system")
        except ImportError:
            # If pipe_client / variable_pb2 are not available, return all empty.
            self._send_json(
                {"status": "ok", "languages": {"r": [], "python": [], "julia": []}}
            )
            return

        languages = {}
        for lang in ("r", "python", "julia"):
            try:
                with _tomar([f"engine:{lang}"], _ESPERA_MOTOR_CORTA_S):
                    client = self._get_pipe_client(lang)
                    var = client.send_function_call(
                        "list-functions",
                        [],
                        target=_system_target,
                    )
                result = variable_to_python(var)
            except (KeyError, PipeClientError):
                languages[lang] = []
                continue
            except Exception:
                languages[lang] = []
                continue

            # Build list of {name, description, arguments} from the arr result.
            # variable_to_python returns {"columns": [...], "rows": [[...],...]}
            # for arr variables.
            func_list = []
            if isinstance(result, dict) and "columns" in result and "rows" in result:
                cols = result["columns"]
                # Locate column indices (case-insensitive, with fallback)
                col_lower = [c.lower() for c in cols]
                try:
                    idx_name = col_lower.index("name")
                except ValueError:
                    idx_name = 0
                try:
                    idx_desc = col_lower.index("description")
                except ValueError:
                    idx_desc = 1 if len(cols) > 1 else 0
                try:
                    idx_args = col_lower.index("arguments")
                except ValueError:
                    idx_args = 2 if len(cols) > 2 else None

                for row in result["rows"]:
                    entry = {
                        "name": row[idx_name] if idx_name < len(row) else "",
                        "description": row[idx_desc] if idx_desc < len(row) else "",
                        "arguments": row[idx_args] if (idx_args is not None and idx_args < len(row)) else [],
                    }
                    func_list.append(entry)

            languages[lang] = func_list

        self._send_json({"status": "ok", "languages": languages})


# ─── Bridge Buffer ────────────────────────────────────────────────────────────

_bridge_buffer = {}


# ─── Server Startup ───────────────────────────────────────────────────────────

_MAX_HANDLERS = 32          # hilos de conexion simultaneos
_TIMEOUT_HANDSHAKE_S = 10   # plazo del handshake TLS por conexion


class _StudioServer(ThreadingHTTPServer):
    """ThreadingHTTPServer con hilos daemon, cola de escucha 64 y tope de _MAX_HANDLERS conexiones
    atendidas a la vez. Superado el tope la conexion se cierra de inmediato (503 si es HTTP plano)."""
    daemon_threads = True
    request_queue_size = 64

    def __init__(self, direccion, handler):
        self.max_handlers = _MAX_HANDLERS
        self._cupo = threading.BoundedSemaphore(self.max_handlers)
        self._ultimo_aviso = 0.0
        super().__init__(direccion, handler)

    def process_request(self, request, client_address):
        if not self._cupo.acquire(blocking=False):
            self._rechazar(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._cupo.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._cupo.release()

    def _rechazar(self, request):
        ahora = time.monotonic()
        if ahora - self._ultimo_aviso > 10:
            self._ultimo_aviso = ahora
            _log.warning("Servidor al tope (%d conexiones): conexion rechazada", self.max_handlers)
        try:
            if not isinstance(request, ssl.SSLSocket):
                request.settimeout(0.2)
                request.sendall(b"HTTP/1.1 503 Service Unavailable\r\nRetry-After: 1\r\n"
                                b"Content-Length: 0\r\nConnection: close\r\n\r\n")
                request.shutdown(_socket.SHUT_WR)
                try:
                    request.recv(65536)   # vacia la peticion: cerrar con datos sin leer envia RST y borra el 503
                except OSError:
                    pass
        except OSError:
            pass
        self.shutdown_request(request)

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (OSError, ssl.SSLError)):   # handshake fallido, cliente caido, timeout
            _log.debug("Conexion de %s terminada: %s", client_address, exc)
            return
        super().handle_error(request, client_address)


def start_server(config=None):
    """Start the HTTP server on a daemon thread. Returns (thread, port) or None.

    Args:
        config: Optional dict that overrides DEFAULT_CONFIG values.  May include
                ``pipe_client_factory``: a ``dict[str, Callable[[], PipeClient]]``
                that maps language names ("r", "python", "julia") to zero-argument
                callables returning a connected PipeClient.  When provided,
                NEVENHandler._get_pipe_client() uses these factories instead of
                raising KeyError, enabling unit tests and start_studio.py to inject
                real or mock clients without modifying handler code (Req 9.5).
    """
    global _server_instance, _server_port, _config

    if config:
        _config = config
    else:
        _config = DEFAULT_CONFIG.copy()

    if not _config.get("enabled", True):
        _log.warning("TaskPane disabled in config — server not started")
        return None

    ports = [_config.get("port", 5555), _config.get("fallbackPort", 5556)]

    server = None
    for port in ports:
        try:
            server = _StudioServer(('127.0.0.1', port), NEVENHandler)
            _server_port = port
            _log.info(f"Bound to localhost:{port}")
            break
        except OSError as e:
            _log.warning(f"Port {port} unavailable: {e}")

    if server is None:
        _log.error("FATAL: Cannot bind HTTP server on any port")
        return None

    # HTTPS setup (if cert available)
    tls_activo = False
    cert_path = _config.get("certPath", "")
    key_path = _config.get("keyPath", "")
    if cert_path and key_path and os.path.isfile(cert_path) and os.path.isfile(key_path):
        try:
            ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ssl_context.load_cert_chain(certfile=cert_path, keyfile=key_path)
            server.socket = ssl_context.wrap_socket(server.socket, server_side=True,
                                                    do_handshake_on_connect=False)
            tls_activo = True
            _log.info(f"HTTPS enabled (cert: {cert_path})")
        except Exception as e:
            _log.warning(f"HTTPS setup failed: {e} — running HTTP only")
    else:
        _log.info("No cert configured — running HTTP (Task Pane may require HTTPS)")

    _log.info("Server mode: threaded (ThreadingHTTPServer, daemon threads), max_handlers=%d, "
              "socket_timeout=%ds, tls_handshake_timeout=%ds, engine_lock_wait=timeout_ms+%ds, "
              "resource_lock_wait=%ds, state_lock_wait=%ds, tls=%s",
              server.max_handlers, NEVENHandler.timeout, _TIMEOUT_HANDSHAKE_S, _ESPERA_MOTOR_EXTRA_S,
              _ESPERA_RECURSO_S, _ESPERA_CANDADO_S, "on" if tls_activo else "off")
    _server_instance = server
    _init_session_token()

    # Inicializar Package Manager Service
    global _pkg_service, _PKG_SERVICE_AVAILABLE
    if _PKG_IMPORT_OK:
        try:
            factory = _config.get("pipe_client_factory", {})
            def _get_pipe_for_pkg(lang: str):
                with _META_PIPES_LOCK:
                    if lang in factory:
                        return _ClienteSerializado(factory[lang](), lang)
                raise KeyError(f"No factory for {lang}")
            _pkg_service = _init_pkg_service(_get_pipe_for_pkg)
            _PKG_SERVICE_AVAILABLE = True
            _log.info("Package Manager Service iniciado")
        except Exception as e:
            _log.warning(f"Package Manager Service no disponible: {e}")

    # Start on daemon thread
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    _log.info(f"Server running on thread (port {_server_port})")

    return thread, _server_port


def stop_server():
    """Stop the HTTP server gracefully."""
    global _server_instance
    if _server_instance:
        _server_instance.shutdown()
        _server_instance = None
        _log.info("Server stopped")


# ─── Standalone entry point ───────────────────────────────────────────────────

if __name__ == "__main__":
    """Run the HTTP server standalone (not embedded in ControlPython.exe)."""
    import signal
    
    _log.info("Starting standalone server...")
    
    # Start server
    result = start_server()
    if result is None:
        _log.error("Failed to start server")
        sys.exit(1)
    
    thread, port = result
    _log.info(f"Standalone server running on http://127.0.0.1:{port}")
    
    # Keep main thread alive until interrupted
    def signal_handler(sig, frame):
        _log.info("Shutting down...")
        stop_server()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Block forever (daemon thread will keep running)
    try:
        while True:
            thread.join(timeout=1.0)
            if not thread.is_alive():
                break
    except KeyboardInterrupt:
        stop_server()
