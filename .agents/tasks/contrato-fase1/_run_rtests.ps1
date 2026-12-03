$ErrorActionPreference = 'Continue'
Set-Location 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src'
$rs = 'C:\Program Files\R\R-4.6.1\bin\Rscript.exe'
foreach ($t in 'test_named_args_r.R', 'test_mr_roc_cholesky.R', 'test_r_object_to_slots.R') {
  Write-Output "##### $t"
  & $rs -e "library(testthat); r <- as.data.frame(test_file('tests/$t', reporter='summary')); cat('RESULT tests=', nrow(r), ' failed=', sum(r\`$failed), ' errors=', sum(r\`$error), ' skipped=', sum(r\`$skipped), '\n')" 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -notmatch 'svDialogs' }
}
Write-Output "##### python"
Set-Location 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src'
python -m pytest tests/test_neven_lint.py tests/test_sidecars_roc_cholesky.py -q 2>&1 | Select-Object -Last 15
