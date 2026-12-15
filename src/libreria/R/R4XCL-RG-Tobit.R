RegresionTobit <- function(
    SetDatosY, 
    SetDatosX,
    Categorica=0,
    Filtro=0,
    DirTruncamiento=1,
    ValorTruncamiento=1,
    TipoOutput=0,
    SetDatosPredecir=NULL
)
  
{

  #-------------------------->>>
  # VALIDACIONES
  #-------------------------->>>
  
  
  # https://stats.idre.ucla.edu/r/dae/tobit-models/
  
  #-------------------------->>>
  # PREPARACION DE DATOS Y PARAMETROS
  #-------------------------->>>
  
  # ARCHIVO  = "~/BERT2/functions/INTERNO/R4XCL-Interno.r"
  # FUENTE01 = file.path(ARCHIVO)
  
  # ResourceSelection y margins eliminados — no se usan en esta función
  # VGAM es necesario para el modelo (vglm), se carga con guard
  if (!requireNamespace("VGAM", quietly=TRUE)) {
    return("Paquete VGAM no instalado. Ejecute: =R.instalar(\"VGAM\")")
  }
  library(VGAM)
  
  FX <- R4XCL_INT_FUNCION(SetDatosX,SetDatosY)
  
  especificacion <- as.formula(FX)
  Procedimientos <- R4XCL_INT_PROCEDIMIENTOS()
  
  DT <- R4XCL_INT_DATOS(
                        SetDatosY=SetDatosY,                   
                        SetDatosX=SetDatosX,
                        Filtro=Filtro,
                        Categorica=Categorica
                       )
  
  P  <- ncol(DT)
  
  #-------------------------->>> 
  # [2] PROCEDIMIENTO ANALITICO
  #-------------------------->>> 
  
  if(DirTruncamiento > 0){
    
    Modelo <- VGAM ::vglm(
                          formula = especificacion, 
                          tobit(Upper = ValorTruncamiento), 
                          data = DT
                         )
    
  } else if (DirTruncamiento < 0){
    
    Modelo <- VGAM::vglm(
                        formula = especificacion,
                        tobit(Lower = ValorTruncamiento), 
                        data = DT
                       )
  }
  
  Y_Pred <- fitted(Modelo)[,1]
  
  #-------------------------->>> 
  # [3] PREPARACION DE RESULTADOS
  #-------------------------->>> 
  
  if (TipoOutput <= 0){
    
    OutPut <- Procedimientos$TOBIT
    
  } else if (TipoOutput == 1){  
    
    OutPut <- data.frame("R4XCL_ModeloEstimado"= capture.output(summary(Modelo)))
    #OutPut <- data.frame("R4XCL_ModeloEstimado"= stargazer(Modelo, type="text", ci=TRUE, ci.level=0.95,single.row=TRUE))
    
  } else if (TipoOutput == 2){
    
    OutPut <- data.frame("R4XL_PrediccionEnMuestra"= Y_Pred)
    
  } else if (TipoOutput == 3){  
    
    if(missing(SetDatosPredecir)){
      
      OutPut <- data.frame("R4XCL_PrediccionDentroDeMuestra"= Y_Pred)
      
    }else{
      
      p        <- ncol(SetDatosPredecir)
      nombresX <- paste0(SetDatosX[1,1:p])
      SetDatosPredecir <- SetDatosPredecir[-1,]
      SetDatosPredecir <- matrix(as.numeric(SetDatosPredecir), nrow=nrow(SetDatosPredecir), ncol=p)
      SetDatosPredecir <- data.frame(SetDatosPredecir)
      
      colnames(SetDatosPredecir)[1:p]=nombresX[1:p]
      
      A <- predict(Modelo, newdata = SetDatosPredecir, type = "response")
      OutPut <- data.frame("R4XCL_PrediccionFueraDeMuestra"= A)
      
    } 
    
  } else if (TipoOutput == 4){      
    
    OutPut <- rbind(FX,ValorTruncamiento)  
    
  } else if (TipoOutput == 5){ 
    
    ListaM <- c(Modelo)
    ListaN <- c("BINARIO")
    OutPut <- R4XCL_INT_CREARDS(ListaM,ListaN)
    
  } else if (TipoOutput == 6){ 
    
    OutPut  = R4XCL_INT_INFO_EJECUCION(FX, DT)  
    
  } else if (TipoOutput == 7){
    
    OutPut <- Extraer_outputs(Modelo, "MR_Tobit")
    
  } else if (TipoOutput > 7){   
    
    OutPut <- "Revisar par?metros disponibles"  
    
  }  
  
  #-------------------------->>> 
  # [4] RESULTADO FINAL
  #-------------------------->>> 
  
  return(OutPut)  
}

DialogosXCL <- R4XCL_INT_DIALOGOS()
attr(RegresionTobit, "description") <- list(
  Detalle = "Estima un modelo de regresi\u00f3n Tobit para una variable dependiente truncada",
  SetDatosY = DialogosXCL$SetDatosY,
  SetDatosX = DialogosXCL$SetDatosX,
  Categorica = DialogosXCL$Categorica,
  Filtro = DialogosXCL$Filtro,
  DirTruncamiento = DialogosXCL$DirTruncamiento,
  ValorTruncamiento = DialogosXCL$ValorTruncamiento,
  TipoOutput = "1:Modelo, 2:Y estimado, 3:Predicci\u00f3n, 4:Especificaci\u00f3n, 5:Guardar en R, 6:Info de ejecuci\u00f3n, 7:Tabla completa",
  SetDatosPredecir = DialogosXCL$SetDatosPredecir
)

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# FIN DE PROCEDIMIENTO                                 +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
attr(RegresionTobit, "category") <- "Regresi\u00f3n"
# Nombre anterior (D6): =R.MR_Tobit.C() sigue funcionando como alias de =R.RegresionTobit().
MR_Tobit.C <- RegresionTobit
