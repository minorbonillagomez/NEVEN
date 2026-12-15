
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# DISTANCIA                                            +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

Distancias <- function(SetDatosX,
                          pEscalaDatos=1,
                          pTipoDistancia=1,
                          pPotenciaMinkowski=2)
    
  {

    #-------------------------->>>   
    # VALIDACIONES
    #-------------------------->>>  
    # if (!is.data.frame(SetDatosX)) {
    #   stop("Error: SetDatosX debe ser un data frame.")
    # }
    # if (!is.numeric(pEscalaDatos) || pEscalaDatos < 0 || pEscalaDatos > 1) {
    #   stop("Error: pEscalaDatos debe ser 0 o 1.")
    # }
    # if (!is.numeric(pTipoDistancia) || pTipoDistancia < 1 || pTipoDistancia > 6) {
    #   stop("Error: pTipoDistancia debe ser un número entre 1 y 6.")
    # }
    # if (!is.numeric(pPotenciaMinkowski) || pPotenciaMinkowski <= 0) {
    #   stop("Error: pPotenciaMinkowski debe ser un número positivo.")
    # }
  
    #-------------------------->>>   
    # [1] PREPARACION DE DATOS Y PARAMETROS  
    #-------------------------->>>  

    # CM-BAJ-004: source() a ruta BERT2 obsoleta eliminado v2.3
    # Las funciones internas R4XCL ya están disponibles globalmente.

    DT <- R4XCL_INT_DATOS(SetDatosX)
    DT <- data.frame(DT)
    P  <- ncol(DT)
    N  <- nrow(DT)
    DT <- matrix(as.numeric(unlist(DT)), nrow=N, ncol=P)
    
    if (pEscalaDatos==1){
    DT.ESCALADO <- scale(DT, center = TRUE, scale = TRUE)
    } else { DT.ESCALADO <- DT}
    
    #-------------------------->>> 
    # [2] PROCEDIMIENTO ANALITICO
    #-------------------------->>> 
    
    TipoDistancia <- c("euclidean", "maximum", "manhattan", "canberra", "binary","minkowski")
    
    #-------------------------->>> 
    # [3] PREPARACION DE RESULTADOS
    #-------------------------->>> 
  
    DISTANCIAS <- as.matrix(
                           dist(
                                DT.ESCALADO, 
                                method = TipoDistancia[pTipoDistancia],
                                diag = TRUE, 
                                upper = TRUE
                                )
                           )
    
    OutPut <- DISTANCIAS
    
    #_________________________________________________________________   
    # [4] RESULTADO FINAL
    #_________________________________________________________________
    
    return(OutPut)
    
  }

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# FIN DE PROCEDIMIENTO                                 +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++ 

Detalle = "Calcula distancias entre individuos"

attr(Distancias, "description") = 
  list(Detalle,
       SetDatosX = "Datos por Analizar",
       pEscalaDatos = "Normalizar Datos: 0-NO, 1-S\u00cd",
       pTipoDistancia= "1:Eucl\u00eddea, 2:M\u00e1xima, 3: Manhattan, 4:Canberra, 5: Binaria, 6: Minkowski",
       pPotenciaMinkowski= "Potencia distancia Minkowski")


#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# GENERACION ALEATORIO: UNIFORME                       +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

AleatorioUniforme <- function(
                                 N,
                                 Min=0,
                                 Max=1,
                                 Semilla=NULL,
                                 Histograma=0
                                 )
  
  {
    #-------------------------->>>   
    # VALIDACIONES
    #-------------------------->>>  
    # if (!is.numeric(N) || N <= 0) {
    #   stop("Error: N debe ser un número positivo.")
    # }
    # if (!is.numeric(Min) ||!is.numeric(Max) || Min >= Max) {
    #   stop("Error: Min debe ser menor que Max.")
    # }
    # if (!is.null(Semilla) &&!is.numeric(Semilla)) {
    #   stop("Error: Semilla debe ser un número.")
    # }
    # if (!is.numeric(Histograma) || Histograma < 0 || Histograma > 1) {
    #   stop("Error: Histograma debe ser 0 o 1.")
    # }
    
  #--------------------------   
  # PREPARACION DE PARAMETROS  
  #--------------------------  
  
  set.seed(Semilla)
  
  #-------------------------- 
  # PROCEDIMIENTO ANALITICO
  #--------------------------
  
  Aleatorios <- runif(N, Min, Max)
  
  #--------------------------
  # RESULTADOS
  #-------------------------- 
  
  if (Histograma == 0) {
    OutPut <- Aleatorios
  } else {
    OutPut <- hist(Aleatorios)
  }
  
  #--------------------------  
  # RESULTADO FINAL
  #-------------------------- 
  
  return(OutPut)
  
}

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# FIN DE PROCEDIMIENTO                                 +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++ 

attr(AleatorioUniforme, "description") = 
  list("Genera N datos aleatorios con distribuci\u00f3n uniforme entre Min y Max",
       N = "Cantidad de Datos a Generar",
       Min = "Valor M\u00ednimo",
       Max = "Valor M\u00e1ximo",
       Semilla = "Semilla de generaci\u00f3n aleatoria (\u00fatil para re generar los mismos resultados)",
       Histograma= "0:NO, 1:S\u00cd")


#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# GENERACION ALEATORIO: UNIFORME                       +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

AleatorioNormal <- function(
                                N=100,
                                Mu=0,
                                Sigma=1,
                                Semilla=123456,
                                Histograma=0
                              )
  
{
  
  #--------------------------   
  # VALIDACIONES
  #--------------------------
  # 
  # if (!is.numeric(N) || N <= 0) {
  #   stop("Error: N debe ser un número positivo.")
  # }
  # if (!is.numeric(Mu) ||!is.numeric(Sigma) || Sigma <= 0) {
  #   stop("Error: Sigma debe ser un número positivo.")
  # }
  # if (!is.null(Semilla) &&!is.numeric(Semilla)) {
  #   stop("Error: Semilla debe ser un número.")
  # }
  # if (!is.numeric(Histograma) || Histograma < 0 || Histograma > 1) {
  #   stop("Error: Histograma debe ser 0 o 1.")
  # }
  
  #--------------------------   
  # PREPARACION DE PARAMETROS  
  #--------------------------  
  
  set.seed(Semilla)
  
  #-------------------------- 
  # PROCEDIMIENTO ANALITICO
  #--------------------------
  
  Aleatorios = rnorm(N,Mu,Sigma)
  
  #-------------------------- 
  # RESULTADOS
  #-------------------------- 
  
  if (Histograma==0)
    {OutPut =  Aleatorios}
  else
    {OutPut = hist(Aleatorios)} 
  
  #--------------------------  
  # RESULTADO FINAL
  #-------------------------- 
  
  return(OutPut)
  
}

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# FIN DE PROCEDIMIENTO                                 +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++ 

attr(AleatorioNormal, "description") = 
  list("Genera N datos aleatorios con distribuci\u00f3n normal de media Mu y desviaci\u00f3n Sigma",
       N = "Cantidad de Datos a Generar",
       Mu = "Media de la distribuci\u00f3n normal",
       Sigma = "Desviaci\u00f3n est\u00e1ndar de la distribuci\u00f3n normal",
       Semilla = "Semilla de generaci\u00f3n aleatoria (\u00fatil para re generar los mismos resultados)",
       Histograma= "0:NO, 1:S\u00cd")

Muestreo = function(SetDatos, Semilla, Porc_Muestral, TipoOutput=0)
{
  
  #--------------------------   
  # VALIDACIONES
  #--------------------------
  # 
  # if (!is.data.frame(SetDatos)) {
  #   stop("Error: SetDatos debe ser un data frame.")
  # }
  # if (!is.numeric(Semilla)) {
  #   stop("Error: Semilla debe ser un número.")
  # }
  # if (!is.numeric(Porc_Muestral) || Porc_Muestral <= 0 || Porc_Muestral >= 1) {
  #   stop("Error: Porc_Muestral debe ser un número entre 0 y 1.")
  # }
  # if (!is.numeric(TipoOutput) || TipoOutput < 0 || TipoOutput > 1) {
  #   stop("Error: TipoOutput debe ser 0 o 1.")
  # }
  
  #--------------------------   
  # PREPARACION DE DATOS Y PARAMETROS  
  #--------------------------
  
  DT <- R4XCL_INT_DATOS(SetDatosX=SetDatos)
  DT <- data.frame(DT)
  P  <- ncol(DT)
  DT <- matrix(as.numeric(unlist(DT)), nrow=nrow(DT), ncol=P)
  N  <- nrow(DT)
  
  set.seed(Semilla)
  random<-sample(1:N)
  
  num.Datos.training<-as.integer(Porc_Muestral*N)
  
  #-------------------------->>> 
  # [2] PROCEDIMIENTO ANALITICO
  #-------------------------->>> 
  
  training.indices<-random[1:num.Datos.training]
  testing.indices <-random[(num.Datos.training+1):N]
  
  #-------------------------->>> 
  # [3] PREPARACION DE RESULTADOS
  #-------------------------->>> 
  
  if (TipoOutput == 0){
    
    A<-data.frame(DT[training.indices,])
    colnames(A)<-SetDatos[1,]
    A$id <- training.indices
    OutPut<- A
    
  }else if(TipoOutput == 1){
    
    A <- data.frame(DT[testing.indices,])
    colnames(A) <- SetDatos[1,]
    A$id <- testing.indices
    OutPut <- A
    
  }else if(TipoOutput > 2){     
    
    OutPut <- "Revisar parámetros disponibles"
    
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
attr(Muestreo, "description") <- list(
  Detalle = "Divide un conjunto de datos en una muestra de entrenamiento y otra de prueba",
  SetDatos = "Datos a dividir, encabezado en la fila 1",
  Semilla = DialogosXCL$Semilla,
  Porc_Muestral = "Fracci\u00f3n de la muestra para entrenar, entre 0 y 1 (ej: 0.7)",
  TipoOutput = "0:Datos de entrenamiento, 1:Datos de prueba"
)
attr(Distancias, "category") <- "An\u00e1lisis de datos"
attr(AleatorioUniforme, "category") <- "Probabilidad y simulaci\u00f3n"
attr(AleatorioNormal, "category") <- "Probabilidad y simulaci\u00f3n"
attr(Muestreo, "category") <- "Probabilidad y simulaci\u00f3n"
# Nombre anterior (D6): =R.FX_Distancias() sigue funcionando como alias de =R.Distancias().
FX_Distancias <- Distancias
# Nombre anterior (D6): =R.FX_AleatorioUniforme() sigue funcionando como alias de =R.AleatorioUniforme().
FX_AleatorioUniforme <- AleatorioUniforme
# Nombre anterior (D6): =R.FX_AleatorioNormal() sigue funcionando como alias de =R.AleatorioNormal().
FX_AleatorioNormal <- AleatorioNormal
# Nombre anterior (D6): =R.FX_Muestreo() sigue funcionando como alias de =R.Muestreo().
FX_Muestreo <- Muestreo
