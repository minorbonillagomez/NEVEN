import json, collections, zipfile, re, os, warnings
warnings.filterwarnings('ignore')
D=r"F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\sin-rownames"
r=json.load(open(D+"\\libros.json",encoding="utf-8"))
c=collections.Counter((x["fn"],x["to_how"][:28],x["clase"]) for b in r["books"] for x in b["calls"])
for k,v in sorted(c.items(), key=lambda kv:-kv[1])[:60]: print(v,k)
# conteo bruto en xml
tot=0; booksraw=0
for b in r["books"]:
    p=b["paths"][0]; n=0
    try:
        with zipfile.ZipFile(p) as z:
            for nm in z.namelist():
                if nm.startswith("xl/worksheets/sheet") and nm.endswith(".xml"):
                    x=z.read(nm).decode("utf-8","ignore"); n+=len(re.findall(r"<f[^>]*>[^<]*R\.[A-Za-z]",x))
    except Exception as e: pass
    tot+=n; booksraw+= (n>0)
    if n and n!=b["r_formulas"]: print("DIF",p,n,b["r_formulas"])
print("raw",tot,booksraw, "openpyxl", sum(b["r_formulas"] for b in r["books"]))