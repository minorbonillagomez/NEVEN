options(width = 200, warn = 1)
r <- "F:/ANTIGRAVITY/2026/NEVEN/.worktrees/contrato-fase1/src/libreria/R/"
for (f in c("R4XCL-0-Interno-1.R", "R4XCL-0-Interno-2.R", "R4XCL-0-Interno-3.R", "R4XCL-RG-Lineal.R")) suppressWarnings(source(paste0(r, f), encoding = "UTF-8"))
lm2 <- function(hdr, vals, nc) { m <- matrix(list(), nrow = nrow(vals) + 1, ncol = nc); for (j in 1:nc) { m[1, j] <- list(hdr[j]); m[-1, j] <- as.list(vals[, j]) }; m }
Yv <- matrix(c(2.4,-0.8,4.7,0,7.6,5.9,5.3,14.1,7.6,16,14.3,11.7), ncol = 1)
Xv <- cbind(1:12, c(2,5,3,7,4,6,8,3,9,5,7,10))
Fv <- matrix(c(0,0,1,0,0,1,0,0,1,0,0,1), ncol = 1)
Y <- lm2("Y", Yv, 1); X <- lm2(c("X1", "X2"), Xv, 2); Fl <- lm2("Filtro", Fv, 1)
cat("--- correcto: lm sobre filas con Filtro == 0\n")
keep <- Fv[, 1] == 0
d <- data.frame(Y = Yv[, 1], X1 = Xv[, 1], X2 = Xv[, 2])[keep, ]
print(round(residuals(lm(Y ~ X1 + X2, d)), 4)); print(round(coef(lm(Y ~ X1 + X2, d)), 4))
cat("--- MR_Lineal(X, Y, 0, 0, Filtro, 12) del repositorio\n")
print(tryCatch(round(unlist(MR_Lineal(Y, X, 0, 0, Fl, NULL, 1, 12)), 4), error = function(e) conditionMessage(e)))
cat("--- datos que ve la funcion\n")
DT <- R4XCL_INT_DATOS(SetDatosY = Y, SetDatosX = X, Escala = 0, Filtro = Fl)
print(DT)
