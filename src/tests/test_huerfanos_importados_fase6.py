"""Huerfanos de produccion importados al repo (fase 6): los 5 skills que carga skill_loader.py y variable_pb2.py."""
import os
import re
import sys
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent
def test_variable_pb2_cubre_el_proto():
    sys.path.insert(0, str(SRC / "TaskPane"))
    try:
        import variable_pb2
    finally:
        sys.path.pop(0)
    proto = (SRC / "PB" / "variable.proto").read_text(encoding="utf-8")
    d = variable_pb2.DESCRIPTOR
    nombres = list(d.message_types_by_name) + list(d.enum_types_by_name)
    assert nombres
    for n in nombres:
        assert re.search(r"(message|enum)\s+%s\b" % n, proto), n
    # y al reves: todo message/enum de nivel superior del .proto esta en el modulo
    top = set(re.findall(r"^(?:message|enum)\s+(\w+)", proto, re.M))
    assert top <= set(nombres), top - set(nombres)
def test_skills_que_carga_skill_loader_existen_en_el_repo():
    sys.path.insert(0, str(SRC / "startup"))
    try:
        import skill_loader
    finally:
        sys.path.pop(0)
    usados = set(skill_loader.ALWAYS_ACTIVE_SKILLS)
    for lista in skill_loader.AGENT_SKILL_MAP.values():
        usados |= set(lista)
    assert {"econometria", "excel-consultant", "statistical-analysis", "unslop-academic", "citation-verification"} <= usados
    for nombre in usados:
        skill = SRC / "skills" / nombre / "SKILL.md"
        assert skill.is_file(), nombre
        assert re.search(r"^name: %s$" % re.escape(nombre), skill.read_text(encoding="utf-8"), re.M), nombre
def test_build_setup_copia_a_startup_los_dos_ficheros_que_startup_r_y_pluto_necesitan():
    """startup.r hace source() de startup\R4XCL-NEVEN-pluto-read.R sin proteccion; ninguna regla lo ponia en Dist\startup."""
    build = (SRC / "Install" / "Build-Setup.ps1").read_text(encoding="utf-8-sig")
    startup_r = (SRC / "startup" / "startup.r").read_text(encoding="utf-8", errors="replace")
    assert "R4XCL-NEVEN-pluto-read.R" in startup_r
    for origen, destino in (("libreria\\R\\R4XCL-NEVEN-pluto-read.R", "startup\\R4XCL-NEVEN-pluto-read.R"), ("libreria\\JULIA\\NEVEN-export-data.jl", "startup\\NEVEN-export-data.jl")):
        assert origen in build and destino in build, destino
        assert (SRC / origen.replace("\\", os.sep)).is_file(), origen

def test_iconos_que_pide_el_manifiesto_estan_en_el_repo_y_build_setup_los_copia():
    manifest = (SRC / "TaskPane" / "manifest.xml").read_text(encoding="utf-8")
    iconos = set(re.findall(r"/assets/(icon-\d+\.png)", manifest))
    assert iconos == {"icon-16.png", "icon-32.png", "icon-64.png", "icon-80.png"}, iconos
    for n in iconos:
        assert (SRC / "TaskPane" / "assets" / n).read_bytes()[:4] == b"\x89PNG", n
    build = (SRC / "Install" / "Build-Setup.ps1").read_text(encoding="utf-8-sig")
    assert "TaskPane\\assets" in build and "taskpane\\assets" in build
