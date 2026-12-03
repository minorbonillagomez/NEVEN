$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$m = Get-Content (Join-Path $here 'manifest.json') -Raw | ConvertFrom-Json
$busy = Get-Process | Where-Object { $_.Name -match '^(EXCEL|ControlPython)$' }
if ($busy) { throw ("Cierre Excel y ControlPython antes de desplegar: " + (($busy | ForEach-Object { "$($_.Name)($($_.Id))" }) -join ', ')) }
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$bk = Join-Path $here ("backup-$stamp-" + [guid]::NewGuid().ToString('N').Substring(0,6))
New-Item -ItemType Directory $bk | Out-Null
$log = @()
foreach ($f in $m.files) {
  $src = Join-Path $here $f.staged
  if ((Get-FileHash $src -Algorithm SHA256).Hash -ne $f.sha256) { throw "Hash de origen no coincide: $($f.name)" }
  if (Test-Path $f.destination) {
    [System.IO.File]::Copy($f.destination, (Join-Path $bk $f.name), $false)
    $log += @{name=$f.name; destination=$f.destination; backup=(Join-Path $bk $f.name); sha256=(Get-FileHash $f.destination -Algorithm SHA256).Hash}
  } else { $log += @{name=$f.name; destination=$f.destination; backup=$null; sha256=$null} }
}
$log | ConvertTo-Json -Depth 3 | Set-Content (Join-Path $here 'last-backup.json') -Encoding ASCII
foreach ($f in $m.files) {
  [System.IO.File]::Copy((Join-Path $here $f.staged), $f.destination, $true)
}
& (Join-Path $here 'Postcheck-NEVEN.ps1')
Write-Host "Backup en $bk"
