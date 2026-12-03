# Paridad de ACP: R.ACP contra los valores de referencia tests/data/acp (los mismos que comparan J.ACP y P.ACP).
# Ejecutar desde src: Rscript -e "testthat::test_file('tests/test_acp_paridad.R')"
library(testthat)
.h <- Filter(file.exists, c("acp_helpers.R", "tests/acp_helpers.R", "src/tests/acp_helpers.R"))[1]
source(.h)
.root <- .acp_src_root()
.acp_cargar(.root)
.dir <- file.path(.root, "tests/data/acp")
.rd <- function(f) .acp_csv_leer(file.path(.dir, f))
.rango_csv <- function(f) { m <- .rd(f); .acp_rango(m[1, ], matrix(as.numeric(m[-1, ]), ncol = ncol(m))) }
.man <- .rd("casos.csv")

test_that("la firma de R.ACP son las 7 posiciones del contrato", {
  expect_equal(names(formals(ACP)),
               c("SetDatosX", "SetDatosY", "Escala", "Categorica", "Filtro", "TipoOutput", "SetDatosPredecir"))
  expect_equal(formals(ACP)$TipoOutput, 0)
})
test_that("R.ACP reproduce los valores de referencia en todos los casos", {
  X <- list(iris = .rango_csv("iris.csv"), sint = .rango_csv("sint.csv"))
  for (i in 2:nrow(.man)) {
    d <- .man[i, 1]
    Fl <- if (.man[i, 4] == "1") .rango_csv(paste0(d, "_filtro.csv")) else NULL
    Nw <- if (.man[i, 5] == "1") .rango_csv(paste0(d, "_nuevo.csv")) else NULL
    r  <- ACP(SetDatosX = X[[d]], Escala = as.numeric(.man[i, 3]), Filtro = Fl,
              TipoOutput = as.numeric(.man[i, 6]), SetDatosPredecir = Nw)
    expect_null(.acp_comparar(.acp_layout(r), .rd(.man[i, 7])), info = .man[i, 7])
  }
})
test_that("TipoOutput 0 devuelve la ayuda sin datos", {
  a <- ACP()
  expect_length(a, 14)
  expect_equal(unname(a), unname(R4XCL_INT_PROCEDIMIENTOS()$ACP))
  expect_equal(ACP(TipoOutput = 0), a)
  expect_equal(unname(.acp_layout(a)[, 1]), .rd("ayuda_t0.csv")[, 1])
})
test_that("TipoOutput inexistente y datos ausentes dan error claro", {
  X <- .rango_csv("iris.csv")
  expect_error(ACP(SetDatosX = X, TipoOutput = 17), "TipoOutput 17 no existe; use 0 para ver las salidas")
  expect_error(ACP(SetDatosX = X, TipoOutput = 100), "no existe")
  expect_error(ACP(TipoOutput = 1), "SetDatosX es obligatorio")
})
test_that("la forma antigua ACP(X, Escala, Filtro, TipoOutput, Predecir) sigue funcionando", {
  X <- .rango_csv("iris.csv"); Fl <- .rango_csv("iris_filtro.csv"); Nw <- .rango_csv("iris_nuevo.csv")
  for (k in c(1, 2, 5, 8, 13)) {
    expect_equal(ACP(X, 1, Fl, k), ACP(SetDatosX = X, Escala = 1, Filtro = Fl, TipoOutput = k))
  }
  expect_equal(ACP(X, 0, NULL, 11, Nw), ACP(SetDatosX = X, TipoOutput = 11, SetDatosPredecir = Nw))
  expect_equal(ACP(X, 0, NULL, 0), ACP(TipoOutput = 0))
  expect_equal(AD_ACP.C(X, 1, NULL, 2), ACP(SetDatosX = X, Escala = 1, TipoOutput = 2))
})
test_that("la salida 13 es la tabla larga Seccion, Parametro, Metrica, Valor", {
  r <- ACP(SetDatosX = .rango_csv("iris.csv"), TipoOutput = 13)
  expect_equal(names(r), c("Seccion", "Parametro", "Metrica", "Valor"))
  expect_equal(unique(r$Seccion), c("Resumen", "ValoresPropios", "Cargas", "Centro", "Escala"))
  expect_equal(nrow(r), 2 + 4 * 3 + 16 + 4 + 4)
})
test_that("la salida 14 pasa los mismos datos al informe", {
  llamada <- NULL
  assign(".ml_html_report", function(model_name, metrics, importances, confusion, classes, params) {
    llamada <<- list(model_name, metrics, importances, params); "ruta"
  }, envir = globalenv())
  on.exit(rm(".ml_html_report", envir = globalenv()))
  expect_equal(ACP(SetDatosX = .rango_csv("iris.csv"), TipoOutput = 14), "ruta")
  expect_equal(llamada[[2]]$Componentes, 4)
  expect_equal(unname(llamada[[2]]$VarPC1), 72.96)
  expect_equal(llamada[[2]]$N, 150)
  expect_equal(llamada[[4]]$Plataforma, "R / princomp")
})
test_that("las salidas 3 y 12 publican en el visor con el texto estandar", {
  Sys.setenv(NEVEN_HOME = tempfile("nv"))
  X <- .rango_csv("iris.csv")
  expect_equal(ACP(SetDatosX = X, TipoOutput = 3), "Grafico en el visor: Grafico de correlaciones")
  expect_equal(ACP(SetDatosX = X, TipoOutput = 12), "Grafico en el visor: Biplot ACP")
  expect_length(list.files(file.path(Sys.getenv("NEVEN_HOME"), "bridge", "visor"), pattern = "^R\\.ACP\\."), 2)
})
