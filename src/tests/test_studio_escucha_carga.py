"""La escucha de la hoja refleja ediciones seguidas, unbind() da de baja los manejadores y el error de /api/load llega al panel (check jsdom en tests/js)."""
import os
import shutil
import subprocess
from pathlib import Path
import pytest
CHECK = Path(__file__).resolve().parent / "js" / "studio_escucha_carga_check.js"
JSDOM = Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "jsdom"
@pytest.mark.skipif(not shutil.which("node"), reason="node no esta en el PATH")
@pytest.mark.skipif(not JSDOM.exists(), reason="jsdom no esta instalado (npm global)")
def test_escucha_ediciones_seguidas_unbind_y_error_de_carga():
    r = subprocess.run(["node", str(CHECK)], capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]