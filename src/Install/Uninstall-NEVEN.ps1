<#
.SYNOPSIS
    NEVEN Uninstaller — Standalone template for removing all NEVEN components.

.DESCRIPTION
    This is the standalone uninstaller template. During installation, Install-NEVEN.ps1
    generates a customized copy of this script inside the NEVEN_Home directory with the
    correct Excel versions embedded.

    This template can also be run directly — it will auto-detect Excel versions.

    Removes:
    - COM registration (regsvr32 /u)
    - XLL registry entries for all Excel versions
    - Ribbon COM registry key
    - User scripts (optional, with prompt)
    - Quarto junction (if present)
    - Desktop shortcut
    - NEVEN_Home directory

.PARAMETER Silent
    Run without interactive prompts. Deletes everything except user scripts.

.EXAMPLE
    .\Uninstall-NEVEN.ps1
    .\Uninstall-NEVEN.ps1 -Silent
#>
param([switch]$Silent)

$ErrorActionPreference = 'Continue'

# The installation directory is always C:\NEVEN (hardcoded during install).
# Do NOT use $PSScriptRoot — that points to wherever the uninstaller was run from
# (e.g., the extracted ZIP folder), not where NEVEN was actually installed.
$NEVENHome = 'C:\NEVEN'

# El instalador endurece la DACL de $NEVENHome (INV-INS-05): los ficheros que
# NEVEN ejecuta solo los puede escribir Administradores y SYSTEM. Sin elevacion,
# el borrado diferido falla fichero a fichero y la consola ya habria dicho que el
# directorio se iba a eliminar, asi que se avisa antes.
$script:IsElevated = ([Security.Principal.WindowsPrincipal] `
    [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)

# Auto-detect Excel versions if not embedded by installer
$ExcelVersions = @()
foreach ($ver in @('15.0','16.0')) {
    $regPath = "HKCU:\Software\Microsoft\Office\$ver\Excel\Options"
    if (Test-Path $regPath) { $ExcelVersions += $ver }
}

Write-Host ''
Write-Host '  ============================================' -ForegroundColor Cyan
Write-Host '   NEVEN Uninstaller' -ForegroundColor Cyan
Write-Host '  ============================================' -ForegroundColor Cyan
Write-Host ''
Write-Host "  This will remove NEVEN from: $NEVENHome" -ForegroundColor White
Write-Host ''
if (-not $script:IsElevated) {
    Write-Host '  [!!] Esta consola no esta elevada. Los ficheros que NEVEN ejecuta solo los' -ForegroundColor Yellow
    Write-Host "       puede borrar un administrador, asi que $NEVENHome puede quedarse." -ForegroundColor Yellow
    Write-Host '       Para retirarlo del todo, vuelva a ejecutar este desinstalador desde' -ForegroundColor Yellow
    Write-Host '       PowerShell como administrador.' -ForegroundColor Yellow
    Write-Host ''
}

# Confirmation
if (-not $Silent) {
    $confirm = Read-Host '  Are you sure you want to uninstall NEVEN? (y/n)'
    if ($confirm -ne 'y') {
        Write-Host '  Uninstallation cancelled.' -ForegroundColor Yellow
        exit 0
    }
}

# Check if Excel is running
$excelProcs = Get-Process -Name 'EXCEL' -ErrorAction SilentlyContinue
if ($excelProcs) {
    Write-Host '  Excel is currently running. Please close Excel before uninstalling.' -ForegroundColor Red
    if (-not $Silent) {
        $wait = Read-Host '  Press Enter after closing Excel, or type "skip" to continue anyway'
        if ($wait -ne 'skip') {
            $excelProcs = Get-Process -Name 'EXCEL' -ErrorAction SilentlyContinue
            if ($excelProcs) {
                Write-Host '  Excel is still running. Some operations may fail.' -ForegroundColor Yellow
            }
        }
    }
}

$removed = @()

# 1. Unregister COM via regsvr32
$ribbonDll = Join-Path $NEVENHome 'NEVENRibbon.dll'
if (Test-Path $ribbonDll) {
    try {
        $proc = Start-Process -FilePath 'regsvr32' -ArgumentList "/u /s `"$ribbonDll`"" -Wait -PassThru -NoNewWindow -ErrorAction SilentlyContinue
        $removed += 'COM registration (regsvr32 /u)'
    } catch {
        Write-Host "  Warning: Failed to unregister COM: $_" -ForegroundColor Yellow
    }
}

# 2. Remove XLL registry entries
foreach ($ver in $ExcelVersions) {
    $regPath = "HKCU:\Software\Microsoft\Office\$ver\Excel\Options"
    if (-not (Test-Path $regPath)) { continue }
    $props = Get-ItemProperty -Path $regPath -ErrorAction SilentlyContinue
    $openKeys = $props.PSObject.Properties | Where-Object { $_.Name -match '^OPEN\d*$' -and $_.Value -match 'NEVEN' }
    foreach ($key in $openKeys) {
        Remove-ItemProperty -Path $regPath -Name $key.Name -ErrorAction SilentlyContinue
        $removed += "XLL entry $($key.Name) (Excel $ver)"
    }
}

# 3. Remove Ribbon registry key
$ribbonKey = 'HKCU:\Software\Microsoft\Office\Excel\Addins\NEVENRibbon.Connect'
if (Test-Path $ribbonKey) {
    Remove-Item -Path $ribbonKey -Recurse -Force -ErrorAction SilentlyContinue
    $removed += 'Ribbon registry key'
}

# 3b. Clear Trusted Locations for NEVEN
foreach ($ver in $ExcelVersions) {
    $trustedBase = "HKCU:\Software\Microsoft\Office\$ver\Excel\Security\Trusted Locations"
    if (Test-Path $trustedBase) {
        Get-ChildItem $trustedBase -ErrorAction SilentlyContinue | ForEach-Object {
            $locPath = (Get-ItemProperty -Path $_.PSPath -Name 'Path' -ErrorAction SilentlyContinue).Path
            if ($locPath -and $locPath -match 'NEVEN') {
                Remove-Item -Path $_.PSPath -Recurse -Force -ErrorAction SilentlyContinue
                $removed += "Trusted Location ($locPath)"
            }
        }
    }
}

# 3b-bis. Office task pane registration (NEVEN Studio): remove only what NEVEN created
$repairTaskPane = Join-Path $NEVENHome 'Repair-NEVENTaskPane.ps1'
if (Test-Path $repairTaskPane) {
    $tpBackup = Join-Path $env:TEMP 'NEVEN_backup_taskpane_uninstall'
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $repairTaskPane -Uninstall -Apply -Silent -InstallDir $NEVENHome -BackupRoot $tpBackup | Out-Null
    if ($LASTEXITCODE -eq 0) { $removed += 'Task pane registration (WEF Developer)' }
    else { Write-Host "  Warning: task pane registration cleanup exited with $LASTEXITCODE" -ForegroundColor Yellow }
}

# 3c. Clear DisabledItems (in case Excel blocked the XLL)
foreach ($ver in $ExcelVersions) {
    $resiliencyKey = "HKCU:\Software\Microsoft\Office\$ver\Excel\Resiliency\DisabledItems"
    if (Test-Path $resiliencyKey) {
        Remove-Item $resiliencyKey -Force -ErrorAction SilentlyContinue
        $removed += "Excel DisabledItems (version $ver)"
    }
}

# 4. User scripts — prompt before deleting
$userNevenDir = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'NEVEN'
if (Test-Path $userNevenDir) {
    $deleteUser = 'n'
    if (-not $Silent) {
        Write-Host ''
        Write-Host "  User scripts found at: $userNevenDir" -ForegroundColor White
        $deleteUser = Read-Host '  Delete user scripts and graphics? This cannot be undone. (y/n) [n]'
    }
    if ($deleteUser -eq 'y') {
        Remove-Item -Path $userNevenDir -Recurse -Force -ErrorAction SilentlyContinue
        $removed += "User scripts directory ($userNevenDir)"
    } else {
        Write-Host "  Preserved user scripts at $userNevenDir" -ForegroundColor Green
    }
}

# 5. Quarto junction
if (Test-Path 'C:\Quarto') {
    $item = Get-Item 'C:\Quarto' -Force -ErrorAction SilentlyContinue
    if ($item -and ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
        try {
            cmd /c rmdir 'C:\Quarto' 2>$null
            $removed += 'Quarto junction (C:\Quarto)'
        } catch {
            Write-Host "  Warning: Could not remove Quarto junction: $_" -ForegroundColor Yellow
        }
    }
}

# 6. Desktop shortcut
$shortcutPath = Join-Path ([Environment]::GetFolderPath('Desktop')) 'NEVEN.lnk'
if (Test-Path $shortcutPath) {
    Remove-Item -Path $shortcutPath -Force -ErrorAction SilentlyContinue
    $removed += 'Desktop shortcut'
}

# 7. Kill any remaining child processes before directory removal
$childProcesses = @('ControlR', 'ControlJulia', 'ControlPython', 'msedgewebview2')
foreach ($proc in $childProcesses) {
    Stop-Process -Name $proc -Force -ErrorAction SilentlyContinue
}

# 8. Remove NEVEN_Home directory
# Since this script may run from inside NEVEN_Home, we spawn a cleanup process
$tempScript = Join-Path $env:TEMP 'neven-cleanup.ps1'
$cleanupCode = @"
Start-Sleep -Seconds 3
`$maxRetries = 5
for (`$i = 0; `$i -lt `$maxRetries; `$i++) {
    if (Test-Path '$NEVENHome') {
        try {
            Remove-Item -Path '$NEVENHome' -Recurse -Force -ErrorAction Stop
            break
        } catch {
            Start-Sleep -Seconds 2
        }
    } else {
        break
    }
}
Remove-Item -Path '$tempScript' -Force -ErrorAction SilentlyContinue
"@
Set-Content -Path $tempScript -Value $cleanupCode -Encoding UTF8

# Summary
Write-Host ''
Write-Host '  ============================================' -ForegroundColor Green
Write-Host '   NEVEN Uninstallation Summary' -ForegroundColor Green
Write-Host '  ============================================' -ForegroundColor Green
foreach ($item in $removed) {
    Write-Host "   [OK] Removed: $item" -ForegroundColor Green
}
if ($script:IsElevated) {
    Write-Host "   [OK] NEVEN directory will be removed: $NEVENHome" -ForegroundColor Green
} else {
    Write-Host "   [!!] Se intentara borrar $NEVENHome, pero sin elevacion los ficheros" -ForegroundColor Yellow
    Write-Host '        endurecidos se quedaran. Compruebelo despues y, si siguen ahi,' -ForegroundColor Yellow
    Write-Host '        ejecute este desinstalador como administrador.' -ForegroundColor Yellow
}
Write-Host ''
Write-Host '  NEVEN has been uninstalled.' -ForegroundColor White
Write-Host ''

# Launch deferred cleanup and exit
Start-Process -FilePath 'powershell.exe' -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$tempScript`"" -WindowStyle Hidden
exit 0
