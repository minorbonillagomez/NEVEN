# Despliegue de julia-argnames a C:\NEVEN. Sin -Aprobado solo corre en -DryRun.
#   .\Deploy-NEVEN.ps1 -DryRun                 # muestra todo, no modifica nada
#   .\Deploy-NEVEN.ps1 -Aprobado               # despliega (backup de nombre unico, copia, postcheck de hashes)
# Reglas: se niega si Excel esta abierto; el backup lleva fecha, hora con segundos y un sufijo aleatorio y se
# niega si ya existe; copia con [IO.File]::Copy (bytes exactos); nunca toca neven-config.json.
# No detiene ni arranca servicios: al terminar indica reiniciar NEVEN Studio y Excel.
# El nombre del backup queda en backup-actual.txt para Rollback-NEVEN.ps1.
param([switch]$DryRun, [switch]$Aprobado, [string]$Manifest = "$PSScriptRoot\manifest.json")
$ErrorActionPreference = 'Stop'
function Fail($m) { Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root = $m.prodRoot.TrimEnd('\')
$bk = Join-Path (Split-Path $root -Parent) ("{0}_{1}_{2}_{3}" -f (Split-Path $root -Leaf), $m.backupPrefix.Replace('NEVEN_', ''), (Get-Date -Format 'yyyyMMdd-HHmmss'), ([guid]::NewGuid().ToString('N').Substring(0, 6)))
if ($DryRun) { Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow }
# 0. Aprobacion explicita
if (-not $DryRun -and -not $Aprobado) { Fail 'Falta -Aprobado: el despliegue real exige la aprobacion explicita del autor.' }
Write-Host "[aprobacion] -Aprobado=$([bool]$Aprobado)$(if ($DryRun) { ' (dry-run: en real se exigiria)' })"
# 1. Excel
if (Get-Process -Name EXCEL -ErrorAction SilentlyContinue) {
  if ($DryRun) { Write-Host 'AVISO: Excel esta abierto (en real se negaria).' -ForegroundColor Yellow } else { Fail 'Excel esta abierto. Cierrelo.' }
}
# 2. Precondiciones
if (Test-Path -LiteralPath $bk) { Fail "La carpeta de backup ya existe: $bk" }
$estado = @{}   # 'nuevo' | 'cambia' | 'ya' (compartido y ya desplegado por el otro paquete)
foreach ($f in $m.files) {
  if (-not (Test-Path -LiteralPath $f.source)) { Fail "Falta el artefacto $($f.source)" }
  if ((Sha $f.source) -ne $f.sourceSha256) { Fail "Hash del artefacto distinto al manifiesto: $($f.source)" }
  if (-not $f.destination.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) { Fail "Destino fuera de ${root}: $($f.destination)" }
  if ($f.destination -ieq "$root\neven-config.json") { Fail 'neven-config.json no se puede desplegar.' }
  $ex = Test-Path -LiteralPath $f.destination
  $dh = if ($ex) { Sha $f.destination } else { $null }
  if ($f.sharedWith -and $ex -and $dh -eq $f.destSha256AfterOther) {
    $estado[$f.destination] = 'ya'; Write-Host "AVISO: $($f.destination) ya lo dejo el paquete $($f.sharedWith); no se vuelve a copiar." -ForegroundColor Yellow; continue
  }
  if ($ex -and $null -eq $f.destSha256Current) { Fail "El destino existe pero el manifiesto dice que no: $($f.destination). Regenere con New-Manifest.ps1." }
  if (-not $ex -and $null -ne $f.destSha256Current) { Fail "El destino no existe pero el manifiesto dice que si: $($f.destination). Regenere con New-Manifest.ps1." }
  if ($ex -and $dh -ne $f.destSha256Current) { Fail "El destino cambio desde el manifiesto: $($f.destination). Regenere con New-Manifest.ps1." }
  if ($ex -and -not $f.destMatchesBase) { Write-Host "AVISO: produccion difiere de la base $($m.baseline) en $($f.destination); el artefacto es produccion + los cambios de esta rama (fusion) y el backup conserva la version actual." -ForegroundColor Yellow }
  $estado[$f.destination] = $(if ($ex) { 'cambia' } else { 'nuevo' })
}
# 3. Backup unico verificado por hash
Write-Host "Backup: $bk"
foreach ($f in $m.files) {
  $rel = $f.destination.Substring($root.Length + 1); $bp = Join-Path $bk $rel
  if ($estado[$f.destination] -ne 'cambia') { Write-Host "[backup] (sin copia: $($estado[$f.destination])) $rel"; continue }
  Write-Host "[backup] $($f.destination) -> $bp"
  if ($DryRun) { continue }
  [IO.Directory]::CreateDirectory((Split-Path $bp -Parent)) | Out-Null
  [IO.File]::Copy($f.destination, $bp, $false)
  if ((Sha $bp) -ne $f.destSha256Current) { Fail "Backup infiel: $bp. No se ha copiado nada a produccion." }
}
if (-not $DryRun) {
  [IO.Directory]::CreateDirectory($bk) | Out-Null
  [IO.File]::WriteAllText("$PSScriptRoot\backup-actual.txt", $bk)
  Write-Host "Backup verificado en $bk" -ForegroundColor Green
}
# 4. Copia
foreach ($f in $m.files) {
  if ($estado[$f.destination] -eq 'ya') { Write-Host "[skip] $($f.destination) (ya desplegado por $($f.sharedWith))"; continue }
  Write-Host "[copy] $($f.source) -> $($f.destination)"
  if ($DryRun) { continue }
  try {
    [IO.Directory]::CreateDirectory((Split-Path $f.destination -Parent)) | Out-Null
    [IO.File]::Copy($f.source, $f.destination, $true)
  } catch { Fail "Copia fallida $($f.destination): $($_.Exception.Message). Ejecute Rollback-NEVEN.ps1 -Aprobado." }
  if ((Sha $f.destination) -ne $f.sourceSha256) { Fail "Hash de destino distinto tras copiar: $($f.destination). Ejecute Rollback-NEVEN.ps1 -Aprobado." }
  $side = "$($f.destination).sha256"
  if (Test-Path -LiteralPath $side) {   # INV-CMN-02: el hash del archivo se actualiza en el mismo directorio
    $sp = Join-Path $bk (($side).Substring($root.Length + 1)); [IO.Directory]::CreateDirectory((Split-Path $sp -Parent)) | Out-Null
    [IO.File]::Copy($side, $sp, $true); (Sha $f.destination) | Out-File -LiteralPath $side -NoNewline; Write-Host "[sha256] actualizado $side"
  }
}
# 5. __pycache__
foreach ($p in $m.cleanPycache) { Write-Host "[pycache] $p"; if (-not $DryRun -and (Test-Path -LiteralPath $p)) { Remove-Item -LiteralPath $p -Recurse -Force } }
# 6. Postcheck de hashes
if (-not $DryRun) {
  & "$PSScriptRoot\Verify-NEVEN.ps1" -Manifest $Manifest -Estado Desplegado
  if ($LASTEXITCODE -ne 0) { Fail 'El postcheck de hashes fallo. Ejecute Rollback-NEVEN.ps1 -Aprobado.' }
  Write-Host 'Despliegue completado y verificado por hash.' -ForegroundColor Green
  Write-Host "Reinicie: $($m.restart -join '; '). Para deshacer: Rollback-NEVEN.ps1 -Aprobado." -ForegroundColor Green
} else {
  Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow
}
