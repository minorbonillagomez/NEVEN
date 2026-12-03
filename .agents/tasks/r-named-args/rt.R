r <- as.data.frame(testthat::test_dir("tests", filter = "named_args|mr_roc_cholesky", reporter = "silent", stop_on_failure = FALSE))
cat(R.version.string, "failed:", sum(r$failed), "passed:", sum(r$passed), "err:", sum(r$error), "\n")
