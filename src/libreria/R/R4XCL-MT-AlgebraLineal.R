#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# ALGEBRA LINEAL: Descomposicion, PropiedadesMatriz, ResolverSistema
# Contrato unico: 7 posiciones, doble precision completa, salida numerica sin encabezado.
# Mismos catalogos y convenciones que J4XCL-MT-AlgebraLineal.jl (paridad R/J).
# MM_Algebra.C queda como alias con la numeracion antigua.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
.ALG_AYUDA_DESC <- c(
  "L (triangular inferior, LU con pivoteo parcial)",
  "U (triangular superior, LU)",
  "P (matriz de permutacion, P*A = L*U)",
  "Q (QR, con diagonal de R no negativa)",
  "R (triangular superior, QR)",
  "U de la SVD",
  "Valores singulares (columna)",
  "Vt de la SVD",
  "Valores propios (descendentes; [Re Im] si hay complejos)",
  "Vectores propios (columnas; bloques [Re Im] si hay complejos)",
  "Pseudoinversa de Moore-Penrose"
)
.ALG_AYUDA_PROP <- c(
  "Determinante",
  "Rango",
  "Traza",
  "Numero de condicion (sigma max / sigma min)",
  "Norma de Frobenius",
  "Norma 1",
  "Norma 2",
  "Norma infinito"
)
.ALG_AYUDA_RESOL <- c(
  "Solucion x de A*x = b (SetDatosY = b, una columna con encabezado)",
  "Inversa de A"
)
#------------------------------------>>>
# NUCLEOS SOBRE MATRICES NUMERICAS LIMPIAS
#------------------------------------>>>
.alg_cuadrada <- function(A, que) {
  if (nrow(A) != ncol(A)) {
    stop(paste0(que, " exige una matriz cuadrada (la entrada es ", nrow(A), "x", ncol(A), ")"))
  }
}
# Cada vector con su primer componente no nulo >= 0. Devuelve TRUE si hay que invertirlo.
.alg_signo_neg <- function(v) {
  i <- which(abs(v) > 1e-10)[1]
  !is.na(i) && v[i] < 0
}
.alg_lu <- function(A) {
  m <- nrow(A); n <- ncol(A); k <- min(m, n)
  U <- A
  L <- matrix(0, m, k)
  perm <- seq_len(m)
  for (j in seq_len(k)) {
    idx <- j:m
    p <- idx[which.max(abs(U[idx, j]))]
    if (p != j) {
      U[c(j, p), ] <- U[c(p, j), , drop = FALSE]
      if (j > 1) L[c(j, p), seq_len(j - 1)] <- L[c(p, j), seq_len(j - 1), drop = FALSE]
      perm[c(j, p)] <- perm[c(p, j)]
    }
    piv <- U[j, j]
    if (piv != 0 && j < m) {
      f <- U[(j + 1):m, j] / piv
      L[(j + 1):m, j] <- f
      U[(j + 1):m, j:n] <- U[(j + 1):m, j:n, drop = FALSE] - outer(f, U[j, j:n])
      U[(j + 1):m, j] <- 0
    }
    L[j, j] <- 1
  }
  list(L = L, U = U[seq_len(k), , drop = FALSE], P = diag(1, m)[perm, , drop = FALSE])
}
.alg_qr <- function(A) {
  q <- qr(A, tol = 0)
  Q <- qr.Q(q)
  R <- qr.R(q)
  for (i in seq_len(min(nrow(R), ncol(Q)))) {
    if (R[i, i] < 0) {
      Q[, i] <- -Q[, i]
      R[i, ] <- -R[i, ]
    }
  }
  list(Q = Q, R = R)
}
.alg_svd <- function(A) {
  S <- svd(A)
  U <- S$u
  V <- S$v
  for (j in seq_len(ncol(U))) {
    if (.alg_signo_neg(U[, j])) {
      U[, j] <- -U[, j]
      V[, j] <- -V[, j]
    }
  }
  list(U = U, s = S$d, Vt = t(V))
}
.alg_simetrica <- function(A) {
  nrow(A) == ncol(A) && max(abs(A - t(A))) <= 1e-8 * max(1, max(abs(A)))
}
# Devuelve (valores, vectores) por valor propio descendente; complejos si los hay
.alg_eigen <- function(A) {
  .alg_cuadrada(A, "Los valores y vectores propios")
  if (.alg_simetrica(A)) {
    E <- eigen(A, symmetric = TRUE)
    o <- order(E$values, decreasing = TRUE)
    vals <- E$values[o]
    V <- E$vectors[, o, drop = FALSE]
    for (j in seq_len(ncol(V))) if (.alg_signo_neg(V[, j])) V[, j] <- -V[, j]
    return(list(values = vals, vectors = V))
  }
  E <- eigen(A, symmetric = FALSE)
  if (is.complex(E$values) && all(Im(E$values) == 0)) {
    E$values <- Re(E$values)
    E$vectors <- Re(E$vectors)
  }
  if (!is.complex(E$values)) {
    o <- order(E$values, decreasing = TRUE)
    V <- E$vectors[, o, drop = FALSE]
    for (j in seq_len(ncol(V))) if (.alg_signo_neg(V[, j])) V[, j] <- -V[, j]
    return(list(values = E$values[o], vectors = V))
  }
  o <- order(Re(E$values), Im(E$values), decreasing = TRUE)
  list(values = E$values[o], vectors = E$vectors[, o, drop = FALSE])
}
.alg_vals_salida <- function(vals) {
  if (is.complex(vals)) cbind(Re(vals), Im(vals)) else matrix(as.numeric(vals), ncol = 1)
}
.alg_vecs_salida <- function(V) {
  if (is.complex(V)) cbind(Re(V), Im(V)) else V
}
.alg_rango <- function(s, A) {
  if (length(s) == 0) 0 else sum(s > max(dim(A)) * .Machine$double.eps * s[1])
}
.alg_pinv <- function(A) {
  S <- .alg_svd(A)
  tol <- if (length(S$s) == 0) 0 else max(dim(A)) * .Machine$double.eps * S$s[1]
  k <- sum(S$s > tol)
  if (k == 0) return(matrix(0, ncol(A), nrow(A)))
  t(S$Vt[seq_len(k), , drop = FALSE]) %*% ((1 / S$s[seq_len(k)]) * t(S$U[, seq_len(k), drop = FALSE]))
}
.alg_cond <- function(s) {
  if (s[length(s)] == 0) Inf else s[1] / s[length(s)]
}
.alg_comprobar_regular <- function(A) {
  s <- svd(A, nu = 0, nv = 0)$d
  if (s[length(s)] <= nrow(A) * .Machine$double.eps * s[1]) {
    stop("la matriz es singular (o numericamente singular)")
  }
}
.alg_inversa <- function(A) {
  solve(A)
}
.alg_desc <- function(A, to) {
  if (to <= 3) {
    r <- .alg_lu(A)
    return(if (to == 1) r$L else if (to == 2) r$U else r$P)
  }
  if (to <= 5) {
    r <- .alg_qr(A)
    return(if (to == 4) r$Q else r$R)
  }
  if (to <= 8) {
    r <- .alg_svd(A)
    return(if (to == 6) r$U else if (to == 7) matrix(r$s, ncol = 1) else r$Vt)
  }
  if (to == 9) return(.alg_vals_salida(.alg_eigen(A)$values))
  if (to == 10) return(.alg_vecs_salida(.alg_eigen(A)$vectors))
  .alg_pinv(A)
}
.alg_prop <- function(A, to) {
  if (to == 1) {
    .alg_cuadrada(A, "El determinante")
    return(as.numeric(det(A)))
  }
  if (to == 2) return(as.numeric(.alg_rango(svd(A, nu = 0, nv = 0)$d, A)))
  if (to == 3) {
    .alg_cuadrada(A, "La traza")
    return(sum(diag(A)))
  }
  if (to == 4) return(.alg_cond(svd(A, nu = 0, nv = 0)$d))
  if (to == 5) return(norm(A, "F"))
  if (to == 6) return(norm(A, "1"))
  if (to == 7) return(svd(A, nu = 0, nv = 0)$d[1])
  norm(A, "I")
}
.alg_resolver <- function(A, b, to) {
  .alg_cuadrada(A, if (to == 1) "Resolver A*x = b" else "La inversa")
  .alg_comprobar_regular(A)
  if (to == 2) return(.alg_inversa(A))
  if (is.null(b)) stop("SetDatosY (b) es obligatorio para la salida 1")
  if (length(b) != nrow(A)) stop(paste0("b tiene ", length(b), " filas y A tiene ", nrow(A)))
  matrix(solve(A, b), ncol = 1)
}
#------------------------------------>>>
# ENTRADA: TipoOutput y matrices numericas
#------------------------------------>>>
.alg_to <- function(TipoOutput, n) {
  if (is.null(TipoOutput) || length(TipoOutput) == 0) TipoOutput <- 0
  TipoOutput <- suppressWarnings(as.numeric(unlist(TipoOutput))[1])
  if (is.na(TipoOutput)) TipoOutput <- 0
  if (TipoOutput <= 0) return(0)
  if (TipoOutput != floor(TipoOutput) || TipoOutput > n) {
    stop(paste0("TipoOutput ", format(TipoOutput), " no existe; use 0 para ver las salidas"))
  }
  TipoOutput
}
.alg_matriz <- function(Rango, nombre) {
  if (is.null(Rango)) stop(paste0(nombre, " es obligatorio salvo con TipoOutput=0"))
  if (is.null(dim(Rango)) || nrow(Rango) < 2) {
    stop(paste0(nombre, " debe ser un rango con encabezado en la primera fila y al menos una fila de datos"))
  }
  cuerpo <- Rango[-1, , drop = FALSE]
  v <- suppressWarnings(as.numeric(as.character(unlist(cuerpo))))
  if (any(is.na(v)) || any(!is.finite(v))) {
    stop(paste0(nombre, " contiene celdas vacias, no numericas, NaN o infinitas"))
  }
  DT <- R4XCL_INT_DATOS(SetDatosX = Rango, Escala = 0, Filtro = NULL, Categorica = 0)
  A <- matrix(as.numeric(unlist(DT)), nrow = nrow(cuerpo), ncol = ncol(cuerpo))
  dimnames(A) <- NULL
  A
}
#------------------------------------>>>
# FUNCIONES DEL CONTRATO
#------------------------------------>>>
Descomposicion <- function(
                           SetDatosX=NULL,
                           SetDatosY=NULL,
                           Escala=0,
                           Categorica=0,
                           Filtro=NULL,
                           TipoOutput=0,
                           SetDatosPredecir=NULL
                           )
{
  to <- .alg_to(TipoOutput, length(.ALG_AYUDA_DESC))
  if (to == 0) return(R4XCL_INT_SALIDAS(.ALG_AYUDA_DESC))
  A <- .alg_matriz(SetDatosX, "SetDatosX")
  .alg_desc(A, to)
}
attr(Descomposicion, "description") =
  list(
        Detalle          = "Factorizaciones de una matriz: LU, QR, SVD, valores y vectores propios, pseudoinversa",
        SetDatosX        = "Matriz num\u00e9rica, encabezado en la fila 1 (cuadrada salvo LU, QR, SVD y pseudoinversa)",
        SetDatosY        = "No se usa en esta funci\u00f3n (reservado)",
        Escala           = "No se usa en esta funci\u00f3n (reservado)",
        Categorica       = "No se usa en esta funci\u00f3n (reservado)",
        Filtro           = "No se usa en esta funci\u00f3n (reservado)",
        TipoOutput       = "0:Ayuda, 1:L, 2:U, 3:P, 4:Q, 5:R, 6:U SVD, 7:Val. singulares, 8:Vt, 9:Val. propios, 10:Vec. propios, 11:Pseudoinversa",
        SetDatosPredecir = "No se usa en esta funci\u00f3n (reservado)"
      )
PropiedadesMatriz <- function(
                              SetDatosX=NULL,
                              SetDatosY=NULL,
                              Escala=0,
                              Categorica=0,
                              Filtro=NULL,
                              TipoOutput=0,
                              SetDatosPredecir=NULL
                              )
{
  to <- .alg_to(TipoOutput, length(.ALG_AYUDA_PROP))
  if (to == 0) return(R4XCL_INT_SALIDAS(.ALG_AYUDA_PROP))
  A <- .alg_matriz(SetDatosX, "SetDatosX")
  .alg_prop(A, to)
}
attr(PropiedadesMatriz, "description") =
  list(
        Detalle          = "Propiedades de una matriz: determinante, rango, traza, condici\u00f3n y normas",
        SetDatosX        = "Matriz num\u00e9rica, encabezado en la fila 1 (cuadrada para determinante y traza)",
        SetDatosY        = "No se usa en esta funci\u00f3n (reservado)",
        Escala           = "No se usa en esta funci\u00f3n (reservado)",
        Categorica       = "No se usa en esta funci\u00f3n (reservado)",
        Filtro           = "No se usa en esta funci\u00f3n (reservado)",
        TipoOutput       = "0:Ayuda, 1:Determinante, 2:Rango, 3:Traza, 4:Num. condici\u00f3n, 5:Norma Frobenius, 6:Norma 1, 7:Norma 2, 8:Norma infinito",
        SetDatosPredecir = "No se usa en esta funci\u00f3n (reservado)"
      )
ResolverSistema <- function(
                            SetDatosX=NULL,
                            SetDatosY=NULL,
                            Escala=0,
                            Categorica=0,
                            Filtro=NULL,
                            TipoOutput=0,
                            SetDatosPredecir=NULL
                            )
{
  to <- .alg_to(TipoOutput, length(.ALG_AYUDA_RESOL))
  if (to == 0) return(R4XCL_INT_SALIDAS(.ALG_AYUDA_RESOL))
  A <- .alg_matriz(SetDatosX, "SetDatosX")
  b <- NULL
  if (to == 1) {
    B <- .alg_matriz(SetDatosY, "SetDatosY")
    if (ncol(B) != 1) stop("SetDatosY debe ser una sola columna con encabezado")
    b <- as.numeric(B)
  }
  .alg_resolver(A, b, to)
}
attr(ResolverSistema, "description") =
  list(
        Detalle          = "Resuelve el sistema A*x = b o calcula la inversa de A",
        SetDatosX        = "Matriz cuadrada A, num\u00e9rica, encabezado en la fila 1",
        SetDatosY        = "Vector b: una columna num\u00e9rica con encabezado (solo para TipoOutput=1)",
        Escala           = "No se usa en esta funci\u00f3n (reservado)",
        Categorica       = "No se usa en esta funci\u00f3n (reservado)",
        Filtro           = "No se usa en esta funci\u00f3n (reservado)",
        TipoOutput       = "0:Ayuda, 1:Soluci\u00f3n x de A*x = b, 2:Inversa de A",
        SetDatosPredecir = "No se usa en esta funci\u00f3n (reservado)"
      )
#------------------------------------>>>
# ALIAS ANTIGUO: MM_Algebra.C (numeracion vieja, mismos resultados)
#------------------------------------>>>
MM_Algebra.C <- function(
                          SetDatosX,
                          TipoOutput=0
                        )
{
  DT <- R4XCL_INT_DATOS(
                       SetDatosX=SetDatosX
                       )
  DT <- as.matrix(DT)
  P  <- ncol(DT)
  N  <- nrow(DT)
  Procedimientos=R4XCL_INT_PROCEDIMIENTOS()
  if (TipoOutput <= 0){
    OutPut <- Procedimientos$ALGEBRA
  }else if(TipoOutput == 1){
    # Factorizacion de Cholesky
    OutPut <- chol(DT)
  }else if(TipoOutput == 2){
    # Valores Propios
    X <- as.numeric(eigen(DT)$values)
    OutPut <- data.frame(X)
  }else if(TipoOutput == 3){
    # Vectores Propios
    X <- as.numeric(eigen(DT)$vectors)
    OutPut <- matrix(X, nrow = nrow(DT), ncol=ncol(DT))
  }else if(TipoOutput == 4){
    # QR Decomposition
    OutPut <- qr(DT)$qr
  }else if(TipoOutput == 5){
    # Inversa (mismo nucleo que ResolverSistema 2)
    OutPut <- .alg_inversa(DT)
  }else if(TipoOutput == 6){
    # Singular Value Decomposition
    OutPut <- svd(DT)$u
  }else if(TipoOutput == 7){
    # Diagonal
    OutPut <- diag(DT)
  }else if(TipoOutput == 8){
    # Transpuesta
    OutPut <- t(DT)
  }else if(TipoOutput > 8){
    OutPut <- "Revisar par\u00e1metros disponibles"
  }
  return(OutPut)
}
DialogosXCL=R4XCL_INT_DIALOGOS()
attr(MM_Algebra.C, DialogosXCL$Descripcion) = 
  list(
        Detalle     = DialogosXCL$Detalle.Algebra,
        SetDatosX   = DialogosXCL$SetDatosX.MT,
        TipoOutput  = DialogosXCL$TipoOutput.MT
      )
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# FIN DE PROCEDIMIENTO
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
attr(Descomposicion, "category") <- "\u00c1lgebra lineal"
attr(PropiedadesMatriz, "category") <- "\u00c1lgebra lineal"
attr(ResolverSistema, "category") <- "\u00c1lgebra lineal"
attr(MM_Algebra.C, "category") <- "\u00c1lgebra lineal"
