p = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\libreria\JULIA\functions.jl"
t = open(p, "rb").read().decode("utf8")
old = ("# KNN y Regresion son aliases de Clasificacion (JML_KNN / JML_Regresion no existen)\r\n"
       "KNN(a...) = JML_Clasificacion(a...)\r\n"
       "Regresion(a...) = JML_Clasificacion(a...)\r\n")
new = ("# KNN y Regresion llaman a sus propias implementaciones (JML_KNN y JML_Regresion, definidas en este archivo)\r\n"
       "KNN(a...) = JML_KNN(a...)\r\n"
       "Regresion(a...) = JML_Regresion(a...)\r\n")
assert old in t
open(p, "wb").write(t.replace(old, new).encode("utf8"))
print("ok", "JML_KNN" in t, t.count("function JML_KNN"), t.count("JML_Regresion"))
