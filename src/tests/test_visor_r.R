# Visor de graficos (D11): .neven_visor y las funciones R migradas publican en bridge/visor.
# Ejecutar desde src: Rscript -e "testthat::test_file('tests/test_visor_r.R')"
library(testthat)
.src_root <- Filter(function(d) dir.exists(file.path(d, "libreria/R")), c(getwd(), file.path(getwd(), "..")))[1]
.src_all <- function(files) for (f in files) suppressWarnings(source(file.path(.src_root, "libreria/R", f), encoding = "UTF-8", local = FALSE))
.src_all(c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-0-Visor.R",
           "R4XCL-AD-ACP.R", "R4XCL-GR-Mapa.R", "R4XCL-GR-QuickPlot.R", "R4XCL-AD-D3.R", "R4XCL-AD-Map.R",
           "R4XCL-AD-Esquisse.R", "R4XCL-AD-TextMining.R", "R4XCL-AD-NonParRolCor.R", "R4XCL-GR-Graficacion.R"))
skip_if_not_installed("jsonlite")

.home <- tempfile("neven_home_")
dir.create(.home)
Sys.setenv(NEVEN_HOME = .home)
.vdir <- file.path(.home, "bridge", "visor")
.leer <- function(clave) jsonlite::fromJSON(file.path(.vdir, paste0(clave, ".json")), simplifyVector = FALSE)
.fig <- function(valor = 1:3) list(data = list(list(type = "scatter", x = I(1:3), y = I(valor))), layout = list(title = list(text = "t")))
.decodificar <- function(valor) {
  b64 <- sub("</neven-plotly>$", "", sub("^<neven-plotly>", "", valor))
  jsonlite::fromJSON(rawToChar(jsonlite::base64_dec(b64)), simplifyVector = FALSE)
}
.lm2 <- function(hdr, vals) {
  nc <- ncol(vals)
  m <- matrix(list(), nrow = nrow(vals) + 1, ncol = nc)
  for (j in 1:nc) { m[1, j] <- list(hdr[j]); m[-1, j] <- as.list(vals[, j]) }
  m
}
.datos <- function(escala = 1) {
  set.seed(7)
  n <- 30
  a <- rnorm(n); b <- a * escala + rnorm(n, sd = 0.5); c <- rnorm(n); d <- b - c + rnorm(n, sd = 0.3)
  .lm2(c("A", "B", "C", "D"), cbind(a, b, c, d))
}

test_that("publica un grafico Plotly con el esquema v1", {
  txt <- .neven_visor(.fig(), nombre = "Prueba.1", titulo = "Mi grafico", huella = c("a", "b"))
  expect_equal(txt, "Grafico en el visor: Mi grafico")
  fs <- list.files(.vdir, pattern = "\\.json$")
  expect_length(fs, 1)
  env <- .leer(sub("\\.json$", "", fs))
  expect_equal(env$v, 1)
  expect_equal(env$tipo, "plotly")
  expect_equal(env$motor, "R")
  expect_equal(env$proc, "Prueba")
  expect_match(env$clave, "^R\\.Prueba\\.1\\.[0-9a-f]{8}$")
  expect_match(env$hash, "^[0-9a-f]{32}$")
  expect_match(env$actualizado, "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}Z$")
  fig <- .decodificar(env$valor)
  expect_equal(fig$data[[1]]$type, "scatter")
  # sin BOM
  b <- readBin(file.path(.vdir, fs), "raw", 3)
  expect_false(identical(b, as.raw(c(0xEF, 0xBB, 0xBF))))
  expect_length(list.files(.vdir, pattern = "\\.tmp$"), 0)
})

test_that("mismo contenido no reescribe; contenido distinto actualiza el mismo archivo", {
  .neven_visor(.fig(), nombre = "Estable", titulo = "T")
  ruta <- file.path(.vdir, list.files(.vdir, pattern = "^R\\.Estable"))
  Sys.setFileTime(ruta, as.POSIXct("2020-01-01 00:00:00", tz = "UTC"))
  antes <- file.info(ruta)$mtime
  .neven_visor(.fig(), nombre = "Estable", titulo = "T")
  expect_equal(file.info(ruta)$mtime, antes)
  h1 <- .leer("R.Estable")$hash
  .neven_visor(.fig(c(3, 2, 1)), nombre = "Estable", titulo = "T")
  expect_true(file.info(ruta)$mtime > antes)
  expect_false(identical(.leer("R.Estable")$hash, h1))
  expect_length(list.files(.vdir, pattern = "^R\\.Estable"), 1)
})

test_that("el nombre se normaliza y no se sale del directorio", {
  .neven_visor(.fig(), nombre = "..\\..\\evil name", titulo = "x")
  fs <- list.files(.vdir, pattern = "evil")
  expect_length(fs, 1)
  expect_false(grepl("\\.\\.", fs))
  expect_false(grepl("[\\\\/ ]", fs))
  expect_false(file.exists(file.path(.home, "evil name.json")))
  expect_error(.neven_visor(.fig(), nombre = ""), "nombre de grafico vacio")
  expect_error(.neven_visor(.fig(), nombre = "   "), "nombre de grafico vacio")
  expect_error(.neven_visor(.fig(), nombre = "..."), "nombre de grafico vacio")
})

test_that("un valor de mas de 5 MB da error y no escribe", {
  grande <- paste0("<html>", strrep("x", 5 * 1024 * 1024 + 10), "</html>")
  expect_error(.neven_visor(grande, nombre = "Enorme"), "supera el limite de 5 MB")
  expect_length(list.files(.vdir, pattern = "Enorme"), 0)
})

test_that("directorio no escribible da error claro", {
  malo <- tempfile("neven_malo_"); dir.create(malo)
  writeLines("no soy un directorio", file.path(malo, "bridge"))
  old <- Sys.getenv("NEVEN_HOME"); Sys.setenv(NEVEN_HOME = malo)
  on.exit(Sys.setenv(NEVEN_HOME = old))
  expect_error(suppressMessages(.neven_visor(.fig(), nombre = "NoEscribe")), "no se pudo escribir")
})

test_that("file.rename sustituye un destino existente (Windows)", {
  a <- tempfile(); b <- tempfile()
  writeLines("a", a); writeLines("b", b)
  expect_true(file.rename(a, b))
  expect_equal(readLines(b), "a")
})

test_that("acepta rutas png/svg/html, texto HTML y funciones de dibujo", {
  png_f <- tempfile(fileext = ".png"); grDevices::png(png_f, 400, 400); plot(1:3); grDevices::dev.off()
  svg_f <- tempfile(fileext = ".svg"); writeLines('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>', svg_f)
  htm_f <- tempfile(fileext = ".html"); writeLines("<html><body>hola</body></html>", htm_f)
  .neven_visor(png_f, nombre = "Img.png")
  .neven_visor(svg_f, nombre = "Img.svg")
  .neven_visor(htm_f, nombre = "Doc.html")
  .neven_visor("<h1>texto</h1>", nombre = "Doc.texto")
  .neven_visor(function() plot(1:5), nombre = "Dibujo")
  expect_equal(.leer("R.Img.png")$tipo, "image")
  expect_match(.leer("R.Img.png")$valor, "^data:image/png;base64,")
  expect_match(.leer("R.Img.svg")$valor, "^data:image/svg\\+xml;base64,")
  expect_equal(.leer("R.Doc.html")$tipo, "html")
  expect_match(.leer("R.Doc.html")$valor, "hola")
  expect_equal(.leer("R.Doc.texto")$tipo, "html")
  expect_equal(.leer("R.Dibujo")$tipo, "image")
  expect_error(.neven_visor(42, nombre = "Malo"), "tipo de grafico no soportado")
  expect_error(.neven_visor("no es ruta ni html", nombre = "Malo"), "tipo de grafico no soportado")
})

test_that("los caracteres no ASCII viajan escapados y se decodifican igual", {
  .neven_visor(list(data = list(list(type = "bar", x = I(c("a\u00f1o", "caf\u00e9")), y = I(c(1, 2)))), layout = list()),
               nombre = "Acentos")
  b64 <- sub("</neven-plotly>$", "", sub("^<neven-plotly>", "", .leer("R.Acentos")$valor))
  crudo <- rawToChar(jsonlite::base64_dec(b64))
  expect_false(grepl("[^\\x01-\\x7f]", crudo, perl = TRUE))
  expect_equal(jsonlite::fromJSON(crudo)$data$x[[1]], c("a\u00f1o", "caf\u00e9"))
})

test_that("se conservan como maximo 12 claves", {
  for (i in 1:15) .neven_visor(.fig(), nombre = paste0("Lote", i))
  expect_lte(length(list.files(.vdir, pattern = "\\.json$")), 12)
  expect_true(file.exists(file.path(.vdir, "R.Lote15.json")))
})

test_that("R.ACP 12 y 99 publican el biplot (puntos y flechas) y 3 el mapa de correlaciones", {
  X <- .datos()
  expect_equal(ACP(X, TipoOutput = 12), "Grafico en el visor: Biplot ACP")
  expect_equal(ACP(X, TipoOutput = 99), "Grafico en el visor: Biplot ACP")
  expect_equal(ACP(X, TipoOutput = 3), "Grafico en el visor: Grafico de correlaciones")
  fs <- sub("\\.json$", "", list.files(.vdir, pattern = "^R\\.ACP"))
  expect_setequal(sub("\\.[0-9a-f]{8}$", "", fs), c("R.ACP.12", "R.ACP.3", "R.ACP.99"))
  e12 <- .leer(fs[grepl("^R\\.ACP\\.12\\.", fs)])
  expect_equal(e12$tipo, "plotly")
  f12 <- .decodificar(e12$valor)
  expect_length(f12$data[[1]]$x, 30)
  expect_length(f12$layout$annotations, 4)
  expect_match(f12$layout$xaxis$title$text, "^PC1 \\(")
  e3 <- .leer(fs[grepl("^R\\.ACP\\.3\\.", fs)])
  f3 <- .decodificar(e3$valor)
  expect_equal(f3$data[[1]]$type, "heatmap")
  expect_length(f3$data[[1]]$z, 4)
  expect_length(f3$data[[1]]$z[[1]], 4)
  # la diagonal de una matriz de correlaciones vale 1
  expect_equal(f3$data[[1]]$z[[2]][[2]], 1)
})
test_that("el biplot y el mapa de calor declaran su tipo de color para la paleta", {
  X <- .datos()
  ACP(X, TipoOutput = 12)
  ACP(X, TipoOutput = 3)
  fs <- sub("\\.json$", "", list.files(.vdir, pattern = "^R\\.ACP"))
  f12 <- .decodificar(.leer(fs[grepl("^R\\.ACP\\.12\\.", fs)])$valor)
  expect_equal(f12$data[[1]]$meta$neven$color, "categorical")
  expect_equal(f12$data[[1]]$meta$neven$index, 0)
  expect_equal(f12$layout$meta$neven$annotations$color, "categorical")
  expect_equal(f12$layout$meta$neven$annotations$index, 1)
  f3 <- .decodificar(.leer(fs[grepl("^R\\.ACP\\.3\\.", fs)])$valor)
  expect_equal(f3$data[[1]]$meta$neven$color, "sequential")
})

test_that("al cambiar los datos de la hoja el grafico se regenera en la misma clave", {
  X1 <- .datos(1); X2 <- .datos(-3)
  ACP(X1, TipoOutput = 12)
  clave <- sub("\\.json$", "", list.files(.vdir, pattern = "^R\\.ACP\\.12\\."))
  h1 <- .leer(clave)$hash
  ACP(X1, TipoOutput = 12)
  expect_equal(.leer(clave)$hash, h1)
  ACP(X2, TipoOutput = 12)
  expect_equal(sub("\\.json$", "", list.files(.vdir, pattern = "^R\\.ACP\\.12\\.")), clave)
  expect_false(identical(.leer(clave)$hash, h1))
})

test_that("ACP con una sola variable da un error claro", {
  X <- .lm2(c("A", "B"), cbind(rnorm(10), rnorm(10)))[, 1, drop = FALSE]
  expect_error(ACP(X, TipoOutput = 12))
})

test_that("MP_MapaISO03 publica un choropleth y devuelve texto (clave por huella)", {
  txt <- MP_MapaISO03(c("CRI", "USA", "BRA"), c(1, 2, 3), "Mi mapa")
  expect_equal(txt, "Grafico en el visor: Mi mapa")
  fs <- list.files(.vdir, pattern = "^R\\.MP_MapaISO03")
  expect_length(fs, 1)
  f <- .decodificar(.leer(sub("\\.json$", "", fs))$valor)
  expect_equal(f$data[[1]]$type, "choropleth")
  expect_equal(unlist(f$data[[1]]$locations), c("CRI", "USA", "BRA"))
  expect_error(MP_MapaISO03(c("CRI", "USA"), c(1, 2, 3), "x"), "misma longitud")
})

test_that("GR_QuickPlot (base R) captura el dibujo; D3, Map y Esquisse publican HTML", {
  X <- .lm2(c("Mes", "Ventas", "Costos"), cbind(1:5, c(3, 5, 2, 8, 6), c(1, 2, 2, 3, 4)))
  X[-1, 1] <- as.list(c("e", "f", "m", "a", "y"))
  expect_equal(GR_QuickPlot(X, NULL, 0, "Titulo QP", 2), "Grafico en el visor: Titulo QP")
  expect_equal(GR_QuickPlot(X, NULL, 0, "Titulo QP", 1), "Grafico en el visor: Titulo QP")
  expect_equal(.leer(sub("\\.json$", "", list.files(.vdir, pattern = "^R\\.GR_QuickPlot\\.2")))$tipo, "image")
  Y <- .lm2(c("origen", "destino", "valor"), cbind(1:4, 2:5, c(3, 4, 5, 6)))
  Y[-1, 1] <- as.list(c("a", "b", "c", "d")); Y[-1, 2] <- as.list(c("x", "y", "x", "z"))
  expect_match(D3(Y, 2), "^Grafico en el visor: ")
  expect_equal(.leer(sub("\\.json$", "", list.files(.vdir, pattern = "^R\\.D3\\.2")))$tipo, "html")
  G <- .lm2(c("lat", "lon", "valor"), cbind(c(9.9, 10.1, 9.7), c(-84, -83.9, -84.2), c(3, 4, 5)))
  expect_match(Map(G, 1), "^Grafico en el visor: ")
  if (requireNamespace("plotly", quietly = TRUE)) expect_match(Esquisse(Y, 1), "^Grafico en el visor: ")
  # ya no se crean archivos en webview2-data
  expect_false(dir.exists(file.path(.home, "webview2-data")))
})

test_that("los constructores de NonParRolCor y del boxplot producen Plotly valido", {
  f <- .neven_rolcor_linea(c(0.1, 0.5, -0.2, 0.3), c(0.4, 0.4), 1:4, 11:14, "Rolcor")
  expect_length(f$data[[1]]$x, 4)
  expect_length(f$layout$shapes, 1)
  expect_error(.neven_rolcor_linea(numeric(0), 0.4, NULL, NULL, "x"), "sin coeficientes")
  DT <- data.frame(Y = c(1, 2, 3, 4, 5, 6), G = c("a", "a", "b", "b", "c", "c"))
  b <- .neven_boxplot_plotly(DT, as.formula("Y ~ G"), "Caja")
  expect_length(b$data, 3)
  expect_equal(b$data[[1]]$type, "box")
  txt <- .neven_visor(b, nombre = "Caja")
  expect_match(txt, "^Grafico en el visor")
})

test_that("ninguna funcion de la libreria abre dispositivos fuera del helper", {
  fs <- list.files(file.path(.src_root, "libreria/R"), pattern = "\\.[Rr]$", full.names = TRUE)
  fs <- fs[!grepl("\\.Studio\\.R$|R4XCL-0-Visor\\.R$", fs)]
  for (f in fs) {
    txt <- readLines(f, warn = FALSE, encoding = "UTF-8")
    txt <- txt[!grepl("^\\s*#", txt)]
    bad <- grep("(^|[^A-Za-z0-9_.$])(png|jpeg|svg|bmp|tiff|pdf|dev\\.new|ggsave)\\(|BERT\\.graphics\\.device", txt, value = TRUE)
    expect_length(bad, 0)
  }
})
