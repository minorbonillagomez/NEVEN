"""Comportamiento de ``Install/Repair-NEVENTaskPane.ps1`` sin tocar el registro real.
El script enruta todo acceso al registro por funciones ``Reg-*``. Aqui un arnes de
PowerShell carga el script (dot-source), las sustituye por un almacen en memoria y
corre los escenarios contra un ``InstallDir`` falso en ``tmp_path``. El registro
real y ``C:\\NEVEN`` no se leen ni se escriben (``INV-TEST-03``).
Se salta si no hay ``powershell.exe`` en el PATH.
"""
import json
import os
import re
import shutil
import subprocess
import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCRIPT = os.path.join(_SRC, "Install", "Repair-NEVENTaskPane.ps1")
_CANONICAL = os.path.join(_SRC, "TaskPane", "manifest.xml")
_POWERSHELL = shutil.which("powershell.exe")

STUDIO_ID = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
AI_ID = "b9c8d7e6-f5a4-3210-9876-fedcba654321"
ROOT = r"HKCU:\Software\NEVENTest\WEF"
DEV = ROOT + r"\Developer"
CATS = ROOT + r"\TrustedCatalogs"
LEGACY_CAT = CATS + r"\{NEVEN-STUDIO-CATALOG}"
ID_KEY = DEV + "\\" + STUDIO_ID

pytestmark = pytest.mark.skipif(_POWERSHELL is None, reason="powershell.exe no esta disponible")

_HARNESS = r"""
$ErrorActionPreference = 'Stop'
. '__SCRIPT__'
$cfg = Get-Content -Raw -LiteralPath '__CFG__' | ConvertFrom-Json
$global:Store = @{}
function K([string]$p) { return $p.ToLower().TrimEnd('\') }
function Ensure-Key([string]$p) {
    $parts = $p.TrimEnd('\').Split('\')
    $acc = $parts[0]
    for ($i = 1; $i -lt $parts.Count; $i++) {
        $acc = $acc + '\' + $parts[$i]
        $k = K $acc
        if (-not $global:Store.ContainsKey($k)) {
            $global:Store[$k] = [pscustomobject]@{ Path = $acc; Vals = [ordered]@{} }
        }
    }
}
function Reg-KeyExists([string]$Path) { return $global:Store.ContainsKey((K $Path)) }
function Reg-GetValues([string]$Path) {
    $r = [ordered]@{}
    $k = K $Path
    if ($global:Store.ContainsKey($k)) {
        foreach ($n in @($global:Store[$k].Vals.Keys)) { $r[$n] = $global:Store[$k].Vals[$n] }
    }
    return $r
}
function Reg-GetSubKeyNames([string]$Path) {
    $k = (K $Path) + '\'
    $o = @()
    foreach ($e in @($global:Store.Keys)) {
        if ($e.StartsWith($k) -and $e.Substring($k.Length).IndexOf('\') -lt 0) {
            $o += (Split-Path -Leaf $global:Store[$e].Path)
        }
    }
    return $o
}
function Reg-SetValue([string]$Path, [string]$Name, [string]$Data) {
    Ensure-Key $Path
    $global:Store[(K $Path)].Vals[$Name] = $Data
}
function Reg-RemoveValue([string]$Path, [string]$Name) {
    $global:Store[(K $Path)].Vals.Remove($Name)
}
function Reg-RemoveKey([string]$Path) {
    $k = K $Path
    foreach ($e in @($global:Store.Keys)) {
        if ($e -eq $k -or $e.StartsWith($k + '\')) { $global:Store.Remove($e) }
    }
}
function Reg-Export([string]$Path, [string]$File) {
    if ($cfg.failExport) { return $false }
    $k = K $Path
    $lines = @()
    foreach ($e in @($global:Store.Keys | Sort-Object)) {
        if ($e -eq $k -or $e.StartsWith($k + '\')) {
            $lines += '[' + $global:Store[$e].Path + ']'
            foreach ($n in $global:Store[$e].Vals.Keys) { $lines += ($n + '=' + $global:Store[$e].Vals[$n]) }
        }
    }
    [System.IO.File]::WriteAllLines($File, [string[]]$lines)
    return $true
}
function Dump-Store {
    $o = [ordered]@{}
    $all = @($global:Store.Keys | Sort-Object)
    foreach ($e in $all) {
        $hasChild = @($all | Where-Object { $_.StartsWith($e + '\') }).Count -gt 0
        if ($global:Store[$e].Vals.Count -eq 0 -and $hasChild) { continue }
        $o[$global:Store[$e].Path] = $global:Store[$e].Vals
    }
    return $o
}
foreach ($p in $cfg.state.PSObject.Properties) {
    Ensure-Key $p.Name
    foreach ($v in $p.Value.PSObject.Properties) { $global:Store[(K $p.Name)].Vals[$v.Name] = [string]$v.Value }
}
$results = @()
foreach ($s in $cfg.steps) {
    $a = @{ InstallDir = $cfg.installDir; RegistryRoot = $cfg.registryRoot }
    if ($s.manifestSource) { $a.ManifestSource = $s.manifestSource }
    if ($s.backupRoot) { $a.BackupRoot = $s.backupRoot }
    if ($s.apply) { $a.Apply = $true }
    if ($s.uninstall) { $a.Uninstall = $true }
    $out = Invoke-Repair @a 6>&1
    $code = -1
    $text = @()
    foreach ($x in @($out)) { if ($x -is [int]) { $code = $x } else { $text += [string]$x } }
    $results += [pscustomobject]@{ code = $code; output = ($text -join "`n"); store = (Dump-Store) }
}
Write-Output ('@@JSON@@' + (ConvertTo-Json -InputObject @($results) -Depth 6 -Compress))
"""


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def _tree(base):
    out = {}
    for dp, _dn, fn in os.walk(base):
        for f in fn:
            full = os.path.join(dp, f)
            out[os.path.relpath(full, base)] = _read(full)
    return out


def _legacy_manifest():
    return _read(_CANONICAL).replace("https://localhost:5555", "http://localhost:5555")


def _ai_manifest():
    return _read(_CANONICAL).replace(STUDIO_ID, AI_ID)


def _build_install(tmp_path, with_legacy=True):
    inst = str(tmp_path / "NEVEN")
    _write(os.path.join(inst, "manifest.xml"), _read(_CANONICAL))
    if with_legacy:
        _write(os.path.join(inst, "taskpane", "manifest.xml"), _legacy_manifest())
        _write(os.path.join(inst, "taskpane", "taskpane.html"), "<html></html>")
        _write(os.path.join(inst, "catalog", "manifest.xml"), _read(_CANONICAL))
        _write(os.path.join(inst, "catalog", "manifest-ai.xml"), _ai_manifest())
        _write(os.path.join(inst, "manifest-share", "manifest.xml"), _read(_CANONICAL))
    return inst


def _author_state(inst):
    drive = os.path.splitdrive(inst)[0][:1]
    rest = os.path.splitdrive(inst)[1]
    return {
        DEV: {
            "NEVENStudio": os.path.join(inst, "manifest.xml"),  # legacy name found on the author machine
            "BUKLO": r"C:\other\buklo\manifest.xml",
        },
        ID_KEY: {
            "Manifest": "file:///" + os.path.join(inst, "taskpane", "manifest.xml").replace("\\", "/"),
            "Status": "1",
        },
        LEGACY_CAT: {"Url": r"\\localhost\C$\NEVEN\catalog", "Flags": "1"},
        CATS + r"\{D062EE4B-05E2-4580-9AB0-9676A11E83E6}": {
            "Url": "\\\\localhost\\" + drive + "$" + rest + "\\manifest-share", "Flags": "1"},
        CATS + r"\{D895C21F-16D2-4455-A85E-6A5B2677757F}": {"Url": r"\\corp\share\addins", "Flags": "0"},
    }


def _run(tmp_path, inst, state, steps, fail_export=False):
    cfg = {
        "installDir": inst,
        "registryRoot": ROOT,
        "state": state,
        "steps": steps,
        "failExport": fail_export,
    }
    cfg_path = str(tmp_path / "cfg.json")
    harness_path = str(tmp_path / "harness.ps1")
    _write(cfg_path, json.dumps(cfg))
    _write(harness_path, _HARNESS.replace("__SCRIPT__", _SCRIPT).replace("__CFG__", cfg_path))
    proc = subprocess.run(
        [_POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", harness_path],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
    )
    match = re.search(r"@@JSON@@(.*)", proc.stdout)
    assert match, proc.stdout + proc.stderr
    return json.loads(match.group(1))


def test_dryrun_changes_nothing_and_lists_the_plan(tmp_path):
    inst = _build_install(tmp_path)
    state = _author_state(inst)
    before_files = _tree(inst)
    backup = str(tmp_path / "backup")
    res = _run(tmp_path, inst, state, [{"apply": False, "backupRoot": backup}])[0]
    assert res["store"] == state
    assert _tree(inst) == before_files
    assert not os.path.exists(backup)
    out = res["output"]
    assert "DRY-RUN" in out
    assert "[REMOVEKEY] " + ID_KEY in out
    assert "[REMOVEKEY] " + LEGACY_CAT in out
    assert "[SETVALUE] " + DEV + " [" + STUDIO_ID + "]" in out
    assert "[REMOVEVALUE] " + DEV + " [NEVENStudio]" in out
    for rel in ("taskpane\\manifest.xml", "catalog\\manifest.xml", "manifest-share\\manifest.xml"):
        assert "[REMOVEFILE] " + os.path.join(inst, rel) in out
    assert "BUKLO" not in out
    assert "manifest-ai.xml" not in out
    assert "{D062EE4B-05E2-4580-9AB0-9676A11E83E6}" in out  # solo aviso
    assert "[REMOVEKEY] " + CATS + r"\{D062EE4B" not in out
    assert res["code"] == 1, out  # the Id-named value is not registered yet


def test_apply_cleans_legacy_and_keeps_foreign_entries(tmp_path):
    inst = _build_install(tmp_path)
    state = _author_state(inst)
    backup = str(tmp_path / "backup")
    res = _run(tmp_path, inst, state, [{"apply": True, "backupRoot": backup}])[0]
    assert res["code"] == 0, res["output"]
    store = {k.lower(): v for k, v in res["store"].items()}
    assert ID_KEY.lower() not in store
    assert LEGACY_CAT.lower() not in store
    assert store[DEV.lower()][STUDIO_ID] == os.path.join(inst, "manifest.xml")
    assert "NEVENStudio" not in store[DEV.lower()]
    assert store[DEV.lower()]["BUKLO"] == r"C:\other\buklo\manifest.xml"
    assert (CATS + r"\{D062EE4B-05E2-4580-9AB0-9676A11E83E6}").lower() in store
    assert (CATS + r"\{D895C21F-16D2-4455-A85E-6A5B2677757F}").lower() in store
    assert not os.path.exists(os.path.join(inst, "taskpane", "manifest.xml"))
    assert os.path.exists(os.path.join(inst, "taskpane", "taskpane.html"))
    assert not os.path.exists(os.path.join(inst, "catalog", "manifest.xml"))
    assert os.path.exists(os.path.join(inst, "catalog", "manifest-ai.xml"))
    assert not os.path.exists(os.path.join(inst, "manifest-share"))
    assert os.path.exists(os.path.join(inst, "manifest.xml"))
    # copias de seguridad
    assert os.path.isfile(os.path.join(backup, "Developer.reg"))
    assert os.path.isfile(os.path.join(backup, "TrustedCatalogs.reg"))
    assert "NEVEN-STUDIO-CATALOG" in _read(os.path.join(backup, "TrustedCatalogs.reg"))
    assert _read(os.path.join(backup, "files", "taskpane", "manifest.xml")) == _legacy_manifest()
    assert os.path.isfile(os.path.join(backup, "files", "catalog", "manifest.xml"))
    assert "[OK]   VersionOverrides present" in res["output"]
    assert "[WARN] SourceLocation" not in res["output"]


def test_apply_twice_is_idempotent(tmp_path):
    inst = _build_install(tmp_path)
    state = _author_state(inst)
    steps = [
        {"apply": True, "backupRoot": str(tmp_path / "b1")},
        {"apply": True, "backupRoot": str(tmp_path / "b2")},
    ]
    first, second = _run(tmp_path, inst, state, steps)
    assert first["code"] == 0 and second["code"] == 0
    assert "nothing to change" in second["output"].lower() or "[REMOVE" not in second["output"]
    assert "[SETVALUE]" not in second["output"]
    assert not os.path.exists(str(tmp_path / "b2"))
    assert second["store"] == first["store"]


def test_fresh_install_creates_only_the_value(tmp_path):
    inst = _build_install(tmp_path, with_legacy=False)
    res = _run(tmp_path, inst, {}, [{"apply": True, "backupRoot": str(tmp_path / "b")}])[0]
    assert res["code"] == 0, res["output"]
    assert res["store"] == {DEV: {STUDIO_ID: os.path.join(inst, "manifest.xml")}}


def test_manifest_source_replaces_stale_manifest(tmp_path):
    inst = _build_install(tmp_path, with_legacy=False)
    _write(os.path.join(inst, "manifest.xml"), _legacy_manifest())
    backup = str(tmp_path / "b")
    res = _run(tmp_path, inst, {}, [{"apply": True, "backupRoot": backup, "manifestSource": _CANONICAL}])[0]
    assert res["code"] == 0, res["output"]
    assert _read(os.path.join(inst, "manifest.xml")) == _read(_CANONICAL)
    assert _read(os.path.join(backup, "files", "manifest.xml")) == _legacy_manifest()


def test_id_subkey_pointing_elsewhere_is_kept(tmp_path):
    inst = _build_install(tmp_path, with_legacy=False)
    state = {
        DEV: {STUDIO_ID: os.path.join(inst, "manifest.xml")},
        ID_KEY: {"Manifest": r"D:\somewhere\else\manifest.xml", "Status": "1"},
    }
    res = _run(tmp_path, inst, state, [{"apply": True, "backupRoot": str(tmp_path / "b")}])[0]
    assert res["store"][ID_KEY]["Manifest"] == r"D:\somewhere\else\manifest.xml"
    assert "kept" in res["output"]


def test_uninstall_removes_only_what_neven_created(tmp_path):
    inst = _build_install(tmp_path, with_legacy=False)
    state = {DEV: {STUDIO_ID: os.path.join(inst, "manifest.xml"), "NEVENStudio": os.path.join(inst, "manifest.xml"), "BUKLO": r"C:\o\m.xml"}}
    res = _run(tmp_path, inst, state, [{"apply": True, "uninstall": True, "backupRoot": str(tmp_path / "b")}])[0]
    assert res["code"] == 0, res["output"]
    assert res["store"] == {DEV: {"BUKLO": r"C:\o\m.xml"}}
    assert os.path.exists(os.path.join(inst, "manifest.xml"))
    # un valor con el Id que apunta a otro sitio no es nuestro
    state2 = {DEV: {STUDIO_ID: r"D:\other\manifest.xml"}}
    res2 = _run(tmp_path, inst, state2, [{"apply": True, "uninstall": True, "backupRoot": str(tmp_path / "b2")}])[0]
    assert res2["store"] == state2


def _break(text, kind):
    if kind == "http_appdomain":
        return text.replace("<AppDomains>", "<AppDomains>\r\n    <AppDomain>http://localhost:5555</AppDomain>", 1)
    if kind == "http_source":
        return text.replace('SourceLocation DefaultValue="https://', 'SourceLocation DefaultValue="http://', 1)
    if kind == "no_overrides":
        return re.sub(r"<VersionOverrides.*?</VersionOverrides>", "", text, flags=re.S)
    if kind == "wrong_id":
        return text.replace(STUDIO_ID, AI_ID)
    raise AssertionError(kind)


@pytest.mark.parametrize("kind", ["missing", "http_appdomain", "http_source", "no_overrides", "wrong_id"])
def test_verification_fails_with_exit_1(tmp_path, kind):
    inst = _build_install(tmp_path, with_legacy=False)
    manifest = os.path.join(inst, "manifest.xml")
    if kind == "missing":
        os.remove(manifest)
        state = {DEV: {STUDIO_ID: manifest}}
    else:
        _write(manifest, _break(_read(_CANONICAL), kind))
        state = {DEV: {STUDIO_ID: manifest}}
    res = _run(tmp_path, inst, state, [{"apply": False}])[0]
    assert res["code"] == 1, res["output"]
    assert "[WARN]" in res["output"]


def test_verification_passes_for_canonical_manifest(tmp_path):
    inst = _build_install(tmp_path, with_legacy=False)
    state = {DEV: {STUDIO_ID: os.path.join(inst, "manifest.xml")}}
    res = _run(tmp_path, inst, state, [{"apply": False}])[0]
    assert res["code"] == 0, res["output"]
    assert "VersionOverrides present" in res["output"]


def test_backup_failure_aborts_before_any_change(tmp_path):
    inst = _build_install(tmp_path)
    state = _author_state(inst)
    before_files = _tree(inst)
    res = _run(tmp_path, inst, state, [{"apply": True, "backupRoot": str(tmp_path / "b")}], fail_export=True)[0]
    assert res["code"] == 2, res["output"]
    assert res["store"] == state
    assert _tree(inst) == before_files


def test_apply_and_dryrun_together_exit_2(tmp_path):
    proc = subprocess.run(
        [_POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", _SCRIPT,
         "-Apply", "-DryRun", "-InstallDir", str(tmp_path / "x"), "-RegistryRoot", ROOT],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 2, proc.stdout + proc.stderr


def test_legacy_named_value_is_not_enough(tmp_path):
    """A value named NEVENStudio alone (the failing state) must be migrated to the Id-named value."""
    inst = _build_install(tmp_path, with_legacy=False)
    state = {DEV: {"NEVENStudio": os.path.join(inst, "manifest.xml")}}
    res = _run(tmp_path, inst, state, [{"apply": False}])[0]
    assert res["code"] == 1, res["output"]
    assert "[SETVALUE]" in res["output"] and "[REMOVEVALUE]" in res["output"]
    res = _run(tmp_path, inst, state, [{"apply": True, "backupRoot": str(tmp_path / "b")}])[0]
    assert res["code"] == 0, res["output"]
    assert res["store"] == {DEV: {STUDIO_ID: os.path.join(inst, "manifest.xml")}}
