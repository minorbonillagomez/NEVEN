#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# PLANTILLA R: funcion de usuario para Excel conforme al contrato de NEVEN
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Guardar como C:\NEVEN\functions\usr_<Procedimiento>.R y cambiar "Plantilla" por el nombre
# del procedimiento (inicial mayuscula, solo letras y digitos, sin guion bajo). En Excel:
#   =R.Plantilla(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, Decimales)
# - Las 7 posiciones estandar van siempre, en ese orden. Los parametros propios, desde la 8.
# - TipoOutput = 0 devuelve la ayuda con las salidas, sin leer datos.
# - Los rangos llegan con encabezado en la primera fila; R4XCL_INT_DATOS lo maneja.
# - Los errores se lanzan con stop(): NEVEN los devuelve como "#NEVEN! R.Plantilla: mensaje".
# - Archivo ASCII sin BOM: las tildes y la n con tilde se escriben con \uXXXX (a = \u00e1,
#   e = \u00e9, i = \u00ed, o = \u00f3, u = \u00fa, n = \u00f1, apertura de signo ? = \u00bf).
# - Sin library() ni require() en el nivel superior. Un paquete se usa dentro de la funcion con
#   requireNamespace("pkg", quietly = TRUE) y, si falta, stop() explicando =R.Instalar("pkg").
# - Los nombres auxiliares llevan el prefijo ".plantilla_": todos los archivos .R comparten
#   un solo espacio de nombres y un nombre repetido pisaria la funcion de otro archivo.
# - Cada texto de ayuda mide 255 caracteres o menos (en la practica 253).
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
  Salidas <- c("Medias por columna", "Desviaciones est\u00e1ndar por columna")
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
  Detalle          = "Calcula las medias o las desviaciones est\u00e1ndar de cada columna de un rango num\u00e9rico.",
  SetDatosX        = "Variables num\u00e9ricas (rango con encabezado en la fila 1)",
  SetDatosY        = "No se usa en esta funci\u00f3n (reservado)",
  Escala           = "\u00bfEscalar los datos? 1:S\u00ed, 0:No (0:Default)",
  Categorica       = "Texto en los datos: 0:Auto, 1:Elegir variables (0:Default)",
  Filtro           = "Una columna con encabezado. 0:Incluir registro, distinto de 0:Excluir registro",
  TipoOutput       = "0:Ayuda, 1:Medias por columna, 2:Desviaciones est\u00e1ndar por columna",
  SetDatosPredecir = "No se usa en esta funci\u00f3n (reservado)",
  Decimales        = "Cantidad de decimales del resultado (4:Default)"
)
attr(Plantilla, "category") <- "An\u00e1lisis de datos"
attr(Plantilla, "tipo_outputs") <- c("Ayuda", "Medias por columna", "Desviaciones est\u00e1ndar por columna")