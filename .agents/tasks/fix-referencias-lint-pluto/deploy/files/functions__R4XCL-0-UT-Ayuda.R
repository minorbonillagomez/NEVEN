#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# REFERENCIAS: PDF DE LIBRERIAS Y TABLA DE SUGERENCIAS
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
Referencias <- function()
{
  #-------------------------->>>
  # VALIDACIONES
  #-------------------------->>>
  # La funcion pide la opcion al usuario con un dialogo (svDialogs).
  if (!requireNamespace("svDialogs", quietly = TRUE)) {
    stop("falta el paquete 'svDialogs'. Instalelo con install.packages(\"svDialogs\")")
  }
  #-------------------------->>>
  # [1] PREPARACION DE DATOS Y PARAMETROS
  #-------------------------->>>
  opciones <- c(
              "Documentos oficiales en PDF de librerias empleadas",
              "Tabla de sugerencias"
              )
  A <- svDialogs::dlg_list(
                opciones,
                multiple = FALSE,
                title = "Seleccione el tipo de referencias disponibles "
               )
  pSeleccion <- A$res
  if (length(pSeleccion) == 0 || is.na(pSeleccion) || !nzchar(pSeleccion)) {
    return("Operacion cancelada por el usuario")
  }
  #-------------------------->>>
  # OBTENER REFERENCIAS
  #-------------------------->>>
  if (pSeleccion == opciones[1]) {
    # Los PDF viven en <NEVEN_HOME>/libreria/DOCUMENTACION/R (fuera del instalador y del repositorio).
    pPath <- file.path(Sys.getenv("NEVEN_HOME", "C:/NEVEN"), "libreria", "DOCUMENTACION", "R")
    if (!dir.exists(pPath)) {
      stop("no existe la carpeta de documentos: ", pPath)
    }
    pListFiles <- list.files(pPath, pattern = "\\.pdf$", ignore.case = TRUE)
    if (length(pListFiles) == 0) {
      stop("la carpeta no contiene archivos PDF: ", pPath)
    }
    A <- svDialogs::dlg_list(pListFiles, multiple = FALSE, title = "Seleccione el documento ")
    pArchivoElegido <- A$res
    if (length(pArchivoElegido) == 0 || is.na(pArchivoElegido) || !nzchar(pArchivoElegido)) {
      return("Operacion cancelada por el usuario")
    }
    path_file <- file.path(pPath, pArchivoElegido)
    if (!file.exists(path_file)) {
      stop("el archivo ", path_file, " no existe.")
    }
    utils::browseURL(normalizePath(path_file))
    OutPut <- "Ver documento PDF"
  } else {
    tabla <- rbind(
              c("TEMA", "RECURSO", "ENLACE"),
              c("Econometr\u00eda Series de Tiempo", "Libro Web", "https://nwfsc-timeseries.github.io/atsa-labs/chap-mss.html"),
              c("Econometr\u00eda Series de Tiempo", "Libro Web", "https://bookdown.org/ccolonescu/RPoE4/intro.html"),
              c("mFilter","Documentaci\u00f3n R","https://cran.r-project.org/web/packages/mFilter/mFilter.pdf"),
              c("An\u00e1lisis de Componentes Principales","Web","https://rstudio-pubs-static.s3.amazonaws.com/585948_abd70a6fc3e24d4fad8944197bc5dd25.html"),
              c("Estad\u00edstica Aplicada","Web","https://stats.idre.ucla.edu/other/dae/"),
              c("Econometr\u00eda Series de Tiempo: VEC", "Libro Web", "https://www.r-econometrics.com/"),
              c("Journal","Journal of Statistical Software" , "https://www.jstatsoft.org/")
              )
    OutPut <- tabla
  }
  #-------------------------->>>
  # RESULTADO FINAL
  #-------------------------->>>
  return(OutPut)
}
attr(Referencias, "category") <- "Sistema y utilidades"
attr(Referencias, "description") <- list(
  Detalle = "Abre un PDF de la documentaci\u00f3n oficial de las librer\u00edas de R empleadas por NEVEN o devuelve una tabla de recursos de consulta (libros, paginas web y revistas)"
)
# Nombre anterior: =R.UT_Referencias() sigue funcionando como alias (oculto del Asistente) de =R.Referencias().
UT_Referencias <- Referencias

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# FIN DE PROCEDIMIENTO                                 +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

Detalle = "Algunas referencias que en lo personal, considero valiosas (Minor Bonilla)"

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# TEST DE RAIZ UNITARIA DF | PP
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
