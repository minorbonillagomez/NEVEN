# Postcheck de hashes contra el manifiesto. Solo lee.
#   -Estado Desplegado : C:\NEVEN debe tener exactamente los artefactos (sourceSha256).
#   -Estado Original   : C:\NEVEN debe tener lo que habia antes (destSha256Current; los nuevos no deben existir).
# Ademas comprueba que los .R no tengan BOM. Codigo de salida 0 = todo coincide.
param([ValidateSet('Desplegado', 'Original')][string]$Estado = 'Desplegado', [string]$Manifest = "$PSScriptRoot\manifest.json")
$ErrorActionPreference = 'Stop'
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$bad = 0
foreach ($f in $m.files) {
  $rel = $f.destination.Substring($m.prodRoot.TrimEnd('\').Length + 1)
  $existe = Test-Path -LiteralPath $f.destination
  if ($Estado -eq 'Desplegado') { $esperado = $f.sourceSha256 } else { $esperado = $f.destSha256Current }
  if ($null -eq $esperado) {
    if ($existe) { Write-Host "[FALLA] $rel no deberia existir" -ForegroundColor Red; $bad++ } else { Write-Host "[ok]    $rel (ausente, como se espera)" }
    continue
  }
  if (-not $existe) { Write-Host "[FALLA] $rel no existe" -ForegroundColor Red; $bad++; continue }
  $h = Sha $f.destination
  if ($h -ne $esperado) { Write-Host "[FALLA] $rel hash $($h.Substring(0,10)) != $($esperado.Substring(0,10))" -ForegroundColor Red; $bad++; continue }
  if ($Estado -eq 'Desplegado' -and $f.mode -eq 'utf8') {
    $b = [IO.File]::ReadAllBytes($f.destination)
    if ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) { Write-Host "[FALLA] $rel tiene BOM" -ForegroundColor Red; $bad++; continue }
  }
  Write-Host "[ok]    $rel $($h.Substring(0,10))"
}
if ($bad -gt 0) { Write-Host "$bad archivo(s) no coinciden" -ForegroundColor Red; exit 1 }
Write-Host "Postcheck ${Estado}: todos los hashes coinciden." -ForegroundColor Green
exit 0
