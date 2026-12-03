$ErrorActionPreference = 'Stop'
$installDir = 'f:\ANTIGRAVITY\2026\NEVEN\.worktrees\harden-instdir-acl\src\Install'

# 1. Los dos ficheros fuente siguen siendo PowerShell valido.
foreach ($name in @('Install-NEVEN.ps1', 'Uninstall-NEVEN.ps1', 'Set-InstallPermissions.ps1', 'Check-NSISSyntax.ps1')) {
    $errors = $null
    [System.Management.Automation.Language.Parser]::ParseFile((Join-Path $installDir $name), [ref]$null, [ref]$errors) | Out-Null
    if ($errors -and $errors.Count -gt 0) {
        Write-Host "FAIL: $name"
        $errors | ForEach-Object { Write-Host "  $($_.Extent.StartLineNumber): $($_.Message)" }
        exit 1
    }
    Write-Host "OK parse: $name"
}

# 2. El desinstalador que genera New-Uninstaller tambien tiene que parsear.
$errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile((Join-Path $installDir 'Install-NEVEN.ps1'), [ref]$null, [ref]$errors)
$fn = $ast.FindAll({ $args[0] -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $args[0].Name -eq 'New-Uninstaller' }, $true)
if (-not $fn) { Write-Host 'FAIL: New-Uninstaller no encontrada'; exit 1 }

function Write-Log { param([string]$Message, [string]$Level = 'INFO') }
Invoke-Expression $fn[0].Extent.Text

$work = Join-Path $env:TEMP ('neven-uninst-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
New-Item -ItemType Directory -Path $work -Force | Out-Null
try {
    New-Uninstaller -TargetDir $work -ExcelVersions @('16.0')
    $generated = Join-Path $work 'Uninstall-NEVEN.ps1'
    if (-not (Test-Path $generated)) { Write-Host 'FAIL: no se genero el desinstalador'; exit 1 }
    $errors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($generated, [ref]$null, [ref]$errors) | Out-Null
    if ($errors -and $errors.Count -gt 0) {
        Write-Host 'FAIL: el desinstalador generado no parsea'
        $errors | ForEach-Object { Write-Host "  $($_.Extent.StartLineNumber): $($_.Message)" }
        exit 1
    }
    Write-Host 'OK parse: Uninstall-NEVEN.ps1 generado por New-Uninstaller'
    $text = Get-Content $generated -Raw
    foreach ($needle in @('$IsElevated', 'puede quedarse', 'endurecidos se quedaran')) {
        if ($text -notmatch [regex]::Escape($needle)) {
            Write-Host "FAIL: el desinstalador generado no dice '$needle'"
            exit 1
        }
    }
    Write-Host 'OK aviso de elevacion en el desinstalador generado'
} finally {
    Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
}
exit 0
