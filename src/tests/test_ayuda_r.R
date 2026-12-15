# Ayuda de funciones R para el asistente de Excel (FEAT-002): NEVEN$align.description y NEVEN$list.functions.
# Ejecutar desde src: Rscript -e "testthat::test_file('tests/test_ayuda_r.R')"
library(testthat)
.src_root <- Filter(function(d) dir.exists(file.path(d, "libreria/R")), c(getwd(), file.path(getwd(), "..")))[1]
# Solo las dos definiciones de startup.r que se prueban (el resto precarga paquetes y abre archivos).
.ev <- new.env(parent = globalenv())
.ev$NEVEN <- new.env(parent = globalenv())
local({
  exprs <- parse(file.path(.src_root, "startup", "startup.r"), encoding = "UTF-8")
  for (e in exprs) {
    if (is.call(e) && length(e) >= 3 && identical(as.character(e[[1]]), "<-") && grepl("^NEVEN\\$(align\\.description|list\\.functions)$", paste(deparse(e[[2]]), collapse = ""))) {
      eval(e, .ev)
    }
  }
})
NEVEN <- .ev$NEVEN
.src_try <- function(f) {
  tryCatch({
    suppressWarnings(suppressMessages(source(file.path(.src_root, "libreria/R", f), encoding = "UTF-8", local = FALSE)))
    TRUE
  }, error = function(e) FALSE)
}
alinear <- NEVEN$align.description

test_that("una cadena unica es la descripcion de la funcion", {
  expect_equal(alinear("Hace algo", c("x", "y")), c("Hace algo", "", ""))
  expect_equal(alinear("Hace algo", character(0)), "Hace algo")
})

test_that("nunca devuelve NULL ni NA", {
  expect_equal(alinear(NULL, c("x", "y")), c("", "", ""))
  expect_equal(alinear(list(Detalle = NULL, x = NA_character_), c("x")), c("", ""))
  expect_false(anyNA(alinear(list(Detalle = "d", x = NA), "x")))
})

test_that("una lista con nombres se asigna por nombre de formal, sin importar el orden", {
  d <- list(Detalle = "Funcion", y = "ayuda de y", x = "ayuda de x")
  expect_equal(alinear(d, c("x", "y", "z")), c("Funcion", "ayuda de x", "ayuda de y", ""))
})

test_that("una lista sin nombres o con nombres que no son formales conserva el orden posicional", {
  expect_equal(alinear(c("F", "a", "b"), c("x", "y")), c("F", "a", "b"))
  expect_equal(alinear(list("F", "a"), c("x", "y")), c("F", "a", ""))
  expect_equal(alinear(list(Detalle = "F", Mu = "media", Sigma = "desv"), c("n", "m", "s")), c("F", "media", "desv", ""))
})

test_that("list.functions entrega siempre un description alineado con los formales", {
  f_cadena <- function(a, b) NULL
  attr(f_cadena, "description") <- "Una sola cadena"
  f_nombres <- function(p, q) NULL
  attr(f_nombres, "description") <- list(Detalle = "Con nombres", q = "ayuda q", p = "ayuda p")
  f_sin <- function(u) NULL
  assign("zz_f_cadena", f_cadena, envir = globalenv())
  assign("zz_f_nombres", f_nombres, envir = globalenv())
  assign("zz_f_sin", f_sin, envir = globalenv())
  on.exit(rm(list = c("zz_f_cadena", "zz_f_nombres", "zz_f_sin"), envir = globalenv()), add = TRUE)
  lista <- NEVEN$list.functions()
  entrada <- function(n) Filter(function(e) identical(e$name, n), lista)[[1]]
  d <- function(n) unlist(entrada(n)$attributes$description)
  expect_equal(d("zz_f_cadena"), c("Una sola cadena", "", ""))
  expect_equal(d("zz_f_nombres"), c("Con nombres", "ayuda p", "ayuda q"))
  expect_equal(d("zz_f_sin"), c("", ""))
  expect_equal(entrada("zz_f_sin")$attributes$category, "Exported R Functions")
})

test_that("las funciones con descripcion desalineada quedan alineadas por nombre", {
  for (f in c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-RG-ArbolDecision.R",
              "R4XCL-RG-Lineal.R", "R4XCL-RG-SVM.R", "R4XCL-AD-KMediass.R", "R4XCL-UT-Pivote.R",
              "R4XCL-GR-Interactivos.R", "R4XCL-GR-Graficacion.R")) .src_try(f)
  for (n in c("ArbolDecision", "RegresionLineal", "SVM", "KMedias", "Pivote", "GraficoInteractivo", "Grafico")) {
    skip_if_not(exists(n, envir = globalenv()), paste("no se cargo", n))
    fn <- get(n, envir = globalenv())
    formales <- names(formals(fn))
    crudo <- attr(fn, "description")
    desc <- alinear(crudo, formales)
    expect_length(desc, 1L + length(formales))
    expect_false(anyNA(desc))
    for (i in seq_along(crudo)) {
      pos <- match(names(crudo)[i], formales)
      if (!is.na(pos) && !is.null(crudo[[i]])) {
        expect_equal(desc[1L + pos], crudo[[i]], info = paste(n, names(crudo)[i]))
      }
    }
  }
})

test_that("ArbolDecision, RegresionLineal y SVM entregan una descripcion de funcion", {
  for (f in c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-RG-ArbolDecision.R",
              "R4XCL-RG-Lineal.R", "R4XCL-RG-SVM.R")) .src_try(f)
  for (n in c("ArbolDecision", "RegresionLineal", "SVM")) {
    skip_if_not(exists(n, envir = globalenv()), paste("no se cargo", n))
    fn <- get(n, envir = globalenv())
    d <- alinear(attr(fn, "description"), names(formals(fn)))
    expect_true(nzchar(d[1L]), info = n)
  }
})