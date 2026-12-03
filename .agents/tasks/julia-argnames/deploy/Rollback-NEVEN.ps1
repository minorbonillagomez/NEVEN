# Deshace el despliegue de julia-argnames con el backup que dejo Deploy-NEVEN.ps1 (backup-actual.txt).
#   .\Rollback-NEVEN.ps1 -DryRun
#   .\Rollback-NEVEN.ps1 -Aprobado [-Backup <carpeta>]
# Restaura cada archivo desde el backup (verifica el hash). Un archivo nuevo se borra solo si sigue siendo el
# desplegado; uno compartido con otro paquete (J4XCL-Visor.jl) no se borra.
param([switch]$DryRun, [switch]$Aprobado, [string]$Manifest = "$PSScriptRoot\manifest.json", [string]$Backup = '')
$ErrorActionPreference = 'Stop'
function Fail($m) { Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root = $m.prodRoot.TrimEnd('\')
$ptr = "$PSScriptRoot\backup-actual.txt"
$bk = if ($Backup) { $Backup } elseif (Test-Path -LiteralPath $ptr) { [IO.File]::ReadAllText($ptr).Trim() } else { '' }
if ($DryRun) { Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow }
if (-not $DryRun -and -not $Aprobado) { Fail 'Falta -Aprobado.' }
if (Get-Process -Name EXCEL -ErrorAction SilentlyContinue) {
  if ($DryRun) { Write-Host 'AVISO: Excel esta abierto (en real se negaria).' -ForegroundColor Yellow } else { Fail 'Excel esta abierto. Cierrelo.' }
}
if (-not $bk -or -not (Test-Path -LiteralPath $bk)) {
  if ($DryRun) { Write-Host "AVISO: aun no hay backup ('$bk'); se crea al desplegar. Se simula la lectura del manifiesto." -ForegroundColor Yellow } else { Fail "No hay backup (backup-actual.txt o -Backup): '$bk'" }
}
foreach ($f in $m.files) {
  $rel = $f.destination.Substring($root.Length + 1); $bp = Join-Path $(if ($bk) { $bk } else { '<backup>' }) $rel
  if ($null -eq $f.destSha256Current) {
    if (-not (Test-Path -LiteralPath $f.destination)) { Write-Host "[skip] $rel ya no existe (era nuevo)"; continue }
    if ($f.sharedWith) { Write-Host "[skip] $rel se conserva (compartido con $($f.sharedWith))"; continue }
    if ((Sha $f.destination) -eq $f.sourceSha256) { Write-Host "[delete] $rel (era nuevo)"; if (-not $DryRun) { Remove-Item -LiteralPath $f.destination -Force } }
    else { Write-Host "AVISO: $rel era nuevo pero cambio despues del despliegue; no se borra." -ForegroundColor Yellow }
    continue
  }
  if (-not $DryRun -and -not (Test-Path -LiteralPath $bp)) { Fail "Falta la copia de respaldo $bp" }
  if (-not $DryRun -and (Sha $bp) -ne $f.destSha256Current) { Fail "La copia de respaldo no coincide con el manifiesto: $bp" }
  Write-Host "[restore] $bp -> $($f.destination)"
  if ($DryRun) { continue }
  [IO.File]::Copy($bp, $f.destination, $true)
  if ((Sha $f.destination) -ne $f.destSha256Current) { Fail "Hash distinto tras restaurar: $($f.destination)" }
  $sp = Join-Path $bk "$rel.sha256"; $side = "$($f.destination).sha256"
  if (Test-Path -LiteralPath $sp) { [IO.File]::Copy($sp, $side, $true) }
}
foreach ($p in $m.cleanPycache) { Write-Host "[pycache] $p"; if (-not $DryRun -and (Test-Path -LiteralPath $p)) { Remove-Item -LiteralPath $p -Recurse -Force } }
if (-not $DryRun) {
  & "$PSScriptRoot\Verify-NEVEN.ps1" -Manifest $Manifest -Estado Original
  if ($LASTEXITCODE -ne 0) { Fail 'El postcheck tras el rollback fallo.' }
  Write-Host 'Rollback completado y verificado por hash. Reinicie NEVEN Studio y Excel.' -ForegroundColor Green
} else { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow }
