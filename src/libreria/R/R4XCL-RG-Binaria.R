#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# MODELO BINARIO                                       +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# NUCLEO ROC / AUC / YOUDEN (interno, no visible en Excel)
# AUC por Mann-Whitney (rangos con empates promedio).
# Lo usa RegresionBinaria TipoOutput 10, 11 y 12. Reemplaza a la funcion MR_ROC.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
.neven_roc_core <- function(y, s, TipoOutput = 1)
{
  Err <- function(msg) data.frame(R4XCL_Error = paste0("RegresionBinaria: ", msg))
  y <- suppressWarnings(as.numeric(as.character(y)))
  s <- suppressWarnings(as.numeric(as.character(s)))
  if (length(y) != length(s)) {
    return(Err(paste0("Y (", length(y), " filas) y probabilidades (", length(s), " filas) tienen distinto largo.")))
  }
  ok <- !is.na(y) & !is.na(s)
  NDescartados <- sum(!ok)
  y <- y[ok]
  s <- s[ok]
  if (length(y) == 0) return(Err("no hay observaciones validas."))
  if (any(!is.finite(s))) return(Err("las probabilidades contienen valores no finitos."))
  if (any(!(y %in% c(0, 1)))) return(Err("Y debe contener solo valores 0 y 1."))
  n1 <- sum(y == 1)
  n0 <- sum(y == 0)
  if (n1 == 0) return(Err("no hay casos positivos (Y=1)."))
  if (n0 == 0) return(Err("no hay casos negativos (Y=0)."))
  auc <- (sum(rank(s)[y == 1]) - n1 * (n1 + 1) / 2) / (n1 * n0)
  Umbrales <- sort(unique(s), decreasing = TRUE)
  TP <- vapply(Umbrales, function(u) sum(s >= u & y == 1), numeric(1))
  FP <- vapply(Umbrales, function(u) sum(s >= u & y == 0), numeric(1))
  Curva <- data.frame(
    R4XCL_Umbral = c(Inf, Umbrales),
    R4XCL_FPR    = c(0, FP / n0),
    R4XCL_TPR    = c(0, TP / n1)
  )
  if (TipoOutput == 1) {
    return(Curva)
  } else if (TipoOutput == 2) {
    return(data.frame(R4XCL_AUC = auc))
  } else if (TipoOutput == 3) {
    return(data.frame(
      R4XCL_Metrica = c("AUC", "Gini", "N", "Positivos", "Negativos"),
      R4XCL_Valor   = c(auc, 2 * auc - 1, length(y), n1, n0)
    ))
  } else if (TipoOutput == 4) {
    j <- which.max(Curva$R4XCL_TPR - Curva$R4XCL_FPR)
    return(data.frame(
      R4XCL_Umbral = Curva$R4XCL_Umbral[j],
      R4XCL_TPR    = Curva$R4XCL_TPR[j],
      R4XCL_FPR    = Curva$R4XCL_FPR[j],
      R4XCL_Youden = Curva$R4XCL_TPR[j] - Curva$R4XCL_FPR[j]
    ))
  }
  Err(paste0("TipoOutput=", TipoOutput, " no disponible."))
}
RegresionBinaria <- function(
    SetDatosY, 
    SetDatosX,
    Categorica=0,
    Filtro=0,
    Escala=0,
    SetDatosPredecir=NULL,
    TipoModelo=0,
    TipoOutput = 0
)
{
  
  #-------------------------->>>
  # VALIDACIONES
  #-------------------------->>>

  
  #-------------------------->>>
  # PREPARACION DE DATOS Y PARAMETROS
  #-------------------------->>> 
  
  
  FX <- R4XCL_INT_FUNCION(SetDatosX,SetDatosY)
  Procedimientos=R4XCL_INT_PROCEDIMIENTOS()
  
  DT <- R4XCL_INT_DATOS(
                        SetDatosX=SetDatosX,
                        SetDatosY=SetDatosY,
                        Escala=Escala,
                        Filtro=Filtro,
                        Categorica=Categorica
                      )
  P  <- ncol(DT)
  
  especificacion <- as.formula(FX)
  
  #-------------------------->>> 
  # [2] PROCEDIMIENTO ANALITICO
  #-------------------------->>> 
  
  pModelo <- ifelse(TipoModelo==0,"logit","probit")
  
  Modelo <- glm(
                formula = especificacion, 
                data = DT, 
                family = binomial(link = pModelo)
               )
  
  Y_Pred <- Modelo$fitted.values
  
  #-------------------------->>> 
  # [3] PREPARACION DE RESULTADOS
  #-------------------------->>> 
  
  if (TipoOutput <= 0){
    
    OutPut <- Procedimientos$BINARIO 
    
  }else if(TipoOutput == 1){ 
    library(stargazer)
    OutPut <- data.frame("R4XCL_ModeloEstimado"= stargazer(Modelo, 
                                                          type="text", 
                                                          ci=TRUE, 
                                                          ci.level=0.95,
                                                          single.row=TRUE))
  }else if(TipoOutput == 2){
    
    OutPut <- data.frame("R4XL_PrediccionDentroDeMuestra" = Y_Pred)
    
  }else if(TipoOutput == 3){    
    
    if(missing(SetDatosPredecir)){
      
      OutPut <- data.frame("R4XL_PrediccionDentroDeMuestra" = Y_Pred)
      
    }else{
      
      p <- ncol(SetDatosPredecir)
      
      SetDatosPredecir <- R4XCL_INT_DATOS(
                                          SetDatosX <- SetDatosPredecir,
                                          Escala <- Escala,
                                          Filtro <- Filtro,
                                          Categorica<-Categorica
                                         )
      
      nombresX <- paste0(SetDatosX[1,1:p])
      
      colnames(SetDatosPredecir)[1:p] <- nombresX[1:p]
      print(class(SetDatosPredecir))
      
      A <- predict(
                    Modelo, 
                    newdata = SetDatosPredecir, 
                    type = "response"
                  )
      
      OutPut <- data.frame("R4XCL_PrediccionFueraDeMuestra"= A)
      
    }
    
  }else if(TipoOutput == 4){ 
    
    DatosY <- as.numeric(DT[,1])
    HL     <- ResourceSelection::hoslem.test(DatosY, Y_Pred, 10)
    HL     <- cbind(HL$expected,HL$observed,"HL"=HL$statistic,Prob=HL$p.value)
    OutPut <- data.frame("R4XL_TestDeHosmerLemeshow"=  data.frame(HL) )
    
  }else if(TipoOutput == 5){
    
    OutPut <- sapply(marginal_effects(Modelo, DT),mean)
    OutPut <- data.frame("R4XL_EfectosMarginales"= capture.output(OutPut))
    
  }else if(TipoOutput == 6){   
    
    A <- anova(Modelo, test = 'Chisq')
    OutPut <- data.frame("R4XL_ANOVA" = A)
    
  }else if(TipoOutput == 7){ 
    
    ListaM <- c(Modelo)
    ListaN <- c("BINARIO")
    OutPut <- R4XCL_INT_CREARDS(
                              ListaM,                        
                              ListaN
                              )
    
  }else if(TipoOutput == 8){ 
    # CM-BAJ-003: R4XCL_INT_DESCRIPCION() no existe — línea eliminada v2.3
    OutPut  <- R4XCL_INT_INFO_EJECUCION(FX, DT)  
    
  }else if(TipoOutput == 9){
    
    OutPut <- Extraer_outputs(Modelo, "MR_Binario")
    
  }else if(TipoOutput == 10 || TipoOutput == 11 || TipoOutput == 12){
    # ROC del modelo (nucleo interno .neven_roc_core): 10 = curva ROC (umbral, FPR, TPR);
    # 11 = resumen (AUC, Gini, N, positivos, negativos); 12 = umbral optimo de Youden.
    DatosY <- as.numeric(as.character(DT[,1]))
    OutPut <- .neven_roc_core(DatosY, Y_Pred,
                              TipoOutput = c(`10` = 1, `11` = 3, `12` = 4)[[as.character(TipoOutput)]])
  }else if(TipoOutput > 12){
    
    OutPut <- "Revisar parametros disponibles"
    
  }
  #-------------------------->>> 
  # [4] RESULTADO FINAL
  #-------------------------->>> 
  
  return(OutPut)  
  
}

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# FIN DE PROCEDIMIENTO                                 +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

DialogosXCL <- R4XCL_INT_DIALOGOS()
attr(RegresionBinaria, "description") <- list(
  Detalle = "Estima un modelo de regresi\u00f3n para variable binaria Y={0,1}, con curva ROC, AUC y umbral de Youden",
  SetDatosY = DialogosXCL$SetDatosY,
  SetDatosX = DialogosXCL$SetDatosX,
  Categorica = DialogosXCL$Categorica,
  Filtro = DialogosXCL$Filtro,
  Escala = DialogosXCL$Escala,
  SetDatosPredecir = DialogosXCL$SetDatosPredecir,
  TipoModelo = DialogosXCL$TipoModelo.Binario,
  TipoOutput = "1:Modelo, 2:P(Y=1) estimada, 3:Predicci\u00f3n, 4:Test HL, 5:Efectos marginales, 6:ANOVA, 7:Especificaci\u00f3n, 8:Guardar, 9:Tabla, 10:Curva ROC, 11:Resumen ROC (AUC, Gini), 12:Umbral de Youden"
)
attr(RegresionBinaria, "category") <- "Regresi\u00f3n"
# Nombre anterior (D6): =R.MR_Binario.C() sigue funcionando como alias de =R.RegresionBinaria().
MR_Binario.C <- RegresionBinaria
