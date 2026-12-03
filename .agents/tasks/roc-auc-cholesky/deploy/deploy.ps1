param([switch]$WhatIf)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$manifest = Get-Content "$here\manifest.json" -Raw | ConvertFrom-Json
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$excel = Get-Process EXCEL -ErrorAction SilentlyContinue
if ($excel -and -not $WhatIf) { Write-Error 'Excel esta abierto. Cierrelo antes de desplegar.'; exit 1 }
if ($excel -and $WhatIf) { Write-Host '[WhatIf] AVISO: Excel esta abierto; el despliegue real se negaria.' }
# Verifica origen contra manifest
foreach ($m in $manifest) {
  $h = (Get-FileHash "$here\files\$($m.archivo)" -Algorithm SHA256).Hash
  if ($h -ne $m.sha256) { Write-Error "Hash de origen no coincide: $($m.archivo)"; exit 1 }
  if ($m.archivo -like '*.R') {
    $b = [IO.File]::ReadAllBytes("$here\files\$($m.archivo)")
    if ($b.Length -ge 3 -and $b[0] -eq 239 -and $b[1] -eq 187 -and $b[2] -eq 191) { Write-Error "BOM en $($m.archivo)"; exit 1 }
    if ($b | Where-Object { $_ -gt 127 }) { Write-Error "No ASCII en $($m.archivo)"; exit 1 }
  }
}
$backup = "C:\NEVEN_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
if ($WhatIf) {
  Write-Host "[WhatIf] Backup en $backup (no se crea)"
  foreach ($m in $manifest) { Write-Host "[WhatIf] $($m.archivo) -> $($m.destino) hash OK $($m.sha256.Substring(0,12))" }
  Write-Host "[WhatIf] $(@($manifest).Count) archivos verificados"
  exit 0
}
New-Item -ItemType Directory -Force $backup | Out-Null
foreach ($m in $manifest) {
  if (Test-Path $m.destino) { [IO.File]::Copy($m.destino, "$backup\$($m.archivo)", $true) }
}
foreach ($m in $manifest) {
  $src = "$here\files\$($m.archivo)"
  if ($m.archivo -like '*.R') {
    $c = [IO.File]::ReadAllText($src, $utf8NoBom)
    [IO.File]::WriteAllText($m.destino, $c, $utf8NoBom)
  } else {
    [IO.File]::Copy($src, $m.destino, $true)
  }
  $h = (Get-FileHash $m.destino -Algorithm SHA256).Hash
  if ($h -ne $m.sha256) { Write-Error "Hash de destino no coincide: $($m.destino)"; exit 1 }
  Write-Host "OK $($m.destino)"
}
Get-ChildItem 'C:\NEVEN' -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
Write-Host "Backup: $backup"
Write-Host 'Siguiente: reiniciar Excel (recarga el dispatcher R y los .jl/.py) y reiniciar Studio.'