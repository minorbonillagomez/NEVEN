library(testthat)
setwd("F:/ANTIGRAVITY/2026/NEVEN/.worktrees/contrato-fase1/src")
fs <- c("test_contrato_envoltorios.R", "test_named_args_r.R", "test_mr_roc_cholesky.R", "test_r_object_to_slots.R",
        "test_ad_funciones.R", "test_rg_avanzado.R", "test_rg_basico.R", "test_rg_econometrico.R", "test_gr_funciones.R")
for (f in fs) {
  r <- tryCatch(as.data.frame(test_file(file.path("tests", f), reporter = "silent", stop_on_failure = FALSE)),
                error = function(e) { cat("ERROR", f, conditionMessage(e), "\n"); NULL })
  if (!is.null(r)) cat("RESULT", f, "tests=", nrow(r), "failed=", sum(r$failed), "errors=", sum(r$error),
                       "skipped=", sum(r$skipped), "passed=", sum(r$passed), "\n")
}
