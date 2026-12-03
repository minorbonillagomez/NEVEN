# Ensayo completo deploy, verify, rollback sobre una copia minima de C:\NEVEN en %TEMP%. No toca C:\NEVEN.
#   .\Test-Sandbox.ps1 [-ConVisorPrevio]   # -ConVisorPrevio: simula que graficos-visor ya dejo J4XCL-Visor.jl
param([switch]$ConVisorPrevio)
$ErrorActionPreference = 'Stop'
$sb = Join-Path ([IO.Path]::GetTempPath()) ("neven_sb_" + [guid]::NewGuid().ToString('N').Substring(0, 8)); $root = Join-Path $sb 'NEVEN'
foreach ($d in 'functions', 'startup') { [IO.Directory]::CreateDirectory("$root\$d") | Out-Null }
foreach ($r in 'functions\functions.jl', 'startup\datalab_handler.py') { [IO.File]::Copy("C:\NEVEN\$r", "$root\$r") }
New-Item -ItemType Directory "$root\startup\__pycache__" | Out-Null; 'x' | Set-Content "$root\startup\__pycache__\a.pyc"
$m = Get-Content "$PSScriptRoot\manifest.json" -Raw | ConvertFrom-Json
if ($ConVisorPrevio) { [IO.File]::Copy(($m.files | Where-Object sharedWith).source, "$root\functions\J4XCL-Visor.jl") }
$txt = (Get-Content "$PSScriptRoot\manifest.json" -Raw).Replace('C:\\NEVEN', $root.Replace('\', '\\'))
if ($ConVisorPrevio) { $mm = $txt | ConvertFrom-Json }
$mf = "$sb\manifest.json"; [IO.File]::WriteAllText($mf, $txt)
Copy-Item "$PSScriptRoot\*.ps1" $sb
Push-Location $sb
try {
  & "$sb\Deploy-NEVEN.ps1" -Aprobado -Manifest $mf; if ($LASTEXITCODE -ne 0) { throw "deploy fallo" }
  if (Test-Path "$root\startup\__pycache__") { throw '__pycache__ no se limpio' }
  & "$sb\Deploy-NEVEN.ps1" -Aprobado -Manifest $mf; if ($LASTEXITCODE -eq 0) { throw 'un segundo despliegue deberia negarse (destino ya cambio)' } else { Write-Host '[ok] el segundo despliegue se niega' }
  & "$sb\Rollback-NEVEN.ps1" -Aprobado -Manifest $mf; if ($LASTEXITCODE -ne 0) { throw "rollback fallo" }
  Write-Host "SANDBOX OK ($sb)" -ForegroundColor Green
} finally { Pop-Location }
