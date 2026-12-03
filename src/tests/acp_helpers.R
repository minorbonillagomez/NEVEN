# Ayudantes compartidos por acp_golden.R y test_acp_paridad.R (paridad de ACP entre R, Julia y Python).
# Los valores de referencia (tests/data/acp/*.csv) los genera R con ACP() y los leen las pruebas de los tres motores.
.acp_src_root <- function() {
  cand <- c(getwd(), file.path(getwd(), ".."), file.path(getwd(), "src"))
  Filter(function(d) dir.exists(file.path(d, "libreria/R")), cand)[1]
}
.acp_cargar <- function(root = .acp_src_root(), con_ml = FALSE) {
  fs <- c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-0-Visor.R", "R4XCL-AD-ACP.R")
  if (con_ml) fs <- c(fs, "R4XCL-RG-ML-Avanzado.R")
  for (f in fs) suppressWarnings(source(file.path(root, "libreria/R", f), encoding = "UTF-8", local = FALSE))
}
# Rango de Excel: matriz de listas con el encabezado en la fila 1 (como llega a las funciones R)
.acp_rango <- function(hdr, vals) {
  vals <- as.matrix(vals)
  m <- matrix(list(), nrow = nrow(vals) + 1, ncol = ncol(vals))
  for (j in seq_len(ncol(vals))) { m[1, j] <- list(hdr[j]); m[-1, j] <- as.list(vals[, j]) }
  m
}
.acp_celda <- function(v) if (is.numeric(v)) sprintf("%.17g", v) else as.character(v)
# Disposicion que ve el usuario en la hoja: fila de encabezado, columna de nombres con esquina "" y
# sin nombres de fila que sean enteros crecientes (D9). Devuelve una matriz de caracteres.
.acp_layout <- function(x) {
  if (is.null(dim(x))) return(matrix(as.character(x), ncol = 1))
  cn <- colnames(x); rn <- rownames(x)
  if (is.data.frame(x)) {
    M <- do.call(cbind, lapply(x, .acp_celda))
  } else {
    M <- matrix(.acp_celda(unclass(x)), nrow = nrow(x), ncol = ncol(x))
  }
  if (!is.null(rn) && !identical(rn, as.character(seq_len(nrow(x))))) {
    M <- cbind(rn, M)
    if (!is.null(cn)) cn <- c("", cn)
  }
  if (!is.null(cn)) M <- rbind(cn, M)
  dimnames(M) <- NULL
  M
}
.acp_csv_escribir <- function(m, path) {
  m <- as.matrix(m)
  lin <- apply(m, 1, function(r) paste0('"', gsub('"', '""', r, fixed = TRUE), '"', collapse = ","))
  con <- file(path, "wb"); on.exit(close(con))
  writeBin(charToRaw(enc2utf8(paste0(paste(lin, collapse = "\n"), "\n"))), con)
}
.acp_csv_leer <- function(path) {
  d <- read.csv(path, header = FALSE, colClasses = "character", na.strings = character(0),
                fileEncoding = "UTF-8", check.names = FALSE, blank.lines.skip = FALSE)
  m <- as.matrix(d); dimnames(m) <- NULL; m
}
# Compara dos matrices de caracteres: celdas numericas con tolerancia, el resto por igualdad.
.acp_comparar <- function(a, b, tol = 1e-8) {
  if (!identical(dim(a), dim(b))) return(paste("dimensiones", paste(dim(a), collapse = "x"), "vs", paste(dim(b), collapse = "x")))
  for (i in seq_len(nrow(a))) for (j in seq_len(ncol(a))) {
    x <- a[i, j]; y <- b[i, j]
    nx <- suppressWarnings(as.numeric(x)); ny <- suppressWarnings(as.numeric(y))
    if (!is.na(nx) && !is.na(ny)) {
      if (abs(nx - ny) > tol) return(sprintf("celda [%d,%d]: %s vs %s", i, j, x, y))
    } else if (!identical(x, y)) return(sprintf("celda [%d,%d]: '%s' vs '%s'", i, j, x, y))
  }
  NULL
}