#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# NEVEN: Gestor de Paquetes R                          +
# Permite instalar, verificar y listar paquetes        +
# desde Excel de forma homogenea con Python y Julia.   +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
#
# Uso en Excel:
#   =R.instalar("ggplot2")                    -> Instala un paquete
#   =R.instalar("ggplot2 dplyr tidyr")        -> Instala varios (separados por espacio)
#   =R.verificar("ggplot2")                   -> Verifica si esta instalado
#   =R.paquetes()                             -> Lista paquetes instalados

instalar <- function(paquetes) {
  lista <- unlist(strsplit(trimws(paquetes), "\\s+"))
  resultados <- character(length(lista))
  
  for (i in seq_along(lista)) {
    paquete <- lista[i]
    tryCatch({
      install.packages(paquete, repos = "https://cloud.r-project.org", quiet = TRUE)
      if (requireNamespace(paquete, quietly = TRUE)) {
        resultados[i] <- paste0("[OK] ", paquete, " instalado correctamente")
      } else {
        resultados[i] <- paste0("[ERROR] ", paquete, ": instalacion fallo silenciosamente")
      }
    }, error = function(e) {
      resultados[i] <<- paste0("[ERROR] ", paquete, ": ", conditionMessage(e))
    })
  }
  
  if (length(resultados) == 1) return(resultados)
  return(data.frame(Resultado = resultados))
}

verificar <- function(paquete) {
  paquete <- trimws(paquete)
  if (requireNamespace(paquete, quietly = TRUE)) {
    version <- as.character(packageVersion(paquete))
    return(paste0(paquete, " v", version, " [instalado]"))
  }
  return(paste0(paquete, " [NO instalado]"))
}

paquetes <- function() {
  pkgs <- installed.packages()[, c("Package", "Version")]
  return(data.frame(Paquete = pkgs[, "Package"], Version = pkgs[, "Version"], 
                    stringsAsFactors = FALSE))
}

attr(instalar, "description") <- list(
  "Instala paquetes R desde CRAN. Varios separados por espacio.",
  paquetes = "Nombre(s) del paquete a instalar (ej: 'ggplot2 dplyr tidyr')"
)
attr(instalar, "category") <- "Utilidades"

attr(verificar, "description") <- list(
  "Verifica si un paquete R esta instalado y su version.",
  paquete = "Nombre del paquete a verificar"
)
attr(verificar, "category") <- "Utilidades"

attr(paquetes, "description") <- list(
  "Lista todos los paquetes R instalados con sus versiones."
)
attr(paquetes, "category") <- "Utilidades"
