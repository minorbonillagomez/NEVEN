param([switch]$DryRun,[string]$Manifest="$PSScriptRoot\manifest.json")
$ErrorActionPreference='Stop'
function Fail($m){ Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p){ (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$m=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root=$m.prodRoot.TrimEnd('\'); $bk=$m.backupDir
if($DryRun){Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow}
# 1. Excel / servidor Studio
$ex=Get-Process -Name EXCEL -ErrorAction SilentlyContinue
if($ex){ if($DryRun){Write-Host 'AVISO: Excel esta abierto (en real se negaria).' -ForegroundColor Yellow}else{Fail 'Excel esta abierto. Cierrelo.'} }
$srv=@()
$c=Get-NetTCPConnection -LocalPort 5555 -State Listen -ErrorAction SilentlyContinue
if($c){$srv+="puerto 5555 en escucha (PID $($c.OwningProcess -join ','))"}
Get-CimInstance Win32_Process -Filter "Name like 'python%' or Name like 'pythonw%'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match 'start_studio|neven_http_server|start_http_server' } | ForEach-Object { $srv+="proceso $($_.ProcessId): $($_.CommandLine)" }
if($srv.Count){ if($DryRun){Write-Host "AVISO: servidor NEVEN Studio activo: $($srv -join '; ') (en real se negaria)." -ForegroundColor Yellow}else{Fail "Servidor NEVEN Studio activo: $($srv -join '; ')"} }
# 2. Precondiciones
if(-not $DryRun -and (Test-Path -LiteralPath $bk)){ Fail "La carpeta de backup ya existe: $bk" }
foreach($f in $m.files){
  if(-not (Test-Path -LiteralPath $f.source)){ Fail "Falta origen $($f.source)" }
  if((Sha $f.source) -ne $f.sourceSha256){ Fail "Hash de origen distinto al manifiesto: $($f.source)" }
  $ex2=Test-Path -LiteralPath $f.destination
  if($ex2 -and $null -eq $f.destSha256Current){ Fail "Destino existe pero el manifiesto dice que no: $($f.destination)" }
  if(-not $ex2 -and $null -ne $f.destSha256Current){ Fail "Destino no existe pero el manifiesto dice que si: $($f.destination)" }
  if($ex2 -and (Sha $f.destination) -ne $f.destSha256Current){ Fail "Destino cambio desde el manifiesto (regenerar): $($f.destination)" }
  if(-not $f.destination.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){ Fail "Destino fuera de $root : $($f.destination)" }
  if($f.destination -match '\.R$'){ $b=[IO.File]::ReadAllBytes($f.source); if(($b.Length -ge 3 -and $b[0] -eq 239 -and $b[1] -eq 187 -and $b[2] -eq 191) -or ($b|Where-Object{$_ -gt 127}|Select-Object -First 1)){ Fail ".R no es ASCII sin BOM: $($f.source)" } }
}
# 3. Backup
foreach($f in $m.files){
  $rel=$f.destination.Substring($root.Length+1); $bp=Join-Path $bk $rel
  if($null -eq $f.destSha256Current){ Write-Host "[backup] (nuevo, sin copia) $rel"; continue }
  Write-Host "[backup] $($f.destination) -> $bp"
  if($DryRun){continue}
  [IO.Directory]::CreateDirectory((Split-Path $bp -Parent)) | Out-Null
  [IO.File]::Copy($f.destination,$bp,$false)
  if((Sha $bp) -ne $f.destSha256Current){ Fail "Backup infiel: $bp. No se ha copiado nada a produccion." }
}
if(-not $DryRun){ Write-Host "Backup verificado en $bk" -ForegroundColor Green }
# 4. Copia
foreach($f in $m.files){
  Write-Host "[copy] $($f.source) -> $($f.destination)"
  if($DryRun){continue}
  try{ [IO.File]::Copy($f.source,$f.destination,$true) }catch{ Fail "Copia fallida $($f.destination): $($_.Exception.Message). Ejecute Rollback-NEVEN.ps1." }
  if((Sha $f.destination) -ne $f.sourceSha256){ Fail "Hash de destino distinto tras copiar: $($f.destination). Ejecute Rollback-NEVEN.ps1." }
}
# 5. Verificacion final
foreach($f in $m.files){ if(-not $DryRun -and (Sha $f.destination) -ne $f.sourceSha256){ Fail "Verificacion final fallida: $($f.destination). Ejecute Rollback-NEVEN.ps1." } }
# 6. __pycache__
foreach($p in $m.cleanPycache){ Write-Host "[pycache] $p"; if(-not $DryRun -and (Test-Path -LiteralPath $p)){ Remove-Item -LiteralPath $p -Recurse -Force } }
if($DryRun){Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow}else{Write-Host 'Despliegue completado y verificado por hash. Reinicie servidor y Excel.' -ForegroundColor Green}