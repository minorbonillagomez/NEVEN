"""El modo SQL del editor de Run Script manda la consulta a /api/query (check jsdom en tests/js)."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

CHECK = Path(__file__).resolve().parent / "js" / "script_sql_mode_check.js"
JSDOM = Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "jsdom"


@pytest.mark.skipif(not shutil.which("node"), reason="node no esta en el PATH")
@pytest.mark.skipif(not JSDOM.exists(), reason="jsdom no esta instalado (npm global)")
def test_ejemplo_sql_deja_modo_sql_y_consulta_a_api_query():
    r = subprocess.run(["node", str(CHECK)], capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]
