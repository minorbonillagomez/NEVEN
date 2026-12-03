<#
Rollback-NEVEN.ps1 - restaura el backup creado por Deploy-NEVEN.ps1.
Los archivos que no existian antes se eliminan. No arranca ni detiene servicios.
Uso: .\Rollback-NEVEN.ps1 [-BackupDir C:\NEVEN_backup_...] [-WhatIf]
Sin -BackupDir usa el backup mas reciente.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param([string]$BackupDir)
$ErrorActionPreference = 'Stop'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
if (Get-Process -Name EXCEL -ErrorAction SilentlyContinue) { throw 'Excel esta abierto. Cierrelo y vuelva a ejecutar.' }
if (-not $BackupDir) {
    $BackupDir = Get-ChildItem 'C:\' -Directory -Filter 'NEVEN_backup_roc-auc-cholesky_*' |
        Where-Object { Test-Path (Join-Path $_.FullName 'restore.json') } |
        Sort-Object Name -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $BackupDir -or -not (Test-Path (Join-Path $BackupDir 'restore.json'))) { throw 'No hay backup valido (falta restore.json).' }
$r = [System.IO.File]::ReadAllText((Join-Path $BackupDir 'restore.json'), $utf8NoBom) | ConvertFrom-Json
foreach ($e in $r.archivos) {
    if ($e.existia) {
        if ($PSCmdlet.ShouldProcess($e.destino, "Restaurar desde $($e.backup)")) { [System.IO.File]::Copy($e.backup, $e.destino, $true) }
    } else {
        if ((Test-Path -LiteralPath $e.destino) -and $PSCmdlet.ShouldProcess($e.destino, 'Eliminar (no existia antes)')) { Remove-Item -LiteralPath $e.destino -Force }
    }
}
foreach ($p in 'C:\NEVEN\functions', 'C:\NEVEN\startup') {
    if (Test-Path -LiteralPath $p) {
        Get-ChildItem -LiteralPath $p -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue |
            ForEach-Object { if ($PSCmdlet.ShouldProcess($_.FullName, 'Eliminar')) { Remove-Item -LiteralPath $_.FullName -Recurse -Force } }
    }
}
Write-Host "Restaurado desde $BackupDir. Reinicie NEVEN Studio y Excel."