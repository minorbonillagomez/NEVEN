# Barrido de rownames por defecto en salidas de funciones R de la libreria (solo lectura).
options(width=250, warn=-1, browser=function(...) invisible(NULL), device=function(...) pdf(NULL))
root <- "F:/ANTIGRAVITY/2026/NEVEN/.worktrees/sin-rownames/src/"
out_csv <- "F:/ANTIGRAVITY/2026/NEVEN/.agents/tasks/sin-rownames/barrido.csv"
only <- commandArgs(TRUE)
q <- function(f) suppressMessages(suppressWarnings(try(source(f, encoding="UTF-8"), silent=TRUE)))
invisible(capture.output({
  q(paste0(root,"startup/startup.r"))
  fs <- list.files(paste0(root,"libreria/R"), pattern="\\.[rR]$", full.names=TRUE); fs <- fs[order(toupper(basename(fs)))]
  for (f in fs) q(f)
}))
setwd(tempdir())
rng <- function(df) { m <- matrix(list(), nrow=nrow(df)+1, ncol=ncol(df)); for (j in seq_along(df)) { m[1,j] <- list(names(df)[j]); m[-1,j] <- as.list(df[[j]]) }; m }
set.seed(1); n <- 30
x1 <- round(rnorm(n),3); x2 <- round(runif(n,0,5),3); x3 <- round(rnorm(n),3)
yl <- round(1+2*x1-x2+rnorm(n,0,.5),3)
yb <- as.integer(x1 + rnorm(n,0,.7) > 0)
yc <- rpois(n, exp(0.3+0.2*x1))
yt <- pmax(0, yl)
cls <- ifelse(yb==1,"a","b")
tsv <- round(cumsum(rnorm(60))+10,3)
flt <- rep(0,n); flt[c(3,10)] <- 1
A <- matrix(c(4,2,1,0, 2,5,1,1, 1,1,6,2, 0,1,2,7),4,4)
D <- list(
 Y=rng(data.frame(Y=yl)), Yb=rng(data.frame(Yb=yb)), Yc=rng(data.frame(Yc=yc)), Yt=rng(data.frame(Yt=yt)), Ycls=rng(data.frame(Cl=cls)),
 X=rng(data.frame(X1=x1,X2=x2)), X1=rng(data.frame(X1=x1)), X3=rng(data.frame(X1=x1,X2=x2,X3=x3)),
 F=rng(data.frame(Filtro=flt)), TS=rng(data.frame(S=tsv)), A=rng(as.data.frame(A)),
 P_i=rng(data.frame(i=rep(1:6,each=5))), P_t=rng(data.frame(t=rep(1:5,6)))
)
# defaults de datos por nombre de argumento y por funcion
base_args <- function(fn, filtro) {
  fl <- if (filtro) D$F else NULL
  Yk <- switch(fn, "MR_Binario.C"="Yb","MR_ROC"="Yb","MR_Poisson.C"="Yc","MR_Tobit.C"="Yt","MR_SVM"="Ycls","KNN"="Ycls","RandomForest"="Ycls","GradientBoosting"="Ycls","RedNeuronal"="Ycls","AD_ArbolDeDecision.C"="Ycls","Y")
  Xk <- if (fn %in% c("AD_ACP.C","ACP","AD_KMedias.C")) "X3" else if (fn=="MR_ROC") "X1" else if (fn %in% c("ST_Autoregresivos","ST_SeriesTemporales","ST_Filtro")) "TS" else if (grepl("^MM_",fn)) "A" else "X"
  a <- list(SetDatosY=D[[Yk]], SetDatosX=D[[Xk]], Filtro=fl, Periodicidad=5, Variable_i=D$P_i, Variable_t=D$P_t)
  if (fn=="MR_PanelData.C") { a$SetDatosX <- D$X; }
  if (fn=="MR_2SLS") { a$SetInstrumentos <- rng(data.frame(Z1=x3)); }
  if (fn=="MR_Tobit.C") { a$DirTruncamiento <- 0; a$ValorTruncamiento <- 0 }
  if (fn=="AD_KMedias.C") { a$K <- 3 }
  rawX <- data.frame(X1=x1,X2=x2); rawY <- factor(cls)
  if (fn %in% c("KNN","RandomForest","GradientBoosting","RedNeuronal")) { a$SetDatosX <- rawX; a$SetDatosY <- if (fn=="GradientBoosting") yb else rawY }
  if (fn=="MR_Tobit.C") { a$DirTruncamiento <- NULL; a$ValorTruncamiento <- NULL }
  if (fn=="MR_SVM") { a$pkernel <- 1; a$ptype <- 1 }
  if (fn=="MR_PanelData.C") { a$SetDatosX <- rng(data.frame(i=rep(1:6,each=5), t=rep(1:5,6), X1=x1, X2=x2)); a$Variable_i <- "i"; a$Variable_t <- "t" }
  if (grepl("^ST_A", fn)) { a$Periodicidad <- 5; a$OrdenP <- 1; a$OrdenD <- 0; a$OrdenQ <- 1; a$SetDatosX <- tsv }
  if (fn %in% c("ST_SeriesTemporales","ST_Filtro")) { a$Periodicidad <- 5; a$SetDatosX <- tsv }
  if (fn=="FX_Muestreo") { a$SetDatos <- rawX; a$Semilla <- 1; a$Porc_Muestral <- 50 }
  if (fn=="FX_Distancias") { a$SetDatosX <- rawX }
  a
}
fns <- c("MR_Lineal","MR_Binario.C","MR_Poisson.C","MR_Tobit.C","MR_PanelData.C","MR_2SLS","MR_SVM","MR_ROC",
  "AD_ACP.C","ACP","AD_KMedias.C","AD_ArbolDeDecision.C","AD_NonParRolCor",
  "ST_Autoregresivos","ST_SeriesTemporales","ST_Filtro","MM_Algebra.C","MM_Cholesky",
  "KNN","RandomForest","GradientBoosting","RedNeuronal",
  "Jerarquico","DavidsonMacKinnon","FGLS","Heckit","NeweyWest","RESET","ECM","VAR","FX_Distancias","FX_Muestreo")
classify_one <- function(r, path) {
  if (is.data.frame(r)) {
    rn <- attr(r,"row.names")
    ch <- is.character(rn)
    kind <- if (!ch) "ninguno(automatico/entero)" else if (identical(rn, as.character(seq_len(nrow(r))))) "DEFECTO_1..n" else if (all(grepl("^[0-9]+$", rn))) "ENTEROS_NO_CONSECUTIVOS" else "significativo"
    data.frame(ruta=path, clase="data.frame", dim=paste(dim(r),collapse="x"), rownames=kind, ejemplo=paste(head(rn,5),collapse=","), stringsAsFactors=FALSE)
  } else if (is.matrix(r)) {
    rn <- rownames(r)
    kind <- if (is.null(rn)) "ninguno" else if (identical(rn, as.character(seq_len(nrow(r))))) "DEFECTO_1..n" else if (all(grepl("^[0-9]+$", rn))) "ENTEROS_NO_CONSECUTIVOS" else "significativo"
    data.frame(ruta=path, clase="matrix", dim=paste(dim(r),collapse="x"), rownames=kind, ejemplo=paste(head(rn,5),collapse=","), stringsAsFactors=FALSE)
  } else if (is.list(r)) {
    do.call(rbind, c(list(data.frame(ruta=path, clase="list", dim=as.character(length(r)), rownames="(lista)", ejemplo="", stringsAsFactors=FALSE)), lapply(seq_along(r), function(i) classify_one(r[[i]], paste0(path,"[[",i,"]]")))))
  } else data.frame(ruta=path, clase=class(r)[1], dim=as.character(length(r)), rownames="ninguno", ejemplo="", stringsAsFactors=FALSE)
}
res <- list()
if (length(only)) fns <- only
for (fn in fns) {
  if (!exists(fn)) { cat("NO EXISTE", fn, "\n"); next }
  f <- get(fn); fm <- names(formals(f))
  tocand <- intersect(c("TipoOutput","TipoOutPut"), fm)
  for (filtro in c(FALSE, TRUE)) {
    if (filtro && !("Filtro" %in% fm)) next
    for (to in if (length(tocand)) 0:16 else NA) {
      ba <- base_args(fn, filtro); ba <- ba[names(ba) %in% fm]
      if (length(tocand)) ba[[tocand]] <- to
      r <- tryCatch({ setTimeLimit(elapsed=25, transient=TRUE); suppressMessages(suppressWarnings(do.call(f, ba))) }, error=function(e) structure(conditionMessage(e), class="ERR"))
      setTimeLimit(elapsed=Inf)
      if (inherits(r,"ERR")) { res[[length(res)+1]] <- data.frame(funcion=fn, TipoOutput=to, filtro=filtro, ruta="", clase="ERROR", dim="", rownames="", ejemplo=substr(gsub("[\r\n,;]+"," ",unclass(r)),1,90), stringsAsFactors=FALSE); next }
      cl <- classify_one(r, "")
      res[[length(res)+1]] <- cbind(funcion=fn, TipoOutput=to, filtro=filtro, cl, stringsAsFactors=FALSE)
    }
  }
  cat("hecho", fn, "\n")
}
R <- do.call(rbind, res)
if (length(only)) out_csv <- sub("barrido.csv","barrido2.csv",out_csv)
write.csv(R, out_csv, row.names=FALSE)
cat("filas:", nrow(R), "\n")