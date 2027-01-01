# NEVEN - Fase 6b: el instalador de usuario final entrega el Audiobook (Build-Setup, Sync-Dist, NEVEN-Setup.nsi,
# Install-NEVEN.ps1, Set-InstallPermissions.ps1), avisa de los paquetes que NEVEN no instala y Studio explica
# con un mensaje claro por que no arranca el servidor de audiolibros.
import http.client
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile

import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_INSTALL = os.path.join(_SRC, "Install")
_AUDIOBOOK = os.path.join(_SRC, "Audiobook")
_STARTUP_SERVER = os.path.join(_SRC, "startup", "neven_http_server.py")
_POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")
_SIN_POWERSHELL = pytest.mark.skipif(_POWERSHELL is None, reason="powershell no esta disponible")
_DISPLAY_ONLY = re.compile(r"^\s*(#|write-host\b|write-log\b)", re.I)


def _leer(*partes):
    with open(os.path.join(*partes), encoding="utf-8-sig") as fh:
        return fh.read()


def _funcion(texto, nombre):
    """Cuerpo de `function <nombre> { ... }` (hasta la siguiente funcion o comentario de seccion de primer nivel)."""
    ini = texto.index("function " + nombre)
    fin = re.search(r"^(function |# =====)", texto[ini + 10:], re.M)
    return texto[ini: ini + 10 + fin.start()] if fin else texto[ini:]


# 1. Build-Setup.ps1 -ContentOnly
@_SIN_POWERSHELL
def test_build_setup_content_only_entrega_el_audiobook_sin_scripts_de_desarrollo(tmp_path):
    dist = tmp_path / "dist"
    build = tmp_path / "build-vacio"
    build.mkdir()
    res = subprocess.run(
        [_POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(_INSTALL, "Build-Setup.ps1"),
         "-ContentOnly", "-DistDir", str(dist), "-BuildDir", str(build)],
        capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    assert res.returncode == 0, res.stdout[-2000:] + res.stderr[-2000:]
    ab = dist / "Audiobook"
    for rel in ("neven_audiobook_server.py", "api/routes.py", "muxer/ffmpeg_muxer.py", "tts/piper_tts.py",
                "README.md", "requirements.txt"):
        assert (ab / rel).is_file(), rel
    prohibidos = []
    for raiz, dirs, files in os.walk(ab):
        prohibidos += [os.path.join(raiz, d) for d in dirs if d in ("__pycache__", "tests", ".pytest_cache")]
        prohibidos += [os.path.join(raiz, f) for f in files
                       if f.endswith((".bat", ".pyc", ".pyo")) or f in ("main_server.py", "start_server.py")
                       or f.startswith("test_")]
    assert not prohibidos, prohibidos
    assert not (dist / "install-manifest.json").exists()
    assert not list(dist.glob("*.xll")) and not list(dist.glob("*.exe"))
    assert "Audiobook" in res.stdout


# 2. NEVEN-Setup.nsi
def test_nsis_instala_y_desinstala_el_audiobook_sin_borrar_datos_del_usuario():
    nsi = _leer(_INSTALL, "NEVEN-Setup.nsi")
    assert 'SetOutPath "$INSTDIR\\Audiobook"' in nsi
    lineas = [l for l in nsi.splitlines() if "Dist\\Audiobook" in l]
    assert len(lineas) == 1 and lineas[0].lstrip().startswith("File /r") and '/x "*.bat"' in lineas[0]
    assert 'RMDir /r "$INSTDIR\\Audiobook"' in nsi
    assert 'Delete "$INSTDIR\\audiobook-server.log"' in nsi
    for datos in ("uploads", "output", "models"):
        assert f'RMDir /r "$INSTDIR\\{datos}"' not in nsi
        assert f'RMDir /r "$INSTDIR\\Audiobook-Outputs\\{datos}"' not in nsi
    assert 'RMDir /r "$INSTDIR\\Audiobook-Outputs"' not in nsi
    assert 'RMDir /r "$INSTDIR\\skills"' not in nsi


def test_check_nsis_syntax_incluye_el_audiobook():
    assert "Audiobook" in _leer(_INSTALL, "Check-NSISSyntax.ps1")


# 3. Install-NEVEN.ps1
def test_instalador_copia_el_audiobook_y_avisa_de_los_paquetes_sin_instalar_nada():
    texto = _leer(_INSTALL, "Install-NEVEN.ps1")
    assert "'neven_audiobook_server.py'" in texto and "[OK] Audiobook deployed" in texto
    assert re.search(r"^\s*Write-AudiobookNotice\b", texto, re.M)
    aviso = _funcion(texto, "Write-AudiobookNotice")
    for palabra in ("flask", "ebooklib", "lxml", "PyMuPDF", "markitdown", "pyttsx3", "edge-tts", "Gyan.FFmpeg"):
        assert palabra in aviso, palabra
    for n, linea in enumerate(aviso.splitlines(), 1):
        if re.search(r"pip\s+install|install\.packages|Pkg\.add", linea, re.I):
            assert _DISPLAY_ONLY.match(linea), (n, linea)


# 4. Set-InstallPermissions.ps1
def test_permisos_declaran_las_rutas_de_trabajo_del_audiobook():
    texto = _leer(_INSTALL, "Set-InstallPermissions.ps1")
    dirs = texto[texto.index("$script:DataDirs = @("): texto.index("$script:DataFiles = @(")]
    for carpeta in ("Audiobook-Outputs", "Audiobook-Outputs\\uploads", "Audiobook-Outputs\\output", "Audiobook-Outputs\\models"):
        assert re.search(r"Path = '%s'" % re.escape(carpeta), dirs), carpeta
    for carpeta in ("uploads", "output", "models"):  # versiones anteriores: LegacyDataDirs, solo para migrar
        assert re.search(r"Path = '%s'" % carpeta, dirs), carpeta
    files = texto[texto.index("$script:DataFiles = @("):]
    files = files[: files.index("\n)\n")]
    assert "Path = 'audiobook-server.log'" in files
    assert re.search(r"Path = 'audiobook-server\.log';\s+Content = ''", texto)


# 5. ffmpeg_muxer.py
def test_muxer_no_fija_la_version_de_ffmpeg_de_winget():
    muxer = _leer(_AUDIOBOOK, "muxer", "ffmpeg_muxer.py")
    assert "ffmpeg-9.0.2" not in muxer
    assert "_find_winget_ffmpeg" in muxer and "winget install Gyan.FFmpeg" in muxer


# 6. README y requirements
def test_readme_y_requirements_dicen_lo_que_el_audiobook_necesita():
    readme = _leer(_AUDIOBOOK, "README.md")
    assert "100% offline" not in readme.lower()
    assert "Edge" in readme and "Hugging Face" in readme and "Gyan.FFmpeg" in readme
    assert readme.startswith("# NEVEN Audiobook")
    reqs = _leer(_AUDIOBOOK, "requirements.txt")
    activos = {l.split(">")[0].strip().lower() for l in reqs.splitlines() if l.strip() and not l.startswith("#")}
    assert {"flask", "ebooklib", "lxml", "pymupdf", "markitdown", "pyttsx3", "edge-tts"} <= activos
    assert not ({"flask-cors", "deep-translator"} & activos)


def test_los_paquetes_obligatorios_del_servidor_coinciden_con_el_aviso_del_instalador():
    srv = _cargar_servidor("srv_fase6b_lista")
    pip = sorted(n.lower() for _m, n in srv._AUDIOBOOK_REQUIRED_MODULES)
    assert pip == sorted(["flask", "ebooklib", "lxml", "pymupdf", "markitdown", "pyttsx3", "edge-tts"])


# 7. Servidor de Studio
def _cargar_servidor(nombre):
    spec = importlib.util.spec_from_file_location(nombre, _STARTUP_SERVER)
    srv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(srv)
    return srv


def _puerto_libre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


@pytest.fixture
def studio(tmp_path):
    root = tmp_path / "NEVEN"
    root.mkdir()
    static_dir = root / "taskpane"
    static_dir.mkdir()
    (static_dir / "taskpane.html").write_text("<html><head></head><body>x</body></html>", encoding="utf-8")
    token = root / "session.token"
    srv = _cargar_servidor("srv_fase6b_" + tmp_path.name)
    # El estado del audiolibro se resuelve sondeando su puerto, de modo que sin esto la prueba
    # depende de que no haya un servidor de audiolibros real escuchando en el 5557: si lo hay,
    # responde /api/health con service=neven-audiobook, _audiobook_probe devuelve "ours" y el
    # estado sale "running" en vez del que se esta probando. Se apunta a un puerto libre, el
    # mismo recurso que ya usa test_sin_paquetes_faltantes_el_arranque_sigue_su_flujo. Parchear
    # _audiobook_port_listening no bastaria: solo se llega a esa funcion cuando la conexion
    # falla o no contesta a tiempo, y el servidor real si contesta.
    puerto_audiobook = _puerto_libre()
    srv._audiobook_port = lambda: puerto_audiobook
    port, fallback = _puerto_libre(), _puerto_libre()
    cfg = srv.DEFAULT_CONFIG.copy()
    cfg.update({"port": port, "fallbackPort": fallback, "staticDir": str(static_dir),
                "functionsDir": str(root / "functions"), "tokenFile": str(token),
                "audiobookDir": str(root / "Audiobook"), "pipe_client_factory": {}})
    assert srv.start_server(cfg) is not None
    ctx = {"srv": srv, "port": port, "root": root, "token": token.read_text(encoding="utf-8")}
    yield ctx
    proc = srv._audiobook_proc
    if proc is not None and proc.poll() is None:
        proc.kill()
    srv.stop_server()


def _llamar(ctx, metodo, ruta, cuerpo=None):
    conn = http.client.HTTPConnection("127.0.0.1", ctx["port"], timeout=15)
    datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
    cab = {"X-NEVEN-Token": ctx["token"]}
    if datos is not None:
        cab["Content-Type"] = "application/json"
    conn.request(metodo, ruta, body=datos, headers=cab)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, json.loads(raw.decode("utf-8"))


def test_studio_dice_que_falta_el_servidor_de_audiolibros(studio):
    studio["srv"]._audiobook_missing_packages = lambda: []
    status, data = _llamar(studio, "POST", "/api/audiobook/start", {})
    assert status == 404
    assert data["status"] == "error" and data["code"] == "audiobook_not_installed"
    assert str(studio["root"] / "Audiobook") in data["message"]
    status, data = _llamar(studio, "GET", "/api/audiobook/status")
    assert status == 200 and data["state"] == "not_installed" and "Audiobook" in data["detail"]


def test_studio_lista_los_paquetes_que_faltan_y_no_instala_nada(studio):
    carpeta = studio["root"] / "Audiobook"
    carpeta.mkdir()
    (carpeta / "neven_audiobook_server.py").write_text("", encoding="utf-8")
    studio["srv"]._audiobook_missing_packages = lambda: ["lxml", "edge-tts"]
    status, data = _llamar(studio, "POST", "/api/audiobook/start", {})
    assert status == 409
    assert data["code"] == "audiobook_missing_packages" and data["missing"] == ["lxml", "edge-tts"]
    assert '=P.Instalar("lxml edge-tts")' in data["message"] and "-m pip install lxml edge-tts" in data["message"]
    assert studio["srv"]._audiobook_proc is None
    status, data = _llamar(studio, "GET", "/api/audiobook/status")
    assert data["state"] == "missing_packages" and "lxml, edge-tts" in data["detail"]


def test_sin_paquetes_faltantes_el_arranque_sigue_su_flujo(studio, monkeypatch):
    carpeta = studio["root"] / "Audiobook"
    carpeta.mkdir()
    (carpeta / "neven_audiobook_server.py").write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
    srv = studio["srv"]
    srv._audiobook_missing_packages = lambda: []
    monkeypatch.setattr(srv, "_audiobook_port", lambda: _puerto_libre())
    monkeypatch.setenv("NEVEN_LOG_DIR", tempfile.mkdtemp(prefix="neven_f6b_log_"))
    status, data = _llamar(studio, "POST", "/api/audiobook/start", {})
    assert status == 200 and data["state"] == "starting"
    assert srv._audiobook_proc is not None
    srv._audiobook_proc.kill()


def test_el_preflight_real_usa_el_interprete_que_lanza_al_hijo():
    srv = _cargar_servidor("srv_fase6b_real")
    faltan = srv._audiobook_missing_packages()
    assert isinstance(faltan, list)
    srv._AUDIOBOOK_REQUIRED_MODULES = [("modulo_que_no_existe_neven_f6b", "paquete-falso")]
    assert srv._audiobook_missing_packages() == ["paquete-falso"]


def test_audiobook_js_muestra_el_detalle_de_los_dos_estados_nuevos():
    js = _leer(_SRC, "TaskPane", "audiobook.js")
    assert "status.state === 'not_installed'" in js and "status.state === 'missing_packages'" in js
