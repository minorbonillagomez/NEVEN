$ErrorActionPreference = 'Continue'
Set-Location 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\a03-descarga'
$env:PYTHONDONTWRITEBYTECODE = '1'
"=== suelto: test_audiobook_download_a03.py ==="
python -m pytest src/tests/test_audiobook_download_a03.py -q -p no:cacheprovider --tb=line 2>&1 | Select-Object -Last 12
"=== lista de NUEVOS del runner ==="
Get-Content 'F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\a03-descarga\deploy\pre_suite_runner.log' | Where-Object { $_ -match '\[NUEVO\]' } | ForEach-Object { $_.Trim() }
"=== primer error del runner con traza ==="
$r = Get-Content 'F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\a03-descarga\deploy\pre_suite_runner.log'
$i = ($r | Select-String -Pattern 'test_constants_and_listings' | Select-Object -First 1).LineNumber
if ($i) { $r[($i-1)..([Math]::Min($r.Count-1,$i+12))] }
