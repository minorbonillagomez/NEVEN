"""B-08: una sola copia versionada de neven_http_server.py.

Antes habia tres (src/startup, src/TaskPane, src/ControlPython/startup) y un
cambio en una sola dejaba el comportamiento dependiendo de cual se ejecutara.
Ahora existe solo src/startup/neven_http_server.py. Aqui se comprueba que:

1. git solo versiona esa copia.
2. Los puntos de arranque la resuelven por ``sys.path`` (no una copia vieja).
3. ``start_studio.py`` la busca en ``..\\startup``.
4. ``Build-Setup.ps1`` empaqueta el servidor desde ``startup\\`` y no desde TaskPane.
5. ``Remove-LegacyTaskPaneServer`` (instalador) retira la copia heredada de una
   instalacion existente con respaldo verificado por SHA-256.

No hace falta R, Julia ni Python embebido (INV-TEST-03). Los casos de git y de
PowerShell se saltan si ``git`` o ``powershell.exe`` no estan en el PATH.
"""
import datetime
import hashlib
import importlib.machinery
import importlib.util
import os
import re
import shutil
import subprocess
import tempfile

import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("NEVEN_LOG_DIR", tempfile.mkdtemp(prefix="neven_test_log_"))
_POWERSHELL = shutil.which("powershell.exe")
_GIT = shutil.which("git")
_CANONICAL = os.path.join(_SRC, "startup", "neven_http_server.py")


def _read(*parts):
    with open(os.path.join(_SRC, *parts), encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# 1. Una sola copia versionada
@pytest.mark.skipif(_GIT is None, reason="git no esta en el PATH")
def test_only_one_versioned_copy_of_the_server():
    out = subprocess.run(
        [_GIT, "-C", _SRC, "ls-files", "--full-name", "*neven_http_server.py"],
        capture_output=True, text=True, check=True,
    ).stdout.split()
    assert out == ["src/startup/neven_http_server.py"], out
    assert os.path.isfile(_CANONICAL)


# 2. Los arranques resuelven a src/startup
def test_start_http_server_and_studio_server_put_startup_on_the_path():
    for name in ("start_http_server.py", "neven_studio_server.py"):
        source = _read("TaskPane", name)
        assert '"startup"' in source, name
    studio_server = _read("TaskPane", "neven_studio_server.py")
    # startup\ se inserta despues de ControlPython\startup: queda primero en sys.path
    assert studio_server.index('"ControlPython", "startup"') < studio_server.index('"..", "startup"')


def test_import_resolves_to_the_canonical_copy(monkeypatch):
    import sys
    paths = [
        os.path.join(_SRC, "TaskPane"),
        os.path.join(_SRC, "ControlPython", "startup"),
        os.path.join(_SRC, "startup"),
    ]
    monkeypatch.setattr(sys, "path", list(reversed(paths)) + list(sys.path))
    spec = importlib.machinery.PathFinder.find_spec("neven_http_server", sys.path)
    assert spec is not None
    assert os.path.normcase(os.path.realpath(spec.origin)) == os.path.normcase(os.path.realpath(_CANONICAL))


# 3. start_studio.py
def test_start_studio_looks_for_the_server_in_startup_only():
    source = _read("TaskPane", "start_studio.py")
    start = source.index("_http_candidates = [")
    block = source[start:source.index("]", start)]
    assert '"..", "startup"' in block
    assert "ControlPython" not in block
    # los modulos hermanos del repo van al final de sys.path
    assert "sys.path.append(_repo_siblings)" in source


# 4. Build-Setup.ps1
def test_build_setup_packages_the_server_from_startup():
    lines = _read("Install", "Build-Setup.ps1").splitlines()
    sync_dirs = [i for i, ln in enumerate(lines)
                 if ln.lstrip().startswith("Sync-Dir") and "'TaskPane'" in ln
                 and "'startup'" in ln]
    sync_server = [i for i, ln in enumerate(lines)
                   if ln.lstrip().startswith("Sync-File")
                   and "startup\\neven_http_server.py" in ln
                   and "'TaskPane" not in ln]
    assert sync_dirs and len(sync_server) == 1
    assert sync_server[0] > max(sync_dirs)
    for ln in lines:
        if ln.lstrip().startswith("Sync-"):
            assert "TaskPane\\neven_http_server.py" not in ln


# 5. Remove-LegacyTaskPaneServer
def _extract_function():
    source = _read("Install", "Install-NEVEN.ps1")
    match = re.search(r"^function Remove-LegacyTaskPaneServer \{.*?^\}\r?$", source,
                      re.S | re.M)
    assert match, "Remove-LegacyTaskPaneServer no esta en Install-NEVEN.ps1"
    return match.group(0)


def _run_function(target_dir, tmp_path):
    script = tmp_path / "run_legacy.ps1"
    script.write_text(
        "$ErrorActionPreference = 'Stop'\n"
        "function Write-Log { param([string]$Message, [string]$Level = 'INFO') "
        "Write-Output \"[$Level] $Message\" }\n"
        + _extract_function() + "\n"
        "Remove-LegacyTaskPaneServer -TargetDir '" + str(target_dir) + "'\n",
        encoding="utf-8",
    )
    return subprocess.run(
        [_POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
         "-File", str(script)],
        capture_output=True, text=True, timeout=120,
    )


def _install_tree(tmp_path, with_legacy=True):
    target = tmp_path / "NEVEN"
    (target / "taskpane").mkdir(parents=True)
    (target / "startup").mkdir()
    (target / "taskpane" / "taskpane.html").write_text("<html></html>", encoding="utf-8")
    (target / "startup" / "neven_http_server.py").write_text("# canonical\n", encoding="utf-8")
    legacy = target / "taskpane" / "neven_http_server.py"
    if with_legacy:
        legacy.write_text("# legacy copy\n", encoding="utf-8")
    return target, legacy


def _backups(tmp_path):
    return sorted(p for p in tmp_path.iterdir() if p.name.startswith("NEVEN_backup_"))


@pytest.mark.skipif(_POWERSHELL is None, reason="powershell.exe no esta en el PATH")
def test_legacy_retire_does_nothing_without_the_file(tmp_path):
    target, legacy = _install_tree(tmp_path, with_legacy=False)
    result = _run_function(target, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert _backups(tmp_path) == []
    assert (target / "taskpane" / "taskpane.html").exists()


@pytest.mark.skipif(_POWERSHELL is None, reason="powershell.exe no esta en el PATH")
def test_legacy_retire_backs_up_then_removes(tmp_path):
    target, legacy = _install_tree(tmp_path)
    digest = _sha256(legacy)
    result = _run_function(target, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    backups = _backups(tmp_path)
    assert len(backups) == 1
    assert re.fullmatch(r"NEVEN_backup_\d{8}-\d{4}", backups[0].name)
    saved = backups[0] / "taskpane" / "neven_http_server.py"
    assert saved.is_file() and _sha256(saved) == digest
    assert not legacy.exists()


@pytest.mark.skipif(_POWERSHELL is None, reason="powershell.exe no esta en el PATH")
def test_legacy_retire_never_reuses_an_existing_backup_folder(tmp_path):
    target, legacy = _install_tree(tmp_path)
    now = datetime.datetime.now()
    existing = []
    for delta in (0, 1):  # el minuto actual y el siguiente, por si cambia durante la prueba
        stamp = (now + datetime.timedelta(minutes=delta)).strftime("%Y%m%d-%H%M")
        folder = tmp_path / ("NEVEN_backup_" + stamp)
        folder.mkdir()
        (folder / "keep.txt").write_text("previous backup", encoding="utf-8")
        existing.append(folder)
    result = _run_function(target, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    created = [p for p in _backups(tmp_path) if p not in existing]
    assert len(created) == 1 and created[0].name.endswith("-2")
    assert (created[0] / "taskpane" / "neven_http_server.py").is_file()
    for folder in existing:
        assert (folder / "keep.txt").read_text(encoding="utf-8") == "previous backup"
        assert not (folder / "taskpane").exists()
    assert not legacy.exists()


@pytest.mark.skipif(_POWERSHELL is None, reason="powershell.exe no esta en el PATH")
def test_legacy_retire_leaves_other_files_alone(tmp_path):
    target, legacy = _install_tree(tmp_path)
    others = {
        target / "taskpane" / "taskpane.html": _sha256(target / "taskpane" / "taskpane.html"),
        target / "startup" / "neven_http_server.py": _sha256(target / "startup" / "neven_http_server.py"),
    }
    result = _run_function(target, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    for path, digest in others.items():
        assert path.is_file() and _sha256(path) == digest
