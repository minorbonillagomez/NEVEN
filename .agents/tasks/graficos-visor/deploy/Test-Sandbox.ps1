# Prueba de Deploy/Rollback/Verify contra una copia de C:\NEVEN en %TEMP% (no toca produccion).
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$sb = Join-Path $env:TEMP 'neven_sandbox'
if (Test-Path $sb) { Remove-Item $sb -Recurse -Force }
$m = Get-Content "$here\manifest.json" -Raw | ConvertFrom-Json
foreach ($f in $m.files) {
  if ($f.destSha256Current) {
    $rel = $f.destination.Substring($m.prodRoot.Length + 1); $d = Join-Path "$sb\NEVEN" $rel
    [IO.Directory]::CreateDirectory((Split-Path $d -Parent)) | Out-Null; [IO.File]::Copy($f.destination, $d, $true)
  }
  $f.destination = Join-Path "$sb\NEVEN" $f.destination.Substring($m.prodRoot.Length + 1)
}
$m.prodRoot = "$sb\NEVEN"; $m.backupDir = "$sb\backup"; $m.cleanPycache = @("$sb\NEVEN\startup\__pycache__")
$mp = "$sb\manifest-sandbox.json"
[IO.File]::WriteAllText($mp, ($m | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding($false)))
function Run($name, [scriptblock]$b) { Write-Host "---- $name"; & $b; Write-Host "     exit=$LASTEXITCODE" }
Run 'deploy sin -Aprobado (debe negarse)' { powershell -NoProfile -File "$here\Deploy-NEVEN.ps1" -Manifest $mp 2>&1 | select -last 2 }
Run 'verify Original antes de desplegar' { powershell -NoProfile -File "$here\Verify-NEVEN.ps1" -Estado Original -Manifest $mp 2>&1 | select -last 2 }
Run 'deploy -Aprobado' { powershell -NoProfile -File "$here\Deploy-NEVEN.ps1" -Aprobado -Manifest $mp 2>&1 | select -last 6 }
Run 'verify Desplegado' { powershell -NoProfile -File "$here\Verify-NEVEN.ps1" -Estado Desplegado -Manifest $mp 2>&1 | select -last 1 }
Run 'segundo deploy (backup ya existe: debe negarse)' { powershell -NoProfile -File "$here\Deploy-NEVEN.ps1" -Aprobado -Manifest $mp 2>&1 | select -last 1 }
Run 'rollback -Aprobado' { powershell -NoProfile -File "$here\Rollback-NEVEN.ps1" -Aprobado -Manifest $mp 2>&1 | select -last 3 }
Run 'verify Original tras rollback' { powershell -NoProfile -File "$here\Verify-NEVEN.ps1" -Estado Original -Manifest $mp 2>&1 | select -last 1 }
Remove-Item $sb -Recurse -Force
