for (f in c("R4XCL-0-Interno-1.R","R4XCL-0-Interno-2.R","R4XCL-0-Interno-3.R","R4XCL-RG-Lineal.R")) suppressWarnings(source(file.path("C:/NEVEN/functions", f), encoding="UTF-8"))
lm2 <- function(hdr, vals, nc) { v <- c(as.list(hdr), as.list(vals)); m <- matrix(list(), nrow=length(v)/nc, ncol=nc); for (j in 1:nc) { m[1,j] <- list(hdr[j]); m[-1,j] <- as.list(vals[,j]) }; m }
Yv <- matrix(c(2.4,-0.8,4.7,0,7.6,5.9,5.3,14.1,7.6,16,14.3,11.7),ncol=1)
Xv <- cbind(1:12, c(2,5,3,7,4,6,8,3,9,5,7,10))
Fv <- matrix(c(0,0,1,0,0,1,0,0,1,0,0,1),ncol=1)
Pv <- cbind(13:15, c(4,6,8))
Y <- lm2("Y",Yv,1); X <- lm2(c("X1","X2"),Xv,2); Fl <- lm2("Filtro",Fv,1); P <- lm2(c("X1","X2"),Pv,2)
tryc <- function(lbl, args) { cat("---", lbl, "\n"); r <- tryCatch(do.call("MR_Lineal", args), error=function(e) paste("ERROR R:", conditionMessage(e))); print(r) }
tryc("compactado (lo que hace RCallSEXP con huecos): MR_Lineal(Y,X,Filtro,12)", unname(list(Y,X,Fl,12)))
tryc("control como en el libro: (Y,X,0,0,Filtro,P,1,2)", unname(list(Y,X,0,0,Fl,P,1,2)))
tryc("control con 12: (Y,X,0,0,Filtro,P,1,12)", unname(list(Y,X,0,0,Fl,P,1,12)))
tryc("nombrado (propuesta): Filtro=,TipoOutput=12", list(Y,X,Filtro=Fl,TipoOutput=12))
