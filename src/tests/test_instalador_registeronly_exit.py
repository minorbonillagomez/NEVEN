# NEVEN - G20: el codigo de salida de Install-NEVEN.ps1 -RegisterOnly refleja el registro y la verificacion, y
# el .exe (NEVEN-Setup.nsi) trata un codigo distinto de 0 como fallo. No ejecuta el instalador: extrae el bloque
# `if ($RegisterOnly) { ... }` del script con el parser de PowerShell y lo corre contra funciones de sustitucion,
# en un directorio temporal, sin tocar el registro, Excel ni C:\NEVEN.
import os
import re
import shutil
import subprocess

import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_INSTALL = os.path.join(_SRC, "Install")
_POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")
_SIN_POWERSHELL = pytest.mark.skipif(_POWERSHELL is None, reason="powershell no esta disponible")

_HARNESS = r'''
$ErrorActionPreference = 'Stop'
$tokens = $null; $errs = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($env:NEVEN_TEST_SCRIPT, [ref]$tokens, [ref]$errs)
$blk = $ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.IfStatementAst] -and
    $n.Clauses[0].Item1.Extent.Text -eq '$RegisterOnly' }, $true) | Select-Object -First 1
if (-not $blk) { Write-Output 'NO-BLOCK'; exit 90 }
$InstallDir = $env:NEVEN_TEST_DIR
$RegisterOnly = $true
$Silent = $true
$script:HasWarnings = $false
$script:RegisterResult = ($env:NEVEN_TEST_REGISTER -eq '1')
$script:VerifyResult = ($env:NEVEN_TEST_VERIFY -eq '1')
function Exit-Installer { param([int]$Code = 0) exit $Code }
function Write-Log { param($Message, $Level) }
function Initialize-LogFile { param($Path) }
function Close-LogFile { }
function Find-R { [PSCustomObject]@{ Found = $false } }
function Find-Julia { [PSCustomObject]@{ Found = $false } }
function Find-Python { [PSCustomObject]@{ Found = $false } }
function Find-LMStudio { [PSCustomObject]@{ Found = $false } }
function Find-ExcelVersions { @('16.0') }
function Find-ExistingInstall { param($TargetPath) $null }
function Show-PreflightSummary { param($RInfoRef, $JuliaInfoRef, $PythonInfoRef, $ExcelVersions, $ExistingInstall) }
function Restore-UserConfigFromBackup { param($ConfigPath, $BackupPath) $false }
function Update-NEVENConfig { param($ConfigPath, $InstallDir, $RInfo, $JuliaInfo, $PythonInfo, $LMStudioInfo, $IsUpdate) }
function Show-EngineSummary { param($RInfo, $JuliaInfo, $PythonInfo) }
function Remove-Item { param([Parameter(ValueFromRemainingArguments)]$Rest) }
function Register-XLL { param($XllPath, $ExcelVersions) return $script:RegisterResult }
function Install-TaskPaneCert { param($TargetDir) }
function Write-RPackagesNotice { }
function Write-JuliaPackagesNotice { }
function Write-PythonPackagesNotice { param($PythonExePath) }
function Write-AudiobookNotice { param($PythonExePath) }
function Test-Installation { param($TargetDir, $ExcelVersions, $RInfo, $JuliaInfo, $PythonInfo)
    [PSCustomObject]@{ AllPassed = $script:VerifyResult; Results = @() } }
function Show-InstallationResult { param($VerificationResult, $TargetDir, $LogPath, $RInfo, $JuliaInfo, $PythonInfo) }
Invoke-Expression $blk.Extent.Text
exit 91
'''


def _leer(nombre):
    with open(os.path.join(_INSTALL, nombre), encoding="utf-8-sig") as fh:
        return fh.read()


def _registeronly(tmp_path, registro_ok, verificacion_ok):
    dest = tmp_path / "inst"
    dest.mkdir()
    (dest / "neven-config.json").write_text("{}", encoding="utf-8")
    (dest / "NEVEN64.xll").write_bytes(b"x")
    harness = tmp_path / "harness.ps1"
    harness.write_text(_HARNESS, encoding="utf-8")
    env = dict(os.environ,
               NEVEN_TEST_SCRIPT=os.path.join(_INSTALL, "Install-NEVEN.ps1"),
               NEVEN_TEST_DIR=str(dest),
               NEVEN_TEST_REGISTER="1" if registro_ok else "0",
               NEVEN_TEST_VERIFY="1" if verificacion_ok else "0")
    res = subprocess.run([_POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(harness)],
                         capture_output=True, text=True, timeout=120, env=env, stdin=subprocess.DEVNULL)
    return res


@_SIN_POWERSHELL
def test_registeronly_sale_0_si_registro_y_verificacion_pasan(tmp_path):
    res = _registeronly(tmp_path, True, True)
    assert res.returncode == 0, res.stdout[-1500:] + res.stderr[-1500:]


@_SIN_POWERSHELL
def test_registeronly_sale_distinto_de_0_si_falla_el_registro(tmp_path):
    res = _registeronly(tmp_path, False, True)
    assert res.returncode not in (0, 90, 91), res.stdout[-1500:] + res.stderr[-1500:]


@_SIN_POWERSHELL
def test_registeronly_sale_distinto_de_0_si_falla_la_verificacion(tmp_path):
    res = _registeronly(tmp_path, True, False)
    assert res.returncode not in (0, 90, 91), res.stdout[-1500:] + res.stderr[-1500:]


def test_el_exe_trata_un_codigo_distinto_de_0_tras_registeronly_como_fallo():
    nsi = _leer("NEVEN-Setup.nsi")
    ini = nsi.index("-RegisterOnly -Silent -InstallDir")
    tramo = nsi[ini: ini + 3000]
    assert re.search(r"Pop \$0\s", tramo)
    assert re.search(r'StrCmp \$0 "0" engine_detection_done', tramo), "el .exe debe saltar el aviso solo con codigo 0"
    assert re.search(r"MessageBox MB_OK\|MB_ICONEXCLAMATION \"El registro de NEVEN en Excel no se completo", tramo)
