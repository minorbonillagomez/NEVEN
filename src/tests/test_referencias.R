# R.Referencias (antes R.UT_Referencias): carpeta de PDF desde NEVEN_HOME, cancelacion limpia y alias del nombre anterior.
# Ejecutar desde src: Rscript -e "testthat::test_file('tests/test_referencias.R')"
library(testthat)
.src_root <- Filter(function(d) dir.exists(file.path(d, "libreria/R")), c(getwd(), file.path(getwd(), "..")))[1]
source(file.path(.src_root, "libreria/R", "R4XCL-0-UT-Ayuda.R"), encoding = "UTF-8", local = FALSE)
OPCION_PDF <- "Documentos oficiales en PDF de librerias empleadas"
# Sustituye svDialogs::dlg_list por una cola de respuestas (character(0) = el usuario cancela).
.con_respuestas <- function(cola, code) {
  skip_if_not_installed("svDialogs")
  ns <- asNamespace("svDialogs")
  original <- get("dlg_list", ns)
  unlockBinding("dlg_list", ns)
  assign("dlg_list", function(...) {
    r <- if (length(cola)) cola[[1]] else character(0)
    cola <<- cola[-1]
    list(res = r)
  }, envir = ns)
  on.exit(assign("dlg_list", original, envir = ns), add = TRUE)
  force(code)
}
test_that("UT_Referencias es alias del mismo objeto y conserva categoria y descripcion", {
  expect_true(identical(UT_Referencias, Referencias))
  expect_identical(attr(UT_Referencias, "category"), "Sistema y utilidades")
  expect_true(nzchar(attr(Referencias, "description")$Detalle))
})
test_that("la tabla de sugerencias tiene TEMA, RECURSO y ENLACE", {
  .con_respuestas(list("Tabla de sugerencias"), {
    x <- Referencias()
    expect_identical(x[1, ], c("TEMA", "RECURSO", "ENLACE"))
    expect_equal(ncol(x), 3)
  })
})
test_that("cancelar el dialogo inicial o el de archivos no produce error", {
  .con_respuestas(list(character(0)), expect_identical(Referencias(), "Operacion cancelada por el usuario"))
  old <- Sys.getenv("NEVEN_HOME", NA)
  home <- file.path(tempdir(), "nh")
  dir.create(file.path(home, "libreria", "DOCUMENTACION", "R"), recursive = TRUE)
  file.create(file.path(home, "libreria", "DOCUMENTACION", "R", "a.pdf"))
  Sys.setenv(NEVEN_HOME = home)
  on.exit(if (is.na(old)) Sys.unsetenv("NEVEN_HOME") else Sys.setenv(NEVEN_HOME = old), add = TRUE)
  .con_respuestas(list(OPCION_PDF, character(0)), expect_identical(Referencias(), "Operacion cancelada por el usuario"))
})
test_that("sin carpeta de PDF en NEVEN_HOME el error nombra la carpeta", {
  old <- Sys.getenv("NEVEN_HOME", NA)
  Sys.setenv(NEVEN_HOME = file.path(tempdir(), "no_existe"))
  on.exit(if (is.na(old)) Sys.unsetenv("NEVEN_HOME") else Sys.setenv(NEVEN_HOME = old), add = TRUE)
  .con_respuestas(list(OPCION_PDF), expect_error(Referencias(), "libreria/DOCUMENTACION/R"))
})