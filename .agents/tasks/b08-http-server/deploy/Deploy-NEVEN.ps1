param([switch]$DryRun,[string]$Manifest="$PSScriptRoot\manifest.json",[string]$ApprovalMessage='')
$ErrorActionPreference='Stop'
function Fail($m){ Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
function Test-Approval([string]$t){
  if([string]::IsNullOrWhiteSpace($t)){ return $false }
  $t=$t.ToLowerInvariant().Normalize([Text.NormalizationForm]::FormD) -replace '\p{M}',''
  if($t -match '\b(no\s+(apruebo|aprobado|confirmo|confirmado|autorizo|lances|despliegues|ejecutes)|rechaz\w*|cancel\w*|deny|denied|reject\w*|not\s+approved|do\s+not|don''t|detente|esperar?|wait|stop|negativo|abort\w*)\b'){ return $false }
  return ($t -match '\b(aprobad[oa]s?|apruebo|aprobar|confirmad[oa]s?|confirmo|autoriz\w+|adelante|procede\w*|lanza\w*|dale|approved?|confirmed?|proceed|go\s+ahead|ok|si|yes)\b')
}
function Unique-Dir([string]$base){ $d=$base; $n=2; while(Test-Path -LiteralPath $d){ $d="$base-$n"; $n++ }; $d }
$m=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root=$m.prodRoot.TrimEnd('\')
if($DryRun){Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow}
$ok=Test-Approval $ApprovalMessage
if(-not $DryRun -and -not $ok){ Fail 'Falta aprobacion afirmativa: pase el mensaje del usuario en -ApprovalMessage.' }
if(Get-Process -Name EXCEL -ErrorAction SilentlyContinue){ if($DryRun){Write-Host 'AVISO: Excel esta abierto (en real se negaria).' -ForegroundColor Yellow}else{Fail 'Excel esta abierto. Cierrelo.'} }
$todo=@()
foreach($f in $m.files){
  if(-not (Test-Path -LiteralPath $f.source)){ Fail "Falta origen $($f.source)" }
  if((Sha $f.source) -ne $f.sourceSha256){ Fail "Hash de origen distinto al manifiesto: $($f.source)" }
  if($f.source -match '\.py$'){ $b=[IO.File]::ReadAllBytes($f.source); if($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF){ Fail "El .py de origen tiene BOM UTF-8: $($f.source)" } }
  if(-not $f.destination.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){ Fail "Destino fuera de $root : $($f.destination)" }
  if($f.destination -ieq "$root\neven-config.json"){ Fail 'neven-config.json no se puede desplegar.' }
  $ex=Test-Path -LiteralPath $f.destination
  if($ex -and $null -eq $f.destSha256Current){ Fail "Destino existe pero el manifiesto dice que no: $($f.destination)" }
  if(-not $ex -and $null -ne $f.destSha256Current){ Fail "Destino no existe pero el manifiesto dice que si: $($f.destination)" }
  if($ex -and (Sha $f.destination) -ne $f.destSha256Current){ Fail "Destino cambio desde el manifiesto (regenerar): $($f.destination)" }
  if($f.action -eq 'copy'){ $todo+=$f }
}
$r=$m.retire; $retireNow=$false
if(Test-Path -LiteralPath $r.path){ if((Sha $r.path) -ne $r.sha256Current){ Fail "La copia heredada cambio desde el manifiesto: $($r.path)" }; $retireNow=$true }
# Respaldo: carpeta nueva que no choca con ninguna existente
$bk=Unique-Dir $m.backupDir
Write-Host "[backup] carpeta: $bk"
foreach($f in $todo){
  $rel=$f.destination.Substring($root.Length+1); $bp=Join-Path $bk $rel
  if($null -eq $f.destSha256Current){ Write-Host "[backup] (nuevo) $rel"; continue }
  Write-Host "[backup] $($f.destination) -> $bp"
  if($DryRun){continue}
  [IO.Directory]::CreateDirectory((Split-Path $bp -Parent)) | Out-Null
  [IO.File]::Copy($f.destination,$bp,$false)
  if((Sha $bp) -ne $f.destSha256Current){ Fail "Backup infiel: $bp. No se ha copiado nada." }
}
if($retireNow){
  $rel=$r.path.Substring($root.Length+1); $bp=Join-Path $bk $rel
  Write-Host "[backup] $($r.path) -> $bp"
  if(-not $DryRun){
    [IO.Directory]::CreateDirectory((Split-Path $bp -Parent)) | Out-Null
    [IO.File]::Copy($r.path,$bp,$false)
    if((Sha $bp) -ne $r.sha256Current){ Fail "Backup infiel de la copia heredada: $bp" }
  }
}
if(-not $DryRun){ [IO.File]::WriteAllText("$PSScriptRoot\backup-used.txt",$bk) }
foreach($f in $todo){
  Write-Host "[copy] $($f.source) -> $($f.destination)"
  if($DryRun){continue}
  try{ [IO.File]::Copy($f.source,$f.destination,$true) }catch{ Fail "Copia fallida $($f.destination): $($_.Exception.Message). Ejecute Rollback-NEVEN.ps1." }
  if((Sha $f.destination) -ne $f.sourceSha256){ Fail "Hash de destino distinto tras copiar: $($f.destination). Ejecute Rollback-NEVEN.ps1." }
}
if($retireNow){
  Write-Host "[retire] $($r.path)"
  if(-not $DryRun){ Remove-Item -LiteralPath $r.path -Force; if(Test-Path -LiteralPath $r.path){ Fail "No se pudo retirar $($r.path)" } }
}
foreach($p in $m.cleanPycache){ Write-Host "[pycache] $p"; if(-not $DryRun){ Get-ChildItem -Path $p -ErrorAction SilentlyContinue | Remove-Item -Force } }
if($DryRun){Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow}else{Write-Host 'Despliegue completado y verificado por hash. No se reinicio nada: reinicie NEVEN Studio (start_studio.py) para cargar servidor, DataLab y start_studio nuevos. Deshacer: Rollback-NEVEN.ps1.' -ForegroundColor Green}
