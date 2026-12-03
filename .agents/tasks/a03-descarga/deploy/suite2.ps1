$ErrorActionPreference = 'Continue'
Remove-Item Env:PYTHONDONTWRITEBYTECODE -ErrorAction SilentlyContinue
foreach ($p in 5555,5557) { "puerto $p escucha: $([bool](Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue))" }
$logBefore = (Get-Item 'C:\NEVEN\neven_http.log').Length
Set-Location 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\a03-descarga'
$out = 'F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\a03-descarga\deploy\suite2_runner.log'
python src/scripts/run_python_tests.py *> $out
"RUNNER_EXIT=$LASTEXITCODE"
Get-Content $out | Where-Object { $_ -match 'recogidos|pasados|esperado-fallo \(|fallos nuevos' } | Select-Object -First 5 | ForEach-Object { "  $($_.Trim())" }
Get-Content $out | Where-Object { $_ -match '\[NUEVO\]' } | ForEach-Object { "  $($_.Trim())" }
"log de produccion cambio: $((Get-Item 'C:\NEVEN\neven_http.log').Length -ne $logBefore)"
