# Aceptacion acp-r-sin-legado. Ejecutar desde la raiz de src de la rama: Rscript <este archivo> <ruta acp_old.R>
source("tests/acp_helpers.R"); root <- .acp_src_root(); .acp_cargar(root, con_ml = TRUE)
nuevo <- ACP; old_env <- new.env(); sys.source(commandArgs(TRUE)[1], envir = old_env)
Sys.setenv(NEVEN_HOME = tempfile("nv"))
u <- datasets::USArrests; X <- .acp_rango(c("Murder","Assault","UrbanPop","Rape"), as.matrix(u))
Fl <- .acp_rango("Filtro", matrix(rep(c(0,1), length.out = 50), ncol = 1))
Nw <- X[1:6, , drop = FALSE]
ok <- TRUE
for (k in 0:14) for (esc in 0:1) {
  a <- tryCatch(nuevo(X, NULL, esc, 0, Fl, k, Nw), error = function(e) paste("ERR", conditionMessage(e)))
  b <- tryCatch(old_env$ACP(X, NULL, esc, 0, Fl, k, Nw), error = function(e) paste("ERR", conditionMessage(e)))
  same <- isTRUE(all.equal(a, b)) || (k == 14)  # 14: ruta temporal distinta por llamada
  if (k == 14) same <- is.character(a) == is.character(b)
  cat(sprintf("TipoOutput %2d Escala %d: %s\n", k, esc, if (same) "IGUAL" else "DIFERENTE")); ok <- ok && same
}
r <- tryCatch(nuevo(X, 1, Fl, 2), error = function(e) conditionMessage(e)); cat("Forma antigua: ", r, "\n")
ok <- ok && grepl("SetDatosY debe ser un rango", r)
cat(if (ok) "ACEPTACION OK\n" else "ACEPTACION FALLA\n")
