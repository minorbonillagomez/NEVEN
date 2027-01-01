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
    - The localhost certificate of NEVEN Studio
    - The files listed in install-manifest.json. What the user created is kept:
      functions\, graphics\, notebooks\, Audiobook-Outputs\, prompts\custom\ and
      neven-config.json. NEVEN_Home itself is removed only if it ends up empty.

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

# 6b. NEVEN Studio localhost certificate
# Install-NEVEN.ps1 creates it with FriendlyName 'NEVEN Studio localhost' in
# Cert:\CurrentUser\My and copies it to Cert:\CurrentUser\Root. It is looked up by that
# exact name: no other localhost certificate of the user is touched.
$nevenCerts = @(Get-ChildItem -Path 'Cert:\CurrentUser\Root', 'Cert:\CurrentUser\My' -ErrorAction SilentlyContinue |
                Where-Object { $_.FriendlyName -eq 'NEVEN Studio localhost' -or
                               ($_.Subject -eq 'CN=localhost' -and $_.FriendlyName -like '*NEVEN*') })
foreach ($cert in $nevenCerts) {
    Remove-Item -Path $cert.PSPath -Force -ErrorAction SilentlyContinue
}
if ($nevenCerts.Count -gt 0) {
    $removed += "NEVEN Studio localhost certificate ($($nevenCerts.Count) copies)"
}

# 7. Kill any remaining child processes before directory removal
$childProcesses = @('ControlR', 'ControlJulia', 'ControlPython', 'msedgewebview2')
foreach ($proc in $childProcesses) {
    Stop-Process -Name $proc -Force -ErrorAction SilentlyContinue
}

# 8. Retirar solo lo que instalo NEVEN, guiado por install-manifest.json
# La desinstalacion NO borra lo que creo el usuario (decision del autor, 31-12), asi que
# $NEVENHome ya no se borra entero: se retiran unicamente las rutas que figuran en el
# manifiesto que escribio el empaquetado (ruta relativa y SHA-256 de cada fichero que el
# instalador copia), y la carpeta de instalacion se elimina solo si queda vacia. Lo que el
# usuario puso en functions\, graphics\, notebooks\, Audiobook-Outputs\ o prompts\custom\
# no figura en el manifiesto y por eso sobrevive; neven-config.json si figura, y se excluye
# a proposito porque su contenido (perfiles de IA, conexiones) es del usuario.
$manifestPath    = Join-Path $NEVENHome 'install-manifest.json'
$preservedFiles  = @('neven-config.json')
$preservedDirs   = @('functions', 'graphics', 'notebooks', 'Audiobook-Outputs', 'prompts\custom')
$manifestMissing = $false

if (-not (Test-Path -LiteralPath $NEVENHome)) {
    Write-Host "  $NEVENHome no existe: no hay ficheros que retirar." -ForegroundColor White
} elseif (-not (Test-Path -LiteralPath $manifestPath)) {
    $manifestMissing = $true
    Write-Host '  [!!] install-manifest.json no esta en la instalacion: no hay forma de saber que' -ForegroundColor Yellow
    Write-Host '       ficheros instalo NEVEN y cuales creo usted, asi que no se borra ninguno y' -ForegroundColor Yellow
    Write-Host "       functions\ se conserva entera. Revise $NEVENHome y retire a mano lo que no" -ForegroundColor Yellow
    Write-Host '       quiera conservar.' -ForegroundColor Yellow
} else {
    $manifest = $null
    try {
        $manifest = [System.IO.File]::ReadAllText($manifestPath) | ConvertFrom-Json
    } catch {
        Write-Host "  Warning: install-manifest.json no es un JSON valido: $_" -ForegroundColor Yellow
    }
    if (-not $manifest) {
        $manifestMissing = $true
    } else {
        $deletedCount = 0
        $failedPaths  = @()
        foreach ($entry in @($manifest.files)) {
            $rel = $entry.path
            if (-not $rel) { continue }
            if ($preservedFiles -contains $rel) { continue }
            $full = Join-Path $NEVENHome $rel
            if (-not (Test-Path -LiteralPath $full)) { continue }
            try {
                Remove-Item -LiteralPath $full -Force -ErrorAction Stop
                $deletedCount++
            } catch {
                $failedPaths += $rel
            }
        }
        # Carpetas que quedaron vacias, de la mas profunda a la menos. Las del usuario no se
        # tocan aunque esten vacias: si el usuario vacio su carpeta, la carpeta sigue siendo suya.
        $dirs = @(Get-ChildItem -LiteralPath $NEVENHome -Recurse -Directory -Force -ErrorAction SilentlyContinue |
                  Sort-Object { $_.FullName.Length } -Descending)
        foreach ($dir in $dirs) {
            $relDir = $dir.FullName.Substring($NEVENHome.Length).TrimStart('\')
            $isUserDir = $false
            foreach ($keep in $preservedDirs) {
                if ($relDir -eq $keep -or $relDir -like "$keep\*") { $isUserDir = $true }
            }
            if ($isUserDir) { continue }
            $contents = @(Get-ChildItem -LiteralPath $dir.FullName -Force -ErrorAction SilentlyContinue)
            if ($contents.Count -eq 0) {
                Remove-Item -LiteralPath $dir.FullName -Force -ErrorAction SilentlyContinue
            }
        }
        $removed += "$deletedCount files listed in install-manifest.json"
        if ($failedPaths.Count -gt 0) {
            Write-Host "  [!!] $($failedPaths.Count) fichero(s) no se pudieron borrar; los primeros:" -ForegroundColor Yellow
            Write-Host "       $(($failedPaths | Select-Object -First 5) -join ', ')" -ForegroundColor Yellow
            if (-not $script:IsElevated) {
                Write-Host '       Vuelva a ejecutar este desinstalador desde PowerShell como administrador.' -ForegroundColor Yellow
            }
        }
    }
}

# 9. La carpeta de instalacion, unicamente si quedo vacia
$installDirRemoved = $false
if (Test-Path -LiteralPath $NEVENHome) {
    $leftovers = @(Get-ChildItem -LiteralPath $NEVENHome -Force -ErrorAction SilentlyContinue)
    if ($leftovers.Count -eq 0) {
        Remove-Item -LiteralPath $NEVENHome -Force -ErrorAction SilentlyContinue
        $installDirRemoved = -not (Test-Path -LiteralPath $NEVENHome)
    }
}

# Summary
Write-Host ''
Write-Host '  ============================================' -ForegroundColor Green
Write-Host '   NEVEN Uninstallation Summary' -ForegroundColor Green
Write-Host '  ============================================' -ForegroundColor Green
foreach ($item in $removed) {
    Write-Host "   [OK] Removed: $item" -ForegroundColor Green
}
if ($installDirRemoved) {
    Write-Host "   [OK] $NEVENHome quedo vacia y se elimino" -ForegroundColor Green
} elseif ($manifestMissing) {
    Write-Host "   [!!] No se retiro ningun fichero de $NEVENHome (falta install-manifest.json)" -ForegroundColor Yellow
} else {
    Write-Host "   [OK] Se conserva $NEVENHome con lo que usted creo: functions, graphics," -ForegroundColor Green
    Write-Host '        notebooks, Audiobook-Outputs, prompts\custom y neven-config.json' -ForegroundColor Green
}
Write-Host ''
Write-Host '  NEVEN has been uninstalled.' -ForegroundColor White
Write-Host ''

exit 0
