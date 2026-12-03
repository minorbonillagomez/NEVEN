options(width=200, warn=-1)
src <- function(f) invisible(capture.output(suppressMessages(suppressWarnings(try(source(f, encoding="UTF-8"), silent=TRUE)))))
r <- "F:/ANTIGRAVITY/2026/NEVEN/.worktrees/sin-rownames/src/libreria/R/"
src("F:/ANTIGRAVITY/2026/NEVEN/.worktrees/sin-rownames/src/startup/startup.r")
for (f in c("R4XCL-0-Interno-1.R","R4XCL-0-Interno-2.R","R4XCL-0-Interno-3.R","R4XCL-RG-Lineal.R","R4XCL-RG-Binaria.R","R4XCL-RG-2SLS.R")) src(paste0(r,f))
rng <- function(df) { m <- matrix(list(), nrow=nrow(df)+1, ncol=ncol(df)); for (j in seq_along(df)) { m[1,j] <- list(names(df)[j]); m[-1,j] <- as.list(df[[j]]) }; m }
set.seed(1); n <- 12
x1 <- round(rnorm(n),3); x2 <- round(runif(n,0,5),3); y <- round(1+2*x1-x2+rnorm(n,.5),3)
flt <- rep(0,n); flt[c(3,10)] <- 1
Y <- rng(data.frame(Y=y)); X <- rng(data.frame(X1=x1,X2=x2)); F <- rng(data.frame(Filtro=flt))
cat("== con Filtro 3 y 10: rownames de residuos\n"); print(rownames(MR_Lineal(Y,X,0,0,F,NULL,1,12)))
y2 <- y; y2[c(4,7)] <- NA; Y2 <- rng(data.frame(Y=y2))
cat("== con NA en Y filas 4 y 7 (sin filtro)\n"); print(tryCatch(rownames(MR_Lineal(Y2,X,0,0,NULL,NULL,1,12)), error=function(e) conditionMessage(e)))
cat("== Y vacio (celda en blanco)\n"); y3 <- as.list(y); y3[5] <- list(""); Y3 <- Y; Y3[-1,1] <- y3
print(tryCatch(rownames(MR_Lineal(Y3,X,0,0,NULL,NULL,1,12)), error=function(e) conditionMessage(e)))
cat("== Filtro + NA\n"); print(tryCatch(rownames(MR_Lineal(Y2,X,0,0,F,NULL,1,12)), error=function(e) conditionMessage(e)))
cat("== TO 3 (predicciones?) con NA\n"); print(tryCatch(rownames(MR_Lineal(Y2,X,0,0,NULL,NULL,1,3)), error=function(e) conditionMessage(e)))
cat("== TO 2 con NA\n"); print(tryCatch(rownames(MR_Lineal(Y2,X,0,0,NULL,NULL,1,2)), error=function(e) conditionMessage(e)))