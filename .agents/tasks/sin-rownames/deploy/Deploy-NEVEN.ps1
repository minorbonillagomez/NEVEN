param([switch]$DryRun, [switch]$Aprobado, [string]$Manifest = "$PSScriptRoot\manifest.json")
# Despliegue unificado: ControlR.exe sin rownames (rama sin-rownames) + R4XCL-AD-ACP.R (registro de R.ACP). NO se ha ejecutado en real.
# Uso: powershell -NoProfile -File Deploy-NEVEN.ps1 -DryRun     (no modifica nada)
#      powershell -NoProfile -File Deploy-NEVEN.ps1 -Aprobado   (despliegue real, con Excel y ControlR.exe cerrados)
$ErrorActionPreference = 'Stop'
function Fail($m) { Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$root = $m.prodRoot.TrimEnd('\'); $bk = $m.backupDir
if ($DryRun) { Write-Host '== DRY RUN: no se modifica nada ==' -ForegroundColor Yellow }
elseif (-not $Aprobado) { Fail 'Falta -Aprobado: el despliegue real solo se ejecuta con la aprobacion del autor.' }
# 1. Excel y todo ControlR.exe deben estar cerrados
foreach ($pn in 'EXCEL', 'ControlR') {
  if (Get-Process -Name $pn -ErrorAction SilentlyContinue) {
    if ($DryRun) { Write-Host "AVISO: $pn esta en ejecucion (en real se negaria)." -ForegroundColor Yellow } else { Fail "$pn esta en ejecucion. Cierrelo." }
  }
}
# 2. Backup unico: la carpeta no puede existir
if (Test-Path -LiteralPath $bk) { if ($DryRun) { Write-Host "AVISO: el backup ya existe (en real se negaria): $bk" -ForegroundColor Yellow } else { Fail "La carpeta de backup ya existe: $bk" } }
# 3. Precondiciones: hashes de origen y de destino iguales a los del manifiesto
foreach ($f in $m.files) {
  if (-not (Test-Path -LiteralPath $f.source)) { Fail "Falta el origen $($f.source)" }
  if ((Sha $f.source) -ne $f.sourceSha256) { Fail "Hash de origen distinto al manifiesto: $($f.source)" }
  if (-not $f.destination.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) { Fail "Destino fuera de $root : $($f.destination)" }
  if ($f.destination -ieq "$root\neven-config.json") { Fail 'neven-config.json no se despliega.' }
  $ex = Test-Path -LiteralPath $f.destination
  if ($ex -and $null -eq $f.destSha256Current) { Fail "El destino existe pero el manifiesto dice que no: $($f.destination)" }
  if (-not $ex -and $null -ne $f.destSha256Current) { Fail "El destino no existe pero el manifiesto dice que si: $($f.destination)" }
  if ($ex -and (Sha $f.destination) -ne $f.destSha256Current) { Fail "El destino cambio desde el manifiesto (regenerar con New-Manifest.ps1): $($f.destination)" }
  if ($f.mode -eq 'R') {
    $b = [IO.File]::ReadAllBytes($f.source)
    if ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) { Fail "El .R de origen tiene BOM: $($f.source)" }
  }
}
# 4. Backup verificado por hash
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
# 5. Copia: .R por ReadAllText/WriteAllText UTF-8 sin BOM; el resto con File.Copy
foreach ($f in $m.files) {
  Write-Host "[copy:$($f.mode)] $($f.source) -> $($f.destination)"
  if ($DryRun) { continue }
  try {
    if ($f.mode -eq 'R') {
      $c = [IO.File]::ReadAllText($f.source, $utf8NoBom)
      [IO.File]::WriteAllText($f.destination, $c, $utf8NoBom)
    } else {
      [IO.File]::Copy($f.source, $f.destination, $true)
    }
  } catch { Fail "Copia fallida $($f.destination): $($_.Exception.Message). Ejecute Rollback-NEVEN.ps1." }
  if ((Sha $f.destination) -ne $f.sourceSha256) { Fail "Hash de destino distinto tras copiar: $($f.destination). Ejecute Rollback-NEVEN.ps1." }
}
if ($DryRun) { Write-Host 'DRY RUN completado: sin errores.' -ForegroundColor Yellow }
else { Write-Host 'Despliegue verificado por hash. Ejecute postcheck.ps1 y abra Excel (ControlR.exe se relanza con el). En neven.log no debe aparecer "ERR register function" para R.ACP ni R.AD_ACP.C. Para deshacer: Rollback-NEVEN.ps1.' -ForegroundColor Green }
