# Solo verifica hashes. No llama a /api/functions (cuelga Studio).
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$m = Get-Content (Join-Path $here 'manifest.json') -Raw | ConvertFrom-Json
$bad = 0
foreach ($f in $m.files) {
  $h = (Get-FileHash $f.destination -Algorithm SHA256).Hash
  if ($h -eq $f.sha256) { Write-Host "OK   $($f.destination) $h" } else { Write-Host "FAIL $($f.destination) $h (esperado $($f.sha256))"; $bad++ }
}
if ($bad) { throw "Postcheck: $bad fichero(s) con hash distinto." }
