# Deploy-NEVEN.ps1 - r-named-args. Copia files\ a C:\NEVEN segun manifest.json.
# Uso: powershell -NoProfile -File Deploy-NEVEN.ps1
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$m = Get-Content (Join-Path $here 'manifest.json') -Raw | ConvertFrom-Json

$run = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -in @('EXCEL','ControlR') })
if ($run.Count -gt 0) {
    Write-Host ('ABORTADO: cierra estos procesos primero: ' + (($run | ForEach-Object { $_.ProcessName + '(' + $_.Id + ')' }) -join ', '))
    exit 2
}

# verificar origenes antes de tocar nada
foreach ($f in $m.files) {
    $src = Join-Path $here ('files\' + $f.name)
    if (-not (Test-Path $src)) { throw "Falta origen: $src" }
    $h = (Get-FileHash $src -Algorithm SHA256).Hash
    if ($h -ne $f.source_sha256) { throw "Hash de origen distinto en $($f.name): $h" }
}

$stamp = (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0,8)
$bak = Join-Path $here ('backup-' + $stamp)
New-Item -ItemType Directory -Path $bak | Out-Null
$record = @()
foreach ($f in $m.files) {
    $dest = $f.destination
    $existed = Test-Path $dest
    if ($existed) { [System.IO.File]::Copy($dest, (Join-Path $bak $f.name), $false) }
    $record += [pscustomobject]@{ name = $f.name; destination = $dest; existed = $existed }
}
$record | ConvertTo-Json | Set-Content -Path (Join-Path $bak 'backup.json') -Encoding ASCII
Set-Content -Path (Join-Path $here 'last-backup.txt') -Value $bak -Encoding ASCII
Write-Host "Respaldo en $bak"

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
foreach ($f in $m.files) {
    $src = Join-Path $here ('files\' + $f.name)
    if ($f.name -like '*.R') {
        $c = [System.IO.File]::ReadAllText($src, $utf8NoBom)
        [System.IO.File]::WriteAllText($f.destination, $c, $utf8NoBom)
    } else {
        [System.IO.File]::Copy($src, $f.destination, $true)
    }
    Write-Host "Copiado $($f.name) -> $($f.destination)"
}
Write-Host 'Listo. Ejecuta Postcheck-NEVEN.ps1.'
