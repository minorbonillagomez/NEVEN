# Deploy-NEVEN.ps1: despliega los archivos de manifest.json. No arranca ni para servicios.
# El servidor HTTP debe estar parado/reiniciado por el orquestador (antes/despues).
$ErrorActionPreference='Stop'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$m=Get-Content "$here\manifest.json" -Raw | ConvertFrom-Json
function Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
foreach($f in $m.files){
  if(-not (Test-Path -LiteralPath $f.source)){ throw "Falta origen: $($f.source)" }
  if((Sha $f.source) -ne $f.sha256_source){ throw "sha256 de origen no coincide: $($f.source)" }
}
$stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
$bk=Join-Path $here "backup-$stamp"
if(Test-Path $bk){ throw "Backup ya existe: $bk" }
New-Item -ItemType Directory -Path $bk | Out-Null
$log=@()
foreach($f in $m.files){
  $existed=Test-Path -LiteralPath $f.destination
  if($existed){ [System.IO.File]::Copy($f.destination,(Join-Path $bk ([System.IO.Path]::GetFileName($f.destination))),$false) }
  $log+=[ordered]@{destination=$f.destination;backup_name=[System.IO.Path]::GetFileName($f.destination);existed=$existed;sha256_before=$(if($existed){Sha $f.destination}else{$null})}
}
$log | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $bk 'backup-index.json') -Encoding UTF8
Set-Content (Join-Path $here 'last-backup.txt') $bk -Encoding ASCII
foreach($f in $m.files){
  [System.IO.File]::Copy($f.source,$f.destination,$true)
  $pc=Join-Path (Split-Path -Parent $f.destination) '__pycache__'
  if(Test-Path -LiteralPath $pc){ Remove-Item -LiteralPath $pc -Recurse -Force }
}
$bad=0
foreach($f in $m.files){
  $h=Sha $f.destination
  if($h -eq $f.sha256_source){ "OK   $($f.destination)" } else { "FAIL $($f.destination) $h"; $bad++ }
}
if($bad){ Write-Error "Verificacion final fallida. Ejecutar Rollback-NEVEN.ps1 (backup: $bk)"; exit 1 }
"Despliegue verificado. Backup: $bk"
