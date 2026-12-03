param([switch]$DryRun, [switch]$Aprobado, [string]$Manifest = "$PSScriptRoot\manifest.json")
# Restaura desde el backup creado por Deploy-NEVEN.ps1. NO se ha ejecutado en real.
$ErrorActionPreference = 'Stop'
function Fail($m) { Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root = $m.prodRoot.TrimEnd('\'); $bk = $m.backupDir
if ($DryRun) { Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow }
elseif (-not $Aprobado) { Fail 'Falta -Aprobado.' }
if (-not (Test-Path -LiteralPath $bk)) { if ($DryRun) { Write-Host "AVISO: el backup aun no existe (se crea en el despliegue real): $bk" -ForegroundColor Yellow } else { Fail "No existe el backup $bk" } }
foreach ($pn in 'EXCEL', 'ControlR') { if (Get-Process -Name $pn -ErrorAction SilentlyContinue) { if ($DryRun) { Write-Host "AVISO: $pn esta en ejecucion (en real se negaria)." -ForegroundColor Yellow } else { Fail "$pn esta en ejecucion. Cierrelo." } } }
foreach ($f in $m.files) {
  if (-not $f.destination.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase) -or $f.destination -ieq "$root\neven-config.json") { Fail "Destino no permitido: $($f.destination)" }
  $rel = $f.destination.Substring($root.Length + 1); $bp = Join-Path $bk $rel
  if ($null -ne $f.destSha256Current -and -not $DryRun) {
    if (-not (Test-Path -LiteralPath $bp)) { Fail "Falta la copia: $bp" }
    if ((Sha $bp) -ne $f.destSha256Current) { Fail "Copia corrupta: $bp" }
  }
}
foreach ($f in $m.files) {
  $rel = $f.destination.Substring($root.Length + 1); $bp = Join-Path $bk $rel
  if ($null -eq $f.destSha256Current) {
    Write-Host "[delete] $($f.destination) (no existia antes)"
    if (-not $DryRun) { if (Test-Path -LiteralPath $f.destination) { Remove-Item -LiteralPath $f.destination -Force }; if (Test-Path -LiteralPath $f.destination) { Fail "No se pudo borrar $($f.destination)" } }
  } else {
    Write-Host "[restore] $bp -> $($f.destination)"
    if (-not $DryRun) {
      [IO.File]::Copy($bp, $f.destination, $true)
      if ((Sha $f.destination) -ne $f.destSha256Current) { Fail "Hash tras restaurar distinto: $($f.destination)" }
    }
  }
}
if ($DryRun) { Write-Host 'DRY RUN completado.' -ForegroundColor Yellow } else { Write-Host 'Rollback verificado por hash. Reinicie Excel.' -ForegroundColor Green }
