<#
.SYNOPSIS  Despliegue UNIFICADO visor-quitar (paleta + boton x + neven_http_server.py) a C:\NEVEN (JS/HTML/Julia/Python por Copy binario, .R UTF-8 sin BOM).
.PARAMETER Aprobado  Obligatorio para escribir en C:\NEVEN.
.PARAMETER DryRun    Solo muestra que haria. No escribe en C:\NEVEN ni crea backup.
.PARAMETER Rollback  Restaura desde el backup (last-backup.txt o -BackupDir); borra los archivos que eran nuevos.
.PARAMETER BackupDir Carpeta de backup (por defecto C:\NEVEN_backup_yyyyMMdd-HHmmss-fff).
#>
[CmdletBinding()]
param([switch]$Aprobado,[switch]$DryRun,[switch]$Rollback,[string]$BackupDir)
$ErrorActionPreference='Stop'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$files=Join-Path $here 'files'
$manifest=Get-Content (Join-Path $here 'manifest.json') -Raw | ConvertFrom-Json
$ptr=Join-Path $here 'last-backup.txt'
$utf8=New-Object System.Text.UTF8Encoding($false)
function Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
function Put($src,$dst,$mode){
  if($mode -eq 'r'){ [IO.File]::WriteAllText($dst,[IO.File]::ReadAllText($src,$utf8),$utf8) }
  else { [IO.File]::Copy($src,$dst,$true) }
}

if(-not $DryRun -and (Get-Process -Name EXCEL -ErrorAction SilentlyContinue)){ throw 'Excel esta abierto. Cierrelo antes de continuar.' }
if(-not $DryRun -and -not $Aprobado){ throw 'Falta -Aprobado. Use -DryRun para simular.' }

function Clear-Pycache{
  foreach($d in 'C:\NEVEN\startup','C:\NEVEN\taskpane'){
    if(Test-Path $d){ Get-ChildItem -LiteralPath $d -Recurse -Directory -Filter __pycache__ -ErrorAction SilentlyContinue | ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force; "PYCACHE eliminado $($_.FullName)" } }
  }
}
if($Rollback){
  if(-not $BackupDir){ if(Test-Path $ptr){ $BackupDir=(Get-Content $ptr -Raw).Trim() } }
  if(-not $BackupDir -or -not (Test-Path $BackupDir)){ throw "No hay backup: $BackupDir" }
  $bm=Get-Content (Join-Path $BackupDir 'backup-manifest.json') -Raw | ConvertFrom-Json
  foreach($e in $bm.entries){
    if($e.existed){
      $b=Join-Path $BackupDir $e.name
      if($DryRun){ "DRYRUN restaurar $($e.dest)"; continue }
      [IO.File]::Copy($b,$e.dest,$true)
      if((Sha $e.dest) -ne $e.sha256){ throw "Hash tras rollback no coincide: $($e.dest)" }
      "RESTAURADO $($e.dest)"
    } else {
      if($DryRun){ "DRYRUN eliminar (era nuevo) $($e.dest)"; continue }
      if(Test-Path $e.dest){ Remove-Item -LiteralPath $e.dest -Force }
      "ELIMINADO (era nuevo) $($e.dest)"
    }
  }
  if(-not $DryRun){ Clear-Pycache; 'Rollback OK. Reinicie Studio/Excel y recargue el panel.' }
  return
}

# Preverificacion de artefactos
foreach($f in $manifest.files){
  $src=Join-Path $files $f.file
  if((Sha $src) -ne $f.sha256_source){ throw "Artefacto alterado: $($f.file)" }
  if(-not (Test-Path (Split-Path $f.dest -Parent))){ throw "No existe destino: $(Split-Path $f.dest -Parent)" }
}

if($DryRun){
  foreach($f in $manifest.files){
    $cur= if(Test-Path $f.dest){ Sha $f.dest } else { $null }
    $estado= if($cur -eq $f.sha256_source){'SIN CAMBIO'} elseif($cur){'REEMPLAZA'} else {'NUEVO'}
    '{0,-10} {1,-6} {2}' -f $estado,$f.mode,$f.dest
  }
  foreach($d in 'C:\NEVEN\startup','C:\NEVEN\taskpane'){ if(Test-Path $d){ Get-ChildItem -LiteralPath $d -Recurse -Directory -Filter __pycache__ -EA SilentlyContinue | % { "DRYRUN limpiaria $($_.FullName)" } } }
  'DRYRUN: no se escribio nada.'
  return
}

if(-not $BackupDir){ $BackupDir='C:\NEVEN_backup_'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff') }
if(Test-Path $BackupDir){ throw "El backup ya existe (debe ser unico): $BackupDir" }
New-Item -ItemType Directory -Path $BackupDir | Out-Null
$entries=@()
foreach($f in $manifest.files){
  $ex=Test-Path $f.dest
  $h=$null
  if($ex){ [IO.File]::Copy($f.dest,(Join-Path $BackupDir $f.file),$false); $h=Sha $f.dest }
  $entries+=[pscustomobject]@{name=$f.file;dest=$f.dest;existed=$ex;sha256=$h}
}
@{entries=$entries}|ConvertTo-Json -Depth 4|Set-Content (Join-Path $BackupDir 'backup-manifest.json') -Encoding UTF8
Set-Content $ptr $BackupDir -Encoding ASCII
"Backup: $BackupDir"

try{
  foreach($f in $manifest.files){ Put (Join-Path $files $f.file) $f.dest $f.mode; "COPIADO $($f.dest)" }
  $bad=@()
  foreach($f in $manifest.files){
    if($f.mode -eq 'r'){ $b=[IO.File]::ReadAllBytes($f.dest); if($b.Length -ge 3 -and $b[0] -eq 239 -and $b[1] -eq 187 -and $b[2] -eq 191){ $bad+="BOM: $($f.dest)" } }
    if((Sha $f.dest) -ne $f.sha256_source){ $bad+="HASH: $($f.dest)" }
  }
  if($bad){ throw ($bad -join '; ') }
  'Postcheck OK: hashes destino = manifest.'
  Clear-Pycache
}catch{
  Write-Warning "Fallo: $_. Ejecute -Rollback -Aprobado."
  throw
}
'Reinicie Studio (servidor HTTP) y Excel; recargue el panel (ver LEEME.md).'

