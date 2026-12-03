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
attr(ECM, "description") <- "Cointegracion y modelo de correccion de errores (ECM/VECM). TipoOutput: 0=ayuda"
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
attr(VAR, "description") <- "Vector autorregresivo (VAR) con seleccion de rezagos y pronosticos. TipoOutput: 0=ayuda"
attr(VAR, "category") <- "Series de tiempo"
attr(VAR, "tipo_outputs") <- c("Ayuda", "resumen_VAR", "criterios_rezagos", "coeficientes", "pronostico")
