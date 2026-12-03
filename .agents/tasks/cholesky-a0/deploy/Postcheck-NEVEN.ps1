<#
Postcheck-NEVEN.ps1 - verificacion de solo lectura. SOLO compara hashes de los destinos con el manifest.
No llama a /api/functions (cuelga Studio, bug abierto) ni a ningun endpoint. No arranca ni detiene nada.
Uso: .\Postcheck-NEVEN.ps1
#>
$ErrorActionPreference = 'Stop'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$m = [System.IO.File]::ReadAllText('F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\cholesky-a0\deploy\manifest.json', $utf8NoBom) | ConvertFrom-Json
$fail = 0
foreach ($e in $m.archivos) {
    $ok = (Test-Path -LiteralPath $e.destino) -and ((Get-FileHash -LiteralPath $e.destino -Algorithm SHA256).Hash -eq $e.sha256_origen)
    Write-Host ("{0,-5} {1}" -f $(if ($ok) { 'OK' } else { 'FALLA' }), $e.destino)
    if (-not $ok) { $fail++ }
}
if ($fail) { Write-Host "Postcheck con $fail fallas."; exit 1 }
Write-Host 'Postcheck correcto (hashes).'