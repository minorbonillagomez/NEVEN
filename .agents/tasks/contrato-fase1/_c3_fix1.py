B = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\libreria\R" + "\\"

def sub(f, old, new):
    t = open(B + f, "rb").read().decode("utf8")
    assert old in t, (f, old)
    open(B + f, "wb").write(t.replace(old, new, 1).encode("utf8"))

sub("R4XCL-0-Interno-3.R", "(is.data.frame(x) && nrow(x) < 1)", "(!is.null(dim(x)) && nrow(x) < 1)")
sub("R4XCL-AD-ACP.R", "(is.data.frame(SetDatosPredecir) && nrow(SetDatosPredecir) < 2)", "(!is.null(dim(SetDatosPredecir)) && nrow(SetDatosPredecir) < 2)")
p = r"F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\contrato-fase1\c3_wrappers_check.R"
t = open(p, encoding="utf8").read()
i = t.index("mkH <- function")
j = t.index("\n", i)
t = t[:i] + 'mkH <- function(M) { m <- matrix(list(), nrow = nrow(M) + 1, ncol = ncol(M)); for (j in seq_len(ncol(M))) { m[1, j] <- list(names(M)[j]); m[-1, j] <- as.list(M[[j]]) }; m }' + t[j:]
t = t.replace('FL <- data.frame(F = c("Filtro", rep(1, 10), rep(0, n - 10)), stringsAsFactors = FALSE)', 'FL <- mkH(data.frame(Filtro = c(rep(1, 10), rep(0, n - 10))))')
t = t.replace('F0 <- data.frame(F = c("Filtro", rep(0, n)), stringsAsFactors = FALSE)', 'F0 <- mkH(data.frame(Filtro = rep(0, n)))')
t = t.replace('Nuevo <- XaH[1:4, ]', 'Nuevo <- XaH[1:4, , drop = FALSE]')
open(p, "w", encoding="utf8").write(t)
