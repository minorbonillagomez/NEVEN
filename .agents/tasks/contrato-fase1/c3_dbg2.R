set.seed(7); n <- 80
x1 <- rnorm(n); x2 <- rnorm(n); x3 <- rnorm(n); y <- 1 + 2 * x1 - x2 + rnorm(n)
mA <- lm(y ~ x1 + x2); mB <- lm(y ~ x3 + I(x1^2))
j <- lmtest::jtest(mA, mB)
print(class(j)); print(names(j)); print(j)
print(colnames(j))
ct <- lmtest::coeftest(mA, vcov = sandwich::NeweyWest(mA, lag = 2, prewhite = FALSE))
print(class(ct)); print(dim(ct)); print(dim(as.data.frame(ct))); print(dim(as.data.frame(unclass(ct))))
print(packageVersion("lmtest"))
