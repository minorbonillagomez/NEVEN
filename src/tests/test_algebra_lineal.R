# Pruebas de R.Descomposicion, R.PropiedadesMatriz, R.ResolverSistema y el alias MM_Algebra.C.
# Ejecutar desde src: Rscript -e "testthat::test_file('tests/test_algebra_lineal.R')"
library(testthat)
.h <- Filter(file.exists, c("acp_helpers.R", "tests/acp_helpers.R", "src/tests/acp_helpers.R"))[1]
source(.h)
.root <- .acp_src_root()
for (.f in c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-MT-AlgebraLineal.R")) {
  suppressWarnings(source(file.path(.root, "libreria/R", .f), encoding = "UTF-8", local = FALSE))
}
.dir <- file.path(.root, "tests/data/algebra")
A1  <- rbind(c(4, 4, 2, 1), c(3, 5, 3, 2), c(2, 1, 6, 6), c(2, 2, 3, 7))
A2  <- rbind(c(4, 1, 0.5), c(1, 3, 0.2), c(0.5, 0.2, 2))
H6  <- outer(1:6, 1:6, function(i, j) 1 / (i + j - 1))
R1  <- rbind(c(1, 2, 3), c(4, 5, 6), c(7, 8, 10), c(2, 1, 0))
ROT <- rbind(c(0, -1), c(1, 0))
rng <- function(M) .acp_rango(paste0("C", seq_len(ncol(M))), M)
rb  <- function(v) .acp_rango("b", matrix(v, ncol = 1))
D <- function(A, k) Descomposicion(rng(A), TipoOutput = k)
P <- function(A, k) PropiedadesMatriz(rng(A), TipoOutput = k)
S <- function(A, b, k) ResolverSistema(rng(A), if (is.null(b)) NULL else rb(b), TipoOutput = k)
rel <- function(a, b) max(abs(a - b)) / max(1, max(abs(b)))
.lee <- function(f) { m <- .acp_csv_leer(file.path(.dir, f)); suppressWarnings(matrix(as.numeric(m), nrow = nrow(m))) }

test_that("la firma de las tres funciones son las 7 posiciones del contrato", {
  pos <- c("SetDatosX", "SetDatosY", "Escala", "Categorica", "Filtro", "TipoOutput", "SetDatosPredecir")
  for (f in list(Descomposicion, PropiedadesMatriz, ResolverSistema)) {
    expect_equal(names(formals(f)), pos)
    expect_equal(formals(f)$TipoOutput, 0)
    d <- attr(f, "description")
    expect_equal(names(d), c("Detalle", pos))
    expect_true(all(nchar(unlist(d)) <= 255))
  }
})
test_that("Descomposicion coincide con base R", {
  for (A in list(A1, A2, H6)) {
    L <- D(A, 1); U <- D(A, 2); Pm <- D(A, 3)
    expect_lt(rel(Pm %*% A, L %*% U), 1e-13)
    expect_true(all(L[upper.tri(L)] == 0) && all(diag(L) == 1))
    expect_true(all(U[lower.tri(U)] == 0))
    Q <- D(A, 4); Rm <- D(A, 5)
    expect_lt(rel(Q %*% Rm, A), 1e-12)
    expect_true(all(diag(Rm) >= 0))
    expect_lt(rel(crossprod(Q), diag(nrow(A))), 1e-12)
    s <- svd(A)$d
    expect_lt(rel(as.numeric(D(A, 7)), s), 1e-12)
    expect_lt(rel(D(A, 6) %*% diag(as.numeric(D(A, 7))) %*% D(A, 8), A), 1e-11)
    expect_lt(rel(A %*% D(A, 11) %*% A, A), 1e-8)
    expect_equal(dim(D(A, 7)), c(nrow(A), 1))
  }
  expect_lt(rel(D(A2, 11), solve(A2)), 1e-12)
  expect_lt(rel(as.numeric(D(A2, 9)), sort(eigen(A2, symmetric = TRUE)$values, decreasing = TRUE)), 1e-12)
  V <- D(A2, 10)
  expect_lt(rel(A2 %*% V, V %*% diag(as.numeric(D(A2, 9)))), 1e-11)
  expect_true(all(apply(V, 2, function(v) v[which(abs(v) > 1e-10)[1]] > 0)))
  expect_lt(rel(as.numeric(D(A1, 9)), sort(Re(eigen(A1)$values), decreasing = TRUE)), 1e-10)
  # Rectangular
  expect_equal(dim(D(R1, 4)), c(4, 3))
  expect_lt(rel(D(R1, 4) %*% D(R1, 5), R1), 1e-12)
  expect_lt(rel(D(R1, 3) %*% R1, D(R1, 1) %*% D(R1, 2)), 1e-13)
  expect_equal(dim(D(R1, 1)), c(4, 3)); expect_equal(dim(D(R1, 2)), c(3, 3))
  # Complejos: [Re Im]
  expect_equal(D(ROT, 9), rbind(c(0, 1), c(0, -1)))
  W <- D(ROT, 10)
  expect_equal(dim(W), c(2, 4))
  expect_true(is.double(W))
})
test_that("PropiedadesMatriz coincide con base R", {
  for (A in list(A1, A2, H6)) {
    s <- svd(A)$d
    expect_lt(abs(P(A, 1) - det(A)) / abs(det(A)), 1e-12)
    expect_equal(P(A, 2), nrow(A))
    expect_equal(P(A, 3), sum(diag(A)))
    expect_lt(abs(P(A, 4) / (s[1] / s[length(s)]) - 1), 1e-12)
    expect_equal(P(A, 5), norm(A, "F"))
    expect_equal(P(A, 6), norm(A, "1"))
    expect_lt(abs(P(A, 7) / s[1] - 1), 1e-12)
    expect_equal(P(A, 8), norm(A, "I"))
  }
  expect_equal(P(matrix(c(1, 2, 2, 4), 2), 2), 1)
  expect_equal(P(R1, 2), 3)
  expect_error(P(R1, 1), "cuadrada")
  expect_error(P(R1, 3), "cuadrada")
})
test_that("ResolverSistema: x e inversa; Hilbert 6x6 contra solve(H, b)", {
  b <- as.numeric(1:6)
  x <- S(H6, b, 1)
  expect_equal(dim(x), c(6, 1))
  expect_lt(max(abs(x - solve(H6, b))) / max(abs(solve(H6, b))), 1e-12)
  b1 <- c(1, 2, 3, 4)
  expect_lt(rel(A1 %*% S(A1, b1, 1), matrix(b1, ncol = 1)), 1e-12)
  expect_lt(rel(S(A1, NULL, 2), solve(A1)), 1e-13)
  expect_lt(rel(S(A1, NULL, 2) %*% A1, diag(4)), 1e-12)
})
test_that("entradas 1e-9 y 1e9 no pierden precision", {
  for (esc in c(1e-9, 1e9)) {
    A <- A2 * esc
    expect_lt(abs(P(A, 3) / (esc * sum(diag(A2))) - 1), 1e-14)
    expect_lt(rel(D(A, 7) / esc, matrix(svd(A2)$d, ncol = 1)), 1e-12)
    expect_lt(max(abs(S(A, NULL, 2) * esc - solve(A2))), 1e-12)
  }
})
test_that("la salida es numerica pura, sin nombres ni redondeo", {
  r <- D(A2, 1)
  expect_true(is.matrix(r) && is.double(r))
  expect_null(dimnames(r))
  expect_null(names(P(A2, 1)))
  expect_false(identical(D(A2, 11)[1, 1], round(D(A2, 11)[1, 1], 6)))
})
test_that("errores claros", {
  expect_error(Descomposicion(TipoOutput = 1), "SetDatosX es obligatorio")
  expect_error(D(A2, 99), "no existe")
  expect_error(D(A2, 1.5), "no existe")
  expect_error(D(R1, 9), "cuadrada")
  expect_error(P(R1, 1), "cuadrada")
  expect_error(S(matrix(c(1, 2, 2, 4), 2), c(1, 1), 1), "singular")
  expect_error(S(matrix(c(1, 2, 2, 4), 2), NULL, 2), "singular")
  expect_error(S(R1, NULL, 2), "cuadrada")
  expect_error(S(A2, NULL, 1), "SetDatosY")
  expect_error(S(A2, c(1, 2), 1), "filas")
  B <- A2; B[2, 2] <- NA
  expect_error(D(B, 1), "vacias")
  X <- rng(A2); X[[2, 2]] <- "abc"
  expect_error(Descomposicion(X, TipoOutput = 1), "no numericas")
  expect_error(Descomposicion(matrix(list("C1"), 1, 1), TipoOutput = 1), "al menos una fila")
  expect_error(ResolverSistema(rng(A2), .acp_rango(c("b", "c"), cbind(1:3, 1:3)), TipoOutput = 1), "una sola columna")
})
test_that("TipoOutput 0 devuelve la ayuda sin datos", {
  a <- Descomposicion()
  expect_equal(nrow(a), 12); expect_equal(a$TipoOutput, 0:11)
  expect_equal(nrow(PropiedadesMatriz()), 9)
  expect_equal(nrow(ResolverSistema(TipoOutput = 0)), 3)
  expect_equal(Descomposicion(TipoOutput = NULL), a)
  expect_equal(Descomposicion(TipoOutput = -1), a)
})
test_that("MM_Algebra.C devuelve lo mismo que las formulas antiguas de base R", {
  M <- rng(A2)
  DT <- as.matrix(R4XCL_INT_DATOS(SetDatosX = M))
  expect_equal(MM_Algebra.C(M, 1), chol(DT))
  expect_equal(MM_Algebra.C(M, 2), data.frame(X = as.numeric(eigen(DT)$values)))
  expect_equal(MM_Algebra.C(M, 3), matrix(as.numeric(eigen(DT)$vectors), nrow = 3, ncol = 3))
  expect_equal(MM_Algebra.C(M, 4), qr(DT)$qr)
  expect_equal(MM_Algebra.C(M, 5), solve(DT))
  expect_equal(MM_Algebra.C(M, 6), svd(DT)$u)
  expect_equal(MM_Algebra.C(M, 7), diag(DT))
  expect_equal(MM_Algebra.C(M, 8), t(DT))
  expect_equal(MM_Algebra.C(M, 9), "Revisar par\u00e1metros disponibles")
  expect_equal(MM_Algebra.C(M, 0), R4XCL_INT_PROCEDIMIENTOS()$ALGEBRA)
  expect_equal(unname(MM_Algebra.C(M, 5)), S(A2, NULL, 2))
  expect_equal(names(formals(MM_Algebra.C)), c("SetDatosX", "TipoOutput"))
  expect_false(is.null(attr(MM_Algebra.C, "description")))
})
test_that("las salidas de referencia en tests/data/algebra se reproducen", {
  man <- .acp_csv_leer(file.path(.dir, "casos.csv"))
  mats <- list(A1 = A1, A2 = A2, H6 = H6, R1 = R1, ROT = ROT)
  bs <- list(A1 = c(1, 2, 3, 4), A2 = c(1, 2, 3), H6 = as.numeric(1:6))
  expect_gt(nrow(man), 70)
  for (i in 2:nrow(man)) {
    n <- man[i, 1]; k <- as.numeric(man[i, 3])
    r <- switch(man[i, 2],
      desc  = D(mats[[n]], k),
      prop  = P(mats[[n]], k),
      resol = S(mats[[n]], if (k == 1) bs[[n]] else NULL, k))
    r <- as.matrix(r)
    expect_null(.acp_comparar(matrix(.acp_celda(unclass(r)), nrow(r), ncol(r)),
                              .acp_csv_leer(file.path(.dir, man[i, 4])), tol = 1e-12), info = man[i, 4])
  }
  expect_equal(.lee("A2_b.csv")[-1, 1], bs$A2)
})
