param([string]$Manifest = "$PSScriptRoot\manifest.json", [switch]$Backup)
# Solo hashes: no arranca servidores ni abre Excel. Sin -Backup compara C:\NEVEN con los artefactos desplegados;
# con -Backup compara con los hashes previos (estado tras un rollback).
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$bad = 0
foreach ($f in $m.files) {
  $want = if ($Backup) { $f.destSha256Current } else { $f.sourceSha256 }
  $have = if (Test-Path -LiteralPath $f.destination) { (Get-FileHash -LiteralPath $f.destination -Algorithm SHA256).Hash } else { $null }
  $ok = ($have -eq $want)
  if (-not $ok) { $bad++ }
  '{0} {1}' -f $(if ($ok) { 'OK  ' } else { 'FALLA' }), $f.destination
}
"Archivos: $($m.files.Count); distintos: $bad"
exit $(if ($bad) { 1 } else { 0 })
