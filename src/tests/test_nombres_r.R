# Depuracion de nombres R (D6): el nombre nuevo es la funcion y el viejo es un alias del mismo objeto.
# Ejecutar desde src: Rscript -e "testthat::test_file('tests/test_nombres_r.R')"
library(testthat)
.src_root <- Filter(function(d) dir.exists(file.path(d, "libreria/R")), c(getwd(), file.path(getwd(), "..")))[1]
.cargados <- character(0)
.src_try <- function(f) {
  ok <- tryCatch({
    suppressWarnings(suppressMessages(source(file.path(.src_root, "libreria/R", f), encoding = "UTF-8", local = FALSE)))
    TRUE
  }, error = function(e) FALSE)
  if (ok) .cargados <<- c(.cargados, f)
  invisible(ok)
}
suppressWarnings(source(file.path(.src_root, "startup", "r_object_to_slots.R"), encoding = "UTF-8", local = FALSE))
for (f in c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R",
            "R4XCL-AD-ACP.R", "R4XCL-AD-ClusteringJerarquico.R", "R4XCL-AD-KMediass.R", "R4XCL-AD-Map.R",
            "R4XCL-AD-NonParRolCor.R", "R4XCL-AD-Pivot.R", "R4XCL-AD-TextMining.R", "R4XCL-BD-ObtieneDatos.R",
            "R4XCL-DS-Wooldridge.R", "R4XCL-FX-Aleatorios.R", "R4XCL-GR-Graficacion.R", "R4XCL-GR-Interactivos.R",
            "R4XCL-GR-PlotlyView.R", "R4XCL-GR-QuickPlot.R", "R4XCL-MT-Cholesky.R", "R4XCL-RG-2SLS.R",
            "R4XCL-RG-ArbolDecision.R", "R4XCL-RG-Binaria.R", "R4XCL-RG-DatosPanel.R", "R4XCL-RG-Econometria.R",
            "R4XCL-RG-Lineal.R", "R4XCL-RG-Poisson.R", "R4XCL-RG-SeriesTiempo.R",
            "R4XCL-RG-SVM.R", "R4XCL-RG-Tobit.R", "R4XCL-ST-Multivariadas.R", "R4XCL-UT-Paquetes.R",
            "R4XCL-UT-Pivote.R", "R4XCL-MT-AlgebraLineal.R", "R4XCL-RG-ML-Avanzado.R")) .src_try(f)
CATEGORIAS <- c("An\u00e1lisis de datos", "Regresi\u00f3n", "Series de tiempo", "\u00c1lgebra lineal", "C\u00e1lculo num\u00e9rico",
                "Ecuaciones diferenciales", "Optimizaci\u00f3n", "Aprendizaje autom\u00e1tico", "Manejo de datos",
                "Gr\u00e1ficos y mapas", "Probabilidad y simulaci\u00f3n", "Miner\u00eda de texto", "Sistema y utilidades", "Ejemplos")
# (nuevo, viejo, categoria)
PARES <- list(
  c("KMedias", "AD_KMedias.C", "An\u00e1lisis de datos"),
  c("CorrelacionMovil", "AD_NonParRolCor", "An\u00e1lisis de datos"),
  c("Distancias", "FX_Distancias", "An\u00e1lisis de datos"),
  c("RegresionLineal", "MR_Lineal", "Regresi\u00f3n"),
  c("RegresionBinaria", "MR_Binario.C", "Regresi\u00f3n"),
  c("Regresion2SLS", "MR_2SLS", "Regresi\u00f3n"),
  c("RegresionPanel", "MR_PanelData.C", "Regresi\u00f3n"),
  c("RegresionPoisson", "MR_Poisson.C", "Regresi\u00f3n"),
  c("RegresionTobit", "MR_Tobit.C", "Regresi\u00f3n"),
  c("RegresionHeckit", "Heckit", "Regresi\u00f3n"),
  c("RegresionFGLS", "FGLS", "Regresi\u00f3n"),
  c("RegresionNeweyWest", "NeweyWest", "Regresi\u00f3n"),
  c("PruebaRESET", "RESET", "Regresi\u00f3n"),
  c("PruebaDavidsonMacKinnon", "DavidsonMacKinnon", "Regresi\u00f3n"),
  c("SeriesTemporales", "ST_SeriesTemporales", "Series de tiempo"),
  c("ARIMA", "ST_Autoregresivos", "Series de tiempo"),
  c("Suavizado", "ST_Filtro", "Series de tiempo"),
  c("Cholesky", "MM_Cholesky", "\u00c1lgebra lineal"),
  c("ArbolDecision", "AD_ArbolDeDecision.C", "Aprendizaje autom\u00e1tico"),
  c("SVM", "MR_SVM", "Aprendizaje autom\u00e1tico"),
  c("Pivote", "DB_Pivote", "Manejo de datos"),
  c("Recodificar", "DB_Recodificar", "Manejo de datos"),
  c("Unicos", "DB_Unicos", "Manejo de datos"),
  c("Combinar", "DB_Union", "Manejo de datos"),
  c("ObtenerDatos", "DS_ObtenerDatos", "Manejo de datos"),
  c("Wooldridge", "DS_Wooldridge", "Manejo de datos"),
  c("TablaDinamica", "Pivot", "Manejo de datos"),
  c("Grafico", "GR_Graficos.D", "Gr\u00e1ficos y mapas"),
  c("GraficoInteractivo", "GR_GraficoInteractivo", "Gr\u00e1ficos y mapas"),
  c("Plotly", "GR_PlotlyView", "Gr\u00e1ficos y mapas"),
  c("GraficoRapido", "GR_QuickPlot", "Gr\u00e1ficos y mapas"),
  c("Mapa", "Map", "Gr\u00e1ficos y mapas"),
  c("AleatorioNormal", "FX_AleatorioNormal", "Probabilidad y simulaci\u00f3n"),
  c("AleatorioUniforme", "FX_AleatorioUniforme", "Probabilidad y simulaci\u00f3n"),
  c("Muestreo", "FX_Muestreo", "Probabilidad y simulaci\u00f3n"),
  c("AnalizarTexto", "TM_TextMining", "Miner\u00eda de texto"),
  c("Instalar", "instalar", "Sistema y utilidades"),
  c("Paquetes", "paquetes", "Sistema y utilidades"),
  c("Verificar", "verificar", "Sistema y utilidades")
)
test_that("cada nombre viejo es el mismo objeto que el nuevo, con la misma descripcion y categoria", {
  vistos <- 0L
  for (p in PARES) {
    if (!exists(p[1], mode = "function") || !exists(p[2], mode = "function")) next
    vistos <- vistos + 1L
    nuevo <- get(p[1]); viejo <- get(p[2])
    expect_identical(nuevo, viejo, info = paste(p[1], "/", p[2]))
    expect_identical(attr(nuevo, "category"), p[3], info = p[1])
    expect_identical(attr(viejo, "category"), p[3], info = p[2])
    expect_true(p[3] %in% CATEGORIAS, info = p[3])
    expect_identical(attr(nuevo, "description"), attr(viejo, "description"), info = p[1])
  }
  expect_gte(vistos, 30L)
})
test_that("las funciones sin cambio de nombre llevan categoria de las 14", {
  for (f in c("ACP", "Jerarquico", "ECM", "VAR", "Descomposicion", "PropiedadesMatriz", "ResolverSistema",
              "KNN", "RandomForest", "GradientBoosting", "RedNeuronal", "D3", "Dashboard", "Esquisse")) {
    if (!exists(f, mode = "function")) next
    expect_true(attr(get(f), "category") %in% CATEGORIAS, info = f)
  }
})
# ---- Datos con la forma de Excel (matriz de listas, encabezado en la fila 1)
.lm2 <- function(hdr, vals, nc) {
  m <- matrix(list(), nrow = nrow(vals) + 1, ncol = nc)
  for (j in 1:nc) { m[1, j] <- list(hdr[j]); m[-1, j] <- as.list(vals[, j]) }
  m
}
Yv <- matrix(c(2.4,-0.8,4.7,0,7.6,5.9,5.3,14.1,7.6,16,14.3,11.7), ncol = 1)
Xv <- cbind(1:12, c(2,5,3,7,4,6,8,3,9,5,7,10))
Y <- .lm2("Y", Yv, 1); X <- .lm2(c("X1","X2"), Xv, 2)
test_that("RegresionLineal y MR_Lineal dan el mismo resultado", {
  skip_if(!exists("RegresionLineal"))
  for (to in c(2, 12)) expect_identical(RegresionLineal(Y, X, 0, 0, NULL, NULL, 1, to), MR_Lineal(Y, X, 0, 0, NULL, NULL, 1, to))
  expect_equal(unname(unlist(RegresionLineal(Y, X, 0, 0, NULL, NULL, 1, 12))),
               unname(residuals(lm(Yv[, 1] ~ Xv[, 1] + Xv[, 2]))), tolerance = 1e-8)
})
set.seed(11)
n <- 120
x1 <- rnorm(n); x2 <- rnorm(n)
yb <- as.numeric(runif(n) < plogis(0.4 + 1.1 * x1 - 0.7 * x2))
yc <- rpois(n, exp(0.3 + 0.4 * x1))
XB <- .lm2(c("x1", "x2"), cbind(x1, x2), 2)
YB <- .lm2("yb", matrix(yb, ncol = 1), 1)
YC <- .lm2("yc", matrix(yc, ncol = 1), 1)
test_that("RegresionBinaria y RegresionPoisson equivalen a sus nombres viejos", {
  skip_if(!exists("RegresionBinaria") || !exists("RegresionPoisson"))
  expect_identical(RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 2), MR_Binario.C(YB, XB, 0, 0, 0, NULL, 0, 2))
  expect_identical(RegresionPoisson(YC, XB, 0, 0, 2), MR_Poisson.C(YC, XB, 0, 0, 2))
})
test_that("RegresionBinaria TipoOutput 10, 11 y 12 usan el nucleo .neven_roc_core sobre las probabilidades del modelo y MR_ROC ya no existe", {
  skip_if(!exists("RegresionBinaria"))
  p  <- RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 2)[[1]]
  curva <- RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 10)
  expect_identical(curva, .neven_roc_core(yb, p, 1))
  expect_identical(RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 11), .neven_roc_core(yb, p, 3))
  expect_identical(RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 12), .neven_roc_core(yb, p, 4))
  expect_identical(MR_Binario.C(YB, XB, 0, 0, 0, NULL, 0, 11), RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 11))
  expect_equal(curva$R4XCL_TPR[nrow(curva)], 1)
  expect_false(exists("MR_ROC", mode = "function"))
})
test_that("TipoOutput de ayuda de RegresionBinaria lista las salidas 10, 11 y 12", {
  skip_if(!exists("RegresionBinaria"))
  h <- unlist(RegresionBinaria(YB, XB, 0, 0, 0, NULL, 0, 0))
  expect_true(any(grepl("ROC", h)))
  expect_true(any(grepl("Youden", h)))
})
Z <- cbind(c(rnorm(30), rnorm(30, 6)), c(rnorm(30), rnorm(30, 6)))
ZH <- .lm2(c("a", "b"), Z, 2)
test_that("KMedias equivale a AD_KMedias.C", {
  skip_if(!exists("KMedias"))
  for (to in c(1, 2, 3)) expect_identical(KMedias(ZH, 0, 0, 2, 5, 99, 1, to), AD_KMedias.C(ZH, 0, 0, 2, 5, 99, 1, to))
})
test_that("KMedias TipoOutput 11 clasifica datos nuevos con el nucleo interno y AD_KmediasClasificar ya no existe", {
  skip_if(!exists("KMedias"))
  nuevos <- .lm2(c("a", "b"), rbind(c(0, 0), c(6, 6), c(5.5, 6.5), c(-0.5, 0.3)), 2)
  cen <- as.matrix(KMedias(ZH, 0, 0, 2, 5, 99, 1, 2)[, 2:3])
  esperado <- apply(as.matrix(rbind(c(0, 0), c(6, 6), c(5.5, 6.5), c(-0.5, 0.3))), 1,
                    function(p) which.min(colSums((t(cen) - p)^2)))
  r <- KMedias(ZH, 0, 0, 2, 5, 99, 1, 11, nuevos)
  expect_equal(unname(r[[1]]), unname(esperado))
  # misma salida que llamar al nucleo viejo con los centros del modelo
  cent <- as.data.frame(rbind(rep(0, 2), unname(cen)))
  expect_identical(r, .neven_kmedias_clasificar(nuevos, Escala = 0, Centroides = cent, FactorMu = 0, FactorSigma = 1))
  # con Escala = 1 el modelo y los datos nuevos usan el mismo centro y escala
  r1 <- KMedias(ZH, 1, 0, 2, 5, 99, 1, 11, nuevos)
  expect_equal(sort(unique(r1[[1]])), c(1, 2))
  expect_identical(r1[[1]][2], r1[[1]][3])
  err <- KMedias(ZH, 0, 0, 2, 5, 99, 1, 11)
  expect_true("R4XCL_Error" %in% names(err))
  # la funcion AD_KmediasClasificar se elimino (misma funcion que KMedias con SetDatosPredecir)
  expect_false(exists("AD_KmediasClasificar", mode = "function"))
  # SetDatosPredecir sigue en la posicion 9
  expect_identical(names(formals(KMedias))[9], "SetDatosPredecir")
})
test_that("KMedias TipoOutput 5 devuelve mu y sigma reales con Escala=1 y 0/1 con Escala=0", {
  skip_if(!exists("KMedias"))
  r1 <- KMedias(ZH, 1, 0, 2, 5, 99, 1, 5)
  expect_false(is.null(r1))
  expect_equal(dim(unname(r1)), c(2, 2))
  expect_true(all(is.finite(unlist(r1))))
  expect_equal(unname(unlist(r1[1, ])), unname(colMeans(Z)), tolerance = 1e-8)
  expect_equal(unname(unlist(r1[2, ])), unname(apply(Z, 2, sd)), tolerance = 1e-8)
  r0 <- KMedias(ZH, 0, 0, 2, 5, 99, 1, 5)
  expect_equal(unname(unlist(r0[1, ])), c(0, 0))
  expect_equal(unname(unlist(r0[2, ])), c(1, 1))
})
test_that("cada funcion aleatoria lleva su propia descripcion de funcion y de argumentos", {
  skip_if(!exists("AleatorioNormal") || !exists("AleatorioUniforme"))
  dn <- attr(AleatorioNormal, "description"); du <- attr(AleatorioUniforme, "description")
  expect_match(dn[[1]], "normal", ignore.case = TRUE)
  expect_match(du[[1]], "uniforme", ignore.case = TRUE)
  expect_false(identical(dn, du))
  expect_identical(names(dn)[-1], names(formals(AleatorioNormal)))
  expect_identical(names(du)[-1], names(formals(AleatorioUniforme)))
  expect_identical(attr(FX_AleatorioNormal, "description"), dn)
})
test_that("MapaISO y Dummies reemplazan a MP_MapaISO03 y UT_Computo_Vars (alias del mismo objeto)", {
  for (p in list(c("MapaISO", "MP_MapaISO03", "R4XCL-GR-Mapa.R"), c("Dummies", "UT_Computo_Vars", "R4XCL-FX-Calculos.R"))) {
    ok <- .src_try(p[3])
    if (!exists(p[1], mode = "function")) skip(paste("no se pudo cargar", p[3]))
    expect_true(exists(p[2], mode = "function"), info = p[2])
    expect_identical(get(p[1]), get(p[2]), info = p[1])
    expect_true(attr(get(p[1]), "category") %in% CATEGORIAS, info = p[1])
  }
})
test_that("el alias SeriesTiempo apunta a SeriesTemporales y los alias de ROC se retiraron", {
  skip_if_not_installed("jsonlite")
  a <- jsonlite::fromJSON(file.path(.src_root, "Install/functions/aliases.json"))
  expect_identical(a$alias_to_function$SeriesTiempo, "SeriesTemporales")
  expect_true("SeriesTiempo" %in% unlist(a$function_to_aliases$SeriesTemporales))
  expect_false("SeriesTiempo" %in% unlist(a$function_to_aliases$ARIMA))
  expect_identical(a$alias_to_function$MP_MapaISO03, "MapaISO")
  expect_identical(a$alias_to_function$UT_Computo_Vars, "Dummies")
  expect_false(any(c("ROC", "AUC", "CurvaROC") %in% names(a$alias_to_function)))
  txt <- paste(readLines(file.path(.src_root, "libreria/R/R4XCL-0-NevenX.R")), collapse = "\n")
  expect_match(txt, "\"SeriesTiempo\"\\s*=\\s*\"SeriesTemporales\"")
  expect_false(grepl("MR_ROC", txt, fixed = TRUE))
})
test_that("Cholesky equivale a MM_Cholesky", {
  skip_if(!exists("Cholesky") || !exists("MM_Cholesky"))
  A <- data.frame(V1 = c("c1", "4", "2"), V2 = c("c2", "2", "3"), stringsAsFactors = FALSE)
  expect_identical(Cholesky(A, TipoOutput = 1), MM_Cholesky(A, TipoOutput = 1))
})
test_that("Instalar/Paquetes/Verificar y sus nombres en minuscula", {
  skip_if(!exists("Instalar"))
  expect_identical(Verificar("stats"), verificar("stats"))
  expect_identical(Paquetes(), paquetes())
  expect_true(grepl("stats", Verificar("stats")))
})
test_that("las funciones aleatorias con semilla dan lo mismo por los dos nombres", {
  skip_if(!exists("AleatorioNormal") || !exists("FX_AleatorioNormal"))
  expect_identical(AleatorioNormal, FX_AleatorioNormal)
  expect_identical(Distancias, FX_Distancias)
})
