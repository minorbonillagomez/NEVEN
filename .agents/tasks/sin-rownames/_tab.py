import csv, collections, json, warnings
warnings.filterwarnings('ignore')
D=r"F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\sin-rownames"
rows=[]; over=set(r["funcion"] for r in csv.DictReader(open(D+"\\barrido2.csv",encoding="utf-8")))
for fn in ("barrido.csv","barrido2.csv"):
    for r in csv.DictReader(open(D+"\\"+fn,encoding="utf-8")):
        if fn=="barrido.csv" and r["funcion"] in over: continue
        rows.append(r)
F=collections.OrderedDict()
for r in rows:
    f=F.setdefault(r["funcion"],{"aff":collections.OrderedDict(),"sig":set(),"none":set(),"err":set(),"ex":{}})
    to=r["TipoOutput"]; to=to[:-2] if to.endswith(".0") else to
    if r["clase"]=="ERROR": f["err"].add(to); continue
    if r["rownames"] in("DEFECTO_1..n","ENTEROS_NO_CONSECUTIVOS"): f["aff"][to]=r["ruta"]+" "+r["dim"]; f["ex"][to]=r["ejemplo"]
    elif r["rownames"]=="significativo": f["sig"].add(to)
    else: f["none"].add(to)
key=lambda s:(int(s) if s.lstrip("-").isdigit() else 99)
out=[]
for fn,f in F.items():
    aff=sorted(f["aff"],key=key); 
    out.append("| `%s` | %s | %s | %s | %s |"%(fn, ", ".join(aff) or "-", ", ".join(sorted(f["sig"]-set(aff),key=key)) or "-", ", ".join(sorted(f["none"]-set(aff)-f["sig"],key=key)) or "-", ", ".join(sorted(f["err"]-set(f["aff"])-f["none"]-f["sig"],key=key)) or "-"))
open(D+"\\_tabla_barrido.md","w",encoding="utf-8").write("\n".join(out))
print("\n".join(out))
tot=len(rows); print(tot, sum(1 for r in rows if r["clase"]=="ERROR"))
print(sum(1 for r in rows if r["rownames"]=="DEFECTO_1..n"), sum(1 for r in rows if r["rownames"]=="ENTEROS_NO_CONSECUTIVOS"), sum(1 for r in rows if r["rownames"]=="significativo"))
r=json.load(open(D+"\\libros.json",encoding="utf-8"))
print(len(r["books"]), r["files_total"], sum(len(b["paths"]) for b in r["books"]))
print(sum(b["r_formulas"] for b in r["books"]), sum(b["r_formulas"]*len(b["paths"]) for b in r["books"]), sum(1 for b in r["books"] if b["r_formulas"]), sum(len(b["paths"]) for b in r["books"] if b["r_formulas"]))
for b in r["books"]:
    for c in b["calls"]:
        if c["clase"]=="AFECTA": print([p for p in b["paths"]])