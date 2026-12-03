# Deploy-NEVEN.ps1: despliega los archivos de manifest.json (commit c29b351). No arranca ni para servicios.
# Despues el orquestador reinicia Studio (start_studio.py) y el usuario reabre el panel.
# Uso: .\Deploy-NEVEN.ps1 [-Force]   (-Force permite destinos cuyo sha256 actual difiere del manifiesto)
param([switch]$Force)
$ErrorActionPreference='Stop'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$m=Get-Content "$here\manifest.json" -Raw | ConvertFrom-Json
function Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
foreach($f in $m.files){
  if(-not (Test-Path -LiteralPath $f.source)){ throw "Falta origen: $($f.source)" }
  if((Sha $f.source) -ne $f.sha256_source){ throw "sha256 de origen no coincide: $($f.source)" }
  if((Test-Path -LiteralPath $f.destination) -and ((Sha $f.destination) -ne $f.sha256_destination_current) -and -not $Force){
    throw "El destino cambio desde que se genero el manifiesto: $($f.destination) (usar -Force si es intencional)"
  }
}
# Backup unico: marca de tiempo + sufijo aleatorio; nunca se sobrescribe uno existente
$stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
$bk=Join-Path $here ("backup-$stamp-" + [guid]::NewGuid().ToString('N').Substring(0,6))
if(Test-Path $bk){ throw "Backup ya existe: $bk" }
New-Item -ItemType Directory -Path $bk | Out-Null
$log=@()
foreach($f in $m.files){
  $existed=Test-Path -LiteralPath $f.destination
  if($existed){ [System.IO.File]::Copy($f.destination,(Join-Path $bk ([System.IO.Path]::GetFileName($f.destination))),$false) }
  $log+=[ordered]@{destination=$f.destination;backup_name=[System.IO.Path]::GetFileName($f.destination);existed=$existed;sha256_before=$(if($existed){Sha $f.destination}else{$null})}
}
ConvertTo-Json -InputObject @($log) -Depth 4 | Set-Content (Join-Path $bk 'backup-index.json') -Encoding UTF8
Set-Content (Join-Path $here 'last-backup.txt') $bk -Encoding ASCII
foreach($f in $m.files){
  [System.IO.File]::Copy($f.source,$f.destination,$true)
  $pc=Join-Path (Split-Path -Parent $f.destination) '__pycache__'
  $stem=[System.IO.Path]::GetFileNameWithoutExtension($f.destination)
  if(Test-Path -LiteralPath $pc){ Get-ChildItem -LiteralPath $pc -Filter "$stem.*.pyc" | Remove-Item -Force }
}
$bad=0
foreach($f in $m.files){
  $h=Sha $f.destination
  if($h -eq $f.sha256_source){ "OK   $($f.destination)" } else { "FAIL $($f.destination) $h"; $bad++ }
}
if($bad){ Write-Error "Verificacion final fallida. Ejecutar Rollback-NEVEN.ps1 (backup: $bk)"; exit 1 }
"Despliegue verificado. Backup: $bk"
