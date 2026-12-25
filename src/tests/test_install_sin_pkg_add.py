"""NEVEN no instala paquetes: ningun script de instalacion puede ejecutar Pkg.add, install.packages(
ni pip install (ni ensurepip, que instala pip en el Python del usuario).
Se permite nombrarlos en lineas que solo muestran o registran texto para el usuario
(Write-Host, Write-Log, DetailPrint, MessageBox, raise de un mensaje) y en comentarios: el aviso del instalador
le da al usuario el comando que debe ejecutar el mismo.
Las acciones explicitas del usuario (=R.Instalar, =P.Instalar, =J.Instalar) viven en libreria/, no en Install/.
Ningun instalador invoca esas funciones.
"""
import re
from pathlib import Path
INSTALL_DIR = Path(__file__).resolve().parent.parent / "Install"
SUFFIXES = {".ps1", ".psm1", ".nsi", ".nsh", ".cmd", ".bat", ".jl", ".py", ".sh"}
SKIP_DIRS = {"Dist", "__pycache__"}
DISPLAY_ONLY = re.compile(r"^\s*(#|;|rem\b|::|write-host\b|write-log\b|write-warning\b|detailprint\b|messagebox\b|raise\b)", re.I)
PKG_ADD = re.compile(r"\bPkg\s*\.\s*add\b", re.I)
INSTALL_PACKAGES = re.compile(r"\binstall\.packages\s*\(", re.I)
PIP_INSTALL = re.compile(r"\bpip3?(\.exe)?\s+install\b|-m\s+pip\s+install\b|\bensurepip\b", re.I)
USER_ACTIONS = re.compile(r"\b[RPJ]\s*\.\s*Instalar\b|\bInstalar\s*\(", re.I)
ALL_RULES = (PKG_ADD, INSTALL_PACKAGES, PIP_INSTALL, USER_ACTIONS)
def find_violations(text, rules=(PKG_ADD, INSTALL_PACKAGES, PIP_INSTALL)):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if any(r.search(line) for r in rules) and not DISPLAY_ONLY.match(line):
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
def test_scanner_detects_install_packages_and_pip():
    assert find_violations("$batch1Cmd = \"install.packages(c('a','b'), repos='https://cloud.r-project.org')\"")
    assert find_violations("& $RscriptPath -e \"install.packages('x')\"")
    assert find_violations("& $PythonExePath -m pip install --quiet --upgrade $pipPkgs")
    assert find_violations("pip install openai")
    assert find_violations("& $pythonExe -m ensurepip --upgrade 2>$null")
    assert not find_violations("Write-Host \"  Rscript -e install.packages(c('a'))\"")
    assert not find_violations("Write-Log \"... -m pip install $pipStr\"")
    assert not find_violations("# install.packages( lo ejecuta el usuario")
    assert not find_violations("DetailPrint \"pip install numpy\"")
def test_scanner_detects_user_action_calls():
    assert find_violations("& $r -e 'Instalar(\"x\")'", ALL_RULES)
    assert find_violations("julia -e 'J4XCL.Instalar(\"x\")'", ALL_RULES)
    assert not find_violations("Write-Host '=R.Instalar(\"plotly\")'", ALL_RULES)
def test_ningun_script_de_instalacion_instala_paquetes():
    scripts = list(install_scripts())
    assert scripts, "no se encontraron scripts de instalacion en src/Install"
    bad = []
    for p in scripts:
        text = p.read_text(encoding="utf-8", errors="replace")
        for n, line in find_violations(text, ALL_RULES):
            bad.append(f"{p.relative_to(INSTALL_DIR)}:{n}: {line}")
    assert not bad, "Instalacion de paquetes en scripts de instalacion (NEVEN no instala paquetes):\n" + "\n".join(bad)
def test_install_neven_ya_no_define_instaladores_de_paquetes():
    text = (INSTALL_DIR / "Install-NEVEN.ps1").read_text(encoding="utf-8", errors="replace")
    for name in ("Install-JuliaPackages", "Install-RPackages", "Install-PythonPackages", "InstallRPackages"):
        assert name not in text, name
    assert "function Write-RPackagesNotice" in text
    assert "function Write-PythonPackagesNotice" in text
def test_el_aviso_da_los_comandos_del_usuario():
    text = (INSTALL_DIR / "Install-NEVEN.ps1").read_text(encoding="utf-8", errors="replace")
    assert '=R.Instalar(' in text and '=P.Instalar(' in text
    assert "Rscript -e" in text and "-m pip install" in text

def test_libreria_python_no_instala_paquetes_salvo_package_manager():
    """Las funciones P.* no pueden hacer pip install por su cuenta: devuelven el comando =P.Instalar.
    Solo package_manager.py (implementacion de P.Instalar, accion del usuario) puede invocar pip install."""
    pydir = INSTALL_DIR.parent / "libreria" / "PYTHON"
    files = [p for p in pydir.glob("*.py") if p.name != "package_manager.py"]
    assert files
    bad = []
    pat = re.compile(r"""["']pip["']\s*,\s*["']install["']|\bpip3?\s+install\b.*subprocess|-m\s+pip\s+install""", re.I)
    for p in files:
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if pat.search(line) and not line.lstrip().startswith("#"):
                bad.append(f"{p.name}:{n}: {line.strip()}")
    assert not bad, "pip install fuera de package_manager.py:\n" + "\n".join(bad)
