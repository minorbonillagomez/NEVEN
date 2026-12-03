# Rollback-NEVEN.ps1 - restaura el ultimo respaldo creado por Deploy-NEVEN.ps1.
# Uso: powershell -NoProfile -File Rollback-NEVEN.ps1 [-Backup <carpeta>]
param([string]$Backup)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$run = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -in @('EXCEL','ControlR') })
if ($run.Count -gt 0) {
    Write-Host ('ABORTADO: cierra estos procesos primero: ' + (($run | ForEach-Object { $_.ProcessName + '(' + $_.Id + ')' }) -join ', '))
    exit 2
}
if (-not $Backup) { $Backup = (Get-Content (Join-Path $here 'last-backup.txt') -Raw).Trim() }
$record = Get-Content (Join-Path $Backup 'backup.json') -Raw | ConvertFrom-Json
foreach ($r in @($record)) {
    if ($r.existed) {
        [System.IO.File]::Copy((Join-Path $Backup $r.name), $r.destination, $true)
        Write-Host "Restaurado $($r.destination)"
    } elseif (Test-Path $r.destination) {
        Remove-Item $r.destination
        Write-Host "Eliminado (no existia antes) $($r.destination)"
    }
}
Write-Host 'Rollback listo.'
