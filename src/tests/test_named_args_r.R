# Tests de argumentos nombrados (named_arguments) y despachador NevenX.
# Ejecutar desde src: Rscript -e "testthat::test_file('tests/test_named_args_r.R')"
# Estado rojo (antes del fix): el test "compactado" documenta que el compactado posicional
# falla con "the condition has length > 1"; los tests de formals y despachador son guardas
# que deben pasar antes y despues.
library(testthat)
.src_root <- Filter(function(d) dir.exists(file.path(d, "libreria/R")), c(getwd(), file.path(getwd(), "..")))[1]
.src_all <- function(files) for (f in files) suppressWarnings(source(file.path(.src_root, "libreria/R", f), encoding = "UTF-8", local = FALSE))
.src_all(c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-RG-Lineal.R"))
.src_all(c("R4XCL-RG-ROC.R", "R4XCL-MT-Cholesky.R"))
.rango <- function(nombre, v) data.frame(V1 = c(nombre, as.character(v)), stringsAsFactors = FALSE)
.mat_df <- function(A) {
  d <- as.data.frame(rbind(paste0("c", seq_len(ncol(A))), matrix(as.character(A), nrow(A), ncol(A))),
                     stringsAsFactors = FALSE)
  colnames(d) <- paste0("V", seq_len(ncol(A)))
  d
}
.lm2 <- function(hdr, vals, nc) {
  m <- matrix(list(), nrow = nrow(vals) + 1, ncol = nc)
  for (j in 1:nc) { m[1, j] <- list(hdr[j]); m[-1, j] <- as.list(vals[, j]) }
  m
}
Yv <- matrix(c(2.4,-0.8,4.7,0,7.6,5.9,5.3,14.1,7.6,16,14.3,11.7), ncol = 1)
Xv <- cbind(1:12, c(2,5,3,7,4,6,8,3,9,5,7,10))
Fv <- matrix(c(0,0,1,0,0,1,0,0,1,0,0,1), ncol = 1)
Y <- .lm2("Y", Yv, 1); X <- .lm2(c("X1","X2"), Xv, 2); Fl <- .lm2("Filtro", Fv, 1)

# Simula RCallSEXP con named_arguments: los kMissing se omiten y los demas llevan su nombre.
.rcall_named <- function(fname, slots) {
  f <- get(fname)
  nms <- names(formals(f))
  keep <- !vapply(slots, is.null, logical(1))
  args <- slots[keep]
  names(args) <- nms[seq_along(slots)][keep]
  do.call(f, args)
}

test_that("MR_Lineal con huecos nombrados iguala a la llamada con defectos escritos", {
  d <- formals(MR_Lineal)
  con_hueco <- .rcall_named("MR_Lineal", list(Y, X, NULL, NULL, Fl, NULL, NULL, 12))
  explicito <- MR_Lineal(Y, X, d$Categorica, d$Escala, Fl, d$SetDatosPredecir, d$Constante, 12)
  expect_equal(con_hueco, explicito)
  expect_equal(nrow(con_hueco), 8)
})

test_that("Compactado posicional (comportamiento previo) falla: documenta el bug", {
  expect_error(MR_Lineal(Y, X, Fl, 12), "length > 1|condition")
})

test_that("Formals: nombres validos, unicos y '...' una sola vez", {
  fs <- Filter(is.function, mget(ls(globalenv()), envir = globalenv()))
  expect_gt(length(fs), 5)
  for (n in names(fs)) {
    nm <- names(formals(fs[[n]]))
    if (is.null(nm)) next
    expect_false(any(is.na(nm) | nm == ""), info = n)
    expect_lte(sum(nm == "..."), 1)
  }
  expect_true(all(c("SetDatosY", "SetDatosX", "TipoOutput") %in% names(formals(MR_Lineal))))
})

test_that("Funciones con punto (MR_Lineal.C, AD_ACP.C) se cubren si existen", {
  for (f in c("MR_Lineal.C", "AD_ACP.C")) {
    fp <- Filter(function(p) any(grepl(paste0("^", f, " *<-"), readLines(p, warn = FALSE))),
                 list.files(file.path(.src_root, "libreria/R"), pattern = "\\.R$", full.names = TRUE))
    if (length(fp) == 0) next
    suppressWarnings(source(fp[[1]], encoding = "UTF-8", local = FALSE))
    nm <- names(formals(get(f)))
    expect_false(any(is.na(nm) | nm == ""), info = f)
  }
})

test_that("Nombrar por posicion de formals iguala al matching posicional", {
  stub <- function(a, b = 2, ..., TipoOutput = 1) match.call(expand.dots = FALSE)
  nms <- names(formals(stub))
  pos <- do.call(stub, list(1, 5, 7))          # 7 va a '...'
  expect_equal(nms, c("a", "b", "...", "TipoOutput"))
  nombrado <- do.call(stub, setNames(list(1, 5), nms[c(1, 2)]))
  expect_equal(as.list(nombrado)$b, as.list(pos)$b)
})

.set_home <- function() {
  tmp <- file.path(tempdir(), "neven_home_named")
  dir.create(file.path(tmp, "functions"), recursive = TRUE, showWarnings = FALSE)
  for (j in c("RG_ROC.json", "MT_Cholesky_R.json"))
    file.copy(file.path(.src_root, "Install/functions", j), file.path(tmp, "functions", j), overwrite = TRUE)
  Sys.setenv(NEVEN_HOME = tmp)
}

test_that("Despachador NevenX: formas compactadas sin nombres siguen funcionando", {
  skip_if_not_installed("jsonlite")
  capture.output(source(file.path(.src_root, "libreria/R", "R4XCL-0-NevenX.R"), local = FALSE))
  old <- Sys.getenv("NEVEN_HOME", unset = NA)
  on.exit(if (is.na(old)) Sys.unsetenv("NEVEN_HOME") else Sys.setenv(NEVEN_HOME = old), add = TRUE)
  .set_home()
  A0 <- matrix(c(4, 2, 2, 2, 5, 3, 2, 3, 6), 3, 3)
  L0 <- t(chol(A0))
  y0 <- c(0, 0, 1, 1); s0 <- c(0.1, 0.4, 0.35, 0.8)
  r <- .nevenx_dispatch("AUC", .rango("y", y0), .rango("p", s0), 2L)
  expect_equal(r$R4XCL_AUC, 0.75, tolerance = 1e-12)
  L <- as.matrix(.nevenx_dispatch("Cholesky", .mat_df(A0), 1L)); dimnames(L) <- NULL   # a1 escalar
  expect_equal(L, L0, tolerance = 1e-12)
  L <- as.matrix(.nevenx_dispatch("Cholesky", a0 = .mat_df(A0), a2 = 1)); dimnames(L) <- NULL
  expect_equal(L, L0, tolerance = 1e-12)
  expect_true(is.data.frame(.nevenx_dispatch("Cholesky", .mat_df(A0), 0L)))
})