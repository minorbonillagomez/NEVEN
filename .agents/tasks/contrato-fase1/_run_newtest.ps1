Set-Location 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src'
& 'C:\Program Files\R\R-4.6.1\bin\Rscript.exe' -e "library(testthat); r <- as.data.frame(test_file('tests/test_contrato_envoltorios.R', reporter='summary')); print(r[, c('test','nb','failed','skipped','error','warning')])" 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -notmatch 'svDialogs' }
