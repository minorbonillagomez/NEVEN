# Tests del nucleo ROC (.neven_roc_core en R4XCL-RG-Binaria.R, TipoOutput 10-12 de RegresionBinaria) y MM_Cholesky (R4XCL-MT-Cholesky.R)
# Ejecutar desde src: Rscript -e "testthat::test_file('tests/test_mr_roc_cholesky.R')"
library(testthat)

.src_root <- Filter(function(d) dir.exists(file.path(d, "libreria/R")), c(getwd(), file.path(getwd(), "..")))[1]
.src_fn <- function(filename) {
  p <- file.path(.src_root, "libreria/R", filename)
  if (!file.exists(p)) stop("No encontrado: ", p)
  source(p, local = FALSE)
  invisible(p)
}
for (.f in c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-RG-Binaria.R")) suppressWarnings(suppressMessages(source(file.path(.src_root, "libreria/R", .f), encoding = "UTF-8", local = FALSE)))
.src_fn("R4XCL-MT-Cholesky.R")

# Rango como llega de Excel: data.frame con el encabezado en la fila 1
.rango <- function(nombre, v) data.frame(V1 = c(nombre, as.character(v)), stringsAsFactors = FALSE)
.mat_df <- function(A) {
  d <- as.data.frame(rbind(paste0("c", seq_len(ncol(A))), matrix(as.character(A), nrow(A), ncol(A))),
                     stringsAsFactors = FALSE)
  colnames(d) <- paste0("V", seq_len(ncol(A)))
  d
}

# Referencia brute-force: P(s+ > s-) + 0.5 P(s+ = s-)
.auc_ref <- function(y, s) {
  p <- s[y == 1]; n <- s[y == 0]
  tot <- 0
  for (a in p) for (b in n) tot <- tot + (a > b) + 0.5 * (a == b)
  tot / (length(p) * length(n))
}

y0 <- c(0, 0, 1, 1)
s0 <- c(0.1, 0.4, 0.35, 0.8)

test_that("ROC: AUC y Gini de un ejemplo calculado a mano", {
  r <- .neven_roc_core(y0, s0, 3)
  expect_equal(r$R4XCL_Valor[r$R4XCL_Metrica == "AUC"], 0.75, tolerance = 1e-12)
  expect_equal(r$R4XCL_Valor[r$R4XCL_Metrica == "Gini"], 0.5, tolerance = 1e-12)
  expect_equal(r$R4XCL_Valor[r$R4XCL_Metrica == "N"], 4)
  cv <- .neven_roc_core(y0, s0, 1)
  expect_equal(c(cv$R4XCL_FPR[1], cv$R4XCL_TPR[1]), c(0, 0))
  expect_equal(c(tail(cv$R4XCL_FPR, 1), tail(cv$R4XCL_TPR, 1)), c(1, 1))
  expect_true(is.infinite(cv$R4XCL_Umbral[1]))
})

.auc <- function(y, s) .neven_roc_core(y, s, 2)$R4XCL_AUC
test_that("ROC: separacion perfecta y empates", {
  expect_equal(.auc(c(0, 0, 1, 1), c(0.1, 0.2, 0.8, 0.9)), 1)
  expect_equal(.auc(c(0, 1), c(0.5, 0.5)), 0.5)
  cv <- .neven_roc_core(c(0, 1), c(0.5, 0.5), 1)
  expect_equal(nrow(cv), 2)  # Inf y un solo punto por el empate
})

test_that("ROC: coincide con referencia brute-force (n=200, con empates)", {
  set.seed(1)
  y <- rbinom(200, 1, 0.4)
  s <- round(runif(200) + 0.3 * y, 2)
  expect_equal(.auc(y, s), .auc_ref(y, s), tolerance = 1e-12)
  # El area bajo la curva por trapecios coincide con el AUC
  cv <- .neven_roc_core(y, s, 1)
  trap <- sum(diff(cv$R4XCL_FPR) * (head(cv$R4XCL_TPR, -1) + tail(cv$R4XCL_TPR, -1)) / 2)
  expect_equal(trap, .auc(y, s), tolerance = 1e-12)
})

test_that("ROC: umbral de Youden", {
  r <- .neven_roc_core(y0, s0, 4)
  # umbral 0.8: TPR 0.5, FPR 0 -> J=0.5; primer maximo
  expect_equal(r$R4XCL_Youden, 0.5, tolerance = 1e-12)
  expect_equal(r$R4XCL_Umbral, 0.8)
})

test_that("ROC: NA descartados y errores", {
  y <- c(0, 0, 1, 1, 1, 0); s <- c(0.1, 0.4, 0.35, 0.8, NA, 0.9)
  r <- .neven_roc_core(y, s, 3)
  expect_equal(r$R4XCL_Valor[r$R4XCL_Metrica == "N"], 5)
  chk <- function(r) expect_true("R4XCL_Error" %in% names(r))
  chk(.neven_roc_core(c(0, 1, 2), c(1, 2, 3), 1))
  chk(.neven_roc_core(c(1, 1), c(1, 2), 1))
  chk(.neven_roc_core(c(0, 0), c(1, 2), 1))
  chk(.neven_roc_core(c(0, 1, 1), c(1, 2), 1))
  chk(.neven_roc_core(y0, s0, 7))
})

test_that("RegresionBinaria TipoOutput 10, 11 y 12 reproducen la curva, el resumen y Youden del modelo", {
  set.seed(7)
  n <- 150; x1 <- rnorm(n); x2 <- rnorm(n)
  yb <- as.numeric(runif(n) < plogis(0.3 + 1.0 * x1 - 0.6 * x2))
  .m2 <- function(hdr, vals, nc) { m <- matrix(list(), nrow = nrow(vals) + 1, ncol = nc); for (j in 1:nc) { m[1, j] <- list(hdr[j]); m[-1, j] <- as.list(vals[, j]) }; m }
  XB <- .m2(c("x1", "x2"), cbind(x1, x2), 2); YB <- .m2("yb", matrix(yb, ncol = 1), 1)
  p <- RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 2)[[1]]
  expect_identical(RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 10), .neven_roc_core(yb, p, 1))
  r11 <- RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 11)
  expect_identical(r11, .neven_roc_core(yb, p, 3))
  expect_equal(r11$R4XCL_Valor[r11$R4XCL_Metrica == "AUC"], .auc_ref(yb, p), tolerance = 1e-12)
  r12 <- RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 12)
  expect_identical(r12, .neven_roc_core(yb, p, 4))
  cv <- RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 10)
  expect_equal(r12$R4XCL_Youden, max(cv$R4XCL_TPR - cv$R4XCL_FPR))
  expect_equal(c(names(r12)), c("R4XCL_Umbral", "R4XCL_TPR", "R4XCL_FPR", "R4XCL_Youden"))
  expect_false(exists("MR_ROC", mode = "function"))
})
A0 <- matrix(c(4, 12, -16, 12, 37, -43, -16, -43, 98), 3, 3, byrow = TRUE)
L0 <- matrix(c(2, 0, 0, 6, 1, 0, -8, 5, 3), 3, 3, byrow = TRUE)

test_that("Cholesky: matriz de referencia", {
  L <- as.matrix(MM_Cholesky(.mat_df(A0), 1)); dimnames(L) <- NULL
  expect_equal(L, L0, tolerance = 1e-12)
  expect_equal(names(MM_Cholesky(.mat_df(A0), 1)), paste0("R4XCL_C", 1:3))
  U <- as.matrix(MM_Cholesky(.mat_df(A0), 2)); dimnames(U) <- NULL
  expect_equal(U, t(L0), tolerance = 1e-12)
  P <- as.matrix(MM_Cholesky(.mat_df(A0), 3)); dimnames(P) <- NULL
  expect_equal(P, A0, tolerance = 1e-12)
  expect_lt(MM_Cholesky(.mat_df(A0), 4)$R4XCL_ErrorMaximo, 1e-12)
  expect_equal(U, unname(chol(A0)), tolerance = 1e-12)
})

test_that("Cholesky: errores explicitos", {
  chk <- function(r) expect_true("R4XCL_Error" %in% names(r))
  chk(MM_Cholesky(.mat_df(matrix(c(1, 2, 3, 4), 2)), 1))            # no simetrica
  chk(MM_Cholesky(.mat_df(matrix(c(1, 2, 2, 1), 2)), 1))            # no definida positiva
  chk(MM_Cholesky(.mat_df(matrix(1:6, 2)), 1))                      # no cuadrada
  chk(MM_Cholesky(NULL, 1))
  expect_true("R4XCL_Ayuda" %in% names(MM_Cholesky(NULL, 0)))
})

test_that("Cholesky: el header de la fila 1 no se interpreta como dato", {
  d <- .mat_df(A0)
  d[1, ] <- c("a", "b", "c")
  L <- as.matrix(MM_Cholesky(d, 1)); dimnames(L) <- NULL
  expect_equal(L, L0, tolerance = 1e-12)
})

test_that("Dispatcher: aliases y TipoOutput via .nevenx_dispatch", {
  skip_if_not_installed("jsonlite")
  disp <- file.path(.src_root, "libreria/R", "R4XCL-0-NevenX.R")
  expect_true(file.exists(disp))
  ok <- tryCatch({ capture.output(source(disp, local = FALSE)); TRUE }, error = function(e) FALSE)
  expect_true(ok)
  tmp <- file.path(tempdir(), "neven_home_test")
  dir.create(file.path(tmp, "functions"), recursive = TRUE, showWarnings = FALSE)
  for (j in c("MT_Cholesky_R.json")) {
    file.copy(file.path(.src_root, "Install/functions", j), file.path(tmp, "functions", j), overwrite = TRUE)
  }
  old <- Sys.getenv("NEVEN_HOME", unset = NA)
  Sys.setenv(NEVEN_HOME = tmp)
  on.exit(if (is.na(old)) Sys.unsetenv("NEVEN_HOME") else Sys.setenv(NEVEN_HOME = old), add = TRUE)

  # Los alias ROC/AUC/CurvaROC se retiraron con MR_ROC
  r <- .nevenx_dispatch("AUC", .rango("y", y0), .rango("p", s0), 2L)
  expect_match(r$R4XCL_Error, "no encontrado")
  # Cholesky: matriz en a0 (convencion de AD_ACP.C), TipoOutput en a2
  L <- as.matrix(.nevenx_dispatch("Cholesky", a0 = .mat_df(A0), a2 = 1))
  dimnames(L) <- NULL
  expect_equal(L, L0, tolerance = 1e-12)
  # ControlR descarta los argumentos omitidos: =NevenX.R("Cholesky",A1:C4,,1) llega como (a0=rango, a1=1)
  L <- as.matrix(.nevenx_dispatch("Cholesky", .mat_df(A0), 1L)); dimnames(L) <- NULL
  expect_equal(L, L0, tolerance = 1e-12)
  U <- as.matrix(.nevenx_dispatch("Cholesky", .mat_df(A0), 2L)); dimnames(U) <- NULL
  expect_equal(U, t(L0), tolerance = 1e-12)
  # Sin TipoOutput (=NevenX.R("Cholesky",A1:C4)) usa TipoOutput = 1
  L <- as.matrix(.nevenx_dispatch("Cholesky", .mat_df(A0))); dimnames(L) <- NULL
  expect_equal(L, L0, tolerance = 1e-12)
  # TipoOutput = 4 y ayuda por el escalar de a1
  expect_lt(.nevenx_dispatch("Cholesky", .mat_df(A0), 4L)$R4XCL_ErrorMaximo, 1e-12)
  h <- .nevenx_dispatch("Cholesky", .mat_df(A0), 0L)
  expect_true(is.data.frame(h) && nrow(h) >= 6)
})
test_that("Sidecar de Cholesky: la matriz va en a0 y no en a1", {
  skip_if_not_installed("jsonlite")
  j <- jsonlite::fromJSON(file.path(.src_root, "Install/functions/MT_Cholesky_R.json"), simplifyVector = FALSE)
  expect_equal(j$nevenx_positions$a0$name, "SetDatosX")
  expect_null(j$nevenx_positions$a1)
})
test_that("Causa del fallo: matriz declarada en a1 y a0 vacio (sidecar anterior)", {
  skip_if_not_installed("jsonlite")
  disp <- file.path(.src_root, "libreria/R", "R4XCL-0-NevenX.R")
  capture.output(source(disp, local = FALSE))
  tmp <- file.path(tempdir(), "neven_home_legacy")
  dir.create(file.path(tmp, "functions"), recursive = TRUE, showWarnings = FALSE)
  j <- readLines(file.path(.src_root, "Install/functions/MT_Cholesky_R.json"), warn = FALSE)
  j <- sub("\"a0\": { \"name\": \"SetDatosX\"", "\"a1\": { \"name\": \"SetDatosX\"", j, fixed = TRUE)
  writeLines(j, file.path(tmp, "functions", "MT_Cholesky_R.json"))
  old <- Sys.getenv("NEVEN_HOME", unset = NA)
  Sys.setenv(NEVEN_HOME = tmp)
  on.exit(if (is.na(old)) Sys.unsetenv("NEVEN_HOME") else Sys.setenv(NEVEN_HOME = old), add = TRUE)
  # =NevenX.R("Cholesky",,A1:C4,1): Excel comprime y llega (a0=rango, a1=1)
  r <- .nevenx_dispatch("Cholesky", .mat_df(A0), 1L)
  expect_match(r$R4XCL_Error, "SetDatosX es requerido")
  # Con a0 vacio y la matriz en a1 el dispatcher la acepta: el fallo no esta ahi
  L <- as.matrix(.nevenx_dispatch("Cholesky", NULL, .mat_df(A0), 1L)); dimnames(L) <- NULL
  expect_equal(L, L0, tolerance = 1e-12)
})