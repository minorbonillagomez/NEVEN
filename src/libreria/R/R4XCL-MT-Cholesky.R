#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# FACTORIZACION DE CHOLESKY
# A = L %*% t(L), con L triangular inferior
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
Cholesky <- function(
    SetDatosX,
    TipoOutput = 1
)
{
  Err <- function(msg) data.frame(R4XCL_Error = paste0("MM_Cholesky: ", msg))
  if (!is.null(TipoOutput) && length(TipoOutput) == 1 && !is.na(TipoOutput) && TipoOutput <= 0) {
    return(data.frame(R4XCL_Ayuda = c(
      "MM_Cholesky(SetDatosX, TipoOutput)",
      "SetDatosX: matriz cuadrada, simetrica y definida positiva, primera fila = encabezado",
      "TipoOutput=1: L (triangular inferior)",
      "TipoOutput=2: U = t(L)",
      "TipoOutput=3: L %*% t(L)",
      "TipoOutput=4: error maximo |A - L %*% t(L)|"
    )))
  }
  if (is.null(SetDatosX) || !is.data.frame(SetDatosX) || nrow(SetDatosX) < 2) {
    return(Err("SetDatosX es requerido (header + datos)."))
  }
  Datos <- SetDatosX[-1, , drop = FALSE]
  A <- suppressWarnings(as.matrix(as.data.frame(lapply(Datos, function(x) as.numeric(as.character(x))))))
  dimnames(A) <- NULL
  if (nrow(A) != ncol(A)) {
    return(Err(paste0("la matriz debe ser cuadrada (recibida ", nrow(A), "x", ncol(A), ").")))
  }
  if (any(is.na(A))) return(Err("la matriz contiene celdas vacias o no numericas."))
  if (max(abs(A - t(A))) > 1e-8 * max(1, max(abs(A)))) {
    return(Err("la matriz no es simetrica."))
  }
  L <- tryCatch(t(chol(A)), error = function(e) NULL)
  if (is.null(L)) return(Err("la matriz no es definida positiva."))
  n <- nrow(L)
  Salida <- function(M) {
    M <- as.data.frame(M)
    colnames(M) <- paste0("R4XCL_C", seq_len(n))
    M
  }
  if (TipoOutput == 1) {
    OutPut <- Salida(L)
  } else if (TipoOutput == 2) {
    OutPut <- Salida(t(L))
  } else if (TipoOutput == 3) {
    OutPut <- Salida(L %*% t(L))
  } else if (TipoOutput == 4) {
    OutPut <- data.frame(R4XCL_ErrorMaximo = max(abs(A - L %*% t(L))))
  } else {
    OutPut <- Err(paste0("TipoOutput=", TipoOutput, " no disponible."))
  }
  return(OutPut)
}
if (exists("R4XCL_INT_DIALOGOS", mode = "function")) {
  DialogosXCL <- R4XCL_INT_DIALOGOS()
  attr(Cholesky, DialogosXCL$Descripcion) =
    list(
      Detalle.Cholesky = "Factorizaci\u00f3n de Cholesky de una matriz sim\u00e9trica definida positiva",
      SetDatosX        = "Matriz cuadrada (rango con header)",
      TipoOutput       = "1=L, 2=U=t(L), 3=L*t(L), 4=Error m\u00e1ximo"
    )
}
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# FIN DE PROCEDIMIENTO
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
attr(Cholesky, "category") <- "\u00c1lgebra lineal"
# Nombre anterior (D6): =R.MM_Cholesky() sigue funcionando como alias de =R.Cholesky().
MM_Cholesky <- Cholesky
