# Postcheck de hashes contra el manifiesto. Solo lee.
#   -Estado Desplegado : C:\NEVEN debe tener exactamente los artefactos (sourceSha256).
#   -Estado Original   : C:\NEVEN debe tener lo que habia antes (destSha256Current; los nuevos no deben existir).
#                        Un archivo compartido con otro paquete (sharedWith) se acepta tambien con el contenido del artefacto.
# Codigo de salida 0 = todo coincide.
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
    if (-not $existe) { Write-Host "[ok]    $rel (ausente, como se espera)"; continue }
    if ($f.sharedWith -and (Sha $f.destination) -eq $f.sourceSha256) { Write-Host "[ok]    $rel (compartido con $($f.sharedWith), se conserva)"; continue }
    Write-Host "[FALLA] $rel no deberia existir" -ForegroundColor Red; $bad++; continue
  }
  if (-not $existe) { Write-Host "[FALLA] $rel no existe" -ForegroundColor Red; $bad++; continue }
  $h = Sha $f.destination
  if ($h -ne $esperado) { Write-Host "[FALLA] $rel hash $($h.Substring(0,10)) != $($esperado.Substring(0,10))" -ForegroundColor Red; $bad++; continue }
  Write-Host "[ok]    $rel $($h.Substring(0,10))"
}
if ($bad -gt 0) { Write-Host "$bad archivo(s) no coinciden" -ForegroundColor Red; exit 1 }
Write-Host "Postcheck ${Estado}: todos los hashes coinciden." -ForegroundColor Green
exit 0
