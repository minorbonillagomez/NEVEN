options(width=250, warn=-1)
root <- "F:/ANTIGRAVITY/2026/NEVEN/.worktrees/sin-rownames/src/"
q <- function(f) suppressMessages(suppressWarnings(try(source(f, encoding="UTF-8"), silent=TRUE)))
q(paste0(root,"startup/startup.r"))
fs <- list.files(paste0(root,"libreria/R"), pattern="\\.[rR]$", full.names=TRUE); fs <- fs[order(toupper(basename(fs)))]
invisible(capture.output(for (f in fs) q(f)))
lf <- NEVEN$list.functions()
for (x in lf) { n <- x$name; if (grepl("Studio|^R4XCL_INT|^GR_|^NEVEN|^UT_|^UC_|^instalar|^paquetes|^verificar|^src|^BERT|^r_object|^Map$|^MP_|^D3|Dash|Esquisse|^DS_|^TM_", n)) next
  f <- get(n); fm <- names(formals(f)); a <- x$arguments
  to <- ""; for (ar in a) if (identical(ar$name,"TipoOutput")) to <- substr(ar$description,1,200)
  cat(n, "(", paste(fm, collapse=","), ")\n   TO: ", to, "\n") }