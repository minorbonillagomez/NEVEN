# Genera los valores de referencia de la ACP (tests/data/acp/) con la propia R.ACP.
# Ejecutar desde src:  Rscript tests/acp_golden.R
# Escribe: entradas (iris.csv, sint.csv, *_nuevo.csv, *_filtro.csv), casos.csv y un CSV por (dataset, caso, salida).
source(file.path(Filter(function(d) file.exists(file.path(d, "tests/acp_helpers.R")), c(getwd(), file.path(getwd(), "src")))[1], "tests/acp_helpers.R"))
root <- .acp_src_root()
.acp_cargar(root)
out <- file.path(root, "tests/data/acp")
dir.create(out, showWarnings = FALSE, recursive = TRUE)
w <- function(m, f) .acp_csv_escribir(m, file.path(out, f))
# Datos: iris (150 x 4) y un caso sintetico (50 x 4, escalas de 0,1 a 100, el caso del 1 % de la ACP de ML)
ir <- iris[, 1:4]; names(ir) <- c("Sepal.Length", "Sepal.Width", "Petal.Length", "Petal.Width")
set.seed(20260212)
z  <- rnorm(60)
sx <- round(cbind(A = 0.1 * (z + 0.3 * rnorm(60)), B = 100 * (0.5 * z + rnorm(60)),
                  C = 5 * (rnorm(60) + 0.2 * z), D = 30 * rnorm(60) + 20), 6)
datos <- list(iris = as.matrix(ir), sint = sx[1:50, ])
nuevo <- list(iris = as.matrix(ir)[c(1, 51, 101, 150), ] + 0.05, sint = sx[51:55, ])
filtro <- lapply(datos, function(M) as.numeric(seq_len(nrow(M)) %% 7 == 0))
for (d in names(datos)) {
  w(rbind(colnames(datos[[d]]), apply(datos[[d]], 2, .acp_celda)), paste0(d, ".csv"))
  w(rbind(colnames(nuevo[[d]]), apply(nuevo[[d]], 2, .acp_celda)), paste0(d, "_nuevo.csv"))
  w(rbind("Filtro", matrix(.acp_celda(filtro[[d]]), ncol = 1)), paste0(d, "_filtro.csv"))
}
w(matrix(ACP(TipoOutput = 0), ncol = 1), "ayuda_t0.csv")
# Casos: (nombre, Escala, Filtro?, Predecir?, salidas)
casos <- list(
  list("esc0",   0, FALSE, FALSE, c(1, 2, 4:11, 13)),
  list("esc1",   1, FALSE, FALSE, c(2, 5, 8, 13)),
  list("pred",   0, FALSE, TRUE,  11),
  list("filtro", 0, TRUE,  FALSE, c(1, 2, 5, 7, 13)),
  list("filtro_pred_esc1", 1, TRUE, TRUE, c(11))
)
man <- rbind(c("dataset", "caso", "escala", "filtro", "pred", "salida", "archivo"))
for (d in names(datos)) {
  H <- colnames(datos[[d]]); X <- .acp_rango(H, datos[[d]])
  Nw <- .acp_rango(colnames(nuevo[[d]]), nuevo[[d]]); Fl <- .acp_rango("Filtro", matrix(filtro[[d]], ncol = 1))
  for (cs in casos) for (k in cs[[5]]) {
    r <- ACP(SetDatosX = X, Escala = cs[[2]], Filtro = if (cs[[3]]) Fl else NULL, TipoOutput = k,
             SetDatosPredecir = if (cs[[4]]) Nw else NULL)
    f <- sprintf("%s_%s_t%d.csv", d, cs[[1]], k)
    w(.acp_layout(r), f)
    man <- rbind(man, c(d, cs[[1]], cs[[2]], as.integer(cs[[3]]), as.integer(cs[[4]]), k, f))
  }
}
w(man, "casos.csv")
cat("Generados", nrow(man) - 1, "casos en", out, "\n")