$ErrorActionPreference = 'Continue'
if (Get-Process -Name EXCEL -ErrorAction SilentlyContinue) { "ABORTA: Excel abierto"; return }
"Excel cerrado"
# parar solo los servidores de NEVEN de produccion
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -match 'C:\\NEVEN\\taskpane\\start_studio\.py|neven_audiobook_server\.py' } | ForEach-Object {
  taskkill /PID $_.ProcessId /T /F 2>&1 | Out-Null; "detenido pid $($_.ProcessId): $($_.CommandLine.Substring(0,[Math]::Min(90,$_.CommandLine.Length)))"
}
Start-Sleep -Seconds 3
foreach ($p in 5555,5557) { "puerto $p escucha: $([bool](Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue))" }
$logBefore = (Get-Item 'C:\NEVEN\neven_http.log').Length
$wt = 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\a03-descarga'
Set-Location $wt
$env:PYTHONDONTWRITEBYTECODE = '1'
python src/scripts/run_python_tests.py *> "$wt\..\..\.agents\tasks\a03-descarga\deploy\pre_suite_runner.log"
"RUNNER_EXIT=$LASTEXITCODE"
Get-Content "$wt\..\..\.agents\tasks\a03-descarga\deploy\pre_suite_runner.log" | Where-Object { $_ -match 'recogidos|pasados|esperado|nuevo|saltados|fallad' } | Select-Object -First 8 | ForEach-Object { "  $($_.Trim())" }
Get-Content "$wt\..\..\.agents\tasks\a03-descarga\deploy\pre_suite_runner.log" | Where-Object { $_ -match 'NUEVO|nuevo:' } | Select-Object -First 10 | ForEach-Object { "  $($_.Trim().Substring(0,[Math]::Min(150,$_.Trim().Length)))" }
"log de produccion cambio: $((Get-Item 'C:\NEVEN\neven_http.log').Length -ne $logBefore)"
