<#
 Deploy-NEVEN.ps1 - despliegue de acp-sin-legado (J4XCL-AD-ACP.jl, ad_acp.py) en C:\NEVEN\functions.
 Uso:
   .\Deploy-NEVEN.ps1 -DryRun                 # solo muestra que haria
   .\Deploy-NEVEN.ps1 -Aprobado               # despliega
   .\Deploy-NEVEN.ps1 -Rollback <carpeta_backup> -Aprobado
#>
[CmdletBinding()]
param([switch]$Aprobado,[switch]$DryRun,[string]$Rollback)
$ErrorActionPreference='Stop'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$manifest=Get-Content "$here\manifest.json" -Raw | ConvertFrom-Json
$backupRoot='C:\NEVEN\backup'
$limpiar=@('C:\NEVEN\functions\__pycache__','C:\NEVEN\startup\__pycache__')
$utf8NoBom=New-Object System.Text.UTF8Encoding($false)

function Copiar($src,$dst){
  if($dst -like '*.R'){
    $c=[System.IO.File]::ReadAllText($src,$utf8NoBom)
    [System.IO.File]::WriteAllText($dst,$c,$utf8NoBom)
  } else { [System.IO.File]::Copy($src,$dst,$true) }
}
function Limpiar-Cache {
  foreach($p in $limpiar){
    if(Test-Path $p){
      if($DryRun){ Write-Host "[dry-run] limpiaria $p" } else { Remove-Item $p -Recurse -Force; Write-Host "Limpiado $p" }
    }
  }
}
if(Get-Process -Name EXCEL -ErrorAction SilentlyContinue){
  throw 'Excel esta abierto. Cierrelo antes de continuar.'
}
if(-not $Aprobado -and -not $DryRun){
  throw 'Falta -Aprobado (o use -DryRun para simular).'
}

if($Rollback){
  if(-not (Test-Path "$Rollback\backup.json")){ throw "No es un backup valido: $Rollback" }
  $bk=Get-Content "$Rollback\backup.json" -Raw | ConvertFrom-Json
  foreach($e in $bk.archivos){
    if($e.existia){
      if($DryRun){ Write-Host "[dry-run] restauraria $($e.destino)" }
      else { [System.IO.File]::Copy((Join-Path $Rollback $e.file),$e.destino,$true); Write-Host "Restaurado $($e.destino)" }
    } else {
      if($DryRun){ Write-Host "[dry-run] eliminaria $($e.destino) (no existia antes)" }
      elseif(Test-Path $e.destino){ Remove-Item $e.destino -Force; Write-Host "Eliminado $($e.destino)" }
    }
  }
  Limpiar-Cache
  if(-not $DryRun){
    foreach($e in $bk.archivos){
      if($e.existia){
        $h=(Get-FileHash $e.destino).Hash
        if($h -ne $e.sha256){ throw "Postcheck rollback fallo: $($e.destino)" }
      }
    }
    Write-Host 'Rollback OK, hashes verificados.'
  }
  return
}

# Verificar que los artefactos coinciden con el manifest
foreach($m in $manifest.archivos){
  $s=Join-Path "$here\files" $m.file
  if((Get-FileHash $s).Hash -ne $m.sha256_origen){ throw "Artefacto alterado: $($m.file)" }
}

# Backup con nombre unico por fecha-hora
$stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
$bdir=Join-Path $backupRoot "acp-sin-legado-$stamp"
$i=1
while(Test-Path $bdir){ $bdir=Join-Path $backupRoot "acp-sin-legado-$stamp-$i"; $i++ }
Write-Host "Backup: $bdir"
if(-not $DryRun){
  New-Item -ItemType Directory $bdir -Force | Out-Null
  $reg=foreach($m in $manifest.archivos){
    $ex=Test-Path $m.destino
    if($ex){ [System.IO.File]::Copy($m.destino,(Join-Path $bdir $m.file),$false) }
    [ordered]@{file=$m.file;destino=$m.destino;existia=$ex;sha256=$(if($ex){(Get-FileHash $m.destino).Hash}else{$null})}
  }
  [ordered]@{creado=(Get-Date -Format s);archivos=@($reg)} | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $bdir 'backup.json') -Encoding UTF8
}

foreach($m in $manifest.archivos){
  $s=Join-Path "$here\files" $m.file
  if($DryRun){ Write-Host "[dry-run] copiaria $($m.file) -> $($m.destino)" }
  else { Copiar $s $m.destino; Write-Host "Copiado $($m.destino)" }
}
Limpiar-Cache

# Postcheck de hashes
if(-not $DryRun){
  foreach($m in $manifest.archivos){
    $h=(Get-FileHash $m.destino).Hash
    if($h -ne $m.sha256_origen){ throw "Postcheck fallo: $($m.destino). Use -Rollback '$bdir' -Aprobado" }
  }
  Write-Host "Despliegue OK, hashes verificados. Rollback: .\Deploy-NEVEN.ps1 -Rollback '$bdir' -Aprobado"
}