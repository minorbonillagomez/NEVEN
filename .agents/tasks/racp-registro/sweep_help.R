args <- commandArgs(TRUE)
fdir <- args[1]; startup <- args[2]
options(warn = -1)
fl <- list.files(fdir, pattern = "\\.[rR]$", full.names = TRUE)
fl <- fl[order(tolower(basename(fl)))]
suppressMessages(try(source(startup, encoding = "UTF-8", local = FALSE), silent = TRUE))
for (f in fl) invisible(try(suppressMessages(suppressWarnings(capture.output(source(f, encoding = "UTF-8", local = FALSE)))), silent = TRUE))
lf <- NEVEN$list.functions()
rows <- list()
for (e in lf) {
  d <- e$attributes$description
  if (is.null(d)) next
  if (is.list(d)) {
    for (n in names(d)) {
      v <- d[[n]]; if (!is.character(v)) next
      rows[[length(rows) + 1]] <- data.frame(fn = e$name, item = if (n == "Detalle") "<funcion>" else n,
        chars = nchar(v[1], "chars"), bytes = nchar(v[1], "bytes"), stringsAsFactors = FALSE)
    }
  } else if (is.character(d)) {
    rows[[length(rows) + 1]] <- data.frame(fn = e$name, item = "<funcion>", chars = nchar(d[1], "chars"), bytes = nchar(d[1], "bytes"), stringsAsFactors = FALSE)
  }
}
df <- do.call(rbind, rows)
cat("funciones en lista:", length(lf), " con descripcion:", length(unique(df$fn)), " items medidos:", nrow(df), "\n")
cat("ACP en lista:", any(vapply(lf, function(e) e$name == "ACP", TRUE)), "\n")
big <- df[df$chars > 200 | df$bytes > 255, ]
big <- big[order(-big$chars), ]
print(big, row.names = FALSE)
cat("MAX chars:", max(df$chars), " >255 chars:", sum(df$chars > 255), " >255 bytes:", sum(df$bytes > 255), "\n")
