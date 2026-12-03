#requires -Version 5.1
# Restore files from a Deploy-NEVEN.ps1 backup. Does not start/stop anything.
param([string]$BackupDir)
$ErrorActionPreference = 'Stop'
if (-not $BackupDir) {
    $last = Get-ChildItem -LiteralPath $PSScriptRoot -Directory -Filter 'backup-*' | Sort-Object Name | Select-Object -Last 1
    if (-not $last) { throw 'No backup-* directory found.' }
    $BackupDir = $last.FullName
}
if (Get-Process -Name EXCEL -ErrorAction SilentlyContinue) { throw 'Excel (EXCEL.EXE) is open. Close it and run again.' }
$idx = Get-Content (Join-Path $BackupDir 'backup-index.json') -Raw | ConvertFrom-Json
foreach ($i in $idx.items) {
    if ($i.existed) {
        if (-not (Test-Path -LiteralPath $i.backup)) { throw "Backup missing: $($i.backup)" }
        [System.IO.File]::Copy($i.backup, $i.destination, $true)
        if ((Get-FileHash -LiteralPath $i.destination -Algorithm SHA256).Hash -ne (Get-FileHash -LiteralPath $i.backup -Algorithm SHA256).Hash) { throw "Hash mismatch after restore: $($i.destination)" }
        Write-Host "Restored $($i.destination)"
        if ([System.IO.Path]::GetExtension($i.destination) -ieq '.py') {
            $pc = Join-Path (Split-Path $i.destination -Parent) '__pycache__'
            if (Test-Path -LiteralPath $pc) { Remove-Item -LiteralPath $pc -Recurse -Force }
        }
    } else {
        if (Test-Path -LiteralPath $i.destination) { Remove-Item -LiteralPath $i.destination -Force; Write-Host "Removed $($i.destination) (did not exist before deploy)" }
    }
}
Write-Host "Rollback complete from $BackupDir"
