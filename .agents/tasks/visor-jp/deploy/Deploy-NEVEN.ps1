<#
 Deploy-NEVEN.ps1 - rama visor-jp. Copia deploy\files\* a C:\NEVEN\functions.
 Uso:
   .\Deploy-NEVEN.ps1 -DryRun                 # no escribe nada
   .\Deploy-NEVEN.ps1 -Aprobado               # despliega
   .\Deploy-NEVEN.ps1 -Rollback -Aprobado [-BackupDir C:\NEVEN_backup_...]
#>
param([switch]$Aprobado,[switch]$DryRun,[switch]$Rollback,[string]$BackupDir)
$ErrorActionPreference='Stop'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$manifest=Get-Content (Join-Path $here 'manifest.json') -Raw | ConvertFrom-Json
$utf8NoBom=New-Object System.Text.UTF8Encoding($false)
function Get-Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }

if(-not $DryRun){
  if(-not $Aprobado){ throw 'Falta -Aprobado. Use -DryRun para simular.' }
  if(Get-Process -Name EXCEL -ErrorAction SilentlyContinue){ throw 'EXCEL.EXE esta en ejecucion. Cierre Excel y reintente.' }
} elseif(Get-Process -Name EXCEL -ErrorAction SilentlyContinue){ Write-Warning 'EXCEL.EXE esta abierto: el despliegue real se negaria.' }

function Write-Dest($src,$dst){
  if([System.IO.Path]::GetExtension($dst) -eq '.R'){
    $c=[System.IO.File]::ReadAllText($src,$utf8NoBom)
    [System.IO.File]::WriteAllText($dst,$c,$utf8NoBom)
  } else { [System.IO.File]::Copy($src,$dst,$true) }
}
function Clear-Pycache{
  $pc='C:\NEVEN\functions\__pycache__'
  if($DryRun){ Write-Host "[dry-run] limpiaria $pc"; return }
  if(Test-Path $pc){ Remove-Item $pc -Recurse -Force }
}

if($Rollback){
  if(-not $BackupDir){ $BackupDir=(Get-ChildItem 'C:\' -Directory -Filter 'NEVEN_backup_*' | Sort-Object Name | Select-Object -Last 1).FullName }
  if(-not $BackupDir -or -not (Test-Path $BackupDir)){ throw 'No hay backup para restaurar.' }
  foreach($m in $manifest){
    $b=Join-Path $BackupDir $m.name
    if($DryRun){ Write-Host "[dry-run] restauraria $b -> $($m.dest)"; continue }
    if(-not (Test-Path $b)){ throw "Falta en backup: $b" }
    Write-Dest $b $m.dest
    if((Get-Sha $m.dest) -ne (Get-Sha $b)){ throw "Rollback: hash distinto en $($m.dest)" }
    Write-Host "restaurado $($m.name)"
  }
  Clear-Pycache
  Write-Host "Rollback completo desde $BackupDir. Reinicie Excel."
  return
}

# Verifica origen
foreach($m in $manifest){
  $src=Join-Path $here ('files\'+$m.name)
  if(-not (Test-Path $src)){ throw "Falta origen $src" }
  if((Get-Sha $src) -ne $m.sha256_source){ throw "Hash de origen no coincide: $($m.name)" }
}

if($DryRun){
  foreach($m in $manifest){
    $cur= if(Test-Path $m.dest){ Get-Sha $m.dest } else { '(no existe)' }
    $estado= if($cur -eq $m.sha256_source){'ya igual'} elseif($cur -eq $m.sha256_dest_before){'cambiaria'} else {'DESTINO CAMBIO desde el manifest'}
    Write-Host ("[dry-run] {0,-22} {1}" -f $m.name,$estado)
  }
  Write-Host '[dry-run] backup en C:\NEVEN_backup_<yyyyMMdd-HHmmss>; limpiaria __pycache__. No se escribio nada.'
  return
}

$stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
$bk="C:\NEVEN_backup_$stamp"; $i=1
while(Test-Path $bk){ $bk="C:\NEVEN_backup_${stamp}_$i"; $i++ }
New-Item -ItemType Directory -Path $bk | Out-Null
foreach($m in $manifest){ if(Test-Path $m.dest){ [System.IO.File]::Copy($m.dest,(Join-Path $bk $m.name),$false) } }
Write-Host "Backup: $bk"

foreach($m in $manifest){ Write-Dest (Join-Path $here ('files\'+$m.name)) $m.dest; Write-Host "copiado $($m.name)" }
Clear-Pycache

$fallos=@()
foreach($m in $manifest){ if((Get-Sha $m.dest) -ne $m.sha256_source){ $fallos+=$m.name } }
if($fallos){ throw "Postcheck fallo: $($fallos -join ', '). Rollback: .\Deploy-NEVEN.ps1 -Rollback -Aprobado -BackupDir $bk" }
Write-Host 'Postcheck OK (hashes de destino = origen).'
Write-Host "Reinicie Excel. Rollback: .\Deploy-NEVEN.ps1 -Rollback -Aprobado -BackupDir $bk"