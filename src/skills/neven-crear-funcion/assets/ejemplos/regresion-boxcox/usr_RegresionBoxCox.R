#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# R.RegresionBoxCox: regresion lineal con transformacion de Box-Cox de Y estimada por maxima verosimilitud
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Funcion de usuario creada con el SKILL neven-crear-funcion. Guardar como
# C:\NEVEN\functions\usr_RegresionBoxCox.R (junto con UC_RegresionBoxCox_R.json) y reiniciar Excel.
#   =R.RegresionBoxCox(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir,
#                      LambdaMin, LambdaMax, Nivel)
# Librerias: solo R base (stats). MASS y car no hacen falta; se usan unicamente en la prueba como referencia.
# Modelo: y(lambda) = (y^lambda - 1) / lambda (lambda distinto de 0) o log(y) (lambda = 0), con
# y(lambda) = X b + e. Log-verosimilitud perfilada:
#   L(lambda) = -n/2 * log(RSS(lambda)/n) + (lambda - 1) * sum(log(y)).
# Intervalo: {lambda : L(lambda_hat) - L(lambda) <= qchisq(Nivel, 1)/2}.
# Archivo ASCII sin BOM: las tildes se escriben con \uXXXX. Sin library() en el nivel superior.
# Todos los auxiliares son locales a la funcion: no se agrega ningun otro nombre al espacio global.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
RegresionBoxCox <- function(
    SetDatosX,
    SetDatosY = NULL,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    LambdaMin = -2,
    LambdaMax = 2,
    Nivel = 0.95
)
{
  Salidas <- c("Lambda e intervalo de confianza",
               "Coeficientes del modelo con Y transformada",
               "Perfil de verosimilitud de lambda",
               "Valores ajustados y residuos (escala transformada)",
               "Predicciones en la escala original (usa SetDatosPredecir)")
  def <- function(x, d) if (is.null(x) || length(x) == 0L || is.na(x[[1L]])) d else x
  num <- function(x, nombre) {
    v <- suppressWarnings(as.numeric(x))
    if (length(v) != 1L || !is.finite(v)) stop(sprintf("%s debe ser un n\u00famero.", nombre))
    v
  }
  TipoOutput <- num(def(TipoOutput, 0), "TipoOutput")
  if (TipoOutput <= 0) return(R4XCL_INT_SALIDAS(Salidas))
  if (!(TipoOutput %in% seq_along(Salidas))) {
    stop(sprintf("TipoOutput %s no existe; use 0 para ver las salidas.", TipoOutput))
  }
  LambdaMin <- num(def(LambdaMin, -2), "LambdaMin (posici\u00f3n 8)")
  LambdaMax <- num(def(LambdaMax, 2), "LambdaMax (posici\u00f3n 9)")
  Nivel <- num(def(Nivel, 0.95), "Nivel (posici\u00f3n 10)")
  if (LambdaMin >= LambdaMax) stop("LambdaMin debe ser menor que LambdaMax.")
  if (Nivel <= 0 || Nivel >= 1) stop("Nivel debe estar entre 0 y 1, sin incluirlos.")

  if (R4XCL_INT_VACIO(SetDatosY)) {
    stop("SetDatosY (posici\u00f3n 2) es obligatorio: rango de la variable dependiente con encabezado.")
  }
  if (!is.null(dim(SetDatosX)) && !is.null(dim(SetDatosY)) && nrow(SetDatosX) != nrow(SetDatosY)) {
    stop(sprintf("SetDatosX tiene %d filas y SetDatosY tiene %d; deben tener las mismas.",
                 nrow(SetDatosX), nrow(SetDatosY)))
  }
  # Escala no se usa: centrar Y la haria negativa y la transformacion exige Y > 0.
  DT <- R4XCL_INT_DATOS_YX(SetDatosX = SetDatosX, SetDatosY = SetDatosY, Escala = 0,
                           Filtro = Filtro, Categorica = Categorica)
  y <- as.numeric(DT$Y[[1L]])
  X <- DT$X
  n <- length(y)
  if (anyNA(y) || any(!is.finite(y))) stop("SetDatosY tiene celdas vac\u00edas, texto o valores no finitos.")
  if (anyNA(X) || any(!is.finite(as.matrix(X)))) stop("SetDatosX tiene celdas vac\u00edas, texto o valores no finitos.")
  if (any(y <= 0)) {
    stop(sprintf("SetDatosY debe ser estrictamente positiva para Box-Cox; el m\u00ednimo es %s (fila %d).",
                 format(min(y), digits = 6), which.min(y)))
  }
  Xm <- cbind(1, as.matrix(X))
  colnames(Xm) <- c("(Intercepto)", names(X))
  p <- ncol(Xm)
  if (n <= p) stop(sprintf("Hay %d observaciones y %d coeficientes; se necesitan m\u00e1s observaciones.", n, p))
  qx <- qr(Xm)
  if (qx$rank < p) stop("Las variables explicativas son colineales o hay una columna constante; elimine una.")

  slogy <- sum(log(y))
  tr <- function(l, v = y) if (abs(l) < 1e-10) log(v) else (v^l - 1) / l
  ll <- function(l) -n / 2 * log(sum(qr.resid(qx, tr(l))^2) / n) + (l - 1) * slogy

  # Busqueda: rejilla gruesa y refinamiento con optimize() alrededor del maximo
  g <- seq(LambdaMin, LambdaMax, length.out = 201L)
  lg <- vapply(g, ll, numeric(1))
  if (!all(is.finite(lg))) stop("La log-verosimilitud no es finita: revise los datos (ajuste perfecto o valores extremos).")
  k <- which.max(lg)
  op <- optimize(ll, c(g[max(k - 1L, 1L)], g[min(k + 1L, length(g))]), maximum = TRUE, tol = 1e-10)
  lam <- if (op$objective >= lg[k]) op$maximum else g[k]
  Lmax <- max(op$objective, lg[k])

  if (TipoOutput == 1) {
    crit <- stats::qchisq(Nivel, 1) / 2
    gf <- function(l) Lmax - ll(l) - crit
    inf <- if (gf(LambdaMin) <= 0) LambdaMin else stats::uniroot(gf, c(LambdaMin, lam), tol = 1e-10)$root
    sup <- if (gf(LambdaMax) <= 0) LambdaMax else stats::uniroot(gf, c(lam, LambdaMax), tol = 1e-10)$root
    e0 <- 2 * (Lmax - ll(0))
    e1 <- 2 * (Lmax - ll(1))
    limita <- as.numeric(gf(LambdaMin) <= 0 || gf(LambdaMax) <= 0 ||
                         lam - LambdaMin < 1e-6 || LambdaMax - lam < 1e-6)
    return(data.frame(
      Indicador = c("Lambda (estimaci\u00f3n)", "L\u00edmite inferior", "L\u00edmite superior", "Nivel de confianza",
                    "Log-verosimilitud en lambda", "Estad\u00edstico RV contra lambda = 0",
                    "Valor p contra lambda = 0", "Estad\u00edstico RV contra lambda = 1",
                    "Valor p contra lambda = 1", "N",
                    "El rango de b\u00fasqueda limita el resultado (1:S\u00ed, 0:No)"),
      Valor = c(lam, inf, sup, Nivel, Lmax, e0, stats::pchisq(e0, 1, lower.tail = FALSE),
                e1, stats::pchisq(e1, 1, lower.tail = FALSE), n, limita),
      stringsAsFactors = FALSE))
  }
  if (TipoOutput == 3) {
    gp <- seq(LambdaMin, LambdaMax, length.out = 101L)
    return(data.frame(Lambda = gp, "Log-verosimilitud" = vapply(gp, ll, numeric(1)), check.names = FALSE))
  }

  z <- tr(lam)
  b <- qr.coef(qx, z)
  res <- qr.resid(qx, z)
  if (TipoOutput == 2) {
    s2 <- sum(res^2) / (n - p)
    se <- sqrt(diag(chol2inv(qr.R(qx))) * s2)
    tv <- as.numeric(b) / se
    return(data.frame(Variable = colnames(Xm), "Estimaci\u00f3n" = as.numeric(b),
                      "Error est\u00e1ndar" = se, t = tv,
                      "Valor p" = 2 * stats::pt(-abs(tv), n - p),
                      check.names = FALSE, stringsAsFactors = FALSE))
  }
  if (TipoOutput == 4) {
    return(data.frame("Observaci\u00f3n" = seq_len(n), Transformada = z, Ajustado = z - res, Residuo = res,
                      check.names = FALSE))
  }
  # TipoOutput 5: predicciones en la escala original
  if (R4XCL_INT_VACIO(SetDatosPredecir)) {
    stop("SetDatosPredecir (posici\u00f3n 7) es obligatorio para TipoOutput 5: observaciones nuevas con encabezado.")
  }
  Xn <- R4XCL_INT_DATOS(SetDatosX = SetDatosPredecir, Escala = 0, Categorica = 0)
  Xn$PESOS <- NULL
  faltan <- setdiff(names(X), names(Xn))
  if (length(faltan)) {
    stop(sprintf("SetDatosPredecir debe tener las columnas de SetDatosX; faltan: %s.", paste(faltan, collapse = ", ")))
  }
  zn <- as.numeric(cbind(1, as.matrix(Xn[, names(X), drop = FALSE])) %*% as.numeric(b))
  yn <- if (abs(lam) < 1e-10) exp(zn) else {
    v <- lam * zn + 1
    if (any(v <= 0)) stop("La transformaci\u00f3n inversa no existe para alguna observaci\u00f3n nueva (lambda * z + 1 <= 0).")
    v^(1 / lam)
  }
  data.frame("Observaci\u00f3n" = seq_along(zn), "Predicci\u00f3n transformada" = zn,
             "Predicci\u00f3n escala original" = yn, check.names = FALSE)
}
attr(RegresionBoxCox, "description") <- list(
  Detalle          = "Estima la transformaci\u00f3n de Box-Cox de Y por m\u00e1xima verosimilitud y devuelve lambda, su intervalo de confianza y el modelo lineal con Y transformada.",
  SetDatosX        = "Variables explicativas (rango con encabezado en la fila 1)",
  SetDatosY        = "Variable dependiente, estrictamente positiva (rango con encabezado en la fila 1)",
  Escala           = "No se usa: la transformaci\u00f3n exige Y sin centrar (reservado)",
  Categorica       = "Texto en los datos: 0:Auto, 1:Elegir variables (0:Default)",
  Filtro           = "Una columna con encabezado. 0:Incluir registro, distinto de 0:Excluir registro",
  TipoOutput       = "0:Ayuda, 1:Lambda e intervalo, 2:Coeficientes, 3:Perfil de verosimilitud, 4:Ajustados y residuos, 5:Predicci\u00f3n",
  SetDatosPredecir = "Observaciones nuevas con encabezado y las columnas de SetDatosX (solo TipoOutput 5)",
  LambdaMin        = "L\u00edmite inferior de la b\u00fasqueda de lambda (-2:Default)",
  LambdaMax        = "L\u00edmite superior de la b\u00fasqueda de lambda (2:Default)",
  Nivel            = "Nivel de confianza del intervalo de lambda, entre 0 y 1 (0.95:Default)"
)
attr(RegresionBoxCox, "category") <- "Regresi\u00f3n"
attr(RegresionBoxCox, "tipo_outputs") <- c("Ayuda", "Lambda e intervalo de confianza",
                                           "Coeficientes del modelo con Y transformada",
                                           "Perfil de verosimilitud de lambda",
                                           "Valores ajustados y residuos (escala transformada)",
                                           "Predicciones en la escala original")
