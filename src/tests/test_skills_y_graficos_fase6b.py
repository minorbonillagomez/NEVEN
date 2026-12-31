# NEVEN - Fase 6b: el instalador entrega los 5 skills de Studio y la Galeria de graficos (scripts\ontology +
# docs\ontologia\graficos). Todo se prueba sobre un Dist temporal; no se toca C:\NEVEN.
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_INSTALL = os.path.join(_SRC, "Install")
_SKILLS_STUDIO = ("citation-verification", "econometria", "excel-consultant", "statistical-analysis", "unslop-academic")
_SEIS = ("neven-crear-funcion",) + _SKILLS_STUDIO
_CUATRO = {"chart_handlers.py", "chart_ontology.py", "convert_anyplot.py", "__init__.py"}


def _leer(*partes):
    with open(os.path.join(*partes), encoding="utf-8-sig") as fh:
        return fh.read()


@pytest.mark.parametrize("nombre", _SKILLS_STUDIO)
def test_skill_de_studio_cumple_agent_skills(nombre):
    skill = _leer(_SRC, "skills", nombre, "SKILL.md")
    fm = skill.replace("\r\n", "\n").split("---\n")[1]
    assert re.search(r"^name: (.+)$", fm, re.M).group(1).strip() == nombre
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", nombre) and len(nombre) <= 64
    desc = re.search(r"^description: (.+)$", fm, re.M).group(1).strip()
    assert 1 <= len(desc) <= 1024


@pytest.fixture(scope="module")
def dist(tmp_path_factory):
    if shutil.which("powershell") is None:
        pytest.skip("requiere powershell de Windows")
    base = tmp_path_factory.mktemp("fase6b")
    d = base / "dist"
    vacio = base / "vacio"
    vacio.mkdir()
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(_INSTALL, "Build-Setup.ps1"), "-ContentOnly", "-DistDir", str(d),
                        "-BuildDir", str(vacio)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr
    return d


def test_build_setup_arma_los_seis_skills_y_los_cuatro_modulos(dist):
    for nombre in _SEIS:
        assert (dist / "skills" / nombre / "SKILL.md").is_file(), nombre
    assert {p.name for p in (dist / "scripts" / "ontology").iterdir()} == _CUATRO
    graficos = dist / "docs" / "ontologia" / "graficos"
    assert (graficos / "_catalog.yaml").is_file()
    assert len(list(graficos.glob("*.yaml"))) == 362  # 361 graficos + _catalog.yaml


_PRUEBA = r"""
import json, sys
from chart_handlers import handle_charts_request
out = {}
for ruta in ("api/charts/stats", "api/charts"):
    resp, status = handle_charts_request(ruta, "")
    out[ruta] = [status, resp.get("total", resp.get("total_charts", 0)), resp.get("status")]
print(json.dumps(out))
"""


def test_galeria_de_graficos_funciona_desde_el_dist(dist, tmp_path):
    pytest.importorskip("yaml")
    home = tmp_path / "home"
    shutil.copytree(str(dist / "docs" / "ontologia" / "graficos"), str(home / "docs" / "ontologia" / "graficos"))
    env = dict(os.environ, NEVEN_HOME=str(home), PYTHONPATH=str(dist / "scripts" / "ontology"))
    r = subprocess.run([sys.executable, "-c", _PRUEBA], capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    for ruta, (status, total, estado) in out.items():
        assert status == 200 and estado == "ok" and total > 0, (ruta, out)


def test_instaladores_mencionan_scripts_ontology():
    assert 'SetOutPath "$INSTDIR\\scripts\\ontology"' in _leer(_INSTALL, "NEVEN-Setup.nsi")
    assert 'RMDir /r "$INSTDIR\\scripts\\ontology"' in _leer(_INSTALL, "NEVEN-Setup.nsi")
    assert "scripts\\ontology" in _leer(_INSTALL, "Install-NEVEN.ps1")
    assert "scripts\\ontology" in _leer(_INSTALL, "Sync-Dist.ps1")
    assert "scripts\\ontology" in _leer(_INSTALL, "Check-NSISSyntax.ps1")


def test_sync_dist_copia_los_cuatro_modulos(tmp_path):
    if shutil.which("powershell") is None:
        pytest.skip("requiere powershell de Windows")
    origen = tmp_path / "origen"
    origen.mkdir()
    dist = tmp_path / "dist"
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(_INSTALL, "Sync-Dist.ps1"), "-SourceDir", str(origen), "-DistDir", str(dist)],
                       capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stdout + r.stderr
    assert {p.name for p in (dist / "scripts" / "ontology").iterdir()} == _CUATRO
    for nombre in _SEIS:
        assert (dist / "skills" / nombre / "SKILL.md").is_file(), nombre


def test_warning_de_charts_incluye_la_causa_y_el_comando():
    srv = _leer(_SRC, "startup", "neven_http_server.py")
    assert "_CHART_ONTOLOGY_ERROR = str(_e_chart)" in srv
    assert 'chart_handlers not available' in srv and '=P.Instalar("pyyaml")' in srv

def test_dist_incluye_el_aviso_mit_de_anyplot(dist):
    # El repositorio guarda un solo aviso, junto al codigo que cubre; Sync-ChartCatalog.ps1 deja la
    # copia que acompana a los YAML derivados, byte a byte desde ese mismo fichero.
    origen = os.path.join(_SRC, "external", "anyplot", "LICENSE")
    copia = dist / "docs" / "ontologia" / "graficos" / "LICENSE-anyplot"
    assert copia.is_file()
    with open(origen, "rb") as fh:
        esperado = fh.read()
    assert copia.read_bytes() == esperado
    texto = esperado.decode("utf-8")
    assert "Copyright (c) 2025-2026 Markus Neusinger" in texto
    assert "Permission is hereby granted, free of charge" in texto
