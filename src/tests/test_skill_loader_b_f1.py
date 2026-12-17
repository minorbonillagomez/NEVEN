# NEVEN - Cargador B del SKILL neven-crear-funcion (descripcion siempre; SKILL.md y
# referencias completos y bajo demanda). El cargador antiguo no cambia.
import os

import pytest

import skill_loader as SL

_SRC = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
NOMBRE = "neven-crear-funcion"


@pytest.fixture(autouse=True)
def _skills_dir(monkeypatch):
    monkeypatch.setattr(SL, "SKILLS_DIR", os.path.join(_SRC, "skills"))


def _skill_md():
    with open(os.path.join(_SRC, "skills", NOMBRE, "SKILL.md"), "r", encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def test_load_skill_full_devuelve_el_cuerpo_sin_truncar():
    crudo = _skill_md()
    cuerpo = crudo.split("\n---\n", 1)[1].strip()
    full = SL.load_skill_full(NOMBRE)
    assert full == cuerpo
    assert len(full) > 17000 - 1200          # el archivo completo mide mas de 17 000 caracteres
    assert "[...contenido truncado...]" not in full
    assert "## Referencias" in full           # la ultima seccion del SKILL
    assert full.rstrip().endswith(crudo.rstrip()[-40:])


def test_get_skill_description():
    d = SL.get_skill_description(NOMBRE)
    assert 100 < len(d) <= 1200
    assert d.startswith("Crea funciones nuevas para Excel en NEVEN")


@pytest.mark.parametrize("ref", ["contrato", "excel", "librerias", "motores", "sidecar"])
def test_load_skill_reference_acepta_las_referencias_reales(ref):
    t = SL.load_skill_reference(NOMBRE, ref)
    with open(os.path.join(_SRC, "skills", NOMBRE, "references", ref + ".md"), "r", encoding="utf-8") as f:
        assert t == f.read().replace("\r\n", "\n").strip()
    assert len(t) > 500


@pytest.mark.parametrize("ref", ["../SKILL", "..\\SKILL", "a/b", "x.md", "contrato.md", "no_existe", "", "a" * 41,
                                 None, 5])
def test_load_skill_reference_rechaza_nombres_invalidos(ref):
    assert SL.load_skill_reference(NOMBRE, ref) == ""


@pytest.mark.parametrize("nombre", ["../x", "a/b", "", "no-existe", None])
def test_nombres_de_skill_invalidos_devuelven_vacio(nombre):
    assert SL.load_skill_full(nombre) == ""
    assert SL.get_skill_description(nombre) == ""
    assert SL.load_skill_reference(nombre, "contrato") == ""
    assert SL.build_skill_catalog_line(nombre) == ""


def test_linea_de_catalogo():
    linea = SL.build_skill_catalog_line(NOMBRE)
    assert NOMBRE in linea
    assert "## Flujo" not in linea and "### 1." not in linea
    assert "Crear función NEVEN".lower().replace("ó", "o") in linea.lower().replace("ó", "o")
    assert len(linea) < 2000


def test_el_comportamiento_antiguo_sigue_igual():
    sk = SL.load_skill(NOMBRE)
    assert sk is not None
    seccion = SL.build_skill_prompt_section([sk], max_content_length=3000)
    assert "[...contenido truncado...]" in seccion
    assert NOMBRE not in SL.AGENT_SKILL_MAP.get("excel-consultant", [])
    assert all(NOMBRE not in v for v in SL.AGENT_SKILL_MAP.values())
