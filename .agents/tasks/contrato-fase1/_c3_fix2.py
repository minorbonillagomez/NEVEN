B = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\libreria\R" + "\\"

def sub(f, old, new, count=1):
    t = open(B + f, "rb").read().decode("utf8")
    assert t.count(old) == count, (f, old, t.count(old))
    open(B + f, "wb").write(t.replace(old, new).encode("utf8"))

sub("RG_Newey_West.Studio.R", "ct <- as.data.frame(coeftest_nw)", "ct <- as.data.frame(unclass(coeftest_nw))")
sub("RG_Davidson_MacKinnon.Studio.R", 'jtest_AvB[2, "t"]', 'jtest_AvB[2, "t value"]')
sub("RG_Davidson_MacKinnon.Studio.R", 'jtest_BvA[2, "t"]', 'jtest_BvA[2, "t value"]')
sub("ST_ECM.Studio.R", "p_opt <- max(1L, p_opt)", "p_opt <- max(2L, p_opt)   # ca.jo exige K >= 2")
sub("R4XCL-0-Interno-1.R", "DatosX_N = as.numeric(unlist(SetFiltrado))", "DatosX_N = as.numeric(unlist(SetFiltrado[,1]))")
