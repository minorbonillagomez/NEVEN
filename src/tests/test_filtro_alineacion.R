# Alineacion del Filtro con las filas de datos (INV-LR-01: fila 1 = encabezado; Filtro 0 = incluir, <>0 = excluir).
# Ejecutar desde src: Rscript -e "testthat::test_file('tests/test_filtro_alineacion.R')"
library(testthat)
.src_root <- Filter(function(d) dir.exists(file.path(d, "libreria/R")), c(getwd(), file.path(getwd(), "..")))[1]
.src_all <- function(files) for (f in files) suppressWarnings(source(file.path(.src_root, "libreria/R", f), encoding = "UTF-8", local = FALSE))
.src_all(c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-RG-Lineal.R", "R4XCL-RG-Poisson.R"))
.lm2 <- function(hdr, vals, nc) {
  m <- matrix(list(), nrow = nrow(vals) + 1, ncol = nc)
  for (j in 1:nc) { m[1, j] <- list(hdr[j]); m[-1, j] <- as.list(vals[, j]) }
  m
}
Yv <- matrix(c(2.4,-0.8,4.7,0,7.6,5.9,5.3,14.1,7.6,16,14.3,11.7), ncol = 1)
Xv <- cbind(1:12, c(2,5,3,7,4,6,8,3,9,5,7,10))
Fv <- c(0,0,1,0,0,1,0,0,1,0,0,1)
Y <- .lm2("Y", Yv, 1); X <- .lm2(c("X1","X2"), Xv, 2); Fl <- .lm2("Filtro", matrix(Fv, ncol = 1), 1)
.res_lm <- function(keep) {
  d <- data.frame(Y = Yv[, 1], X1 = Xv[, 1], X2 = Xv[, 2])[keep, ]
  unname(residuals(lm(Y ~ X1 + X2, d)))
}

test_that("MR_Lineal (caso ensayo-huecos) usa las filas con Filtro == 0", {
  r <- unlist(MR_Lineal(Y, X, 0, 0, Fl, NULL, 1, 12))
  esperado <- c(0.2358, -0.2981, -0.4072, 0.4970, 0.4085, -0.6079, 0.3831, -0.2112)
  expect_equal(unname(round(r, 4)), esperado)
  expect_equal(unname(r), .res_lm(Fv == 0), tolerance = 1e-8)
})

test_that("Filtro todo 0 no cambia nada", {
  F0 <- .lm2("Filtro", matrix(rep(0, 12), ncol = 1), 1)
  r0 <- unlist(MR_Lineal(Y, X, 0, 0, F0, NULL, 1, 12))
  rn <- unlist(MR_Lineal(Y, X, 0, 0, NULL, NULL, 1, 12))
  expect_length(r0, 12)
  expect_equal(unname(r0), unname(rn))
  expect_equal(unname(r0), .res_lm(rep(TRUE, 12)), tolerance = 1e-8)
})

test_that("Filtro con encabezado de texto, como data.frame y con celdas vacias", {
  Fdf <- data.frame(Filtro = as.character(Fv), stringsAsFactors = FALSE)
  DT <- R4XCL_INT_DATOS(SetDatosY = Y, SetDatosX = X, Escala = 0, Filtro = Fdf)
  expect_equal(DT$X1, c(1, 2, 4, 5, 7, 8, 10, 11))
  expect_equal(DT$Y, Yv[Fv == 0, 1])
  # una celda vacia (NA) cuenta como incluir
  Fna <- .lm2("Filtro", matrix(Fv, ncol = 1), 1); Fna[2, 1] <- list(NA)
  DT2 <- R4XCL_INT_DATOS(SetDatosY = Y, SetDatosX = X, Escala = 0, Filtro = Fna)
  expect_equal(DT2$X1, c(1, 2, 4, 5, 7, 8, 10, 11))
  # Filtro mas largo/corto que los datos: se ignora (no filtra)
  Fcorto <- .lm2("Filtro", matrix(c(1, 1, 1), ncol = 1), 1)
  expect_equal(nrow(suppressWarnings(R4XCL_INT_DATOS(SetDatosY = Y, SetDatosX = X, Escala = 0, Filtro = Fcorto))), 12)
})

test_that("MR_Poisson.C (otra funcion con Filtro) usa las filas correctas", {
  Yc <- matrix(c(1,0,2,3,1,4,2,6,3,8,5,9), ncol = 1)
  Yp <- .lm2("Y", Yc, 1)
  keep <- Fv == 0
  d <- data.frame(Y = Yc[, 1], X1 = Xv[, 1], X2 = Xv[, 2])[keep, ]
  esperado <- unname(coef(glm(Y ~ X1 + X2, family = poisson, data = d)))
  r <- MR_Poisson.C(Yp, X, 0, Fl, 1, NULL, 1)
  txt <- paste(unlist(r), collapse = "\n")  # salida stargazer: coeficientes con 3 decimales
  expect_match(txt, sprintf("X1 +%.3f", esperado[2]), fixed = FALSE)
  expect_match(txt, sprintf("X2 +%.3f", esperado[3]), fixed = FALSE)
  expect_match(txt, "Observations +8")})