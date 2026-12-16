# Prueba de R.RegresionBoxCox contra MASS::boxcox y car::powerTransform. No usa Excel ni escribe archivos.
# Uso: Rscript --vanilla probar_RegresionBoxCox.R [carpeta_de_funciones]
#   carpeta_de_funciones: por defecto C:/NEVEN/functions (solo se lee, de ahi salen los ayudantes de NEVEN).
# Sale con codigo 0 solo si todas las comprobaciones estan dentro de su tolerancia.
# Los rangos se construyen como los entrega ControlR: matriz de listas con el encabezado en la fila 1.
args <- commandArgs(TRUE)
fdir <- if (length(args) >= 1L) args[1L] else "C:/NEVEN/functions"
aqui <- {
  a <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(a)) dirname(sub("^--file=", "", a[1L])) else "."
}
options(warn = 1, width = 160)
for (f in c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R")) {
  suppressWarnings(suppressMessages(source(file.path(fdir, f), encoding = "UTF-8")))
}
source(file.path(aqui, "usr_RegresionBoxCox.R"), encoding = "UTF-8")

ok <- TRUE
verificar <- function(nombre, cond, detalle = "") {
  cond <- isTRUE(cond)
  cat(sprintf("%-66s %s %s\n", nombre, if (cond) "OK   " else "FALLA", detalle))
  if (!cond) ok <<- FALSE
}
mkH <- function(M) {
  m <- matrix(list(), nrow = nrow(M) + 1, ncol = ncol(M))
  for (j in seq_len(ncol(M))) { m[1, j] <- list(names(M)[j]); m[-1, j] <- as.list(M[[j]]) }
  m
}
fila <- function(df, k) setNames(df$Valor[k], df$Indicador[k])
tiene_mass <- requireNamespace("MASS", quietly = TRUE)
tiene_car <- requireNamespace("car", quietly = TRUE)
cat("R", R.version.string, "| MASS:", tiene_mass, "| car:", tiene_car, "\n")
if (!tiene_mass && !tiene_car) {
  cat("FALLA: no hay ninguna referencia instalada (MASS o car). Instale una con =R.Instalar(\"MASS\").\n")
  quit(status = 1L)
}
if (!tiene_mass) cat("aviso: falta MASS; se omite la comparacion con MASS::boxcox\n")
if (!tiene_car) cat("aviso: falta car; se omite la comparacion con car::powerTransform\n")

# Tres conjuntos: cars (publicado con R), mtcars (dos explicativas) y una muestra simulada con lambda verdadero 0.5
set.seed(2026)
xs <- runif(120, 0, 4)
zs <- 3 + 2 * xs + rnorm(120, 0, 0.4)
sim <- data.frame(y = (0.5 * zs + 1)^2, x = xs)
conjuntos <- list(
  cars   = list(d = data.frame(y = cars$dist, x = cars$speed), f = y ~ x),
  mtcars = list(d = data.frame(y = mtcars$mpg, wt = mtcars$wt, hp = mtcars$hp), f = y ~ wt + hp),
  sim    = list(d = sim, f = y ~ x)
)

for (nm in names(conjuntos)) {
  d <- conjuntos[[nm]]$d
  fm <- conjuntos[[nm]]$f
  X <- d[, setdiff(names(d), "y"), drop = FALSE]
  Xh <- mkH(X); Yh <- mkH(d["y"])
  cat("\n== Conjunto", nm, "(n =", nrow(d), ") ==\n")
  r1 <- RegresionBoxCox(Xh, Yh, 0, 0, NULL, 1)
  lam <- fila(r1, 1); lo <- fila(r1, 2); hi <- fila(r1, 3); Lmax <- fila(r1, 5)
  cat(sprintf("   lambda = %.6f, IC 95%% = [%.6f, %.6f], N = %d\n", lam, lo, hi, as.integer(fila(r1, 10))))
  verificar("TipoOutput 1: tabla de 11 indicadores", nrow(r1) == 11 && ncol(r1) == 2)

  if (tiene_mass) {
    b <- MASS::boxcox(lm(fm, data = d), lambda = seq(-2, 2, 0.001), plotit = FALSE)
    lref <- b$x[which.max(b$y)]
    dentro <- b$x[b$y >= max(b$y) - qchisq(0.95, 1) / 2]
    verificar("MASS::boxcox: lambda a 1e-3", abs(lam - lref) <= 1e-3, sprintf("dif = %.2e", abs(lam - lref)))
    verificar("MASS::boxcox: limite inferior del IC a 2e-3", abs(lo - min(dentro)) <= 2e-3, sprintf("dif = %.2e", abs(lo - min(dentro))))
    verificar("MASS::boxcox: limite superior del IC a 2e-3", abs(hi - max(dentro)) <= 2e-3, sprintf("dif = %.2e", abs(hi - max(dentro))))
    r3 <- RegresionBoxCox(Xh, Yh, 0, 0, NULL, 3, NULL, -2, 2)
    gp <- r3$Lambda
    mref <- approx(b$x, b$y, xout = gp)$y
    # Las dos log-verosimilitudes difieren en una constante aditiva (cada una omite terminos que no dependen de lambda)
    delta <- (r3[[2]] - mref)[is.finite(mref)]
    verificar("MASS::boxcox: perfil de verosimilitud, constante aditiva", diff(range(delta)) <= 1e-8,
              sprintf("rango de la diferencia = %.2e (constante %.6f)", diff(range(delta)), mean(delta)))
  }
  if (tiene_car) {
    pt <- suppressWarnings(car::powerTransform(lm(fm, data = d)))
    # El IC de car es de Wald (aproximacion cuadratica); el de esta funcion es de razon de verosimilitudes.
    # No son comparables; se compara la prueba de razon de verosimilitudes de car::testTransform.
    for (l0 in c(0, 1)) {
      tt <- car::testTransform(pt, l0)
      mia <- fila(r1, if (l0 == 0) 6 else 8)
      verificar(sprintf("car::testTransform: estadistico RV contra lambda = %d a 1e-3", l0), abs(mia - tt$LRT) <= 1e-3,
                sprintf("dif = %.2e (%.5f contra %.5f)", abs(mia - tt$LRT), mia, tt$LRT))
    }
  }
  # Coeficientes y errores estandar contra lm() con la misma transformacion (lambda estimado)
  bc <- function(v) if (abs(lam) < 1e-10) log(v) else (v^lam - 1) / lam
  ajuste <- lm(update(fm, bc(y) ~ .), data = d)
  sm <- summary(ajuste)$coefficients
  r2 <- RegresionBoxCox(Xh, Yh, 0, 0, NULL, 2)
  dif <- max(abs(as.matrix(r2[, 2:5]) - unname(sm)))
  verificar("TipoOutput 2: coeficientes, EE, t y p contra lm() a 1e-8", dif <= 1e-8, sprintf("dif max = %.2e", dif))
  r4 <- RegresionBoxCox(Xh, Yh, 0, 0, NULL, 4)
  verificar("TipoOutput 4: residuos contra lm() a 1e-8", max(abs(r4$Residuo - residuals(ajuste))) <= 1e-8)
  # TipoOutput 5: devolver las predicciones de la muestra equivale a invertir los ajustados
  r5 <- RegresionBoxCox(Xh, Yh, 0, 0, NULL, 5, Xh)
  inv <- if (abs(lam) < 1e-10) exp(fitted(ajuste)) else (lam * fitted(ajuste) + 1)^(1 / lam)
  verificar("TipoOutput 5: prediccion en escala original contra la inversa de lm()", max(abs(r5[[3]] - inv) / abs(inv)) <= 1e-8)
}

cat("\n== Datos de la muestra simulada: lambda verdadero 0.5 ==\n")
rs <- RegresionBoxCox(mkH(sim["x"]), mkH(sim["y"]), 0, 0, NULL, 1)
verificar("sim: el IC del 95% contiene el lambda verdadero 0.5", fila(rs, 2) <= 0.5 && fila(rs, 3) >= 0.5,
          sprintf("[%.4f, %.4f]", fila(rs, 2), fila(rs, 3)))

cat("\n== Opciones ==\n")
r0 <- RegresionBoxCox(mkH(cars["speed"]), mkH(data.frame(y = cars$dist)), 0, 0, NULL, 0)
verificar("TipoOutput 0: ayuda sin datos (sin SetDatosX)", is.data.frame(RegresionBoxCox(NULL, NULL, 0, 0, NULL, 0)) && nrow(r0) == 6)
Xc <- mkH(data.frame(x = cars$speed)); Yc <- mkH(data.frame(y = cars$dist))
a95 <- RegresionBoxCox(Xc, Yc, 0, 0, NULL, 1, NULL, -2, 2, 0.95)
a99 <- RegresionBoxCox(Xc, Yc, 0, 0, NULL, 1, NULL, -2, 2, 0.99)
verificar("Nivel 0.99 da un intervalo mas ancho que 0.95", fila(a99, 3) - fila(a99, 2) > fila(a95, 3) - fila(a95, 2))
est <- RegresionBoxCox(Xc, Yc, 0, 0, NULL, 1, NULL, -2, 2, NULL)
verificar("argumento vacio (NULL) toma el valor por defecto", isTRUE(all.equal(est$Valor, a95$Valor)))
fl <- mkH(data.frame(Filtro = c(rep(1, 10), rep(0, nrow(cars) - 10))))
rf <- RegresionBoxCox(Xc, Yc, 0, 0, fl, 1)
verificar("Filtro: excluye 10 filas (N = 40)", fila(rf, 10) == 40, paste("N =", fila(rf, 10)))
rb <- RegresionBoxCox(Xc, Yc, 0, 0, NULL, 1, NULL, 0.2, 0.6)
verificar("rango estrecho: avisa que el rango limita el resultado", fila(rb, 11) == 1)

cat("\n== Errores (cada uno debe detenerse con un mensaje) ==\n")
malo <- function(nombre, expr) {
  msg <- tryCatch({ force(expr); NA_character_ }, error = function(e) conditionMessage(e))
  verificar(paste("error:", nombre), !is.na(msg) && nzchar(msg) && !grepl("\n", msg), if (is.na(msg)) "no hubo error" else msg)
}
Yneg <- mkH(data.frame(y = c(-1, cars$dist[-1])))
malo("Y con valores <= 0", RegresionBoxCox(Xc, Yneg, 0, 0, NULL, 1))
malo("Y con cero", RegresionBoxCox(Xc, mkH(data.frame(y = c(0, cars$dist[-1]))), 0, 0, NULL, 1))
malo("X y Y con filas distintas", RegresionBoxCox(mkH(data.frame(x = cars$speed[-1])), Yc, 0, 0, NULL, 1))
malo("SetDatosY ausente", RegresionBoxCox(Xc, NULL, 0, 0, NULL, 1))
malo("Nivel fuera de (0,1)", RegresionBoxCox(Xc, Yc, 0, 0, NULL, 1, NULL, -2, 2, 1.5))
malo("LambdaMin >= LambdaMax", RegresionBoxCox(Xc, Yc, 0, 0, NULL, 1, NULL, 2, -2))
malo("TipoOutput inexistente", RegresionBoxCox(Xc, Yc, 0, 0, NULL, 9))
malo("TipoOutput 5 sin SetDatosPredecir", RegresionBoxCox(Xc, Yc, 0, 0, NULL, 5))
malo("SetDatosPredecir con otras columnas", RegresionBoxCox(Xc, Yc, 0, 0, NULL, 5, mkH(data.frame(z = 1:3))))
malo("variables colineales", RegresionBoxCox(mkH(data.frame(a = cars$speed, b = 2 * cars$speed)), Yc, 0, 0, NULL, 1))
malo("lambda no numerico", RegresionBoxCox(Xc, Yc, 0, 0, NULL, 1, NULL, "abc", 2))

cat(if (ok) "\nRESULTADO: todas las comprobaciones pasaron\n" else "\nRESULTADO: hay comprobaciones que fallaron\n")
quit(status = if (ok) 0L else 1L)
