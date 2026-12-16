#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# RegresionBoxCoxMV: regresion lineal con transformacion Box-Cox de la variable dependiente.
# Busca el lambda de maxima verosimilitud, su intervalo de confianza (razon de verosimilitud),
# los coeficientes y sus errores estandar. Solo R base (stats): no necesita paquetes.
#   =R.RegresionBoxCoxMV(SetDatosX, SetDatosY, , , Filtro, TipoOutput, , Nivel, LambdaMin, LambdaMax)
# Los errores estandar son condicionales al lambda estimado (regresion lineal de la variable
# transformada con ese lambda). Archivo ASCII sin BOM: las tildes se escriben con \uXXXX.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

# Valor por defecto si el argumento llego vacio (NULL, longitud 0 o NA).
.regboxcoxmv_def <- function(x, d) {
  if (is.null(x) || length(x) == 0L || is.na(x[[1L]])) d else x[[1L]]
}

# Rango de Excel (matriz con encabezado en la fila 1) a lista(nombres, matriz numerica).
.regboxcoxmv_rango <- function(R, nombre) {
  if (is.null(R) || length(R) == 0L) {
    stop(sprintf("%s est\u00e1 vac\u00edo; seleccione un rango con encabezado en la primera fila.", nombre))
  }
  if (is.null(dim(R))) R <- matrix(R, ncol = 1L)
  if (is.data.frame(R)) R <- as.matrix(R)
  if (nrow(R) < 2L) {
    stop(sprintf("%s debe incluir el encabezado en la primera fila y al menos un dato.", nombre))
  }
  nom <- vapply(seq_len(ncol(R)), function(j) as.character(R[[1L, j]]), character(1L))
  M <- matrix(NA_real_, nrow(R) - 1L, ncol(R))
  for (j in seq_len(ncol(R))) {
    M[, j] <- vapply(seq_len(nrow(R) - 1L), function(i) {
      v <- R[[i + 1L, j]]
      if (is.null(v) || length(v) == 0L) return(NA_real_)
      suppressWarnings(as.numeric(v[[1L]]))
    }, numeric(1L))
  }
  list(nombres = nom, M = M)
}

# Log-verosimilitud perfil de lambda (hasta una constante), regresion de y^(lambda) sobre Xm.
.regboxcoxmv_trans <- function(y, l) if (abs(l) < 1e-8) log(y) else (y^l - 1) / l
.regboxcoxmv_ll <- function(l, y, Xm) {
  n <- length(y)
  z <- .regboxcoxmv_trans(y, l)
  rss <- sum(stats::lm.fit(Xm, z)$residuals^2)
  -n / 2 * log(rss / n) + (l - 1) * sum(log(y))
}

RegresionBoxCoxMV <- function(
    SetDatosX,
    SetDatosY = NULL,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    Nivel = 0.95,
    LambdaMin = -2,
    LambdaMax = 2
)
{
  Salidas <- c("Lambda e intervalo de confianza",
               "Coeficientes y errores est\u00e1ndar",
               "Perfil de verosimilitud de lambda")
  if (is.null(TipoOutput) || length(TipoOutput) == 0L || is.na(TipoOutput[[1L]])) TipoOutput <- 0
  TipoOutput <- TipoOutput[[1L]]
  if (TipoOutput <= 0) {
    return(data.frame(TipoOutput = c(0L, seq_along(Salidas)), Salida = c("Esta ayuda", Salidas),
                      stringsAsFactors = FALSE))
  }
  if (!(TipoOutput %in% seq_along(Salidas))) {
    stop(sprintf("TipoOutput %s no existe; use 0 para ver las salidas.", TipoOutput))
  }
  Nivel <- .regboxcoxmv_def(Nivel, 0.95)
  LambdaMin <- .regboxcoxmv_def(LambdaMin, -2)
  LambdaMax <- .regboxcoxmv_def(LambdaMax, 2)
  if (!is.numeric(Nivel) || Nivel <= 0 || Nivel >= 1) {
    stop("Nivel debe ser un n\u00famero entre 0 y 1 (por ejemplo 0.95).")
  }
  if (!is.numeric(LambdaMin) || !is.numeric(LambdaMax) || LambdaMin >= LambdaMax) {
    stop("LambdaMin debe ser menor que LambdaMax (por ejemplo -2 y 2).")
  }
  if (.regboxcoxmv_vacio(SetDatosY)) {
    stop("SetDatosY es obligatorio: indique la columna de resultados (positiva) con encabezado en la primera fila.")
  }
  X <- .regboxcoxmv_rango(SetDatosX, "SetDatosX")
  Y <- .regboxcoxmv_rango(SetDatosY, "SetDatosY")
  if (ncol(Y$M) != 1L) stop("SetDatosY debe tener una sola columna.")
  if (nrow(X$M) != nrow(Y$M)) {
    stop(sprintf("SetDatosX tiene %d filas de datos y SetDatosY tiene %d; deben ser iguales.",
                 nrow(X$M), nrow(Y$M)))
  }
  y <- Y$M[, 1L]
  Xv <- X$M
  if (!.regboxcoxmv_vacio(Filtro)) {
    Fl <- .regboxcoxmv_rango(Filtro, "Filtro")
    if (nrow(Fl$M) != length(y)) stop("Filtro debe tener las mismas filas de datos que SetDatosX.")
    excluir <- is.na(Fl$M[, 1L]) | Fl$M[, 1L] != 0
    y <- y[!excluir]
    Xv <- Xv[!excluir, , drop = FALSE]
  }
  if (anyNA(y) || anyNA(Xv)) {
    stop("Hay celdas vac\u00edas o con texto en SetDatosX o SetDatosY; revise que todas sean n\u00fameros.")
  }
  if (any(y <= 0)) {
    stop("SetDatosY debe ser positiva: Box-Cox no se puede aplicar con valores cero o negativos.")
  }
  n <- length(y)
  p <- ncol(Xv) + 1L
  if (n < p + 2L) {
    stop(sprintf("Hay %d observaciones para %d coeficientes; se necesitan al menos %d.", n, p, p + 2L))
  }
  Xm <- cbind(1, Xv)
  colnames(Xm) <- c("(Intercepto)", X$nombres)
  if (stats::lm.fit(Xm, y)$rank < p) {
    stop("Las variables explicativas son colineales; elimine una de las columnas redundantes.")
  }
  # lambda de maxima verosimilitud
  opt <- stats::optimize(.regboxcoxmv_ll, interval = c(LambdaMin, LambdaMax), maximum = TRUE,
                         y = y, Xm = Xm, tol = 1e-10)
  lam <- opt$maximum
  llmax <- opt$objective
  hacia <- 1e-6 * (LambdaMax - LambdaMin)
  if (lam - LambdaMin < hacia || LambdaMax - lam < hacia) {
    stop("El lambda \u00f3ptimo est\u00e1 en el borde del rango; ampl\u00ede LambdaMin y LambdaMax y vuelva a calcular.")
  }
  # intervalo por razon de verosimilitud
  corte <- llmax - stats::qchisq(Nivel, 1) / 2
  f <- function(l) .regboxcoxmv_ll(l, y, Xm) - corte
  if (f(LambdaMin) > 0 || f(LambdaMax) > 0) {
    stop("El intervalo de confianza sale del rango de b\u00fasqueda; ampl\u00ede LambdaMin y LambdaMax y vuelva a calcular.")
  }
  inf <- stats::uniroot(f, c(LambdaMin, lam), tol = 1e-10)$root
  sup <- stats::uniroot(f, c(lam, LambdaMax), tol = 1e-10)$root
  if (TipoOutput == 1) {
    return(data.frame(Medida = c("Lambda (m\u00e1xima verosimilitud)", "L\u00edmite inferior del intervalo",
                                 "L\u00edmite superior del intervalo", "Nivel de confianza",
                                 "Log-verosimilitud en el m\u00e1ximo", "Observaciones usadas",
                                 "Variables explicativas"),
                      Valor = c(lam, inf, sup, Nivel, llmax, n, p - 1L),
                      stringsAsFactors = FALSE))
  }
  if (TipoOutput == 2) {
    fit <- stats::lm.fit(Xm, .regboxcoxmv_trans(y, lam))
    gl <- n - p
    s2 <- sum(fit$residuals^2) / gl
    ee <- sqrt(s2 * diag(chol2inv(fit$qr$qr[seq_len(p), seq_len(p), drop = FALSE])))
    b <- fit$coefficients
    tt <- b / ee
    out <- data.frame(Variable = colnames(Xm), b, ee, tt, 2 * stats::pt(-abs(tt), gl),
                      stringsAsFactors = FALSE)
    names(out) <- c("Variable", "Estimaci\u00f3n", "Error est\u00e1ndar", "Estad\u00edstico t", "Valor p")
    rownames(out) <- NULL
    return(out)
  }
  lg <- seq(LambdaMin, LambdaMax, length.out = 101L)
  data.frame(Lambda = lg, "Log-verosimilitud" = vapply(lg, .regboxcoxmv_ll, numeric(1L), y = y, Xm = Xm),
             check.names = FALSE)
}
.regboxcoxmv_vacio <- function(x) is.null(x) || length(x) == 0L || (!is.null(dim(x)) && nrow(x) < 1L)
attr(RegresionBoxCoxMV, "description") <- list(
  Detalle          = "Estima una regresi\u00f3n con transformaci\u00f3n Box-Cox: busca el lambda de m\u00e1xima verosimilitud y devuelve el lambda con su intervalo de confianza, los coeficientes y sus errores est\u00e1ndar.",
  SetDatosX        = "Variables explicativas num\u00e9ricas (rango con encabezado en la fila 1)",
  SetDatosY        = "Variable dependiente positiva: una columna con encabezado en la fila 1",
  Escala           = "No se usa en esta funci\u00f3n (reservado)",
  Categorica       = "No se usa en esta funci\u00f3n (reservado)",
  Filtro           = "Una columna con encabezado. 0:Incluir registro, distinto de 0:Excluir registro",
  TipoOutput       = "0:Ayuda, 1:Lambda e intervalo, 2:Coeficientes y errores, 3:Perfil de verosimilitud (0:Default)",
  SetDatosPredecir = "No se usa en esta funci\u00f3n (reservado)",
  Nivel            = "Nivel de confianza del intervalo de lambda, entre 0 y 1 (0.95:Default)",
  LambdaMin        = "L\u00edmite inferior de la b\u00fasqueda de lambda (-2:Default)",
  LambdaMax        = "L\u00edmite superior de la b\u00fasqueda de lambda (2:Default)"
)
attr(RegresionBoxCoxMV, "category") <- "Regresi\u00f3n"
attr(RegresionBoxCoxMV, "tipo_outputs") <- c("Ayuda", "Lambda e intervalo de confianza",
                                             "Coeficientes y errores est\u00e1ndar",
                                             "Perfil de verosimilitud de lambda")
