#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# SERIES DE TIEMPO MULTIVARIADAS: FUNCIONES DE EXCEL SOBRE LOS .Studio.R
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Forma oficial (CONTRATO_FUNCIONES.md):
#   =R.Procedimiento(SetDatosX, SetDatosY, Escala, Categorica, Filtro,
#                    TipoOutput, SetDatosPredecir, [extras desde la posicion 8])
# SetDatosX contiene todas las series (una por columna, con encabezado).
# SetDatosY y SetDatosPredecir estan reservadas y estos procedimientos no las usan.
# TipoOutput = 0 devuelve la lista de salidas sin necesitar datos.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# ECM: modelo de correccion de errores (Johansen)
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
ECM <- function(
    SetDatosX,
    SetDatosY = NULL,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    MaxRezagos = 8,
    CriterioSel = 2,
    NivelCoint = 1,
    TipoPrueba = 1
)
{
  Salidas <- c("resumen_ECM", "raiz_unitaria", "johansen_test", "terminos_ECT")
  if (TipoOutput <= 0) return(R4XCL_INT_SALIDAS(Salidas))
  DT <- R4XCL_INT_DATOS(SetDatosX = SetDatosX, Escala = Escala, Filtro = Filtro, Categorica = Categorica)
  Slots <- ST_ECM.Studio(DT, MaxRezagos, CriterioSel, NivelCoint, TipoPrueba)
  return(R4XCL_INT_SLOTS(Slots, TipoOutput))
}
DialogosXCL <- R4XCL_INT_DIALOGOS()
attr(ECM, "description") <- list(
  Detalle = "Estima la cointegraci\u00f3n de Johansen y el modelo de correcci\u00f3n de errores (ECM/VECM)",
  SetDatosX = "Series de tiempo, una por columna, encabezado en la fila 1",
  SetDatosY = "Reservado, este procedimiento no lo usa",
  Escala = DialogosXCL$Escala,
  Categorica = DialogosXCL$Categorica,
  Filtro = DialogosXCL$Filtro,
  TipoOutput = "0:Lista de salidas, 1:Resumen ECM, 2:Ra\u00edz unitaria, 3:Test de Johansen, 4:T\u00e9rminos de correcci\u00f3n de errores (ECT)",
  SetDatosPredecir = "Reservado, este procedimiento no lo usa",
  MaxRezagos = "M\u00e1ximo de rezagos a evaluar (8:Default)",
  CriterioSel = "Criterio de selecci\u00f3n de rezagos. 1:AIC, 2:BIC (SC), 3:Hannan-Quinn, 4:FPE (2:Default)",
  NivelCoint = "Nivel de significancia de la cointegraci\u00f3n. 1:10%, 2:5%, 3:1% (1:Default)",
  TipoPrueba = "Estad\u00edstico de Johansen. 1:Traza, 2:Valor propio m\u00e1ximo (1:Default)"
)
attr(ECM, "category") <- "Series de tiempo"
attr(ECM, "tipo_outputs") <- c("Ayuda", "resumen_ECM", "raiz_unitaria", "johansen_test", "terminos_ECT")

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# VAR: vectores autorregresivos
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
VAR <- function(
    SetDatosX,
    SetDatosY = NULL,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    MaxRezagos = 8,
    CriterioSel = 1,
    TipoConst = 1,
    HorizontePron = 4
)
{
  Salidas <- c("resumen_VAR", "criterios_rezagos", "coeficientes", "pronostico")
  if (TipoOutput <= 0) return(R4XCL_INT_SALIDAS(Salidas))
  DT <- R4XCL_INT_DATOS(SetDatosX = SetDatosX, Escala = Escala, Filtro = Filtro, Categorica = Categorica)
  Slots <- ST_VAR.Studio(DT, MaxRezagos, CriterioSel, TipoConst, HorizontePron)
  return(R4XCL_INT_SLOTS(Slots, TipoOutput))
}
DialogosXCL <- R4XCL_INT_DIALOGOS()
attr(VAR, "description") <- list(
  Detalle = "Estima un modelo de vectores autorregresivos (VAR) con selecci\u00f3n de rezagos y pron\u00f3stico",
  SetDatosX = "Series de tiempo, una por columna, encabezado en la fila 1",
  SetDatosY = "Reservado, este procedimiento no lo usa",
  Escala = DialogosXCL$Escala,
  Categorica = DialogosXCL$Categorica,
  Filtro = DialogosXCL$Filtro,
  TipoOutput = "0:Lista de salidas, 1:Resumen VAR, 2:Criterios de rezagos, 3:Coeficientes, 4:Pron\u00f3stico",
  SetDatosPredecir = "Reservado, este procedimiento no lo usa",
  MaxRezagos = "M\u00e1ximo de rezagos a evaluar (8:Default)",
  CriterioSel = "Criterio de selecci\u00f3n de rezagos. 1:AIC, 2:BIC (SC), 3:Hannan-Quinn, 4:FPE (1:Default)",
  TipoConst = "T\u00e9rminos determin\u00edsticos. 1:Constante, 2:Tendencia, 3:Ambos (1:Default)",
  HorizontePron = "Per\u00edodos a pronosticar (4:Default)"
)
attr(VAR, "category") <- "Series de tiempo"
attr(VAR, "tipo_outputs") <- c("Ayuda", "resumen_VAR", "criterios_rezagos", "coeficientes", "pronostico")
