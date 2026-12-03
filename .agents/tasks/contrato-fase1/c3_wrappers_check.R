options(width = 200, warn = 1)
base <- "F:/ANTIGRAVITY/2026/NEVEN/.worktrees/contrato-fase1/src/"
r <- paste0(base, "libreria/R/")
source(paste0(base, "startup/r_object_to_slots.R"), encoding = "UTF-8")
for (f in c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-AD-ACP.R",
            "R4XCL-RG-ML-Avanzado.R", "R4XCL-RG-Econometria.R", "R4XCL-ST-Multivariadas.R",
            "R4XCL-AD-ClusteringJerarquico.R", "R4XCL-AD-ClusteringJerarquico.Studio.R",
            "RG_FGLS.Studio.R", "RG_Newey_West.Studio.R", "RG_RESET.Studio.R",
            "RG_Davidson_MacKinnon.Studio.R", "RG_HECKIT.Studio.R", "ST_ECM.Studio.R", "ST_VAR.Studio.R"))
  tryCatch(suppressWarnings(source(paste0(r, f), encoding = "UTF-8")), error = function(e) cat("ERR source", f, conditionMessage(e), "\n"))
cat(R.version.string, "\n")
pk <- c("jsonlite", "lmtest", "sandwich", "sampleSelection", "vars", "urca")
cat("paquetes:", paste(pk, sapply(pk, requireNamespace, quietly = TRUE), collapse = " | "), "\n")

# Rango de Excel con encabezado: primera fila texto, resto numeros (columnas lista)
mkH <- function(M) { m <- matrix(list(), nrow = nrow(M) + 1, ncol = ncol(M)); for (j in seq_len(ncol(M))) { m[1, j] <- list(names(M)[j]); m[-1, j] <- as.list(M[[j]]) }; m }
set.seed(7)
n <- 80
x1 <- rnorm(n); x2 <- rnorm(n); x3 <- rnorm(n)
y  <- 1 + 2 * x1 - x2 + rnorm(n) * (1 + abs(x1))
XH <- mkH(data.frame(x1 = x1, x2 = x2)); YH <- mkH(data.frame(y = y))
XBH <- mkH(data.frame(x3 = x3, x1b = x1^2))
s  <- as.numeric(x1 + rnorm(n) > -0.3)
SH <- mkH(data.frame(sel = s))
show <- function(nm, r) { cat("\n#####", nm, "->", class(r)[1], paste(dim(r), collapse = "x"), "\n"); print(if (is.data.frame(r)) head(r, 4) else r) }
run <- function(nm, expr) { r <- tryCatch(suppressWarnings(expr), error = function(e) paste("ERROR:", conditionMessage(e))); show(nm, r); invisible(r) }

run("FGLS 0", FGLS(TipoOutput = 0))
for (t in 1:4) run(paste("FGLS", t), FGLS(XH, YH, 0, 0, NULL, t))
run("FGLS alpha .1 t4", FGLS(XH, YH, 0, 0, NULL, 4, NULL, 0.1))
run("FGLS t9", FGLS(XH, YH, 0, 0, NULL, 9))
run("FGLS sin Y", FGLS(XH))
run("NeweyWest 1", NeweyWest(XH, YH, 0, 0, NULL, 1))
run("NeweyWest 2 rezagos 3", NeweyWest(XH, YH, 0, 0, NULL, 2, NULL, 3))
run("RESET 1", RESET(XH, YH, 0, 0, NULL, 1))
run("RESET 1 pot 3", RESET(XH, YH, 0, 0, NULL, 1, NULL, 3))
run("DavidsonMacKinnon 1", DavidsonMacKinnon(XH, YH, 0, 0, NULL, 1, NULL, XBH))
run("DavidsonMacKinnon sin B", DavidsonMacKinnon(XH, YH, 0, 0, NULL, 1))
run("Heckit 5", Heckit(XH, YH, 0, 0, NULL, 5, NULL, SH))
run("Heckit 1", Heckit(XH, YH, 0, 0, NULL, 1, NULL, SH))
run("Heckit sin S", Heckit(XH, YH))
# Filtro: excluir 10 primeras observaciones
FL <- mkH(data.frame(Filtro = c(rep(1, 10), rep(0, n - 10))))
run("FGLS con Filtro t3", FGLS(XH, YH, 0, 0, FL, 3))
run("FGLS Escala=1 t1", FGLS(XH, YH, 1, 0, NULL, 1))

# Series
e1 <- cumsum(rnorm(120)); e2 <- 0.7 * e1 + rnorm(120); e3 <- rnorm(120)
SerH <- mkH(data.frame(a = e1, b = e2, c = e3))
SerH2 <- mkH(data.frame(a = e1, b = e2))
run("VAR 0", VAR(TipoOutput = 0))
for (t in 1:4) run(paste("VAR", t), VAR(SerH, NULL, 0, 0, NULL, t, NULL, 4))
run("ECM 0", ECM(TipoOutput = 0))
for (t in 1:4) run(paste("ECM", t), ECM(SerH2, NULL, 0, 0, NULL, t, NULL, 4))
# Jerarquico
J <- mkH(data.frame(u = c(rnorm(30), rnorm(30, 5)), v = c(rnorm(30), rnorm(30, 5))))
run("Jerarquico 0", Jerarquico(TipoOutput = 0))
for (t in 1:3) run(paste("Jerarquico", t), Jerarquico(J, NULL, 0, 0, NULL, t, NULL, 2))
run("Jerarquico Escala=1 t2", Jerarquico(J, NULL, 1, 0, NULL, 2, NULL, 2))

# ACP
cat("\n\n=========== ACP\n")
Xa <- data.frame(a = x1 * 10 + rnorm(n), b = x1 + x2 + rnorm(n), c = x2 * 100, d = rnorm(n))
XaH <- mkH(Xa); F0 <- mkH(data.frame(Filtro = rep(0, n)))
cat("existe ACP:", exists("ACP"), "| identical AD_ACP.C:", identical(ACP, AD_ACP.C), "\n")
run("ACP 0", ACP(XaH, 0, F0, 0))
run("ACP 8", ACP(XaH, 0, F0, 8))
run("ACP 11 sin predecir", ACP(XaH, 0, F0, 11))
Nuevo <- XaH[1:4, , drop = FALSE]
run("ACP 11 con predecir (4 filas: encabezado + 3)", ACP(XaH, 0, F0, 11, Nuevo))
cat("\ncomparacion con princomp directo (primera fila de datos nueva = fila 1 de datos):\n")
pc <- princomp(Xa, cor = TRUE)
print(round(predict(pc, newdata = Xa[1:3, ]), 4))
cat("scores de res.pca fila 1:\n"); print(round(head(pc$scores, 3), 4))
run("ACP 11 Escala=1 con predecir", ACP(XaH, 1, F0, 11, Nuevo))
.ml_html_report <- function(model_name, metrics, importances, confusion, classes, params) paste("mock:", model_name, nrow(importances), paste(names(metrics), collapse = ","))
run("ACP 14 informe (con .ml_html_report simulado)", ACP(XaH, 0, F0, 14))
cat("ACP es alias de AD_ACP.C:", identical(ACP, AD_ACP.C), "\n")
