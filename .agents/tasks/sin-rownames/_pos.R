options(warn=-1)
src <- function(f) invisible(capture.output(suppressMessages(suppressWarnings(try(source(f, encoding="UTF-8"), silent=TRUE)))))
root <- "F:/ANTIGRAVITY/2026/NEVEN/.worktrees/sin-rownames/src/"
src(paste0(root,"startup/startup.r"))
fs <- list.files(paste0(root,"libreria/R"), pattern="\\.[rR]$", full.names=TRUE); fs <- fs[order(toupper(basename(fs)))]
for (f in fs) src(f)
lf <- NEVEN$list.functions(); out <- character()
for (x in lf) { n <- x$name; f <- get(n); fm <- formals(f); nm <- names(fm); i <- which(tolower(nm)=="tipooutput"); if (!length(i)) next
  d <- tryCatch(paste(deparse(fm[[i]]), collapse=""), error=function(e) "?")
  out <- c(out, sprintf('%s\t%d\t%s\t%d', n, i, d, length(nm))) }
writeLines(out, "F:/ANTIGRAVITY/2026/NEVEN/.agents/tasks/sin-rownames/_tipooutput_pos.tsv")