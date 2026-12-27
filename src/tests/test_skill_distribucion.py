# NEVEN - Distribucion del SKILL neven-crear-funcion al usuario final: Sync-Dist, Build-Setup, NEVEN-Setup.nsi
# e Install-NEVEN.ps1 lo copian a <home>\skills\neven-crear-funcion, y la guia COMO_USAR_CON_TU_AGENTE.md existe.
import os
import re
import shutil
import subprocess
import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_INSTALL = os.path.join(_SRC, "Install")
_SKILL = os.path.join(_SRC, "skills", "neven-crear-funcion")
_RUTA_SKILL = "skills\\neven-crear-funcion"


def _leer(*partes):
    with open(os.path.join(*partes), encoding="utf-8-sig") as fh:
        return fh.read()


def _archivos(raiz):
    out = set()
    for r, _d, fs in os.walk(raiz):
        for f in fs:
            out.add(os.path.relpath(os.path.join(r, f), raiz))
    return out


def _distribuibles():
    return {a for a in _archivos(_SKILL)
            if not re.search(r"(^|\\)(__pycache__|\.pytest_cache|tests)(\\|$)", a)
            and not a.endswith((".pyc", ".pyo")) and not os.path.basename(a).startswith("test_")}


def test_skill_cumple_agent_skills_y_trae_la_guia():
    skill = _leer(_SKILL, "SKILL.md")
    fm = skill.split("---")[1]
    assert re.search(r"^name: neven-crear-funcion$", fm, re.M)
    desc = re.search(r"^description: (.+)$", fm, re.M).group(1)
    assert 1 <= len(desc) <= 1024
    assert os.path.isfile(os.path.join(_SKILL, "COMO_USAR_CON_TU_AGENTE.md"))


def test_guia_cubre_requisitos_y_reglas_del_skill():
    guia = _leer(_SKILL, "COMO_USAR_CON_TU_AGENTE.md")
    for frase in ("Agent Skills", "verificar_funcion.py", "evaluar_entorno.py", "usr_", "Nunca instala paquetes de Julia",
                  "nh", "C:\\NEVEN\\functions", "creadorFunciones", "C:\\NEVEN\\skills\\neven-crear-funcion",
                  "Claude", "Kiro", "tú apruebas", "NEVEN instalado"):
        assert frase.lower() in guia.lower(), frase
    assert "ASCII" in guia and "tildes" in guia


def test_guia_enlazada_desde_la_documentacion_de_usuario():
    antes = _leer(_SRC, "docs", "ANTES_DE_INICIAR.md")
    assert "COMO_USAR_CON_TU_AGENTE.md" in antes and "neven-crear-funcion" in antes
    assert "skills" in _leer(_INSTALL, "README.md")


def test_nsis_instala_y_desinstala_solo_el_skill_de_neven():
    nsi = _leer(_INSTALL, "NEVEN-Setup.nsi")
    assert 'SetOutPath "$INSTDIR\\skills\\neven-crear-funcion"' in nsi
    linea = [l for l in nsi.splitlines() if "Dist\\skills\\neven-crear-funcion" in l]
    assert len(linea) == 1 and "File /r" in linea[0] and '/x "__pycache__"' in linea[0] and '/x "*.pyc"' in linea[0]
    assert 'RMDir /r "$INSTDIR\\skills\\neven-crear-funcion"' in nsi
    # skills\ puede tener skills del usuario: solo se quita si queda vacia (RMDir sin /r)
    assert 'RMDir "$INSTDIR\\skills"' in nsi
    assert 'RMDir /r "$INSTDIR\\skills"' not in nsi


def test_scripts_de_instalacion_mencionan_el_skill():
    for nombre in ("Sync-Dist.ps1", "Build-Setup.ps1", "Install-NEVEN.ps1", "Check-NSISSyntax.ps1"):
        assert "neven-crear-funcion" in _leer(_INSTALL, nombre), nombre
    assert "__pycache__" in _leer(_INSTALL, "Build-Setup.ps1")
    assert "$ExcludePatterns" in _leer(_INSTALL, "Sync-Dist.ps1")


@pytest.mark.skipif(shutil.which("powershell") is None, reason="requiere powershell de Windows")
def test_sync_dist_copia_el_skill_sin_cache_ni_pruebas(tmp_path):
    base = tmp_path.resolve()
    skills = base / "skills"
    shutil.copytree(os.path.join(_SRC, "skills"), str(skills))
    sk = skills / "neven-crear-funcion"
    (sk / "scripts" / "__pycache__").mkdir(parents=True, exist_ok=True)
    (sk / "scripts" / "__pycache__" / "a.cpython-312.pyc").write_bytes(b"x")
    (sk / "tests").mkdir(exist_ok=True)
    (sk / "tests" / "t.txt").write_text("x")
    (sk / "scripts" / "test_algo.py").write_text("x")
    origen = base / "origen"
    origen.mkdir()
    dist = base / "dist"
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(_INSTALL, "Sync-Dist.ps1"), "-SourceDir", str(origen), "-DistDir", str(dist),
                        "-SkillsSource", str(skills)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    copiados = _archivos(str(dist / "skills" / "neven-crear-funcion"))
    assert copiados == _distribuibles()
    assert "SKILL.md" in copiados and "COMO_USAR_CON_TU_AGENTE.md" in copiados
    assert not any("__pycache__" in a or a.endswith(".pyc") or "test" in os.path.basename(a) for a in copiados)

_SEIS = ("neven-crear-funcion", "citation-verification", "econometria", "excel-consultant",
         "statistical-analysis", "unslop-academic")


@pytest.mark.parametrize("nombre", _SEIS)
def test_los_seis_skills_estan_en_todos_los_instaladores(nombre):
    assert nombre in _leer(_INSTALL, "Build-Setup.ps1").split("$distSkills", 2)[1].split("\n", 1)[0]
    sync = _leer(_INSTALL, "Sync-Dist.ps1")
    assert nombre in sync.split("$Skills = @(", 1)[1].split(")", 1)[0]
    assert nombre in _leer(_INSTALL, "Install-NEVEN.ps1")
    nsi = _leer(_INSTALL, "NEVEN-Setup.nsi")
    assert 'SetOutPath "$INSTDIR\\skills\\%s"' % nombre in nsi
    assert 'RMDir /r "$INSTDIR\\skills\\%s"' % nombre in nsi
    assert len([l for l in nsi.splitlines() if "Dist\\skills\\%s\\" % nombre in l]) == 1
    assert 'RMDir /r "$INSTDIR\\skills"' not in nsi
