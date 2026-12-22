"""Python Librerias: tabla Paquete, Version, Ruta con importlib.metadata."""
import importlib.util
import builtins
import subprocess
from pathlib import Path

RUTA = Path(__file__).resolve().parents[1] / "libreria" / "PYTHON" / "package_manager.py"


def _cargar(monkeypatch):
    registros = []
    monkeypatch.setattr(builtins, "register_function", lambda *a, **k: registros.append(a), raising=False)
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, "", ""))
    spec = importlib.util.spec_from_file_location("package_manager_test", RUTA)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, registros


def test_librerias_devuelve_cabecera_y_filas(monkeypatch):
    mod, _ = _cargar(monkeypatch)
    r = mod.Librerias()
    assert r[0] == ["Paquete", "Version", "Ruta"]
    assert len(r) > 1
    assert all(len(f) == 3 for f in r)
    assert "pytest" in [f[0].lower() for f in r[1:]]


def test_librerias_se_registra_sin_parametros(monkeypatch):
    _, registros = _cargar(monkeypatch)
    reg = [a for a in registros if a[0] == "Librerias"]
    assert len(reg) == 1
    assert reg[0][2] == "Sistema y utilidades"
    assert reg[0][3] == []