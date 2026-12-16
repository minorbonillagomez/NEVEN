#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Prueba de RegresionBoxCoxMV contra valores de referencia independientes.
#   Rscript --vanilla probar_RegresionBoxCoxMV.R
# Referencias (solo viven aqui; la funcion no usa paquetes):
#   - MASS::boxcox (perfil de verosimilitud en malla de paso 0.001): lambda e intervalo.
#   - car::powerTransform (bcPower): lambda de maxima verosimilitud.
#   - lm() sobre car::bcPower(y, lambda): coeficientes y errores estandar con el mismo lambda.
# Los rangos se construyen como los entrega ControlR: matriz de listas, encabezado en la fila 1.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
args0 <- commandArgs(trailingOnly = FALSE)
f0 <- sub("^--file=", "", args0[grepl("^--file=", args0)])
dir0 <- if (length(f0)) dirname(normalizePath(f0)) else getwd()
source(file.path(dir0, "usr_RegresionBoxCoxMV.R"))
ok <- 0L; mal <- 0L
chk <- function(nombre, cond, detalle = "") {
  if (isTRUE(cond)) { ok <<- ok + 1L; cat("OK   ", nombre, detalle, "\n") }
  else { mal <<- mal + 1L; cat("FALLA", nombre, detalle, "\n") }
}
mkH <- function(df) {
  m <- matrix(list(), nrow(df) + 1L, ncol(df))
  for (j in seq_len(ncol(df))) {
    m[[1L, j]] <- names(df)[j]
    for (i in seq_len(nrow(df))) m[[i + 1L, j]] <- df[[j]][i]
  }
  m
}
tiene_MASS <- requireNamespace("MASS", quietly = TRUE)
tiene_car <- requireNamespace("car", quietly = TRUE)
cat("MASS:", tiene_MASS, " car:", tiene_car, "\n")
chk("hay al menos una referencia instalada (MASS o car)", tiene_MASS || tiene_car)
val <- function(tab, nombre) tab$Valor[tab$Medida == nombre]
# Referencia por MASS: lambda e intervalo en malla fina
ref_mass <- function(fml, data, nivel = 0.95) {
  g <- seq(-2, 2, by = 0.001)
  b <- MASS::boxcox(fml, data = data, lambda = g, plotit = FALSE)
  i <- which.max(b$y)
  cut <- b$y[i] - qchisq(nivel, 1) / 2
  cruz <- function(idx) {   # cruce lineal entre dos puntos de la malla
    a <- idx[1]; c <- idx[2]
    b$x[a] + (cut - b$y[a]) * (b$x[c] - b$x[a]) / (b$y[c] - b$y[a])
  }
  izq <- max(which(b$y[seq_len(i)] < cut)); der <- i - 1L + min(which(b$y[i:length(g)] < cut))
  list(lam = b$x[i], inf = cruz(c(izq, izq + 1L)), sup = cruz(c(der - 1L, der)))
}
caso <- function(etq, df, fml, xn, yn, nivel = 0.95, tolc = 1e-8) {
  X <- mkH(df[, xn, drop = FALSE]); Y <- mkH(df[, yn, drop = FALSE])
  r1 <- RegresionBoxCoxMV(X, Y, , , , 1, , nivel)
  lam <- val(r1, "Lambda (m\u00e1xima verosimilitud)")
  inf <- val(r1, "L\u00edmite inferior del intervalo"); sup <- val(r1, "L\u00edmite superior del intervalo")
  cat(sprintf("  [%s] lambda=%.8f IC=[%.8f, %.8f]\n", etq, lam, inf, sup))
  chk(paste(etq, "lambda dentro de su intervalo"), inf < lam && lam < sup)
  if (tiene_MASS) {
    rm <- ref_mass(fml, df, nivel)
    chk(paste(etq, "lambda vs MASS::boxcox (tol 1e-3, paso de malla 1e-3)"), abs(lam - rm$lam) < 1e-3,
        sprintf("dif = %.3g", abs(lam - rm$lam)))
    chk(paste(etq, "limite inferior vs MASS (tol 2e-3)"), abs(inf - rm$inf) < 2e-3,
        sprintf("dif = %.3g", abs(inf - rm$inf)))
    chk(paste(etq, "limite superior vs MASS (tol 2e-3)"), abs(sup - rm$sup) < 2e-3,
        sprintf("dif = %.3g", abs(sup - rm$sup)))
  }
  if (tiene_car) {
    pt <- car::powerTransform(fml, data = df, family = "bcPower")
    lc <- unname(pt$lambda)
    chk(paste(etq, "lambda vs car::powerTransform (tol 1e-3)"), abs(lam - lc) < 1e-3,
        sprintf("dif = %.3g", abs(lam - lc)))
    dd <- df
    dd$yt <- car::bcPower(df[[yn]], lam)
    ref <- summary(lm(reformulate(xn, "yt"), data = dd))$coefficients
    r2 <- RegresionBoxCoxMV(X, Y, , , , 2, , nivel)
    chk(paste(etq, "coeficientes vs lm(bcPower) (tol", tolc, ")"),
        max(abs(r2[["Estimaci\u00f3n"]] - ref[, 1])) < tolc,
        sprintf("dif max = %.3g", max(abs(r2[["Estimaci\u00f3n"]] - ref[, 1]))))
    chk(paste(etq, "errores est\u00e1ndar vs lm(bcPower) (tol", tolc, ")"),
        max(abs(r2[["Error est\u00e1ndar"]] - ref[, 2])) < tolc,
        sprintf("dif max = %.3g", max(abs(r2[["Error est\u00e1ndar"]] - ref[, 2]))))
    chk(paste(etq, "valor p vs lm(bcPower) (tol", tolc, ")"),
        max(abs(r2[["Valor p"]] - ref[, 4])) < tolc, sprintf("dif max = %.3g", max(abs(r2[["Valor p"]] - ref[, 4]))))
    chk(paste(etq, "nombres de las filas de coeficientes"),
        identical(r2$Variable, c("(Intercepto)", xn)))
  }
  invisible(list(X = X, Y = Y, lam = lam))
}
# Caso 1: datos simulados, resultado positivo y muy sesgado (log-normal: lambda verdadero 0)
set.seed(20260101)
n <- 150
d1 <- data.frame(x1 = rnorm(n), x2 = rnorm(n), x3 = runif(n))
z <- 1 + 0.8 * d1$x1 - 0.5 * d1$x2 + 0.3 * d1$x3 + 0.5 * rnorm(n)
d1$y <- exp(z)
cat("sesgo de y (media/mediana):", mean(d1$y) / median(d1$y), "\n")
c1 <- caso("simulado", d1, y ~ x1 + x2 + x3, c("x1", "x2", "x3"), "y")
# Caso 2: nivel de confianza distinto (el intervalo al 90% es mas estrecho)
c2 <- caso("simulado 90%", d1, y ~ x1 + x2 + x3, c("x1", "x2", "x3"), "y", nivel = 0.90)
r95 <- RegresionBoxCoxMV(c1$X, c1$Y, , , , 1)
r90 <- RegresionBoxCoxMV(c2$X, c2$Y, , , , 1, , 0.90)
chk("intervalo al 90% dentro del intervalo al 95%",
    val(r90, "L\u00edmite inferior del intervalo") > val(r95, "L\u00edmite inferior del intervalo") &&
    val(r90, "L\u00edmite superior del intervalo") < val(r95, "L\u00edmite superior del intervalo"))
# Caso 3: datos reales del paquete datasets (cars)
dc <- data.frame(speed = cars$speed, dist = cars$dist)
caso("cars", dc, dist ~ speed, "speed", "dist")
# Perfil de verosimilitud: maximo en el lambda estimado
r3 <- RegresionBoxCoxMV(c1$X, c1$Y, , , , 3)
chk("perfil: 101 filas y 2 columnas", nrow(r3) == 101L && ncol(r3) == 2L)
chk("perfil: el maximo de la malla esta a un paso del lambda", abs(r3$Lambda[which.max(r3[[2L]])] - c1$lam) <= 0.04 + 1e-9)
# Omitidos y celdas vacias referenciadas (NULL) en los extras
r4 <- RegresionBoxCoxMV(c1$X, c1$Y, 0, 0, NULL, 1, NULL, NULL, NULL, NULL)
chk("extras NULL toman los valores por defecto", abs(val(r4, "Lambda (m\u00e1xima verosimilitud)") - c1$lam) < 1e-12)
# Filtro: excluir filas equivale a ajustar solo con las filas incluidas
fl <- data.frame(Filtro = as.numeric(seq_len(n) %% 5 == 0))
r5 <- RegresionBoxCoxMV(c1$X, c1$Y, , , mkH(fl), 1)
sub <- d1[fl$Filtro == 0, ]
r5b <- RegresionBoxCoxMV(mkH(sub[, c("x1", "x2", "x3")]), mkH(sub[, "y", drop = FALSE]), , , , 1)
chk("filtro equivale a usar solo las filas incluidas",
    abs(val(r5, "Lambda (m\u00e1xima verosimilitud)") - val(r5b, "Lambda (m\u00e1xima verosimilitud)")) < 1e-12 &&
    val(r5, "Observaciones usadas") == sum(fl$Filtro == 0))
# TipoOutput 0: ayuda sin leer datos
h <- RegresionBoxCoxMV(NULL, , , , , 0)
chk("TipoOutput 0 devuelve la ayuda con 4 filas sin datos", nrow(h) == 4L && h$TipoOutput[1L] == 0L)
h2 <- RegresionBoxCoxMV()
chk("sin argumentos devuelve la ayuda", nrow(h2) == 4L)
# Errores: cada caso debe detenerse con un mensaje legible de una linea (300 caracteres o menos)
err <- function(nombre, expr) {
  m <- tryCatch({ force(expr); NA_character_ }, error = function(e) conditionMessage(e))
  chk(paste("error:", nombre), !is.na(m) && nchar(m) <= 300L && !grepl("\n", m), if (!is.na(m)) paste0("-> ", m) else "no hubo error")
}
dneg <- d1; dneg$y[3] <- -1
err("datos X vacios", RegresionBoxCoxMV(NULL, c1$Y, , , , 1))
err("Y ausente", RegresionBoxCoxMV(c1$X, NULL, , , , 1))
err("Y con valor negativo", RegresionBoxCoxMV(c1$X, mkH(dneg[, "y", drop = FALSE]), , , , 1))
err("Y con cero", { dz <- d1; dz$y[1] <- 0; RegresionBoxCoxMV(c1$X, mkH(dz[, "y", drop = FALSE]), , , , 1) })
err("solo encabezado", RegresionBoxCoxMV(c1$X[1, , drop = FALSE], c1$Y[1, , drop = FALSE], , , , 1))
err("filas distintas", RegresionBoxCoxMV(c1$X, c1$Y[1:50, , drop = FALSE], , , , 1))
err("Y con dos columnas", RegresionBoxCoxMV(c1$X, mkH(d1[, c("y", "x1")]), , , , 1))
err("texto en X", { dt <- d1; dt$x1 <- as.character(dt$x1); dt$x1[2] <- "abc"; RegresionBoxCoxMV(mkH(dt[, c("x1", "x2")]), c1$Y, , , , 1) })
err("celda vacia en X", { M <- c1$X; M[5, 1] <- list(NULL); RegresionBoxCoxMV(M, c1$Y, , , , 1) })
err("Nivel fuera de rango", RegresionBoxCoxMV(c1$X, c1$Y, , , , 1, , 1.5))
err("Nivel cero", RegresionBoxCoxMV(c1$X, c1$Y, , , , 1, , 0))
err("LambdaMin >= LambdaMax", RegresionBoxCoxMV(c1$X, c1$Y, , , , 1, , 0.95, 2, -2))
err("TipoOutput inexistente", RegresionBoxCoxMV(c1$X, c1$Y, , , , 9))
err("pocas observaciones", RegresionBoxCoxMV(c1$X[1:4, ], c1$Y[1:4, , drop = FALSE], , , , 1))
err("variables colineales", { dc2 <- d1; dc2$x4 <- 2 * dc2$x1; RegresionBoxCoxMV(mkH(dc2[, c("x1", "x4")]), c1$Y, , , , 1) })
err("rango de busqueda demasiado estrecho", RegresionBoxCoxMV(c1$X, c1$Y, , , , 1, , 0.95, 0.9, 1.0))
err("filtro con filas distintas", RegresionBoxCoxMV(c1$X, c1$Y, , , mkH(fl)[1:20, , drop = FALSE], 1))
cat(sprintf("\nRESUMEN: %d OK, %d FALLA\n", ok, mal))
quit(status = if (mal == 0L) 0L else 1L)
