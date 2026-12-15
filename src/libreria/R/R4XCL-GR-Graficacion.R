#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# Graficacion                                          +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

# Boxplot Plotly: respuesta = primera variable de la formula; una caja por combinacion de las demas.
.neven_boxplot_plotly <- function(DT, especificacion, titulo = "Boxplot") {
  vars <- all.vars(especificacion)
  vars <- vars[vars %in% colnames(DT)]
  if (length(vars) == 0L) stop("la formula no tiene variables presentes en los datos")
  y <- as.numeric(DT[[vars[1]]])
  grupos <- if (length(vars) > 1L) {
    interaction(DT[vars[-1]], drop = TRUE)
  } else {
    factor(rep(vars[1], length(y)))
  }
  niveles <- head(levels(grupos), 30)
  trazas <- lapply(niveles, function(g) {
    list(type = "box", name = g, y = I(round(y[grupos == g], 4)))
  })
  list(data = trazas,
       layout = list(title = list(text = titulo), showlegend = FALSE,
                     yaxis = list(title = list(text = vars[1]))))
}
Grafico <- function(
                          SetDatosY,
                          SetDatosX, 
                          Categorica=1
                         )
  {

  #-------------------------->>>
  # VALIDACIONES
  #-------------------------->>>
  # if (missing(SetDatosX)) {
  #   stop("Error: SetDatosX es un parámetro obligatorio.")
  # }
  # if (!is.data.frame(SetDatosX)) {
  #   stop("Error: SetDatosX debe ser un data frame.")
  # }
  # if (!missing(SetDatosY) &&!is.data.frame(SetDatosY)) {
  #   stop("Error: SetDatosY debe ser un data frame.")
  # }
  
  #-------------------------->>>
  # PREPARACION DE DATOS Y PARAMETROS
  #-------------------------->>>
  
  library(svDialogs)

  #-------------------------->>>   
  # [1] PREPARACION DE DATOS Y PARAMETROS  
  #-------------------------->>>  

  FX <- R4XCL_INT_FUNCION(
                          SetDatosX,
                          SetDatosY
                          )

  DT <- R4XCL_INT_DATOS(
                        SetDatosY=SetDatosY,                   
                        SetDatosX=SetDatosX,
                        Categorica=Categorica
                        )
  
  Procedimientos<-R4XCL_INT_PROCEDIMIENTOS()
  
  
  especificacion <- as.formula(FX)
  
  #-------------------------->>> 
  # [2] PROCEDIMIENTO ANALITICO
  #-------------------------->>> 

  
  #-------------------------->>> 
  # [3] PREPARACION DE RESULTADOS
  #-------------------------->>> 
  
  A <- dlg_list(Procedimientos$GRAFICA)
  TipoOutput=A$res
  
  if (TipoOutput == Procedimientos$GRAFICA[1]){

    OutPut  <- .neven_visor(.neven_boxplot_plotly(DT, especificacion, "Boxplot"),
                            nombre = "GR_Graficos.D.1", titulo = "Boxplot",
                            huella = colnames(DT))
  } else if (TipoOutput == Procedimientos$GRAFICA[2]){
    
    OutPut  = "EN PROCESO"   
    
  } else if (TipoOutput == Procedimientos$GRAFICA[3]){   
    
    OutPut  <- "EN PROCESO"   
    
  } else if (TipoOutput == Procedimientos$GRAFICA[4]){
    
    OutPut  <- "EN PROCESO"   
    
  } else if (TipoOutput == Procedimientos$GRAFICA[5]){
    
    OutPut  <- "EN PROCESO"   
    
  } else if (TipoOutput == Procedimientos$GRAFICA[6]){
    
    OutPut  <- "EN PROCESO"   
    
  } else if (TipoOutput == Procedimientos$GRAFICA[7]){    
    
    OutPut  <- "EN PROCESO"   
  
  } else if (TipoOutput == Procedimientos$GRAFICA[8]){ 
    
    OutPut  <- "EN PROCESO"   
    
  } else if (TipoOutput == Procedimientos$GRAFICA[9]){ 

    OutPut  <- "EN PROCESO"   

  } 
  #_________________________________________________________________   
  # [4] RESULTADO FINAL
  #_________________________________________________________________
  
  return(OutPut)
  
}

DialogosXCL <- R4XCL_INT_DIALOGOS()
attr(Grafico, DialogosXCL$Descripcion) = 
  list(
        Detalle     = DialogosXCL$Detalle.KM,
        SetDatosX   = DialogosXCL$SetDatosX.NS,
        Escala      = DialogosXCL$Escala,
        Filtro      = DialogosXCL$Filtro,
        K           = DialogosXCL$K,
        Koptimo     = DialogosXCL$Koptimo,
        Semilla     = DialogosXCL$Semilla,
        TipoModelo  = DialogosXCL$TipoModelo.KM
      )
attr(Grafico, "category") <- "Gr\u00e1ficos y mapas"
# Nombre anterior (D6): =R.GR_Graficos.D() sigue funcionando como alias de =R.Grafico().
GR_Graficos.D <- Grafico
