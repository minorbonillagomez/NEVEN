# NEVEN Startup Script for R
# Copyright (c) 2026 NEVEN Project - GPL v3

# ══════════════════════════════════════════════════════════════════════════════
# Configurar rutas de biblioteca de usuario
# ══════════════════════════════════════════════════════════════════════════════
# Asegurar que la biblioteca de usuario está en el path de búsqueda
user_lib <- file.path(Sys.getenv("USERPROFILE"), "AppData", "Local", "R", "win-library", 
                      paste0(R.version$major, ".", strsplit(R.version$minor, "\\.")[[1]][1]))
if (dir.exists(user_lib) && !user_lib %in% .libPaths()) {
  .libPaths(c(user_lib, .libPaths()))
}

# ══════════════════════════════════════════════════════════════════════════════
# Pre-cargar librerías de anyplot para evitar cold start en Chart Gallery
# DESHABILITADO: La pre-carga bloqueaba el startup
# ══════════════════════════════════════════════════════════════════════════════
# .neven_preload <- function() {
#   libs <- c("ggplot2", "ragg", "dplyr", "scales")
#   for (lib in libs) {
#     tryCatch(
#       suppressPackageStartupMessages(library(lib, character.only = TRUE, quietly = TRUE)),
#       error = function(e) message("NEVEN: Could not preload ", lib)
#     )
#   }
# }
# .neven_preload()
NEVEN <- new.env(parent = globalenv())

NEVEN$install.application.pointer <- function(p) { assign("application.pointer", p, envir = NEVEN); invisible(NULL) }

# Alinea el atributo "description" con la firma: devuelve un vector de caracteres de largo
# 1 + numero de formales (posicion 1 = descripcion de la funcion, k+1 = ayuda del k-esimo formal).
# Acepta una cadena unica (solo descripcion de la funcion), una lista/vector sin nombres
# (posicional) o con nombres (se asigna por nombre de formal; el primer elemento cuyo nombre no
# es un formal, p. ej. Detalle, es la descripcion de la funcion). Nunca devuelve NULL ni NA.
NEVEN$align.description <- function(desc, formal_names) {
  n_formals <- length(formal_names)
  out <- rep("", 1L + n_formals)
  if (is.null(desc) || length(desc) == 0L) return(out)
  d <- lapply(as.list(desc), function(x) {
    if (is.null(x) || length(x) == 0L || is.na(x[1L])) "" else paste(as.character(x), collapse = " ")
  })
  nm <- names(d)
  if (is.null(nm)) nm <- rep("", length(d))
  nm[is.na(nm)] <- ""
  if (length(d) == 1L && !(nm[1L] %in% formal_names)) {
    out[1L] <- d[[1L]]
    return(out)
  }
  first_is_function <- !(nm[1L] %in% formal_names)
  rest <- if (first_is_function) seq_along(d)[-1L] else seq_along(d)
  by_name <- n_formals > 0L && any(nm[rest] %in% formal_names)
  if (!by_name) {
    # sin nombres que coincidan con los formales: se conserva el orden posicional
    k <- min(length(d), length(out))
    out[seq_len(k)] <- unlist(d[seq_len(k)], use.names = FALSE)
    return(out)
  }
  if (first_is_function) out[1L] <- d[[1L]]
  for (i in rest) {
    pos <- match(nm[i], formal_names)
    if (!is.na(pos)) out[1L + pos] <- d[[i]]
  }
  out
}
NEVEN$list.functions <- function() {
  funcs <- list()
  for (name in ls(globalenv())) {
    obj <- get(name, envir = globalenv())
    if (is.function(obj)) {
      entry <- list()
      entry$name <- name
      entry$flags <- 0
      args_info <- list()
      fargs <- formals(obj)
      if (!is.null(fargs)) {
        for (aname in names(fargs)) {
          arg_entry <- list(name = aname)
          defval <- fargs[[aname]]
          if (!missing(defval) && !is.symbol(defval)) { arg_entry[["default"]] <- defval }
          args_info[[length(args_info) + 1]] <- arg_entry
        }
      }
      entry$arguments <- args_info
      cat_attr <- attr(obj, "category")
      entry$attributes <- list(description = as.list(NEVEN$align.description(attr(obj, "description"), names(fargs))),
                               category = if (!is.null(cat_attr)) cat_attr else "Exported R Functions")
      funcs[[length(funcs) + 1]] <- entry
    }
  }
  return(funcs)
}

cat("NEVEN R startup complete\n")

# =========================================================================
# CM-BAJ-011/012: Extraer_outputs y helpers .neven_* eliminados v2.3
# La versiÃ³n canÃ³nica vive en libreria/R/R4XCL-0-Interno-3.R
# y se carga automÃ¡ticamente por el AutoLoader antes que este startup.
# =========================================================================

# â”€â”€ Data Lab: Serializador de slots â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
local({
  sr_path <- tryCatch(
    file.path(dirname(sys.frame(1)$ofile), "r_object_to_slots.R"),
    error = function(e) NA_character_
  )
  if (is.na(sr_path) || !file.exists(sr_path)) {
    # Fallback: buscar en el directorio estÃ¡ndar de producciÃ³n
    sr_path <- "C:\\NEVEN\\startup\\r_object_to_slots.R"
  }
  if (file.exists(sr_path)) {
    source(sr_path, local = FALSE)
    cat("NEVEN Data Lab: r_object_to_slots cargado\n")
  } else {
    warning("r_object_to_slots.R no encontrado â€” Data Lab no disponible")
  }
})

# â”€â”€ Pre-carga de paquetes para funciones econometricas avanzadas â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# Evita que la primera llamada al Benchmark o a las funciones avanzadas tarde
# mas de lo permitido por el timeout del Named Pipe, causando cierre del canal.
# Los paquetes se cargan silenciosamente -- si no estan instalados se ignoran.
local({
  pkgs_econometria <- c("lmtest", "sandwich", "AER", "sampleSelection",
                         "vars", "urca", "plm", "wooldridge")
  for (pkg in pkgs_econometria) {
    tryCatch(
      suppressMessages(suppressWarnings(
        requireNamespace(pkg, quietly = TRUE)
      )),
      error = function(e) invisible(NULL)
    )
  }
  cat("NEVEN: paquetes econometria precargados\n")
})

# PLUTO.READ: leer datos exportados desde Pluto de vuelta a Excel
source(file.path(Sys.getenv('NEVEN_HOME', 'C:/NEVEN'), 'startup', 'R4XCL-NEVEN-pluto-read.R'), local=FALSE)

# NevenX: dispatcher generico de procesos (NevenX.R / NevenX.J / NevenX.P)
local({
  nx_path <- file.path(Sys.getenv('NEVEN_HOME', 'C:/NEVEN'), 'functions', 'R4XCL-0-NevenX.R')
  if (file.exists(nx_path)) {
    tryCatch(
      source(nx_path, local = FALSE),
      error = function(e) cat(paste0("[NevenX] ERROR al cargar dispatcher: ", conditionMessage(e), "\n"),
                              file = "C:/NEVEN/nevenx_startup.log", append = TRUE)
    )
  } else {
    cat("[NevenX] R4XCL-0-NevenX.R no encontrado\n",
        file = "C:/NEVEN/nevenx_startup.log", append = TRUE)
  }
})
