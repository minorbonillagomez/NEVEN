$ErrorActionPreference = 'Continue'
Set-Location 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src'
$files = Get-ChildItem -Recurse -Filter 'test_*.py' | Where-Object { $_.FullName -notmatch '\\(node_modules|Build|Dist|_deps|Releases|external|libreria|Include|\.git)\\' } | Sort-Object FullName
foreach ($f in $files) {
  $rel = $f.FullName.Substring((Get-Location).Path.Length + 1).Replace('\', '/')
  $out = Join-Path $env:TEMP ('pt_' + [guid]::NewGuid().ToString('N') + '.txt')
  $p = Start-Process python -ArgumentList '-m', 'pytest', $rel, '-q', '-rfE', '--import-mode=importlib', '-p', 'no:cacheprovider' -NoNewWindow -PassThru -RedirectStandardOutput $out -RedirectStandardError ($out + '.err')
  if (-not $p.WaitForExit(240000)) {
    & taskkill /F /T /PID $p.Id | Out-Null
    Write-Output "TIMEOUT $rel"
  }
  $txt = Get-Content $out -ErrorAction SilentlyContinue
  $sum = ($txt | Select-String -Pattern '(passed|failed|error|no tests ran|skipped)' | Select-Object -Last 1).Line
  Write-Output "FILE $rel :: $sum"
  $txt | Where-Object { $_ -match '^(FAILED|ERROR) ' } | ForEach-Object { Write-Output "  $_" }
  Remove-Item $out, ($out + '.err') -ErrorAction SilentlyContinue
}
Write-Output '=== PYTEST DONE'
