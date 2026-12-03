#requires -Version 5.1
# Deploy the ControlJulia crash fix to C:\NEVEN. Reads manifest.json. Does not start/stop anything.
param([string]$Manifest = (Join-Path $PSScriptRoot 'manifest.json'))
$ErrorActionPreference = 'Stop'
if (Get-Process -Name EXCEL -ErrorAction SilentlyContinue) { throw 'Excel (EXCEL.EXE) is open. Close it and run again.' }
$m = Get-Content $Manifest -Raw | ConvertFrom-Json
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$backupDir = Join-Path $PSScriptRoot "backup-$stamp"
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
function Get-Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }

# Preflight: sources exist and match the manifest, destinations are not locked.
foreach ($f in $m.files) {
    if (-not (Test-Path -LiteralPath $f.source)) { throw "Missing source: $($f.source)" }
    if ((Get-Sha $f.source) -ne $f.sha256_source) { throw "Source hash differs from manifest: $($f.source)" }
    if (Test-Path -LiteralPath $f.destination) {
        try { $fs = [System.IO.File]::Open($f.destination, 'Open', 'ReadWrite', 'None'); $fs.Close() }
        catch { throw "Destination is in use (a running process holds it): $($f.destination). Nothing was changed." }
    }
}
New-Item -ItemType Directory -Path $backupDir | Out-Null
$log = @()
foreach ($f in $m.files) {
    $existed = Test-Path -LiteralPath $f.destination
    $bak = $null
    if ($existed) {
        $bak = Join-Path $backupDir ($f.name + '.' + $stamp + '.bak')
        [System.IO.File]::Copy($f.destination, $bak, $false)
        if ((Get-Sha $bak) -ne (Get-Sha $f.destination)) { throw "Backup hash mismatch: $($f.destination)" }
    }
    $ext = [System.IO.Path]::GetExtension($f.destination).ToLowerInvariant()
    if ($ext -eq '.r') {
        $bytes = [System.IO.File]::ReadAllBytes($f.source)
        if ($bytes.Length -ge 3 -and $bytes[0] -eq 239 -and $bytes[1] -eq 187 -and $bytes[2] -eq 191) { throw "R file has BOM: $($f.source)" }
        $c = [System.IO.File]::ReadAllText($f.source, $utf8NoBom)
        [System.IO.File]::WriteAllText($f.destination, $c, $utf8NoBom)
    } else {
        [System.IO.File]::Copy($f.source, $f.destination, $true)
    }
    $after = Get-Sha $f.destination
    if ($after -ne $f.sha256_source) { throw "Hash mismatch after copy: $($f.destination). Run Rollback-NEVEN.ps1 -BackupDir '$backupDir'" }
    Write-Host "OK $($f.destination) sha256=$after"
    $log += [ordered]@{ destination = $f.destination; backup = $bak; existed = $existed; sha256_deployed = $after }
    if ($ext -eq '.py') {
        $pc = Join-Path (Split-Path $f.destination -Parent) '__pycache__'
        if (Test-Path -LiteralPath $pc) { Remove-Item -LiteralPath $pc -Recurse -Force; Write-Host "Cleared $pc" }
    }
}
[ordered]@{ stamp = $stamp; items = $log } | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $backupDir 'backup-index.json') -Encoding ASCII
Write-Host "Deployed. Backup: $backupDir"
Write-Host 'Nothing was started or stopped. Start Excel/Studio yourself, then run Postcheck-NEVEN.ps1.'
