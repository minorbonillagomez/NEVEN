$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$busy = Get-Process | Where-Object { $_.Name -match '^(EXCEL|ControlPython)$' }
if ($busy) { throw "Cierre Excel y ControlPython antes del rollback." }
$lb = Join-Path $here 'last-backup.json'
if (-not (Test-Path $lb)) { throw 'No existe last-backup.json; no hay despliegue que revertir.' }
$entries = Get-Content $lb -Raw | ConvertFrom-Json
foreach ($e in @($entries)) {
  if ($e.backup) {
    if ((Get-FileHash $e.backup -Algorithm SHA256).Hash -ne $e.sha256) { throw "Backup corrupto: $($e.backup)" }
    [System.IO.File]::Copy($e.backup, $e.destination, $true)
    if ((Get-FileHash $e.destination -Algorithm SHA256).Hash -ne $e.sha256) { throw "Rollback fallo: $($e.destination)" }
    Write-Host "OK restaurado $($e.destination)"
  } else { Write-Host "Sin backup para $($e.destination) (no existia); no se elimina." }
}
