#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# ANALISIS DE COMPONENTES PRINCIPALES                  +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

ACP <- function(
                     SetDatosX=NULL,
                     SetDatosY=NULL,
                     Escala=0,
                     Categorica=0,
                     Filtro=NULL,
                     TipoOutput=0, 
                     SetDatosPredecir=NULL
                     )
{
  # PerformanceAnalytics se carga solo cuando se necesita (TipoOutput==3)
  #-------------------------->>>
  # FORMA ANTIGUA (transitoria): ACP(SetDatosX, Escala, Filtro, TipoOutput, SetDatosPredecir).
  # Si la posicion 2 llega como numero escalar es la forma antigua: SetDatosY no puede ser un
  # numero porque la ACP lo ignora. Se retira cuando se migren R4XL-ACP.xlsx y ML.xlsx.
  #-------------------------->>>
  if (is.numeric(SetDatosY) && length(SetDatosY) == 1 && is.null(dim(SetDatosY))) {
    Esc <- SetDatosY; Fil <- Escala; Tip <- Categorica; Pre <- Filtro
    Escala <- Esc; Filtro <- Fil; TipoOutput <- Tip; SetDatosPredecir <- Pre
    SetDatosY <- NULL; Categorica <- 0
  }
  #-------------------------->>>   
  # VALIDACIONES
  #-------------------------->>>  
  if (is.null(Escala)) Escala <- 0
  if (is.null(Categorica)) Categorica <- 0
  if (is.null(TipoOutput) || length(TipoOutput) == 0) TipoOutput <- 0
  TipoOutput <- suppressWarnings(as.numeric(unlist(TipoOutput))[1])
  if (is.na(TipoOutput)) TipoOutput <- 0
  Procedimientos = R4XCL_INT_PROCEDIMIENTOS()
  # La ayuda no necesita datos
  if (TipoOutput <= 0) return(Procedimientos$ACP)
  if (!(TipoOutput %in% c(1:14, 99))) {
    stop(paste0("TipoOutput ", format(TipoOutput), " no existe; use 0 para ver las salidas"))
  }
  if (is.null(SetDatosX)) stop("SetDatosX es obligatorio salvo con TipoOutput=0.")
  #-------------------------->>>   
  # [1] PREPARACION DE DATOS Y PARAMETROS  
  #-------------------------->>>  
  DT = R4XCL_INT_DATOS(
                        SetDatosX=SetDatosX,
                        Escala=Escala,
                        Filtro=Filtro,
                        Categorica=Categorica
                      )
  P  = ncol(DT)
  N  = nrow(DT)
  #-------------------------->>> 
  # [2] PROCEDIMIENTO ANALITICO
  #-------------------------->>> 
  res.pca   = princomp(DT,cor = TRUE)
  #-------------------------->>> 
  # [3] PREPARACION DE RESULTADOS
  #-------------------------->>> 
  
  if (TipoOutput <= 0){
    
    OutPut = Procedimientos$ACP
    
  }else if(TipoOutput == 1){
    
    OutPut =  cor(DT)
    
  }else if(TipoOutput == 2){
    
    OutPut =  cov(DT)
    
  }else if(TipoOutput == 3){   
    # Grafico de correlaciones en el visor: mapa de calor de cor(DT) (sin PerformanceAnalytics)
    OutPut <- .neven_visor(
      .neven_visor_heatmap(cor(DT), titulo = "Grafico de correlaciones", zmin = -1, zmax = 1),
      nombre = "ACP.3", titulo = "Grafico de correlaciones", huella = colnames(DT))
  }else if(TipoOutput == 4){
    
    A       = res.pca$loadings
    SIGMA_2 = res.pca$sdev^2
    OutPut  = rbind(A,SIGMA_2)  
    
  }else if(TipoOutput == 5){ 
    
    #:::::::::::::::::::::::::::::::    
    # Coordenadas de Individuos
    #:::::::::::::::::::::::::::::::
    
    OutPut =  res.pca$scores
    
  }else if(TipoOutput == 6){ 
    
    #:::::::::::::::::::::::::::::::    
    # COS^2 de Individuos
    #:::::::::::::::::::::::::::::::
    
    # PCA CENTROS DE GRAVEDAD
    getd2 = function(x_i, center, scale){return(sum(((x_i-center)/scale)^2))}
    
    x_i   = res.pca$scores
    
    cos2  = function(x_i, d2){return(x_i^2/d2)}
    
    center= res.pca$center
    scale = res.pca$scale
    
    d2    = apply(DT,1,getd2, center, scale)
    
    OutPut= apply(x_i, 2, cos2, d2)
    
  }else if(TipoOutput == 7){   
    
    #:::::::::::::::::::::::::::::::
    # Contribucion de individuos
    #:::::::::::::::::::::::::::::::
    
    x_i   = res.pca$scores
    
    contrib <- function(x_i, comp.sdev, n.ind){100*(1/n.ind)*x_i^2/comp.sdev^2}
    
    OutPut = t(apply(x_i, 1, contrib, res.pca$sdev, nrow(x_i)))    
    
  }else if(TipoOutput == 8){  
    
    #:::::::::::::::::::::::::::::::    
    # Coordenadas de Variables
    #:::::::::::::::::::::::::::::::
    
    OutPut = cbind("Valores Propios"=res.pca$sdev^2,
                   "Aporte a la Varianza"=res.pca$sdev^2/sum(res.pca$sdev^2),
                   "Aporte Acumulado"=cumsum(res.pca$sdev^2/sum(res.pca$sdev^2)))
    
  }else if(TipoOutput == 9){    
    
    #:::::::::::::::::::::::::::::::    
    # COS^2 de variables
    #:::::::::::::::::::::::::::::::
    
    var_coord_func <- function(loadings, comp.sdev){loadings*comp.sdev}
    
    loadings  <- res.pca$loadings
    sdev      <- res.pca$sdev
    var.coord <- t(apply(loadings, MARGIN = 1, var_coord_func, sdev)) 
    OutPut    <- var.coord^2
    
  }else if(TipoOutput == 10){     
    
    #:::::::::::::::::::::::::::::::
    # Contribucion de variables
    #:::::::::::::::::::::::::::::::
    
    contrib   <- function(var.cos2, comp.cos2){var.cos2*100/comp.cos2}
    var_coord_func <- function(loadings, comp.sdev){loadings*comp.sdev}
    
    loadings  <- res.pca$loadings
    sdev      <- res.pca$sdev
    var.coord <- t(apply(loadings, MARGIN = 1, var_coord_func, sdev)) 
    var.cos2  <- var.coord^2 
    comp.cos2 <- apply(var.cos2, MARGIN = 2, FUN = sum)
    
    OutPut    <- t(apply(var.cos2, MARGIN = 1, contrib, comp.cos2))
    
  }else if(TipoOutput == 11){  
    #:::::::::::::::::::::::::::::::    
    # Prediccion fuera de muestra
    #:::::::::::::::::::::::::::::::
    sin_datos <- is.null(SetDatosPredecir) || length(SetDatosPredecir) == 0 ||
                 (!is.null(dim(SetDatosPredecir)) && nrow(SetDatosPredecir) < 2)
    if(sin_datos){
      OutPut <- res.pca$scores
    }else{
      # Los datos nuevos se proyectan sobre el modelo ajustado con los datos sin escalar
      # (princomp con cor=TRUE estandariza internamente con la media y la desviacion del ajuste).
      DT0   <- R4XCL_INT_DATOS(SetDatosX=SetDatosX, Escala=0, Filtro=Filtro)
      Nuevo <- R4XCL_INT_DATOS(SetDatosX=SetDatosPredecir, Escala=0, Filtro=NULL)
      if (ncol(Nuevo) != ncol(DT0)) {
        stop("SetDatosPredecir debe tener las mismas columnas que SetDatosX.")
      }
      colnames(Nuevo) <- colnames(DT0)
      A <- predict(princomp(DT0, cor = TRUE), newdata = Nuevo)
      OutPut <- data.frame("R4XCL_PrediccionFueraDeMuestra"= A)
    }
  }else if(TipoOutput == 12){    
    # Biplot en el visor (se regenera cuando cambian los datos de la hoja)
    OutPut <- .neven_visor(
      .neven_visor_biplot(res.pca$scores, res.pca$loadings,
                          round(res.pca$sdev^2 / sum(res.pca$sdev^2) * 100, 1), "Biplot ACP"),
      nombre = "ACP.12", titulo = "Biplot ACP", huella = colnames(DT))
  }else if(TipoOutput == 13){
    
    OutPut <- .acp_tabla_completa(res.pca, DT)
    
  }else if(TipoOutput == 14){
    #:::::::::::::::::::::::::::::::
    # Informe visual en el Viewer (antes TipoOutput 5 de la ACP de ML-Avanzado)
    #:::::::::::::::::::::::::::::::
    if (!exists(".ml_html_report", mode = "function")) {
      stop("Falta .ml_html_report (R4XCL-RG-ML-Avanzado.R no esta cargado).")
    }
    var_exp  <- res.pca$sdev^2 / sum(res.pca$sdev^2)
    comp_df  <- data.frame(name = paste0("PC", seq_along(var_exp)),
                           val  = round(var_exp, 4),
                           stringsAsFactors = FALSE)
    metrics  <- list(Componentes = length(var_exp),
                     VarPC1      = round(var_exp[1] * 100, 2),
                     N           = N,
                     Variables   = P)
    params   <- list(Algoritmo = "ACP / PCA", Componentes = as.character(length(var_exp)),
                     Plataforma = "R / princomp")
    OutPut   <- .ml_html_report("ACP (PCA)", metrics, comp_df, NULL, NULL, params)
  }else if(TipoOutput == 99){
    # Mismo biplot que TipoOutput 12 (con el numero de cada individuo); sale por el visor,
    # ya no se escribe un PNG en C:/NEVEN/temp ni se devuelve el marcador NEVEN_EMBED_CHART.
    OutPut <- .neven_visor(
      .neven_visor_biplot(res.pca$scores, res.pca$loadings,
                          round(res.pca$sdev^2 / sum(res.pca$sdev^2) * 100, 1), "Biplot ACP"),
      nombre = "ACP.99", titulo = "Biplot ACP", huella = colnames(DT))
  }else if(TipoOutput > 99){   
    
    OutPut <- "Revisar parámetros disponibles" 
    
  }  
  
  #-------------------------->>>   
  # [4] RESULTADO FINAL
  #-------------------------->>> 
  
  return(OutPut)
  
}

#:::::::::::::::::::::::::::::::
# Tabla completa (TipoOutput 13): Seccion, Parametro, Metrica, Valor
#:::::::::::::::::::::::::::::::
.acp_tabla_completa <- function(res.pca, DT)
{
  nombres <- colnames(DT)
  lambda  <- unname(res.pca$sdev^2)
  p       <- length(lambda)
  comps   <- paste0("Comp.", seq_len(p))
  V       <- unclass(res.pca$loadings)
  fila    <- function(s, par, met, v) data.frame(Seccion = s, Parametro = par, Metrica = met,
                                                 Valor = as.numeric(v), stringsAsFactors = FALSE)
  partes  <- list(fila("Resumen", "Observaciones", "n", nrow(DT)),
                  fila("Resumen", "Variables", "p", p))
  prop    <- lambda / sum(lambda)
  for (k in seq_len(p)) {
    partes[[length(partes) + 1]] <- fila("ValoresPropios", comps[k],
                                         c("ValorPropio", "Varianza", "Acumulado"),
                                         c(lambda[k], prop[k], cumsum(prop)[k]))
  }
  for (k in seq_len(p)) {
    partes[[length(partes) + 1]] <- fila("Cargas", nombres, comps[k], V[, k])
  }
  partes[[length(partes) + 1]] <- fila("Centro", nombres, "Media", res.pca$center)
  partes[[length(partes) + 1]] <- fila("Escala", nombres, "DesvEstandar_n", res.pca$scale)
  out <- do.call(rbind, partes)
  rownames(out) <- NULL
  out
}
attr(ACP, "description") = 
  list(
        Detalle          = "Analisis de Componentes Principales [ACP]",
        SetDatosX        = "Variables numericas, encabezado en la fila 1",
        SetDatosY        = "No se usa en ACP (reservado)",
        Escala           = "Escalar datos? 1:SI, 0:NO (0:Default)",
        Categorica       = "Texto en los datos: 0:Auto, 1:Elegir variables, 2:Auto silencioso (0:Default)",
        Filtro           = "0:Incluir registro, 1:Excluir registro (0:Default)", 
        TipoOutput       = "0:Ayuda, 1:Correlacion, 2:Covarianza, 3:Graf. correlaciones, 4:Cargas, 5:Coord. individuos, 6:COS2 indiv., 7:Contrib. indiv., 8:Varianza, 9:COS2 var., 10:Contrib. var., 11:Prediccion, 12:Biplot, 13:Tabla, 14:Informe visual", 
        SetDatosPredecir = "Computar datos fuera de muestra"
      )
# Nombre largo anterior (D6, F1-2): =R.AD_ACP.C() sigue funcionando como alias de =R.ACP().
AD_ACP.C <- ACP
