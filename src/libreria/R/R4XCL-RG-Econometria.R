#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# ECONOMETRIA: FUNCIONES DE EXCEL SOBRE LOS .Studio.R
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Forma oficial (CONTRATO_FUNCIONES.md):
#   =R.Procedimiento(SetDatosX, SetDatosY, Escala, Categorica, Filtro,
#                    TipoOutput, SetDatosPredecir, [extras desde la posicion 8])
# El calculo vive en el .Studio.R de cada procedimiento. Estas funciones solo
# preparan los rangos (R4XCL_INT_DATOS_YX) y eligen la salida (R4XCL_INT_SLOTS).
# SetDatosPredecir esta reservada (posicion 7) y estos procedimientos no la usan.
# TipoOutput = 0 devuelve la lista de salidas sin necesitar datos.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# FGLS: minimos cuadrados generalizados factibles
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
RegresionFGLS <- function(
    SetDatosX,
    SetDatosY,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    NivelAlpha = 0.05
)
{
  Salidas <- c("coeficientes_FGLS", "coeficientes_OLS", "bondad_de_ajuste", "nota")
  if (TipoOutput <= 0) return(R4XCL_INT_SALIDAS(Salidas))
  DT <- R4XCL_INT_DATOS_YX(SetDatosX, SetDatosY, Escala, Filtro, Categorica)
  Slots <- RG_FGLS.Studio(DT$Y, DT$X, NivelAlpha)
  return(R4XCL_INT_SLOTS(Slots, TipoOutput))
}
attr(RegresionFGLS, "description") <- "Minimos cuadrados generalizados factibles (FGLS) con correccion de heterocedasticidad. TipoOutput: 0=ayuda"
attr(RegresionFGLS, "category") <- "Regresi\u00f3n"
attr(RegresionFGLS, "tipo_outputs") <- c("Ayuda", "coeficientes_FGLS", "coeficientes_OLS", "bondad_de_ajuste", "nota")

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# NeweyWest: errores estandar HAC
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
RegresionNeweyWest <- function(
    SetDatosX,
    SetDatosY,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    Rezagos = NULL,
    NivelAlpha = 0.05
)
{
  Salidas <- c("coeficientes_HAC", "coeficientes_OLS", "nota")
  if (TipoOutput <= 0) return(R4XCL_INT_SALIDAS(Salidas))
  DT <- R4XCL_INT_DATOS_YX(SetDatosX, SetDatosY, Escala, Filtro, Categorica)
  Slots <- RG_Newey_West.Studio(DT$Y, DT$X, Rezagos, NivelAlpha)
  return(R4XCL_INT_SLOTS(Slots, TipoOutput))
}
attr(RegresionNeweyWest, "description") <- "Errores estandar HAC de Newey-West. TipoOutput: 0=ayuda"
attr(RegresionNeweyWest, "category") <- "Regresi\u00f3n"
attr(RegresionNeweyWest, "tipo_outputs") <- c("Ayuda", "coeficientes_HAC", "coeficientes_OLS", "nota")

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# RESET: prueba de especificacion de Ramsey
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
PruebaRESET <- function(
    SetDatosX,
    SetDatosY,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    Potencia = 2,
    NivelAlpha = 0.05
)
{
  Salidas <- c("prueba_RESET", "modelo_base", "interpretacion")
  if (TipoOutput <= 0) return(R4XCL_INT_SALIDAS(Salidas))
  DT <- R4XCL_INT_DATOS_YX(SetDatosX, SetDatosY, Escala, Filtro, Categorica)
  Slots <- RG_RESET.Studio(DT$Y, DT$X, Potencia, NivelAlpha)
  return(R4XCL_INT_SLOTS(Slots, TipoOutput))
}
attr(PruebaRESET, "description") <- "Prueba de especificacion de Ramsey (RESET). TipoOutput: 0=ayuda"
attr(PruebaRESET, "category") <- "Regresi\u00f3n"
attr(PruebaRESET, "tipo_outputs") <- c("Ayuda", "prueba_RESET", "modelo_base", "interpretacion")

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# DavidsonMacKinnon: prueba J entre dos modelos no anidados
# SetDatosX = regresores del modelo A; SetDatosXB (posicion 8) = regresores del modelo B
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
PruebaDavidsonMacKinnon <- function(
    SetDatosX,
    SetDatosY,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    SetDatosXB = NULL,
    NivelAlpha = 0.05
)
{
  Salidas <- c("jtest_resultados", "comparativa_modelos", "decision")
  if (TipoOutput <= 0) return(R4XCL_INT_SALIDAS(Salidas))
  if (R4XCL_INT_VACIO(SetDatosXB)) {
    stop("SetDatosXB (posicion 8) es obligatorio: regresores del modelo B con encabezado.")
  }
  DT <- R4XCL_INT_DATOS_YX(SetDatosX, SetDatosY, Escala, Filtro, Categorica)
  XB <- R4XCL_INT_DATOS(SetDatosX = SetDatosXB, Escala = Escala, Filtro = Filtro, Categorica = Categorica)
  Slots <- RG_Davidson_MacKinnon.Studio(DT$Y, DT$X, XB, NivelAlpha)
  return(R4XCL_INT_SLOTS(Slots, TipoOutput))
}
attr(PruebaDavidsonMacKinnon, "description") <- "Prueba J de Davidson-MacKinnon entre dos modelos no anidados. TipoOutput: 0=ayuda"
attr(PruebaDavidsonMacKinnon, "category") <- "Regresi\u00f3n"
attr(PruebaDavidsonMacKinnon, "tipo_outputs") <- c("Ayuda", "jtest_resultados", "comparativa_modelos", "decision")

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Heckit: modelo de seleccion muestral de Heckman
# SetDatosX = regresores de la ecuacion de resultado; SetDatosY = Y observada;
# SetDatosS (posicion 8) = indicador 0/1 de seleccion;
# SetDatosXSeleccion (posicion 9, opcional) = regresores adicionales de seleccion.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
RegresionHeckit <- function(
    SetDatosX,
    SetDatosY,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    SetDatosS = NULL,
    SetDatosXSeleccion = NULL,
    NivelAlpha = 0.05
)
{
  Salidas <- c("tabla_cientifica", "ecuacion_resultado", "ecuacion_seleccion",
               "diagnostico_seleccion", "resumen_modelo")
  if (TipoOutput <= 0) return(R4XCL_INT_SALIDAS(Salidas))
  if (R4XCL_INT_VACIO(SetDatosS)) {
    stop("SetDatosS (posicion 8) es obligatorio: indicador de seleccion 0/1 con encabezado.")
  }
  DT <- R4XCL_INT_DATOS_YX(SetDatosX, SetDatosY, Escala, Filtro, Categorica)
  S  <- R4XCL_INT_DATOS(SetDatosX = SetDatosS, Escala = 0, Filtro = Filtro)
  XS <- NULL
  if (!R4XCL_INT_VACIO(SetDatosXSeleccion)) {
    XS <- R4XCL_INT_DATOS(SetDatosX = SetDatosXSeleccion, Escala = 0, Filtro = Filtro)
  }
  Slots <- RG_HECKIT.Studio(DT$Y, DT$X, S, XS, NivelAlpha)
  return(R4XCL_INT_SLOTS(Slots, TipoOutput))
}
attr(RegresionHeckit, "description") <- "Modelo de seleccion muestral de Heckman (Heckit). TipoOutput: 0=ayuda"
attr(RegresionHeckit, "category") <- "Regresi\u00f3n"
attr(RegresionHeckit, "tipo_outputs") <- c("Ayuda", "tabla_cientifica", "ecuacion_resultado", "ecuacion_seleccion", "diagnostico_seleccion", "resumen_modelo")
# Nombre anterior (D6): =R.FGLS() sigue funcionando como alias de =R.RegresionFGLS().
FGLS <- RegresionFGLS
# Nombre anterior (D6): =R.NeweyWest() sigue funcionando como alias de =R.RegresionNeweyWest().
NeweyWest <- RegresionNeweyWest
# Nombre anterior (D6): =R.RESET() sigue funcionando como alias de =R.PruebaRESET().
RESET <- PruebaRESET
# Nombre anterior (D6): =R.DavidsonMacKinnon() sigue funcionando como alias de =R.PruebaDavidsonMacKinnon().
DavidsonMacKinnon <- PruebaDavidsonMacKinnon
# Nombre anterior (D6): =R.Heckit() sigue funcionando como alias de =R.RegresionHeckit().
Heckit <- RegresionHeckit
