"""NEVEN no instala paquetes de Julia: ningun script de instalacion puede ejecutar Pkg.add.

Se permite nombrar Pkg.add en lineas que solo muestran o registran texto para el usuario
(Write-Host, Write-Log, DetailPrint, MessageBox) y en comentarios: el aviso del instalador
le da al usuario el comando que debe ejecutar el mismo.
"""
import re
from pathlib import Path

INSTALL_DIR = Path(__file__).resolve().parent.parent / "Install"
SUFFIXES = {".ps1", ".psm1", ".nsi", ".nsh", ".cmd", ".bat", ".jl", ".py", ".sh"}
SKIP_DIRS = {"Dist", "__pycache__"}
DISPLAY_ONLY = re.compile(r"^\s*(#|;|rem\b|::|write-host\b|write-log\b|write-warning\b|detailprint\b|messagebox\b)", re.I)
PKG_ADD = re.compile(r"\bPkg\s*\.\s*add\b", re.I)


def find_violations(text):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if PKG_ADD.search(line) and not DISPLAY_ONLY.match(line):
            out.append((n, line.strip()))
    return out


def install_scripts():
    for p in INSTALL_DIR.rglob("*"):
        if p.is_file() and p.suffix.lower() in SUFFIXES and not (set(p.relative_to(INSTALL_DIR).parts) & SKIP_DIRS):
            yield p


def test_scanner_detects_an_executed_pkg_add():
    assert find_violations("$cmd = 'import Pkg; Pkg.add(\"Distributions\")'")
    assert find_violations("& julia -e 'using Pkg; Pkg.add(\"X\")'")
    assert not find_violations("Write-Host '  julia -e \"import Pkg; Pkg.add(...)\"'")
    assert not find_violations("# Pkg.add es una accion del usuario")


def test_ningun_script_de_instalacion_ejecuta_pkg_add():
    scripts = list(install_scripts())
    assert scripts, "no se encontraron scripts de instalacion en src/Install"
    bad = []
    for p in scripts:
        text = p.read_text(encoding="utf-8", errors="replace")
        for n, line in find_violations(text):
            bad.append(f"{p.relative_to(INSTALL_DIR)}:{n}: {line}")
    assert not bad, "Pkg.add en scripts de instalacion (NEVEN no instala paquetes de Julia):\n" + "\n".join(bad)


def test_install_neven_ya_no_define_install_juliapackages():
    text = (INSTALL_DIR / "Install-NEVEN.ps1").read_text(encoding="utf-8", errors="replace")
    assert "Install-JuliaPackages" not in text
