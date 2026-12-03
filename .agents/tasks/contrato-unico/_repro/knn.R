src <- readLines("C:/NEVEN/functions/R4XCL-RG-ML-Avanzado.R", encoding="UTF-8")
i <- grep("^KNN <- function", src); j <- grep("^GradientBoosting <- function", src)[1]
eval(parse(text=src[i:(j-1)]))
set.seed(1)
X <- rbind(matrix(c(1.2,1.5,.8,.7,1.4,1.3,1.9,.9,.6,1.8,1.1,1.1,1.6,.6,.9,1.6,1.5,1.2,.7,.5),ncol=2,byrow=TRUE)[1:10,], matrix(c(8,8.3,8.5,7.8,7.7,8.4,8.3,8.9,7.9,7.6,8.8,8.1,8.1,8.6,7.6,7.9,8.6,8.5,8.2,7.7),ncol=2,byrow=TRUE))
Y <- matrix(c(rep("a",10),rep("b",10)),ncol=1)
# lo que hace RCallSEXP: sargs (lista sin nombres) -> do.call("KNN", sargs); SetNames con "" para todos
call <- function(...) { a <- list(...); names(a) <- rep("", length(a)); do.call("KNN", a) }
cat("--- do.call KNN(X,Y,5,1) positional, names ''\n"); print(call(X,Y,5,1))
cat("--- hueco compactado KNN(X,Y,1)\n"); print(call(X,Y,1))
cat("--- K=1 explicito KNN(X,Y,1,1)\n"); print(call(X,Y,1,1))
cat("--- K como real 5 (xltypeNum) -> as.integer\n"); print(as.integer(5))
cat("--- hueco hasta TipoOutput: KNN(X,Y,TipoOutput=1) con K default\n"); print(do.call("KNN", list(X,Y,TipoOutput=1)))
