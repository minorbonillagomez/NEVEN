# Postcheck-NEVEN.ps1 - solo verifica hashes de destino contra manifest.json.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$m = Get-Content (Join-Path $here 'manifest.json') -Raw | ConvertFrom-Json
$bad = 0
foreach ($f in $m.files) {
    if (-not (Test-Path $f.destination)) { Write-Host "FALTA   $($f.destination)"; $bad++; continue }
    $h = (Get-FileHash $f.destination -Algorithm SHA256).Hash
    if ($h -eq $f.source_sha256) { Write-Host "OK      $($f.name)  $h" }
    else { Write-Host "DISTINTO $($f.name)  esperado $($f.source_sha256)  actual $h"; $bad++ }
}
if ($bad -eq 0) { Write-Host 'POSTCHECK OK'; exit 0 } else { Write-Host "POSTCHECK FALLO ($bad)"; exit 1 }
