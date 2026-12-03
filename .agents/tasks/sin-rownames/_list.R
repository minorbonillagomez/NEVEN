options(width=220, warn=-1)
root <- "F:/ANTIGRAVITY/2026/NEVEN/.worktrees/sin-rownames/src/"
src <- function(f) tryCatch(suppressWarnings(source(f, encoding="UTF-8")), error=function(e) cat("ERR", basename(f), conditionMessage(e), "\n"))
src(paste0(root,"startup/startup.r"))
fs <- list.files(paste0(root,"libreria/R"), pattern="\\.[rR]$", full.names=TRUE)
fs <- fs[order(toupper(basename(fs)))]
for (f in fs) src(f)
lf <- NEVEN$list.functions()
cat(class(lf), length(lf), "\n")
str(lf[[1]], max.level=1)
nm <- vapply(lf, function(x) x$name, "")
cat(nm, sep=" ")
