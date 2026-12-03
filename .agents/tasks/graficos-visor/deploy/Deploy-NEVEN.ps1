# Despliegue de graficos-visor a C:\NEVEN. Sin -Aprobado solo corre en -DryRun.
#   .\Deploy-NEVEN.ps1 -DryRun                 # muestra todo, no modifica nada
#   .\Deploy-NEVEN.ps1 -Aprobado               # despliega (backup unico, copia, postcheck de hashes)
# Reglas: se niega si Excel esta abierto; .R y startup.r se escriben UTF-8 sin BOM; el resto con
# [IO.File]::Copy; un solo backup nuevo (se niega si ya existe); nunca toca neven-config.json.
# No detiene ni arranca servicios: al terminar indica reiniciar NEVEN Studio y Excel.
param([switch]$DryRun, [switch]$Aprobado, [string]$Manifest = "$PSScriptRoot\manifest.json")
$ErrorActionPreference = 'Stop'
function Fail($m) { Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$utf8 = New-Object Text.UTF8Encoding($false)
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root = $m.prodRoot.TrimEnd('\'); $bk = $m.backupDir
if ($DryRun) { Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow }
# 0. Aprobacion explicita
if (-not $DryRun -and -not $Aprobado) { Fail 'Falta -Aprobado: el despliegue real exige la aprobacion explicita del autor.' }
Write-Host "[aprobacion] -Aprobado=$([bool]$Aprobado)$(if ($DryRun) { ' (dry-run: en real se exigiria)' })"
# 1. Excel
if (Get-Process -Name EXCEL -ErrorAction SilentlyContinue) {
  if ($DryRun) { Write-Host 'AVISO: Excel esta abierto (en real se negaria).' -ForegroundColor Yellow } else { Fail 'Excel esta abierto. Cierrelo.' }
}
# 2. Precondiciones
if (Test-Path -LiteralPath $bk) { if ($DryRun) { Write-Host "AVISO: el backup ya existe (en real se negaria): $bk" -ForegroundColor Yellow } else { Fail "La carpeta de backup ya existe: $bk" } }
foreach ($f in $m.files) {
  if (-not (Test-Path -LiteralPath $f.source)) { Fail "Falta el artefacto $($f.source)" }
  if ((Sha $f.source) -ne $f.sourceSha256) { Fail "Hash del artefacto distinto al manifiesto: $($f.source)" }
  if ($f.mode -eq 'utf8') {
    $b = [IO.File]::ReadAllBytes($f.source)
    if ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) { Fail "El artefacto tiene BOM UTF-8: $($f.source)" }
  }
  $ex = Test-Path -LiteralPath $f.destination
  if ($ex -and $null -eq $f.destSha256Current) { Fail "El destino existe pero el manifiesto dice que no: $($f.destination). Regenere con New-Manifest.ps1." }
  if (-not $ex -and $null -ne $f.destSha256Current) { Fail "El destino no existe pero el manifiesto dice que si: $($f.destination). Regenere con New-Manifest.ps1." }
  if ($ex -and (Sha $f.destination) -ne $f.destSha256Current) { Fail "El destino cambio desde el manifiesto: $($f.destination). Regenere con New-Manifest.ps1." }
  if (-not $f.destination.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) { Fail "Destino fuera de ${root}: $($f.destination)" }
  if ($f.destination -ieq "$root\neven-config.json") { Fail 'neven-config.json no se puede desplegar.' }
  if ($ex -and -not $f.destMatchesBase) { Write-Host "AVISO: produccion difiere de la base $($m.baseline) en $($f.destination); el artefacto es produccion + los cambios de esta rama (fusion), y el backup conserva la version actual." -ForegroundColor Yellow }
}
# 3. Backup unico verificado por hash
foreach ($f in $m.files) {
  $rel = $f.destination.Substring($root.Length + 1); $bp = Join-Path $bk $rel
  if ($null -eq $f.destSha256Current) { Write-Host "[backup] (nuevo, sin copia) $rel"; continue }
  Write-Host "[backup] $($f.destination) -> $bp"
  if ($DryRun) { continue }
  [IO.Directory]::CreateDirectory((Split-Path $bp -Parent)) | Out-Null
  [IO.File]::Copy($f.destination, $bp, $false)
  if ((Sha $bp) -ne $f.destSha256Current) { Fail "Backup infiel: $bp. No se ha copiado nada a produccion." }
}
if (-not $DryRun) { Write-Host "Backup verificado en $bk" -ForegroundColor Green }
# 4. Copia
foreach ($f in $m.files) {
  Write-Host "[copy:$($f.mode)] $($f.source) -> $($f.destination)"
  if ($DryRun) { continue }
  try {
    [IO.Directory]::CreateDirectory((Split-Path $f.destination -Parent)) | Out-Null
    if ($f.mode -eq 'utf8') { [IO.File]::WriteAllText($f.destination, [IO.File]::ReadAllText($f.source, $utf8), $utf8) }
    else { [IO.File]::Copy($f.source, $f.destination, $true) }
  } catch { Fail "Copia fallida $($f.destination): $($_.Exception.Message). Ejecute Rollback-NEVEN.ps1." }
  if ((Sha $f.destination) -ne $f.sourceSha256) { Fail "Hash de destino distinto tras copiar: $($f.destination). Ejecute Rollback-NEVEN.ps1." }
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
  if ($LASTEXITCODE -ne 0) { Fail 'El postcheck de hashes fallo. Ejecute Rollback-NEVEN.ps1.' }
  Write-Host 'Despliegue completado y verificado por hash.' -ForegroundColor Green
  Write-Host "Reinicie: $($m.restart -join '; '). Para deshacer: Rollback-NEVEN.ps1 -Aprobado." -ForegroundColor Green
} else {
  Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow
}
