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
#   =R.Librerias()                            -> Tabla Paquete, Version, Ruta de las librerias

Instalar <- function(paquetes) {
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

Verificar <- function(paquete) {
  paquete <- trimws(paquete)
  if (requireNamespace(paquete, quietly = TRUE)) {
    version <- as.character(packageVersion(paquete))
    return(paste0(paquete, " v", version, " [instalado]"))
  }
  return(paste0(paquete, " [NO instalado]"))
}

Paquetes <- function() {
  pkgs <- installed.packages()[, c("Package", "Version")]
  return(data.frame(Paquete = pkgs[, "Package"], Version = pkgs[, "Version"], 
                    stringsAsFactors = FALSE))
}

Librerias <- function() {
  pkgs <- installed.packages(lib.loc = .libPaths())
  if (nrow(pkgs) == 0) return("No hay librerias R instaladas")
  res <- data.frame(Paquete = unname(pkgs[, "Package"]), Version = unname(pkgs[, "Version"]),
                    Ruta = unname(pkgs[, "LibPath"]), stringsAsFactors = FALSE)
  res <- res[order(tolower(res$Paquete)), , drop = FALSE]
  rownames(res) <- NULL
  return(res)
}
attr(Instalar, "description") <- list(
  "Instala paquetes R desde CRAN. Varios separados por espacio.",
  paquetes = "Nombre(s) del paquete a instalar (ej: 'ggplot2 dplyr tidyr')"
)
attr(Instalar, "category") <- "Sistema y utilidades"

attr(Verificar, "description") <- list(
  "Verifica si un paquete R est\u00e1 instalado y su versi\u00f3n.",
  paquete = "Nombre del paquete a verificar"
)
attr(Verificar, "category") <- "Sistema y utilidades"

attr(Paquetes, "description") <- list(
  "Lista todos los paquetes R instalados con sus versiones."
)
attr(Paquetes, "category") <- "Sistema y utilidades"
attr(Librerias, "description") <- list(
  "Muestra una tabla con las librer\u00edas R instaladas: Paquete, Versi\u00f3n y Ruta. Sin par\u00e1metros. Paquetes es la lista de texto anterior."
)
attr(Librerias, "category") <- "Sistema y utilidades"
# Nombre anterior (D6): =R.instalar() sigue funcionando como alias de =R.Instalar().
instalar <- Instalar
# Nombre anterior (D6): =R.verificar() sigue funcionando como alias de =R.Verificar().
verificar <- Verificar
# Nombre anterior (D6): =R.paquetes() sigue funcionando como alias de =R.Paquetes().
paquetes <- Paquetes
