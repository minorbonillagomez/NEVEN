"""Hook PreToolUse .kiro/hooks/validate-before-run.ps1: decision para comandos de alto riesgo,
silencio para comandos inofensivos, falla abierta (exit 0) con entrada rota o rutas ausentes,
y ninguna ruta del layout anterior (NEVEN\\NEVEN\\)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
HOOK = REPO / ".kiro" / "hooks" / "validate-before-run.ps1"
POWERSHELL = shutil.which("powershell")

pytestmark = pytest.mark.skipif(POWERSHELL is None or not HOOK.exists(), reason="requiere powershell y el hook")


def run_hook(stdin_text, hook=HOOK):
    p = subprocess.run(
        [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(hook)],
        input=stdin_text, capture_output=True, text=True, timeout=60,
    )
    return p.returncode, p.stdout.strip()


def payload(command, tool="execute_pwsh"):
    return json.dumps({"toolName": tool, "toolInput": {"command": command}})


def test_deploy_r_pide_confirmacion():
    code, out = run_hook(payload(r"[System.IO.File]::Copy($src, 'C:\NEVEN\functions\x.R', $true)"))
    assert code == 0
    assert json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_formato_snake_case_tambien_pide_confirmacion():
    body = json.dumps({"tool_name": "execute_pwsh", "tool_input": {"command": "git reset --hard HEAD~1"}})
    code, out = run_hook(body)
    assert code == 0
    assert json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_ribbon_pide_confirmacion_y_encuentra_archivos():
    code, out = run_hook(payload("msbuild NEVENRibbon.vcxproj"))
    assert code == 0
    reason = json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"]
    assert "INV-RIBBON-01" in reason
    assert "ribbon_connect.h" in reason and "ribbon_ui.xml es XML valido" in reason


def test_comando_inofensivo_sin_salida():
    assert run_hook(payload("Get-ChildItem .")) == (0, "")


@pytest.mark.parametrize("stdin_text", ["", "no es json", "{}", json.dumps({"toolName": "otra"})])
def test_entrada_rota_falla_abierto(stdin_text):
    assert run_hook(stdin_text) == (0, "")


def test_sin_archivos_de_entrada_no_bloquea(tmp_path):
    # Copia el hook a un arbol sin src\: debe seguir devolviendo exit 0 (con "ask" para el Ribbon)
    hooks = tmp_path / ".kiro" / "hooks"
    hooks.mkdir(parents=True)
    copy = hooks / HOOK.name
    shutil.copy(HOOK, copy)
    code, out = run_hook(payload("msbuild NEVENRibbon.vcxproj"), hook=copy)
    assert code == 0
    assert json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_sin_rutas_del_layout_anterior():
    text = HOOK.read_text(encoding="utf-8")
    assert not re.search(r"NEVEN\\NEVEN\\", text)
    assert text.isascii()
    for rel in re.findall(r'"(src\\[^"]+)"', text):
        if rel.startswith("src\\Build"):  # artefacto de build, no versionado
            continue
        assert (REPO / rel).exists(), rel
