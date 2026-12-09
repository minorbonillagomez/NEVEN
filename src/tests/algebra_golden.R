# Genera los valores de referencia del algebra lineal (tests/data/algebra/) con la propia R.
# Ejecutar desde src:  Rscript tests/algebra_golden.R
# Escribe las entradas (<mat>.csv con encabezado C1..Cn, <mat>_b.csv con encabezado b) y un CSV por (matriz, funcion, salida),
# mas casos.csv. Julia (test_algebra_lineal.jl) lee estos CSV y compara con tolerancia.
source(file.path(Filter(function(d) file.exists(file.path(d, "tests/acp_helpers.R")), c(getwd(), file.path(getwd(), "src")))[1], "tests/acp_helpers.R"))
root <- .acp_src_root()
for (f in c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-MT-AlgebraLineal.R")) {
  suppressWarnings(source(file.path(root, "libreria/R", f), encoding = "UTF-8", local = FALSE))
}
out <- file.path(root, "tests/data/algebra")
dir.create(out, showWarnings = FALSE, recursive = TRUE)
w <- function(m, f) .acp_csv_escribir(m, file.path(out, f))
A1  <- rbind(c(4, 4, 2, 1), c(3, 5, 3, 2), c(2, 1, 6, 6), c(2, 2, 3, 7))
A2  <- rbind(c(4, 1, 0.5), c(1, 3, 0.2), c(0.5, 0.2, 2))
H6  <- outer(1:6, 1:6, function(i, j) 1 / (i + j - 1))
R1  <- rbind(c(1, 2, 3), c(4, 5, 6), c(7, 8, 10), c(2, 1, 0))
ROT <- rbind(c(0, -1), c(1, 0))
mats <- list(A1 = A1, A2 = A2, H6 = H6, R1 = R1, ROT = ROT)
bs   <- list(A1 = c(1, 2, 3, 4), A2 = c(1, 2, 3), H6 = as.numeric(1:6))
# Rango como lo ve la funcion: encabezado en la fila 1
rng <- function(M) .acp_rango(paste0("C", seq_len(ncol(M))), M)
for (n in names(mats)) w(rbind(paste0("C", seq_len(ncol(mats[[n]]))), apply(mats[[n]], 2, .acp_celda)), paste0(n, ".csv"))
for (n in names(bs)) w(rbind("b", matrix(.acp_celda(bs[[n]]), ncol = 1)), paste0(n, "_b.csv"))
sal <- function(r) { r <- as.matrix(r); dimnames(r) <- NULL; matrix(.acp_celda(unclass(r)), nrow = nrow(r), ncol = ncol(r)) }
man <- rbind(c("matriz", "funcion", "salida", "archivo"))
reg <- function(n, fn, k, r) {
  f <- sprintf("%s_%s_t%d.csv", n, fn, k)
  w(sal(r), f)
  man <<- rbind(man, c(n, fn, k, f))
}
# Descomposicion: todas sobre A1, A2, H6, R1 salvo las que exigen cuadrada; ROT solo valores propios
for (n in c("A1", "A2", "H6", "R1")) {
  for (k in 1:11) {
    if (n == "R1" && k %in% 9:10) next
    reg(n, "desc", k, Descomposicion(rng(mats[[n]]), TipoOutput = k))
  }
}
reg("ROT", "desc", 9, Descomposicion(rng(ROT), TipoOutput = 9))
# PropiedadesMatriz: R1 no es cuadrada (sin determinante ni traza)
for (n in c("A1", "A2", "H6", "R1")) {
  for (k in 1:8) {
    if (n == "R1" && k %in% c(1, 3)) next
    reg(n, "prop", k, PropiedadesMatriz(rng(mats[[n]]), TipoOutput = k))
  }
}
# ResolverSistema
for (n in names(bs)) {
  reg(n, "resol", 1, ResolverSistema(rng(mats[[n]]), .acp_rango("b", matrix(bs[[n]], ncol = 1)), TipoOutput = 1))
  reg(n, "resol", 2, ResolverSistema(rng(mats[[n]]), TipoOutput = 2))
}
w(man, "casos.csv")
cat("Generados", nrow(man) - 1, "casos en", out, "\n")
