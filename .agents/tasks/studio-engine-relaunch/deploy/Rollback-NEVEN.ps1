# Rollback-NEVEN.ps1: restaura destinos desde un backup de Deploy-NEVEN.ps1. No arranca ni para servicios.
# Uso: .\Rollback-NEVEN.ps1 [-BackupDir <ruta>]   (por defecto el de last-backup.txt)
# Despues el orquestador reinicia Studio para cargar los ficheros restaurados.
param([string]$BackupDir)
$ErrorActionPreference='Stop'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
if(-not $BackupDir){ $BackupDir=(Get-Content "$here\last-backup.txt" -Raw).Trim() }
$idx=Get-Content (Join-Path $BackupDir 'backup-index.json') -Raw | ConvertFrom-Json
$bad=0
foreach($e in @($idx)){
  $b=Join-Path $BackupDir $e.backup_name
  if($e.existed){
    [System.IO.File]::Copy($b,$e.destination,$true)
    $h=(Get-FileHash -LiteralPath $e.destination -Algorithm SHA256).Hash.ToLower()
    if($h -eq $e.sha256_before){ "RESTAURADO $($e.destination)" } else { "FAIL $($e.destination)"; $bad++ }
  } else {
    if(Test-Path -LiteralPath $e.destination){ Remove-Item -LiteralPath $e.destination -Force }
    "ELIMINADO (no existia antes) $($e.destination)"
  }
  $pc=Join-Path (Split-Path -Parent $e.destination) '__pycache__'
  $stem=[System.IO.Path]::GetFileNameWithoutExtension($e.destination)
  if(Test-Path -LiteralPath $pc){ Get-ChildItem -LiteralPath $pc -Filter "$stem.*.pyc" | Remove-Item -Force }
}
if($bad){ exit 1 }
"Rollback verificado desde $BackupDir"
