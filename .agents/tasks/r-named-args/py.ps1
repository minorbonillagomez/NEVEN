Set-Location 'F:/ANTIGRAVITY/2026/NEVEN/.worktrees/r-named-args/src'
$files = git ls-files '*test_*.py'
foreach ($f in $files) {
  $out = "F:/ANTIGRAVITY/2026/NEVEN/.agents/tasks/r-named-args/py/" + ($f -replace '[\\/]','__') + '.txt'
  $p = Start-Process python -ArgumentList @('-m','pytest','-q','--no-header','-rfE',$f.Replace('\','/')) -WorkingDirectory 'F:/ANTIGRAVITY/2026/NEVEN/.worktrees/r-named-args/src' -RedirectStandardOutput $out -RedirectStandardError ($out+'.err') -PassThru -NoNewWindow
  if (-not $p.WaitForExit(240000)) { $p.Kill(); Add-Content "F:/ANTIGRAVITY/2026/NEVEN/.agents/tasks/r-named-args/py_summary.txt" "TIMEOUT $f" } else { Add-Content "F:/ANTIGRAVITY/2026/NEVEN/.agents/tasks/r-named-args/py_summary.txt" ("exit " + $p.ExitCode + " $f") }
}
Add-Content "F:/ANTIGRAVITY/2026/NEVEN/.agents/tasks/r-named-args/py_summary.txt" 'DONE'

