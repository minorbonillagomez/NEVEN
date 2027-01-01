# NEVEN - G20: el paquete que produce Build-Setup.ps1 lleva todo lo que la herramienta necesita.
#
# Antes de G20, un paquete reconstruido desde un clon limpio de master no dejaba funcionar NEVEN: a
# Dist\functions solo llegaban los 45 sidecars JSON y ningun fichero de codigo (que es lo que recorre el
# XLL), no viajaba taskpane\start_studio.py (que es lo que resuelve NEVEN Studio.vbs), faltaban los 13
# modulos que importa el servidor de Studio y faltaba taskpane\presentaciones\**. El paquete del autor solo
# funcionaba porque src\Install\Dist esta en .gitignore, nunca se limpiaba y arrastraba ficheros venidos de
# produccion.
#
# Tres grupos de pruebas:
#   (a) el criterio: se empaqueta de verdad sobre tmp_path y la puerta Test-PackagePayload.ps1 da 0; al
#       quitar una pieza da 1 y la nombra. Es lenta (el catalogo de graficos son 5777 ficheros).
#   (b) reproducibilidad desde un clon limpio, sin clonar: toda fuente que nombra Build-Setup.ps1 esta
#       versionada en git.
#   (c) las reglas nuevas del empaquetado, fijadas como texto sobre los scripts de entrega.
import os
import re
import shutil
import subprocess

import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO = os.path.dirname(_SRC)
_INSTALL = os.path.join(_SRC, "Install")
_BUILD_SETUP = os.path.join(_INSTALL, "Build-Setup.ps1")
_PAYLOAD_GATE = os.path.join(_INSTALL, "Test-PackagePayload.ps1")
_POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")
_SIN_POWERSHELL = pytest.mark.skipif(_POWERSHELL is None, reason="powershell no esta disponible")

# Fuentes que nombra Build-Setup.ps1 con ruta literal (las de la forma "...\$n" llevan variable y no se
# pueden resolver leyendo el texto). Poblacion de la prueba (b): las 29 rutas unicas que da este patron.
_RE_FUENTE = re.compile(r"Join-Path \$repoRoot '([^']+)'")

# Piezas que el criterio de G20 enumera una a una.
_PIEZAS = (
    "functions\\R4XCL-0-NevenX.R",
    "functions\\NEVEN_Chart.json",
    "taskpane\\start_studio.py",
    "taskpane\\taskpane.html",
    "taskpane\\presentaciones\\index.html",
    "taskpane\\laboratorio-econometria.html",
    "startup\\datalab_handler.py",
    "startup\\sheet_analyzer.py",
    "startup\\package_manager_service.py",
    "startup\\config_manager.py",
    "startup\\ontology_manager.py",
    "startup\\catalog_loader.py",
    "startup\\excel_translations.py",
    "startup\\buklo_manager.py",
    "startup\\ontology_engine.py",
    "startup\\ontology_enricher.py",
    "startup\\rag_engine.py",
    "startup\\functions_catalog.json",
    "startup\\kg_function_map.json",
    "startup\\skill_loader.py",
    "startup\\sandbox_guard.py",
    "startup\\creador_funciones.py",
    "startup\\r_object_to_slots.R",
    "startup\\neven_http_server.py",
    "startup\\startup.r",
    "prompts\\default.txt",
    "prompts\\system.txt",
    "prompts\\prompts_config.json",
    "external\\anyplot\\LICENSE",
    "manifest.xml",
    "neven-config.json",
    "NEVEN Studio.vbs",
    "scripts\\ontology\\chart_handlers.py",
    # Visor de la documentacion: destino de la pagina final del .exe y del acceso directo.
    "docs\\neven-docs.html",
    # Ontologia de ejecucion, la que resuelven rag_engine.py y ontology_engine.py bajo <home>.
    "ontology\\econometria\\graph.jsonl",
    "ontology\\algebra_lineal\\graph.jsonl",
    "docs\\ontologia\\econometrics\\graph.jsonl",
)
_AUSENCIAS = ("startup\\tests", "docs\\ontologia\\neven-core")


def _leer(*partes):
    with open(os.path.join(*partes), encoding="utf-8-sig") as fh:
        return fh.read()


def _correr(script, *args):
    proc = subprocess.run(
        [_POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script] + list(args),
        capture_output=True, text=True, timeout=1800, stdin=subprocess.DEVNULL)
    return proc.returncode, proc.stdout + proc.stderr


# ── (a) El criterio: se empaqueta de verdad y la puerta enumera las piezas obligatorias ──────────────
@_SIN_POWERSHELL
def test_el_empaquetado_produce_un_paquete_completo_y_la_puerta_lo_comprueba(tmp_path):
    dist = tmp_path / "Dist"
    codigo, salida = _correr(_BUILD_SETUP, "-ContentOnly",
                             "-DistDir", str(dist), "-BuildDir", str(tmp_path / "_nobuild"))
    assert codigo == 0, salida
    # Un WARN de 'not found' significa que el empaquetado nombra una fuente que no esta en el repositorio.
    assert "not found" not in salida, salida

    faltan = [p for p in _PIEZAS if not (dist / p).is_file()]
    assert not faltan, faltan
    sobran = [p for p in _AUSENCIAS if (dist / p).exists()]
    assert not sobran, sobran
    assert not list(dist.rglob("__pycache__")), "el paquete no lleva cache de Python"

    codigo, salida = _correr(_PAYLOAD_GATE, "-DistDir", str(dist))
    assert codigo == 0, salida

    # Al faltar una pieza, la puerta falla y la nombra: es lo que impide que el hueco llegue al usuario.
    (dist / "taskpane" / "start_studio.py").unlink()
    codigo, salida = _correr(_PAYLOAD_GATE, "-DistDir", str(dist))
    assert codigo == 1, salida
    assert "start_studio.py" in salida, salida


# ── (b) Reproducibilidad desde un clon limpio: toda fuente del empaquetado esta versionada ───────────
def test_toda_fuente_del_empaquetado_esta_versionada_en_git():
    rutas = sorted(set(_RE_FUENTE.findall(_leer(_INSTALL, "Build-Setup.ps1"))))
    assert len(rutas) >= 25, rutas  # poblacion medida hoy: 29 rutas unicas
    proc = subprocess.run(["git", "ls-files", "-z", "src"], cwd=_REPO,
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    # En minuscula para no fijar la grafia de cada ruta: lo que se comprueba aqui es que la fuente
    # este versionada. La grafia de libreria\Python, que era el unico caso en que git y el
    # empaquetado discrepaban, la fija test_la_libreria_de_python_esta_versionada_con_la_misma_grafia.
    versionados = set(p.lower() for p in proc.stdout.split("\0") if p)
    sin_versionar = []
    for rel in rutas:
        prefijo = ("src/" + rel.replace("\\", "/")).lower()
        if prefijo in versionados:
            continue
        if any(p.startswith(prefijo + "/") for p in versionados):
            continue
        sin_versionar.append(rel)
    assert not sin_versionar, sin_versionar


# ── (c) Las reglas nuevas del empaquetado ────────────────────────────────────────────────────────────
def test_el_codigo_de_las_funciones_llega_a_functions():
    build = _leer(_INSTALL, "Build-Setup.ps1")
    for fuente, filtro in (("libreria\\R", "*.R"), ("libreria\\JULIA", "*.jl"), ("libreria\\Python", "*.py")):
        linea = "(Join-Path $repoRoot '%s')" % fuente
        assert linea in build
        assert "(Join-Path $distDir 'functions') '%s'" % filtro in build
    # libreria\ sigue viajando ademas de functions\: es la vista por lenguaje.
    assert "(Join-Path $distDir 'libreria\\R')" in build
    # El sidecar de NEVEN.Grafico pertenece a functions\.
    assert "(Join-Path $repoRoot 'functions')" in build


def test_el_empaquetado_entrega_el_servidor_de_studio_y_su_frontend():
    build = _leer(_INSTALL, "Build-Setup.ps1")
    assert "(Join-Path $repoRoot 'ControlPython\\startup')" in build
    assert "-ExcludeFiles @('test_*')" in build
    assert "(Join-Path $distDir 'taskpane\\start_studio.py')" in build
    assert "(Join-Path $distDir 'taskpane') '*.html'" in build
    assert "(Join-Path $repoRoot 'CreadorPresentaciones')" in build
    assert "(Join-Path $distDir 'taskpane\\presentaciones')" in build
    for n in ("skill_loader.py", "sandbox_guard.py", "creador_funciones.py", "r_object_to_slots.R"):
        assert n in build


def test_la_ontologia_de_desarrollo_no_viaja():
    build = _leer(_INSTALL, "Build-Setup.ps1")
    assert "-ExcludeDirs @('neven-core')" in build
    # El criterio de que viaja y que no queda escrito junto a la regla.
    bloque = build[build.index("# -- ontologias"):build.index("# -- sidecars JSON")]
    assert "F:/ANTIGRAVITY" in bloque and "rag_engine.py" in bloque


def test_sync_dir_excluye_cache_y_artefactos_de_prueba():
    build = _leer(_INSTALL, "Build-Setup.ps1")
    assert "$syncExcludeDirs" in build and "$syncExcludeFiles" in build
    bloque = build[build.index("$syncExcludeDirs"):build.index("function Sync-Dir")]
    for patron in ("'__pycache__'", "'tests'", "'.git'", "'*.pyc'", "'*.pyo'", "'*.zip'", "'.Rhistory'"):
        assert patron in bloque, patron
    assert "[string[]]$ExcludeDirs" in build and "[string[]]$ExcludeFiles" in build


def test_el_empaquetado_parte_de_una_carpeta_limpia():
    build = _leer(_INSTALL, "Build-Setup.ps1")
    assert "function Clear-DistContent" in build
    assert "Clear-DistContent" in build[build.index("if (-not $SkipSync)"):]
    assert "[switch]$NoClean" in build
    # Guardas: no se vacia una ruta de menos de dos segmentos ni el propio repositorio.
    bloque = build[build.index("function Clear-DistContent"):build.index("function Get-BinarySpecs")]
    assert "menos de dos segmentos" in bloque and "$repoFull" in bloque


def test_el_zip_lleva_el_instalador_y_no_solo_el_contenido_de_dist():
    build = _leer(_INSTALL, "Build-Setup.ps1")
    assert 'Compress-Archive -Path $zipItems' in build
    assert '$zipItems = @($distDir)' in build
    for n in ("Install-NEVEN.ps1", "Install-NEVEN.cmd", "Uninstall-NEVEN.ps1", "Uninstall-NEVEN.cmd",
              "Set-InstallPermissions.ps1", "Repair-NEVENTaskPane.ps1", "Test-CleanInstall.ps1",
              "LEEME-CleanInstall.md"):
        assert "'%s'" % n in build, n
        assert os.path.isfile(os.path.join(_INSTALL, n)), n
    # Es la disposicion que ya espera Install-NEVEN.cmd.
    assert '%~dp0Dist' in _leer(_INSTALL, "Install-NEVEN.cmd")


def test_la_puerta_corre_dentro_del_empaquetado():
    build = _leer(_INSTALL, "Build-Setup.ps1")
    assert "Test-PackagePayload.ps1'" in build
    # Corre antes del resumen de -ContentOnly y antes del manifiesto, y propaga su codigo de salida.
    assert build.index("Test-PackagePayload.ps1'") < build.index("if ($ContentOnly) {")
    assert build.index("Test-PackagePayload.ps1'") < build.index("Write-InstallManifest\n")
    assert "exit $payloadCode" in build


def test_la_puerta_declara_las_piezas_obligatorias():
    gate = _leer(_INSTALL, "Test-PackagePayload.ps1")
    for pieza in ("functions\\R4XCL-0-NevenX.R", "taskpane\\start_studio.py",
                  "taskpane\\presentaciones\\index.html", "prompts\\prompts_config.json",
                  "external\\anyplot\\LICENSE", "scripts\\ontology\\chart_handlers.py",
                  "docs\\neven-docs.html", "startup\\skill_loader.py", "startup\\sandbox_guard.py",
                  "startup\\creador_funciones.py", "ontology\\econometria\\graph.jsonl",
                  "docs\\ontologia\\econometrics\\graph.jsonl"):
        assert "'%s'" % pieza in gate, pieza
    for ausencia in ("startup\\tests", "docs\\ontologia\\neven-core"):
        assert "'%s'" % ausencia in gate, ausencia
    assert "'__pycache__'" in gate
    assert "exit 1" in gate and "exit 0" in gate


def test_la_fase_5_del_instalador_encuentra_la_carga_util_en_los_dos_caminos():
    ps1 = _leer(_INSTALL, "Install-NEVEN.ps1")
    assert "function Get-PayloadDir" in ps1
    for nombre in ("'libreria'", '"skills\\$skillName"', "'scripts\\ontology'", "'external\\anyplot'",
                   "'Audiobook'", "'ejemplos'", "'startup'", "'prompts'"):
        assert "Get-PayloadDir -Name %s" % nombre in ps1, nombre
    # Ya no queda ninguna carpeta de carga util buscada solo junto al script.
    assert "Join-Path $PSScriptRoot 'libreria'" not in ps1
    # El bloque de prompts copia tambien prompts_config.json, no solo los .txt.
    bloque = ps1[ps1.index("$srcPromptsDir = Get-PayloadDir"):ps1.index("# R packages:")]
    assert "prompts_config.json" in bloque


def test_la_libreria_de_python_esta_versionada_con_la_misma_grafia_que_usa_el_empaquetado():
    # git guardaba la carpeta como src/libreria/PYTHON y Build-Setup.ps1 la nombra 'libreria\Python'
    # en dos sitios (functions\ y libreria\Python): el empaquetado solo funcionaba porque Windows no
    # distingue mayusculas. En un arbol que si las distinga, Sync-Dir avisaria 'dir not found' y el
    # paquete llegaria sin las funciones de Python.
    proc = subprocess.run(["git", "ls-files", "-z", "src/libreria"], cwd=_REPO,
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    rutas = [p for p in proc.stdout.split("\0") if p]
    carpetas = set(p.split("/")[2] for p in rutas if p.count("/") >= 3)
    assert "Python" in carpetas, sorted(carpetas)
    assert "PYTHON" not in carpetas, sorted(carpetas)
    build = _leer(_INSTALL, "Build-Setup.ps1")
    assert build.count("'libreria\\Python'") == 3, build.count("'libreria\\Python'")
