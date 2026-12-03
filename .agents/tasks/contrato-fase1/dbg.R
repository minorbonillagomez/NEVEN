base <- "F:/ANTIGRAVITY/2026/NEVEN/.worktrees/contrato-fase1/src/libreria/R/"
for (f in c("R4XCL-0-Interno-1.R","R4XCL-0-Interno-2.R","R4XCL-0-Interno-3.R")) suppressWarnings(source(paste0(base,f), encoding="UTF-8"))
set.seed(1); X <- data.frame(a=rnorm(5), b=rnorm(5))
M <- X
H <- as.data.frame(lapply(seq_along(M), function(j) I(c(list(names(M)[j]), as.list(M[[j]])))), stringsAsFactors=FALSE); names(H) <- NULL
str(H)
muestra <- H[-1,,drop=FALSE]; print(as.character(muestra))
print(R4XCL_INT_DATOS(SetDatosX=H, Escala=0, Filtro=NULL))