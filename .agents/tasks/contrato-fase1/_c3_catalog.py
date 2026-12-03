import json
p = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\ControlPython\startup\functions_catalog.json"
t = open(p, "rb").read().decode("utf8")
eol = "\r\n" if "\r\n" in t else "\n"
L = t.split(eol)
def idx(sub, start=0):
    for i in range(start, len(L)):
        if sub in L[i]:
            return i
    raise SystemExit("no encontrado: " + sub)
# ST_VAR
i = idx('"function_id": "ST_VAR"')
j = idx('"xll_name": null', i)
ind = L[j][:len(L[j]) - len(L[j].lstrip())]
L[j] = ind + '"xll_name": "VAR",' + eol + ind + '"xll_example": "=R.VAR(Series, , , , , 1)",'
# ST_ECM
i = idx('"function_id": "ST_ECM"')
j = idx('"xll_name": null', i)
ind = L[j][:len(L[j]) - len(L[j].lstrip())]
L[j] = ind + '"xll_name": "ECM",' + eol + ind + '"xll_example": "=R.ECM(Series, , , , , 1)",'
# ACP
j = idx('"xll_name": "AD_ACP.C"')
L[j] = L[j].replace("AD_ACP.C", "ACP")
L[j + 1] = L[j + 1].replace('=NevenX.R(\\"AD_ACP.C\\", X, , 4)', '=R.ACP(X, , , 4)')
t2 = eol.join(L)
json.loads(t2)
open(p, "wb").write(t2.encode("utf8"))
print("ok")
