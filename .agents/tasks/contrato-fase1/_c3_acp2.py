p = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\libreria\R\R4XCL-AD-ACP.R"
t = open(p, "rb").read().decode("utf8")
assert t.count("AD_ACP.C <- function(") == 1
t = t.replace("AD_ACP.C <- function(", "ACP <- function(", 1)
assert t.count('attr(AD_ACP.C, "description")') == 1
t = t.replace('attr(AD_ACP.C, "description")', 'attr(ACP, "description")', 1)
old = ("# Nombre corto oficial (D6, F1-2): =R.ACP() ejecuta AD_ACP.C. AD_ACP.C sigue siendo valido.\r\n"
       "ACP <- AD_ACP.C\r\n")
new = ("# Nombre largo anterior (D6, F1-2): =R.AD_ACP.C() sigue funcionando como alias de =R.ACP().\r\n"
       "AD_ACP.C <- ACP\r\n")
assert old in t
t = t.replace(old, new, 1)
open(p, "wb").write(t.encode("utf8"))
print("ok")
