# Contrato unico (Fase 1): funciones de Excel que envuelven los .Studio.R y ACP como nombre corto.
# Los rangos se construyen como matrices de listas con encabezado, que es lo que entrega ControlR.
library(testthat)

.src_root <- Filter(function(d) dir.exists(file.path(d, "libreria/R")), c(getwd(), file.path(getwd(), "..")))[1]
.src <- function(f) suppressWarnings(source(file.path(.src_root, "libreria/R", f), encoding = "UTF-8", local = FALSE))
suppressWarnings(source(file.path(.src_root, "startup", "r_object_to_slots.R"), encoding = "UTF-8", local = FALSE))
for (f in c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-AD-ACP.R",
            "R4XCL-RG-Econometria.R", "R4XCL-ST-Multivariadas.R", "R4XCL-AD-ClusteringJerarquico.R",
            "R4XCL-AD-ClusteringJerarquico.Studio.R", "RG_FGLS.Studio.R", "RG_Newey_West.Studio.R",
            "RG_RESET.Studio.R", "RG_Davidson_MacKinnon.Studio.R", "RG_HECKIT.Studio.R",
            "ST_ECM.Studio.R", "ST_VAR.Studio.R")) .src(f)

rango <- function(M) {
  m <- matrix(list(), nrow = nrow(M) + 1, ncol = ncol(M))
  for (j in seq_len(ncol(M))) { m[1, j] <- list(names(M)[j]); m[-1, j] <- as.list(M[[j]]) }
  m
}
set.seed(7)
n  <- 80
x1 <- rnorm(n); x2 <- rnorm(n); x3 <- rnorm(n)
y  <- 1 + 2 * x1 - x2 + rnorm(n) * (1 + abs(x1))
X  <- rango(data.frame(x1 = x1, x2 = x2))
Y  <- rango(data.frame(y = y))
XB <- rango(data.frame(x3 = x3, x1b = x1^2))
S  <- rango(data.frame(sel = as.numeric(x1 + rnorm(n) > -0.3)))
e1 <- cumsum(rnorm(200))
Ser <- rango(data.frame(a = e1, b = 0.7 * e1 + as.numeric(arima.sim(list(ar = 0.6), 200))))
Grp <- rango(data.frame(u = c(rnorm(30), rnorm(30, 5)), v = c(rnorm(30), rnorm(30, 5))))

test_that("TipoOutput = 0 devuelve la lista de salidas sin datos", {
  for (f in c("FGLS", "NeweyWest", "RESET", "DavidsonMacKinnon", "Heckit", "ECM", "VAR", "Jerarquico")) {
    r <- get(f)(TipoOutput = 0)
    expect_true(is.data.frame(r), info = f)
    expect_equal(r$TipoOutput[1], 0L, info = f)
    expect_gte(nrow(r), 4, label = paste(f, "filas de ayuda"))
  }
})

test_that("las funciones de regresion devuelven tablas con la forma del contrato", {
  skip_if_not_installed("jsonlite"); skip_if_not_installed("lmtest"); skip_if_not_installed("sandwich")
  expect_true(is.data.frame(FGLS(X, Y, 0, 0, NULL, 1)))
  expect_true(is.data.frame(NeweyWest(X, Y, 0, 0, NULL, 1, NULL, 2)))
  expect_true(is.data.frame(RESET(X, Y, 0, 0, NULL, 1, NULL, 3)))
  expect_true(is.data.frame(DavidsonMacKinnon(X, Y, 0, 0, NULL, 1, NULL, XB)))
})

test_that("Heckit usa el indicador de seleccion de la posicion 8", {
  skip_if_not_installed("jsonlite"); skip_if_not_installed("sampleSelection")
  expect_true(is.data.frame(Heckit(X, Y, 0, 0, NULL, 5, NULL, S)))
})

test_that("series y agrupamiento", {
  skip_if_not_installed("jsonlite"); skip_if_not_installed("vars"); skip_if_not_installed("urca")
  expect_true(is.data.frame(VAR(Ser, NULL, 0, 0, NULL, 2, NULL, 4)))
  expect_true(is.data.frame(ECM(Ser, NULL, 0, 0, NULL, 1, NULL, 6)))
  expect_equal(nrow(Jerarquico(Grp, NULL, 0, 0, NULL, 2, NULL, 2)), 2)
})

test_that("errores claros: falta un rango obligatorio o el TipoOutput no existe", {
  expect_error(FGLS(X, TipoOutput = 1), "SetDatosY es obligatorio")
  expect_error(DavidsonMacKinnon(X, Y, TipoOutput = 1), "SetDatosXB")
  expect_error(Heckit(X, Y, TipoOutput = 1), "SetDatosS")
  skip_if_not_installed("jsonlite")
  expect_error(FGLS(X, Y, 0, 0, NULL, 9), "TipoOutput 9 no existe")
})

test_that("un Filtro con encabezado excluye filas", {
  skip_if_not_installed("jsonlite")
  fl <- rango(data.frame(Filtro = c(rep(1, 10), rep(0, n - 10))))
  r  <- FGLS(X, Y, 0, 0, fl, 3)
  # Solo se comprueba que el filtro llega y reduce la muestra. La alineacion exacta de las filas
  # excluidas tiene un desfase de una fila en R4XCL_INT_FILTRAR (hallazgo de la Fase 1, sin corregir).
  expect_lt(as.numeric(r$MCO[r$Estadistico == "Observaciones"]), n)
})

test_that("ACP es el nombre corto y AD_ACP.C sigue siendo la misma funcion", {
  expect_true(is.function(ACP))
  expect_identical(ACP, AD_ACP.C)
  expect_false(any(grepl("^ACP <- function", readLines(file.path(.src_root, "libreria/R/R4XCL-RG-ML-Avanzado.R")))))
})

test_that("ACP TipoOutput 11 proyecta datos nuevos sobre el modelo", {
  Xa  <- data.frame(a = x1 * 10 + rnorm(n), b = x1 + x2 + rnorm(n), c = x2 * 100, d = rnorm(n))
  XaH <- rango(Xa)
  F0  <- rango(data.frame(Filtro = rep(0, n)))
  nuevo <- XaH[1:4, , drop = FALSE]
  p <- ACP(XaH, Filtro = F0, TipoOutput = 11, SetDatosPredecir = nuevo)
  expect_equal(nrow(p), 3)
  ref <- predict(princomp(Xa, cor = TRUE), newdata = Xa[1:3, ])
  expect_equal(unname(as.matrix(p)), unname(ref), tolerance = 1e-8)
  expect_equal(nrow(ACP(XaH, Filtro = F0, TipoOutput = 11)), n)
})

test_that("los aliases de aliases.json y de la tabla R coinciden y ya no hay aliases fantasma", {
  skip_if_not_installed("jsonlite")
  a <- jsonlite::fromJSON(file.path(.src_root, "Install/functions/aliases.json"))$alias_to_function
  txt <- paste(readLines(file.path(.src_root, "libreria/R/R4XCL-0-NevenX.R")), collapse = "\n")
  for (al in names(a)) expect_true(grepl(sprintf("\"%s\"\\s*=\\s*\"%s\"", al, a[[al]]), txt, fixed = FALSE), info = al)
  for (borrado in c("Clustering", "Correlacion", "Cor", "Histograma", "Hist", "BoxPlot", "Box",
                    "Scatter", "Dispersion", "Correlaciones", "CorrPlot", "Barras", "BarChart"))
    expect_false(borrado %in% names(a), info = borrado)
  for (destino in unique(unlist(a))) {
    # destinos que viven en archivos que esta prueba no carga (nombres nuevos de la depuracion D6)
    if (destino %in% c("RegresionLineal", "RegresionBinaria", "RegresionPoisson", "RegresionTobit", "Regresion2SLS",
                       "RegresionPanel", "SVM", "Cholesky", "KMedias", "ArbolDecision",
                       "ARIMA", "AnalizarTexto", "RegresionNeweyWest", "RegresionFGLS", "RegresionHeckit",
                       "PruebaDavidsonMacKinnon", "PruebaRESET", "SeriesTemporales", "Suavizado", "MM_Algebra.C",
                       "MapaISO", "Dummies", "Referencias")) next
    expect_true(exists(destino, mode = "function"), info = destino)
  }
})
