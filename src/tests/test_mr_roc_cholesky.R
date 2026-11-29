# Tests MR_ROC y MM_Cholesky (R4XCL-RG-ROC.R, R4XCL-MT-Cholesky.R)
# Ejecutar desde src: Rscript -e "testthat::test_file('tests/test_mr_roc_cholesky.R')"
library(testthat)

.src_root <- Filter(function(d) dir.exists(file.path(d, "libreria/R")), c(getwd(), file.path(getwd(), "..")))[1]
.src_fn <- function(filename) {
  p <- file.path(.src_root, "libreria/R", filename)
  if (!file.exists(p)) stop("No encontrado: ", p)
  source(p, local = FALSE)
  invisible(p)
}
.src_fn("R4XCL-RG-ROC.R")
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
  r <- MR_ROC(.rango("y", y0), .rango("p", s0), TipoOutput = 2)
  expect_equal(r$R4XCL_AUC, 0.75, tolerance = 1e-12)
  r3 <- MR_ROC(.rango("y", y0), .rango("p", s0), TipoOutput = 3)
  expect_equal(r3$R4XCL_Valor[r3$R4XCL_Metrica == "Gini"], 0.5, tolerance = 1e-12)
  expect_equal(r3$R4XCL_Valor[r3$R4XCL_Metrica == "N"], 4)
  cv <- MR_ROC(.rango("y", y0), .rango("p", s0), TipoOutput = 1)
  expect_equal(c(cv$R4XCL_FPR[1], cv$R4XCL_TPR[1]), c(0, 0))
  expect_equal(c(tail(cv$R4XCL_FPR, 1), tail(cv$R4XCL_TPR, 1)), c(1, 1))
  expect_true(is.infinite(cv$R4XCL_Umbral[1]))
})

test_that("ROC: separacion perfecta y empates", {
  r <- MR_ROC(.rango("y", c(0, 0, 1, 1)), .rango("p", c(0.1, 0.2, 0.8, 0.9)), TipoOutput = 2)
  expect_equal(r$R4XCL_AUC, 1)
  r <- MR_ROC(.rango("y", c(0, 1)), .rango("p", c(0.5, 0.5)), TipoOutput = 2)
  expect_equal(r$R4XCL_AUC, 0.5)
  cv <- MR_ROC(.rango("y", c(0, 1)), .rango("p", c(0.5, 0.5)), TipoOutput = 1)
  expect_equal(nrow(cv), 2)  # Inf y un solo punto por el empate
})

test_that("ROC: coincide con referencia brute-force (n=200, con empates)", {
  set.seed(1)
  y <- rbinom(200, 1, 0.4)
  s <- round(runif(200) + 0.3 * y, 2)
  r <- MR_ROC(.rango("y", y), .rango("p", s), TipoOutput = 2)
  expect_equal(r$R4XCL_AUC, .auc_ref(y, s), tolerance = 1e-12)
  # El area bajo la curva por trapecios coincide con el AUC
  cv <- MR_ROC(.rango("y", y), .rango("p", s), TipoOutput = 1)
  trap <- sum(diff(cv$R4XCL_FPR) * (head(cv$R4XCL_TPR, -1) + tail(cv$R4XCL_TPR, -1)) / 2)
  expect_equal(trap, r$R4XCL_AUC, tolerance = 1e-12)
})

test_that("ROC: umbral de Youden", {
  r <- MR_ROC(.rango("y", y0), .rango("p", s0), TipoOutput = 4)
  # umbral 0.8: TPR 0.5, FPR 0 -> J=0.5; primer maximo
  expect_equal(r$R4XCL_Youden, 0.5, tolerance = 1e-12)
  expect_equal(r$R4XCL_Umbral, 0.8)
})

test_that("ROC: filtro, NA y errores", {
  y <- c(0, 0, 1, 1, 1, 0); s <- c(0.1, 0.4, 0.35, 0.8, NA, 0.9)
  r9 <- MR_ROC(.rango("y", y), .rango("p", s), TipoOutput = 9)
  expect_true(any(grepl("NA descartados: 1", r9$R4XCL_InfoEjecucion)))
  expect_true(any(grepl("N usado: 5", r9$R4XCL_InfoEjecucion)))
  # Filtro: excluir la ultima fila (0.9, negativo) -> vuelve al caso base
  fl <- .rango("f", c(0, 0, 0, 0, 1, 1))
  r <- MR_ROC(.rango("y", y), .rango("p", s), Filtro = fl, TipoOutput = 2)
  expect_equal(r$R4XCL_AUC, 0.75, tolerance = 1e-12)
  expect_true("R4XCL_Error" %in% names(MR_ROC(.rango("y", c(0, 1, 2)), .rango("p", c(1, 2, 3)))))
  expect_true("R4XCL_Error" %in% names(MR_ROC(.rango("y", c(1, 1)), .rango("p", c(1, 2)))))
  expect_true("R4XCL_Error" %in% names(MR_ROC(.rango("y", c(0, 0)), .rango("p", c(1, 2)))))
  expect_true("R4XCL_Error" %in% names(MR_ROC(.rango("y", c(0, 1, 1)), .rango("p", c(1, 2)))))
  expect_true("R4XCL_Error" %in% names(MR_ROC(.rango("y", y0), .rango("p", s0), TipoOutput = 7)))
  expect_true("R4XCL_Ayuda" %in% names(MR_ROC(NULL, NULL, TipoOutput = 0)))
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
  for (j in c("RG_ROC.json", "MT_Cholesky_R.json")) {
    file.copy(file.path(.src_root, "Install/functions", j), file.path(tmp, "functions", j), overwrite = TRUE)
  }
  old <- Sys.getenv("NEVEN_HOME", unset = NA)
  Sys.setenv(NEVEN_HOME = tmp)
  on.exit(if (is.na(old)) Sys.unsetenv("NEVEN_HOME") else Sys.setenv(NEVEN_HOME = old), add = TRUE)

  r <- .nevenx_dispatch("AUC", .rango("y", y0), .rango("p", s0), 2L)
  expect_equal(r$R4XCL_AUC, 0.75, tolerance = 1e-12)
  r <- .nevenx_dispatch("CurvaROC", .rango("y", y0), .rango("p", s0), 1L)
  expect_true("R4XCL_TPR" %in% names(r))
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
  h <- .nevenx_dispatch("MR_ROC", NULL, NULL, 0L)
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