#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# CURVA ROC Y AUC (clasificacion binaria)
# AUC por Mann-Whitney (rangos con empates promedio)
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
MR_ROC <- function(
    SetDatosY,
    SetDatosX,
    Filtro     = NULL,
    TipoOutput = 1
)
{
  #-------------------------->>>
  # [0] AYUDA
  #-------------------------->>>
  Err <- function(msg) data.frame(R4XCL_Error = paste0("MR_ROC: ", msg))
  if (!is.null(TipoOutput) && length(TipoOutput) == 1 && !is.na(TipoOutput) && TipoOutput <= 0) {
    return(data.frame(R4XCL_Ayuda = c(
      "MR_ROC(SetDatosY, SetDatosX, Filtro, TipoOutput)",
      "SetDatosY: Y real 0/1, una columna, primera fila = encabezado",
      "SetDatosX: probabilidad o score, una columna, primera fila = encabezado",
      "Filtro: opcional, 0 = incluir, distinto de 0 = excluir",
      "TipoOutput=1: curva ROC (umbral, FPR, TPR)",
      "TipoOutput=2: AUC",
      "TipoOutput=3: resumen (AUC, Gini, N, positivos, negativos)",
      "TipoOutput=4: umbral optimo de Youden",
      "TipoOutput=9: informacion de ejecucion"
    )))
  }
  #-------------------------->>>
  # [1] PREPARACION DE DATOS
  #-------------------------->>>
  if (is.null(SetDatosY) || is.null(SetDatosX)) {
    return(Err("SetDatosY y SetDatosX son requeridos."))
  }
  ToNum <- function(x) {
    if (is.data.frame(x)) x <- x[[1]]
    x <- as.vector(x)
    x <- x[-1]
    suppressWarnings(as.numeric(as.character(x)))
  }
  y <- ToNum(SetDatosY)
  s <- ToNum(SetDatosX)
  if (length(y) != length(s)) {
    return(Err(paste0("SetDatosY (", length(y), " filas) y SetDatosX (", length(s), " filas) tienen distinto largo.")))
  }
  if (!is.null(Filtro) && is.data.frame(Filtro) && nrow(Filtro) > 1) {
    f <- ToNum(Filtro)
    if (length(f) > length(y)) f <- f[seq_along(y)]
    if (length(f) == length(y)) {
      excl <- !is.na(f) & f != 0
      y <- y[!excl]
      s <- s[!excl]
    }
  }
  ok <- !is.na(y) & !is.na(s)
  NDescartados <- sum(!ok)
  y <- y[ok]
  s <- s[ok]
  if (length(y) == 0) return(Err("no hay observaciones validas."))
  if (any(!is.finite(s))) return(Err("el score contiene valores no finitos."))
  if (any(!(y %in% c(0, 1)))) return(Err("Y debe contener solo valores 0 y 1."))
  n1 <- sum(y == 1)
  n0 <- sum(y == 0)
  if (n1 == 0) return(Err("no hay casos positivos (Y=1)."))
  if (n0 == 0) return(Err("no hay casos negativos (Y=0)."))
  #-------------------------->>>
  # [2] AUC Y CURVA
  #-------------------------->>>
  auc <- (sum(rank(s)[y == 1]) - n1 * (n1 + 1) / 2) / (n1 * n0)
  Umbrales <- sort(unique(s), decreasing = TRUE)
  TP <- vapply(Umbrales, function(u) sum(s >= u & y == 1), numeric(1))
  FP <- vapply(Umbrales, function(u) sum(s >= u & y == 0), numeric(1))
  Curva <- data.frame(
    R4XCL_Umbral = c(Inf, Umbrales),
    R4XCL_FPR    = c(0, FP / n0),
    R4XCL_TPR    = c(0, TP / n1)
  )
  #-------------------------->>>
  # [3] SALIDAS
  #-------------------------->>>
  if (TipoOutput == 1) {
    OutPut <- Curva
  } else if (TipoOutput == 2) {
    OutPut <- data.frame(R4XCL_AUC = auc)
  } else if (TipoOutput == 3) {
    OutPut <- data.frame(
      R4XCL_Metrica = c("AUC", "Gini", "N", "Positivos", "Negativos"),
      R4XCL_Valor   = c(auc, 2 * auc - 1, length(y), n1, n0)
    )
  } else if (TipoOutput == 4) {
    j <- which.max(Curva$R4XCL_TPR - Curva$R4XCL_FPR)
    OutPut <- data.frame(
      R4XCL_Umbral = Curva$R4XCL_Umbral[j],
      R4XCL_TPR    = Curva$R4XCL_TPR[j],
      R4XCL_FPR    = Curva$R4XCL_FPR[j],
      R4XCL_Youden = Curva$R4XCL_TPR[j] - Curva$R4XCL_FPR[j]
    )
  } else if (TipoOutput == 9) {
    OutPut <- data.frame(R4XCL_InfoEjecucion = c(
      paste0("N usado: ", length(y)),
      paste0("NA descartados: ", NDescartados),
      paste0("Positivos: ", n1),
      paste0("Negativos: ", n0)
    ))
  } else {
    OutPut <- Err(paste0("TipoOutput=", TipoOutput, " no disponible."))
  }
  return(OutPut)
}
if (exists("R4XCL_INT_DIALOGOS", mode = "function")) {
  DialogosXCL <- R4XCL_INT_DIALOGOS()
  attr(MR_ROC, DialogosXCL$Descripcion) =
    list(
      Detalle.ROC = "Curva ROC y AUC para clasificacion binaria",
      SetDatosY   = "Y real 0/1 (una columna, con header)",
      SetDatosX   = "Probabilidad o score predicho (una columna, con header)",
      Filtro      = DialogosXCL$Filtro,
      TipoOutput  = "1=Curva ROC, 2=AUC, 3=Resumen con Gini, 4=Umbral de Youden, 9=Info"
    )
}
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# FIN DE PROCEDIMIENTO
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
attr(MR_ROC, "category") <- "Regresi\u00f3n"
