# R.Librerias: tabla Paquete, Version, Ruta sin parametros.
# Ejecutar desde src: Rscript tests/test_librerias.R
library(testthat)
.src_root <- Filter(function(d) dir.exists(file.path(d, "libreria/R")), c(getwd(), file.path(getwd(), "..")))[1]
source(file.path(.src_root, "libreria/R", "R4XCL-UT-Paquetes.R"), encoding = "UTF-8", local = FALSE)

test_that("Librerias no tiene parametros y declara categoria y descripcion", {
  expect_length(formals(Librerias), 0)
  expect_identical(attr(Librerias, "category"), "Sistema y utilidades")
  expect_true(nzchar(attr(Librerias, "description")[[1]]))
})

test_that("Librerias devuelve Paquete, Version y Ruta con filas", {
  x <- Librerias()
  expect_s3_class(x, "data.frame")
  expect_identical(names(x), c("Paquete", "Version", "Ruta"))
  expect_gt(nrow(x), 0)
  expect_true("base" %in% x$Paquete)
  expect_false(anyNA(x$Ruta))
})

test_that("el archivo es ASCII sin BOM", {
  b <- readBin(file.path(.src_root, "libreria/R", "R4XCL-UT-Paquetes.R"), "raw", 1e6)
  expect_true(all(b < as.raw(128)))
})