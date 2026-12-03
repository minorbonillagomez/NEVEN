param([string]$Manifest="$PSScriptRoot\manifest.json")
$ErrorActionPreference='Stop'
function Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$m=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root=$m.prodRoot.TrimEnd('\'); $bk=$m.backupDir
if(Test-Path -LiteralPath $bk){ throw "El backup ya existe: $bk" }
if(-not $bk.StartsWith('C:\NEVEN_backup_')){ throw 'Ruta de backup inesperada' }
foreach($f in $m.files){
  if($null -eq $f.destSha256Current){ "[backup] (nuevo, sin copia) $($f.destination)"; continue }
  if((Sha $f.destination) -ne $f.destSha256Current){ throw "Destino cambio desde el manifiesto (regenerar): $($f.destination)" }
  $bp=Join-Path $bk $f.destination.Substring($root.Length+1)
  [IO.Directory]::CreateDirectory((Split-Path $bp -Parent)) | Out-Null
  [IO.File]::Copy($f.destination,$bp,$false)
  $h=Sha $bp; "{0} {1} {2}" -f $(if($h -eq $f.destSha256Current){'HASH OK '}else{'HASH BAD'}),$h,$bp
  if($h -ne $f.destSha256Current){ throw "Backup infiel: $bp" }
}
"Backup verificado: $bk"
