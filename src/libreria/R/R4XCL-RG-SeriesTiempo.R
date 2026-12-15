#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# SERIES TEMPORALES
# ( COINTEGRACION,RAIZ UNITARIA, AUTOCORRELACIÓN, ADITIVO, MULTIPLICATIVO )
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

SeriesTemporales<- function(SetDatosX,Periodicidad=1, TipoOutPut=0)
{
  
    if (!requireNamespace("tseries", quietly=TRUE)) {
      if (TipoOutPut == 0) {
        return(R4XCL_INT_PROCEDIMIENTOS()$SERIES_T)
      }
      return("Paquete tseries no instalado. Ejecute: =R.instalar(\"tseries\")")
    }
    library(tseries)
  
    Procedimientos <- R4XCL_INT_PROCEDIMIENTOS()
    
    pPeriodicidad <- c(1,2,3,4,12)
    DatosX        <- na.omit(as.numeric(SetDatosX))  
    DatosXts      <- ts(SetDatosX,frequency=pPeriodicidad[Periodicidad])
    pTipoDescomp  <- c("additive","multiplicative")
    pVariables    <- ncol(SetDatosX)

    if (TipoOutPut==0){
      
        OutPut = Procedimientos$SERIES_T
        
    }else if (TipoOutPut==1){
      
      # COINTEGRACION
      if(pVariables==1)
        {OutPut="Este test requiere al menos dos variables"}
      else
        {
          a <- tseries::po.test(DatosXts)
          OutPut  <- capture.output(a)
        }
      
    }else if (TipoOutPut==2){
      
        # RAIZ UNITARIA                      
        a <- tseries::adf.test(DatosXts)
        OutPut  <- capture.output(a)
        
    }else if (TipoOutPut==3){
      
        # PHILLIPS - PERRON
        a <- tseries::pp.test(DatosXts)
        OutPut  <- capture.output(a)
      
    }else if (TipoOutPut==4){
      
        # JARQUE BERA                      
        a <- tseries::jarque.bera.test(DatosXts) 
        OutPut  <- capture.output(a)                
        
    }else if (TipoOutPut==5){
      
        # AUTOCORRELACIÓN
        b <- acf(DatosXts, pl=FALSE)
        c <- pacf(DatosXts, pl=FALSE)
        n <- b$n.used
        h <- (-1/n) + c(-2, 2)/sqrt(n)
        
        OutPut  = cbind(
                        "AutoCorrelogramaTotal"=b$acf,
                        "AutoCorrelogramaParcial"=c$acf,
                        "LIM_inf"=h[1],
                        "LIM_sup"=h[2]
                       )
        
  }else if (TipoOutPut==6){
    
       # ADITIVO
       Modelo  <- decompose(DatosXts, type="additive") 
       OutPut  <- cbind(Modelo$trend, Modelo$seasonal,Modelo$random)
  
  }else if (TipoOutPut==7){
    
        # MULTIPLICATIVO
        Modelo  <- decompose(DatosXts, type="multiplicative") 
        OutPut  <- cbind(Modelo$trend, Modelo$seasonal,Modelo$random)
  
  }else if (TipoOutPut==8){
    
    Modelo  <- decompose(DatosXts, type="additive")
    OutPut <- Extraer_outputs(Modelo, "ST_SeriesTemporales")
    
  }else if (TipoOutPut > 8){
    
    OutPut <- "Revisar parametros disponibles"
  }
    
  return(OutPut);  

}

attr(SeriesTemporales, "description") <- list(
  Detalle = "Aplica pruebas de cointegraci\u00f3n, ra\u00edz unitaria, autocorrelaci\u00f3n y descomposici\u00f3n a series de tiempo",
  SetDatosX = "Series de tiempo por analizar, encabezado en la fila 1",
  Periodicidad = "Periodicidad. 1:Anual, 2:Semestral, 3:Trimestral, 4:Mensual (1:Default)",
  TipoOutPut = "0:Lista, 1:Phillips-Ouliaris, 2:ADF, 3:Phillips-Perron, 4:Jarque-Bera, 5:Autocorrelaci\u00f3n, 6:Descomp. aditiva, 7:Descomp. multiplicativa, 8:Tabla completa"
)

ARIMA<- function(SetDatosX,Periodicidad=1, TipoOutPut=0, OrdenP, OrdenD, OrdenQ)
{
  
  if (!requireNamespace("tseries", quietly=TRUE)) {
    if (TipoOutPut == 0) {
      return(R4XCL_INT_PROCEDIMIENTOS()$SERIES_AR)
    }
    return("Paquete tseries no instalado. Ejecute: =R.instalar(\"tseries\")")
  }
  library(tseries)
  Procedimientos <- R4XCL_INT_PROCEDIMIENTOS()

  pPeriodicidad <- c(1,2,3,4,12)
  DatosX        <- na.omit(as.numeric(SetDatosX))  
  DatosXts      <- ts(SetDatosX,frequency=pPeriodicidad[Periodicidad])
  pTipoDescomp  <- c("additive","multiplicative")
  
  if (TipoOutPut==0){
    
    OutPut = Procedimientos$SERIES_AR
    
  }else if (TipoOutPut==1){
    
    # PREDICCIONARMA
    a       <- tseries::arma(DatosXts, order=c(OrdenP,OrdenQ))
    OutPut  <- capture.output(summary(a))
  
  }else if (TipoOutPut==1.1){
    
    # ARMA
    a       <- tseries::arma(DatosXts, order=c(OrdenP,OrdenQ))
    OutPut  <- data.frame(predict(a, n.ahead = 6,se.fit = TRUE))   
    
  }else if (TipoOutPut==2){
    
    # ARIMA                     
    a       <- stats::arima(DatosXts, order=c(OrdenP,OrdenD,OrdenQ))
    OutPut  <- capture.output(a)
  
  }else if (TipoOutPut==2.1){
    
    # PREDICCION ARIMA                     
    a       <- stats::arima(DatosXts, order=c(OrdenP,OrdenD,OrdenQ))
    OutPut  <- data.frame(predict(a, n.ahead = 6,se.fit = TRUE))
      
  }else if (TipoOutPut==3){
    
    # SARiMA                     
    OutPut  <- "EN PROCESO"
    
  }else if (TipoOutPut==3.1){
    
    # PREDICCION SARiMA                     
    OutPut  <- "EN PROCESO"    

  }else if (TipoOutPut==4){
    
    # GARCH                     
    a       <- tseries::garch(DatosXts, order=c(OrdenP,OrdenQ))
    OutPut  <- capture.output(summary(a))  

  }else if (TipoOutPut==4.1){
    
    # PREDICCION GARCH                     
    a       <- tseries::garch(DatosXts, order=c(OrdenP,OrdenQ))
    OutPut  <- data.frame(predict(a, n.ahead = 6,se.fit = TRUE))    
            
  }else if (TipoOutPut==5){
    # E GARCH                     
    OutPut  <- "EN PROCESO"
    
  }else if (TipoOutPut==5.1){
    
    # PREDICCION E GARCH                      
    OutPut  <- "EN PROCESO" 
    
  }else if (TipoOutPut>04){
    
    OutPut  <- "REVISAR PARAMETRO TIPO OUTPUT"
    
  }
  
  return(OutPut);  
  
}

attr(ARIMA, "description") <- list(
  Detalle = "Estima modelos ARMA, ARIMA y GARCH para una serie de tiempo, con pron\u00f3stico",
  SetDatosX = "Serie de tiempo por analizar, encabezado en la fila 1",
  Periodicidad = "Periodicidad. 1:Anual, 2:Semestral, 3:Trimestral, 4:Mensual (1:Default)",
  TipoOutPut = "0:Lista, 1:ARMA, 1.1:Predicci\u00f3n ARMA, 2:ARIMA, 2.1:Predicci\u00f3n ARIMA, 4:GARCH, 4.1:Predicci\u00f3n GARCH (3 y 5 en proceso)",
  OrdenP = "Orden autorregresivo p",
  OrdenD = "Orden de diferenciaci\u00f3n d (solo ARIMA)",
  OrdenQ = "Orden de media m\u00f3vil q"
)

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# FILTROS:  1:Hodrick-Prescott, 
#           2:Baxter-King
#           3:Christiano-Fitzgerald
#           4:Butterworth
#           5:Trigonometric regression                 
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

Suavizado <- function(
                     SetDatosX, 
                     Periodicidad=1,
                     TipoModelo=1,
                     Drift=0,
                     RaizUnitaria=0,
                     TipoOutput=0
                     )
{
  
  #-------------------------->>>
  # PREPARACION DE DATOS Y PARAMETROS
  #-------------------------->>>
  
  # tseries eliminado — no se usa en ST_Filtro
  # mFilter es necesario para todos los modelos de filtro
  if (!requireNamespace("mFilter", quietly=TRUE)) {
    return("Paquete mFilter no instalado. Ejecute: =R.instalar(\"mFilter\")")
  }
  library(mFilter)
 
  Procedimientos <- R4XCL_INT_PROCEDIMIENTOS()
  
  #-------------------------->>>   
  # [1] PREPARACION DE DATOS Y PARAMETROS  
  #-------------------------->>>  
  
  pLambda       <- c(100,800,1600,14400)
  pFiltro       <- c("HP","BK","CF","BW","TR")
  pPeriodicidad <- c(1,2,4,12)
  pRaizUnitaria <- c("FALSE", "TRUE")
  pDrift        <- c("FALSE", "TRUE")
  pTipoDescomp  <- c("additive","multiplicative")
  
  SetDatosX <- na.omit(as.numeric(SetDatosX))  
  
  SetDatosX_TS <- ts(SetDatosX,frequency=pPeriodicidad[Periodicidad])

  #-------------------------->>> 
  # [2] PROCEDIMIENTO ANALITICO
  #-------------------------->>> 
  
  if (TipoModelo == 1){ 
    
    Modelo <- mFilter(SetDatosX_TS, 
                      filter = pFiltro[TipoModelo],
                      freq   = pLambda[Periodicidad], 
                      root   = pRaizUnitaria[RaizUnitaria+1],
                      drift  = pDrift[Drift+1]) 
  
  }else if (TipoModelo == 3 |TipoModelo == 5 ){ 
    
    pRaizUnitaria  <- c(0,1) 
    pDrift  <- c(0,1)    
    Modelo  <- mFilter(SetDatosX_TS, 
                      filter = pFiltro[TipoModelo],
                      root   = pRaizUnitaria[RaizUnitaria+1],
                      drift  = pDrift[Drift+1])
    
  }else{ 
      
    Modelo <- mFilter(SetDatosX_TS, 
                      filter = pFiltro[TipoModelo],
                      root   = pRaizUnitaria[RaizUnitaria+1],
                      drift  = pDrift[Drift+1])
  }

   #-------------------------->>> 
   # [3] PREPARACION DE RESULTADOS
   #-------------------------->>> 
   
  if (TipoOutput == 0){
    
    OutPut = Procedimientos$Reg_SeriesTiempo_F

              
  }else if(TipoOutput == 1){      
    
    OutPut  <- cbind(Modelo$trend, Modelo$cycle,Modelo$lambda)
    
  }else if(TipoOutput == 2){
    
    OutPut <- Extraer_outputs(Modelo, "ST_Filtro")
    
  }else if(TipoOutput > 2){
    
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

attr(Suavizado, "description") <- list(
  Detalle = "Aplica filtros de tendencia y ciclo a una serie de tiempo",
  SetDatosX = "Serie de tiempo observada",
  Periodicidad = "Periodicidad. 1:Anual, 2:Semestral, 3:Trimestral, 4:Mensual (1:Default)",
  TipoModelo = "1:Hodrick-Prescott, 2:Baxter-King, 3:Christiano-Fitzgerald, 4:Butterworth, 5:Regresi\u00f3n trigonom\u00e9trica",
  Drift = "Hay presencia de Drift T|F (0:NO, 1:S\u00cd)",
  RaizUnitaria = "Hay presencia de ra\u00edz unitaria T|F (0:NO, 1:S\u00cd)",
  TipoOutput = "0:Lista, 1:Tendencia y ciclo, 2:Tabla completa"
)
attr(SeriesTemporales, "category") <- "Series de tiempo"
attr(ARIMA, "category") <- "Series de tiempo"
attr(Suavizado, "category") <- "Series de tiempo"
# Nombre anterior (D6): =R.ST_SeriesTemporales() sigue funcionando como alias de =R.SeriesTemporales().
ST_SeriesTemporales <- SeriesTemporales
# Nombre anterior (D6): =R.ST_Autoregresivos() sigue funcionando como alias de =R.ARIMA().
ST_Autoregresivos <- ARIMA
# Nombre anterior (D6): =R.ST_Filtro() sigue funcionando como alias de =R.Suavizado().
ST_Filtro <- Suavizado
