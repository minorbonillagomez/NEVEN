import json, collections, warnings
warnings.filterwarnings('ignore')
D=r"F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\sin-rownames"
r=json.load(open(D+"\\libros.json",encoding="utf-8"))
print("skipped", r["skipped"])
for b in r["books"]:
    for c in b["calls"]:
        if c["clase"].startswith("AFECTA") or c["clase"].startswith("NO_MEDIDA"):
            print(c["clase"], len(b["paths"]), b["paths"][0], "|", c["hoja"], c["celda"], c["ref"], c["fn"], "TO=",c["to"], c["to_how"], "| ancho", c.get("ancho_guardado"), "ids_cache", c.get("ids_en_cache"), "refs", c.get("n_refs_desplazadas"), c.get("charts"), c.get("nombres_definidos"))
print(collections.Counter((c["fn"],c["to"]) for b in r["books"] for c in b["calls"] if c["clase"]=="SIN_CAMBIO" and c["fn"]=="MR_Lineal"))
ind=[(b["paths"][0],i) for b in r["books"] for i in b.get("indirect_list",[])]
for p,i in ind[:12]: print(p.split("\\")[-1], i["hoja"], i["celda"], i["formula"][:110])