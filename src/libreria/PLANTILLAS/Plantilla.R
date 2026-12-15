#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# PLANTILLA R: funcion de Excel conforme al CONTRATO_FUNCIONES.md
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Copiar a src/libreria/R/R4XCL-<FAM>-<Tema>.R y cambiar el nombre "Plantilla".
# Forma oficial: =R.Plantilla(SetDatosX, SetDatosY, Escala, Categorica, Filtro,
#                             TipoOutput, SetDatosPredecir, [extras desde la posicion 8])
# - Las 7 posiciones estandar van siempre, en ese orden (D1-D3).
# - TipoOutput = 0 devuelve la ayuda con las salidas, sin leer datos.
# - Los rangos llegan con encabezado en la primera fila; R4XCL_INT_DATOS lo maneja
#   (D4), la funcion no vuelve a descartarlo.
# - Los errores se lanzan con stop(): ControlR los devuelve como
#   "#NEVEN! R.Plantilla: mensaje" (D5). No devolver R4XCL_Error.
# - El archivo es ASCII sin BOM, sin library() ni require() en el nivel superior.
# - La ayuda de la funcion y la de cada argumento (attr "description") mide como maximo
#   255 caracteres (CF-13). Con mas, Excel rechaza el registro y la celda da #NOMBRE!.
#   Para TipoOutput basta una lista corta y remitir a TipoOutput=0.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
Plantilla <- function(
    SetDatosX,
    SetDatosY = NULL,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    Decimales = 4
)
{
  Salidas <- c("Medias por columna", "Desviaciones estandar por columna")
  if (TipoOutput <= 0) return(R4XCL_INT_SALIDAS(Salidas))
  if (!(TipoOutput %in% seq_along(Salidas))) {
    stop(sprintf("TipoOutput %s no existe; use 0 para ver las salidas.", TipoOutput))
  }
  DT <- R4XCL_INT_DATOS(SetDatosX = SetDatosX, Escala = Escala, Filtro = Filtro, Categorica = Categorica)
  DT$PESOS <- NULL
  Valores <- if (TipoOutput == 1) sapply(DT, mean) else sapply(DT, sd)
  data.frame(Variable = names(DT), Valor = round(as.numeric(Valores), Decimales),
             stringsAsFactors = FALSE)
}
attr(Plantilla, "description") <- list(
  Detalle          = "Medias o desviaciones estandar por columna de un rango",
  SetDatosX        = "Variables numericas, encabezado en la fila 1",
  SetDatosY        = "No se usa en esta funcion (reservado)",
  Escala           = "Escalar datos? 1:SI, 0:NO (0:Default)",
  Categorica       = "Texto en los datos: 0:Auto, 1:Elegir variables (0:Default)",
  Filtro           = "0:Incluir registro, 1:Excluir registro (0:Default)",
  TipoOutput       = "0:Ayuda, 1:Medias por columna, 2:Desviaciones estandar por columna",
  SetDatosPredecir = "No se usa en esta funcion (reservado)",
  Decimales        = "Cantidad de decimales del resultado (4:Default)"
)
attr(Plantilla, "category") <- "Plantillas"
attr(Plantilla, "tipo_outputs") <- c("Ayuda", "Medias por columna", "Desviaciones estandar por columna")