# Genera los graficos de ACP (TipoOutput 3 y 12) de R en NEVEN_HOME\bridge\visor para la prueba de paridad
# tests/test_acp_visor_paridad.py. Ejecutar desde src: Rscript tests/acp_visor_gen.R
.h <- Filter(file.exists, c("acp_helpers.R", "tests/acp_helpers.R"))[1]
source(.h)
.root <- .acp_src_root()
.acp_cargar(.root)
.dir <- file.path(.root, "tests/data/acp")
for (d in c("iris", "sint")) {
  m <- .acp_csv_leer(file.path(.dir, paste0(d, ".csv")))
  X <- .acp_rango(m[1, ], matrix(as.numeric(m[-1, ]), ncol = ncol(m)))
  for (t in c(3, 12)) cat(d, t, ACP(SetDatosX = X, TipoOutput = t), "\n", sep = "|")
}