#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# VISOR: unico punto de salida grafica de las funciones R  +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Toda funcion que produce un grafico lo publica con .neven_visor(). El helper escribe una
# envoltura JSON en <NEVEN_HOME>\bridge\visor\<clave>.json y la pestana Visor del TaskPane
# la muestra (esquema v:1, docs/CONTRATO_FUNCIONES.md, apartado de graficos).
# Es el unico lugar donde se permite abrir un dispositivo grafico (regla CF-14 del lint).
# Los nombres con prefijo "." no se registran como funciones de Excel.

.neven_visor_limite_bytes <- 5 * 1024 * 1024
.neven_visor_max_claves   <- 12L
.neven_visor_max_dias     <- 7

.neven_visor_dir <- function() {
  home <- Sys.getenv("NEVEN_HOME", "C:/NEVEN")
  file.path(home, "bridge", "visor")
}

# Normaliza a [A-Za-z0-9_.-], sin ".." y como maximo 60 caracteres.
.neven_visor_nombre <- function(x) {
  x <- gsub("[^A-Za-z0-9_.-]", "_", as.character(x)[1])
  x <- gsub("\\.{2,}", "_", x)
  substr(x, 1L, 60L)
}

.neven_visor_md5 <- function(txt) {
  tf <- tempfile(fileext = ".txt")
  on.exit(unlink(tf), add = TRUE)
  writeBin(charToRaw(enc2utf8(txt)), tf)
  unname(as.character(tools::md5sum(tf)))
}

# Escapa los caracteres no ASCII como \uXXXX: el navegador decodifica el base64 con atob()
# (bytes Latin-1) y un JSON con UTF-8 crudo se veria con caracteres rotos.
.neven_visor_ascii_json <- function(json) {
  json <- enc2utf8(as.character(json))
  m <- gregexpr("[^\\x01-\\x7f]", json, perl = TRUE)
  if (m[[1]][1] == -1L) return(json)
  ch <- regmatches(json, m)[[1]]
  esc <- vapply(ch, function(z) {
    cp <- utf8ToInt(z)
    if (cp > 65535L) {
      cp <- cp - 65536L
      sprintf("\\u%04x\\u%04x", 55296L + (cp %/% 1024L), 56320L + (cp %% 1024L))
    } else {
      sprintf("\\u%04x", cp)
    }
  }, character(1), USE.NAMES = FALSE)
  regmatches(json, m) <- list(esc)
  json
}

.neven_visor_plotly <- function(fig) {
  json <- jsonlite::toJSON(fig, auto_unbox = TRUE, null = "null", na = "null",
                           digits = 6, force = TRUE)
  json <- .neven_visor_ascii_json(json)
  b64  <- gsub("[\r\n]", "", jsonlite::base64_enc(charToRaw(json)))
  paste0("<neven-plotly>", b64, "</neven-plotly>")
}

.neven_visor_data_uri <- function(bytes, mime) {
  paste0("data:", mime, ";base64,", gsub("[\r\n]", "", jsonlite::base64_enc(bytes)))
}

# Dibuja con graficos base en un PNG temporal que solo este helper abre.
.neven_visor_capturar <- function(fn, ancho = 800, alto = 600) {
  tf <- tempfile(fileext = ".png")
  on.exit(unlink(tf), add = TRUE)
  png(filename = tf, width = ancho, height = alto, res = 96)
  abierto <- TRUE
  on.exit(if (abierto) try(dev.off(), silent = TRUE), add = TRUE)
  fn()
  dev.off()
  abierto <- FALSE
  if (!file.exists(tf) || file.info(tf)$size <= 0) stop("el dibujo no produjo ninguna imagen")
  bytes <- readBin(tf, "raw", n = file.info(tf)$size)
  .neven_visor_data_uri(bytes, "image/png")
}

# Devuelve list(tipo, valor) segun la clase de `grafico`.
.neven_visor_clasificar <- function(grafico) {
  if (is.function(grafico)) {
    return(list(tipo = "image", valor = .neven_visor_capturar(grafico)))
  }
  if (is.character(grafico) && length(grafico) == 1L && !is.na(grafico)) {
    txt <- grafico
    if (grepl("^\\s*<", txt)) return(list(tipo = "html", valor = enc2utf8(txt)))
    if (nchar(txt) < 1000 && !grepl("[\r\n]", txt) && file.exists(txt)) {
      ext <- tolower(tools::file_ext(txt))
      mimes <- c(png = "image/png", jpg = "image/jpeg", jpeg = "image/jpeg",
                 gif = "image/gif", svg = "image/svg+xml")
      if (ext %in% names(mimes)) {
        bytes <- readBin(txt, "raw", n = file.info(txt)$size)
        return(list(tipo = "image", valor = .neven_visor_data_uri(bytes, mimes[[ext]])))
      }
      if (ext %in% c("html", "htm")) {
        bytes <- readBin(txt, "raw", n = file.info(txt)$size)
        return(list(tipo = "html", valor = rawToChar(bytes)))
      }
    }
    stop("tipo de grafico no soportado: texto que no es HTML ni ruta .png/.jpg/.svg/.html")
  }
  if (inherits(grafico, "plotly")) {
    if (!requireNamespace("plotly", quietly = TRUE)) {
      stop("falta el paquete plotly: =R.instalar(\"plotly\")")
    }
    b <- plotly::plotly_build(grafico)
    return(list(tipo = "plotly",
                valor = .neven_visor_plotly(list(data = b$x$data, layout = b$x$layout))))
  }
  if (inherits(grafico, "ggplot")) {
    if (requireNamespace("plotly", quietly = TRUE)) {
      r <- tryCatch(.neven_visor_clasificar(plotly::ggplotly(grafico)), error = function(e) NULL)
      if (!is.null(r)) return(r)
    }
    return(list(tipo = "image", valor = .neven_visor_capturar(function() print(grafico))))
  }
  if (is.list(grafico) && !is.null(grafico$data)) {
    return(list(tipo = "plotly", valor = .neven_visor_plotly(grafico)))
  }
  stop(paste0("tipo de grafico no soportado: ", paste(class(grafico), collapse = "/")))
}

.neven_visor_hash_publicado <- function(ruta) {
  if (!file.exists(ruta)) return(NA_character_)
  cab <- tryCatch(readChar(ruta, 800L, useBytes = TRUE), error = function(e) "")
  m <- regmatches(cab, regexpr("\"hash\":\"[0-9a-f]{32}\"", cab))
  if (length(m) == 0L) return(NA_character_)
  substr(m, 9L, 40L)
}

# Borra las claves de mas de 7 dias y, si hay mas de 12, las mas antiguas (nunca la propia).
.neven_visor_limpiar <- function(dir, propia) {
  fs <- list.files(dir, pattern = "\\.json$", full.names = TRUE)
  fs <- fs[basename(fs) != propia]
  if (length(fs) == 0L) return(invisible(0L))
  mt <- file.info(fs)$mtime
  viejos <- fs[as.numeric(difftime(Sys.time(), mt, units = "days")) > .neven_visor_max_dias]
  fs <- setdiff(fs, viejos)
  exceso <- length(fs) + 1L - .neven_visor_max_claves
  if (exceso > 0L) {
    mt <- file.info(fs)$mtime
    viejos <- c(viejos, fs[order(mt)][seq_len(exceso)])
  }
  if (length(viejos) > 0L) unlink(viejos)
  invisible(length(viejos))
}

.neven_visor <- function(grafico, nombre, titulo = nombre, huella = NULL, celda = NULL) {
  if (missing(nombre) || is.null(nombre) || !is.character(nombre) || length(nombre) != 1L ||
      is.na(nombre) || !nzchar(trimws(nombre))) {
    stop("nombre de grafico vacio")
  }
  nom <- .neven_visor_nombre(nombre)
  if (!nzchar(gsub("[_.-]", "", nom))) stop("nombre de grafico vacio")
  if (!requireNamespace("jsonlite", quietly = TRUE)) {
    stop("falta el paquete jsonlite: =R.instalar(\"jsonlite\")")
  }
  titulo <- if (is.null(titulo) || length(titulo) == 0L || is.na(titulo[1])) nombre else as.character(titulo[1])
  titulo <- substr(trimws(titulo), 1L, 120L)
  if (!nzchar(titulo)) titulo <- nom
  clave <- paste0("R.", nom)
  if (!is.null(huella) && length(huella) > 0L) {
    h8 <- substr(.neven_visor_md5(paste(as.character(huella), collapse = "\001")), 1L, 8L)
    clave <- paste0(clave, ".", h8)
  }
  clave <- substr(clave, 1L, 120L)
  cl <- .neven_visor_clasificar(grafico)
  if (nchar(cl$valor, type = "bytes") > .neven_visor_limite_bytes) {
    stop(sprintf("grafico de %.1f MB supera el limite de 5 MB",
                 nchar(cl$valor, type = "bytes") / 1024 / 1024))
  }
  texto <- paste0("Grafico en el visor: ", titulo)
  hash  <- .neven_visor_md5(paste(cl$tipo, titulo, cl$valor, sep = "\001"))
  dir   <- .neven_visor_dir()
  ruta  <- file.path(dir, paste0(clave, ".json"))
  if (identical(.neven_visor_hash_publicado(ruta), hash)) return(texto)
  ok <- dir.exists(dir) || dir.create(dir, recursive = TRUE, showWarnings = FALSE)
  if (!ok) stop(paste0("no se pudo escribir ", ruta, ": no se pudo crear el directorio"))
  env <- list(v = 1L, clave = clave, titulo = titulo, motor = "R",
              proc = strsplit(nom, ".", fixed = TRUE)[[1]][1],
              tipo = cl$tipo, hash = hash,
              actualizado = format(Sys.time(), "%Y-%m-%dT%H:%M:%SZ", tz = "UTC"),
              valor = cl$valor)
  json <- as.character(jsonlite::toJSON(env, auto_unbox = TRUE, null = "null"))
  tmp  <- paste0(ruta, ".tmp")
  res  <- tryCatch({
    writeBin(charToRaw(enc2utf8(json)), tmp)
    if (!file.rename(tmp, ruta)) {
      if (!file.copy(tmp, ruta, overwrite = TRUE)) stop("no se pudo sustituir el archivo existente")
      unlink(tmp)
    }
    NULL
  }, error = function(e) conditionMessage(e))
  if (!is.null(res)) {
    unlink(tmp)
    message("NEVEN visor: no se pudo escribir ", ruta, ": ", res)
    stop(paste0("no se pudo escribir ", ruta, ": ", res))
  }
  try(.neven_visor_limpiar(dir, basename(ruta)), silent = TRUE)
  texto
}

# Declaracion del tipo de color para la paleta de NEVEN Studio (la aplica el visor, plotly-palette.js):
#   trace$meta = .neven_visor_color("categorical", 0L)   # color de la paleta (indice base 0)
#   trace$meta = .neven_visor_color("sequential")        # escala continua de la paleta
#   "fixed" (o sin meta) = el visor no toca los colores de la traza.
# Para las anotaciones: layout$meta = .neven_visor_color("categorical", 1L, "annotations").
.neven_visor_color <- function(tipo = c("categorical", "sequential", "fixed"), indice = NULL, destino = NULL) {
  tipo <- match.arg(tipo)
  d <- list(color = tipo)
  if (!is.null(indice)) d$index <- as.integer(indice)
  if (!is.null(destino)) d <- setNames(list(d), destino)
  list(neven = d)
}
# Biplot de ACP: puntuaciones (puntos, color 0 de la paleta) y cargas (flechas, color 1).
# Sin paleta aplicada los colores de respaldo son azul y rojo.
# Es el mismo grafico que el biplot ggplot2 de TipoOutput 99, construido como Plotly directo.
.neven_visor_biplot <- function(scores, loadings, var_exp, titulo = "Biplot ACP") {
  sc <- as.matrix(unclass(scores))
  ld <- as.matrix(unclass(loadings))
  if (ncol(sc) < 2L || ncol(ld) < 2L) stop("el biplot necesita al menos 2 componentes")
  sc <- sc[, 1:2, drop = FALSE]
  ld <- ld[, 1:2, drop = FALSE]
  nombres <- rownames(ld)
  if (is.null(nombres)) nombres <- paste0("V", seq_len(nrow(ld)))
  den <- max(abs(ld))
  factor <- if (is.finite(den) && den > 0) max(abs(sc)) / den * 0.8 else 1
  ld <- ld * factor
  n  <- nrow(sc)
  grande <- n > 2000L
  pts <- list(type = if (grande) "scattergl" else "scatter",
              mode = if (grande) "markers" else "markers+text",
              x = I(round(unname(sc[, 1]), 4)), y = I(round(unname(sc[, 2]), 4)),
              name = "Individuos", marker = list(color = "#3498db", size = 7, opacity = 0.7),
              meta = .neven_visor_color("categorical", 0L))
  if (!grande) {
    pts$text <- I(as.character(seq_len(n)))
    pts$textposition <- "top center"
    pts$textfont <- list(size = 9, color = "#7f8c8d")
  }
  flechas <- lapply(seq_len(nrow(ld)), function(i) {
    list(x = round(ld[i, 1], 4), y = round(ld[i, 2], 4), ax = 0, ay = 0,
         xref = "x", yref = "y", axref = "x", ayref = "y",
         showarrow = TRUE, arrowhead = 2, arrowsize = 1, arrowwidth = 1.6,
         arrowcolor = "#e74c3c", text = paste0("<b>", nombres[i], "</b>"),
         font = list(color = "#e74c3c", size = 12), yshift = 6)
  })
  var_exp <- as.numeric(var_exp)
  eje <- function(k) paste0("PC", k, " (", var_exp[k], "%)")
  linea <- list(dash = "dash", color = "#95a5a6", width = 1)
  layout <- list(title = list(text = titulo), showlegend = FALSE,
                 meta = .neven_visor_color("categorical", 1L, "annotations"),
                 xaxis = list(title = list(text = eje(1)), zeroline = FALSE),
                 yaxis = list(title = list(text = eje(2)), zeroline = FALSE),
                 annotations = flechas,
                 shapes = list(
                   list(type = "line", xref = "paper", yref = "y", x0 = 0, x1 = 1, y0 = 0, y1 = 0, line = linea),
                   list(type = "line", xref = "x", yref = "paper", x0 = 0, x1 = 0, y0 = 0, y1 = 1, line = linea)))
  list(data = list(pts), layout = layout)
}

# Mapa de calor con los valores en las celdas (matriz de correlaciones, ventanas de NonParRolCor).
.neven_visor_heatmap <- function(z, x = NULL, y = NULL, titulo = "", zmin = NULL, zmax = NULL,
                                 colorscale = "RdBu", tipo_color = "sequential") {
  z <- as.matrix(z)
  if (is.null(x)) x <- if (is.null(colnames(z))) seq_len(ncol(z)) else colnames(z)
  if (is.null(y)) y <- if (is.null(rownames(z))) seq_len(nrow(z)) else rownames(z)
  tr <- list(type = "heatmap", z = unname(round(z, 4)), x = I(as.character(x)), y = I(as.character(y)),
             colorscale = colorscale, hoverongaps = FALSE,
             meta = .neven_visor_color(tipo_color))
  if (!is.null(zmin)) tr$zmin <- zmin
  if (!is.null(zmax)) tr$zmax <- zmax
  if (length(z) <= 400L) {
    tr$texttemplate <- "%{z:.2f}"
  }
  list(data = list(tr),
       layout = list(title = list(text = titulo),
                     xaxis = list(type = "category"),
                     yaxis = list(type = "category", autorange = "reversed")))
}

# Huella de un rango de Excel: los nombres de columna (primera fila).
.neven_visor_huella_x <- function(X) {
  tryCatch(as.character(unlist(X[1, ])), error = function(e) NULL)
}
