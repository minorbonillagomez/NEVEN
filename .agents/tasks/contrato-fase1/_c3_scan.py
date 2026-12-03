import os, re, sys, zipfile, json
sys.stdout.reconfigure(encoding="utf8")
WT = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1"
ALIASES = "Clustering HClust Correlacion Cor Histograma Hist BoxPlot Box Scatter Dispersion Correlaciones CorrPlot Barras BarChart Davidson MacKinnon FGLS GLS Heckit Heckman NeweyWest HAC RESET ECM Cointegracion ErrorCorrection VAR VectorAR".split()
DELETE = "Clustering Correlacion Cor Histograma Hist BoxPlot Box Scatter Dispersion Correlaciones CorrPlot Barras BarChart".split()
ROOTS = {"repo": WT, "prod": r"C:\NEVEN", "autor": r"F:\ordenar"}
alt = "|".join(map(re.escape, ALIASES))
# fórmula que invoca un alias: NevenX.R("Alias"...), NEVEN.R("Alias"...), o R./J./P.Alias(
pat_formula = re.compile(r'("(?:' + alt + r')"|\b[RJP]\.(?:' + alt + r')\s*\()', re.I)
hits = {k: [] for k in ROOTS}
counts = {k: 0 for k in ROOTS}
for k, root in ROOTS.items():
    for dp, dn, fn in os.walk(root):
        if ".git" in dp.split(os.sep) or "node_modules" in dp.split(os.sep):
            continue
        for f in fn:
            if not f.lower().endswith((".xlsx", ".xlsm")) or f.startswith("~$"):
                continue
            p = os.path.join(dp, f)
            counts[k] += 1
            try:
                z = zipfile.ZipFile(p)
            except Exception as e:
                hits[k].append(("ERROR_LEYENDO", p, str(e)))
                continue
            for nm in z.namelist():
                if nm.startswith("xl/worksheets/sheet") and nm.endswith(".xml"):
                    t = z.read(nm).decode("utf8", "ignore")
                    for m in re.finditer(r"<f[^>]*>([^<]*)</f>", t):
                        fx = m.group(1).replace("&quot;", '"')
                        if pat_formula.search(fx):
                            hits[k].append(("FORMULA", p, fx[:160]))
print("libros por origen:", counts)
for k in hits:
    print(k, len(hits[k]))
    for h in hits[k][:30]:
        print("  ", h)

# texto: documentación, TaskPane/Studio/DataLab, código y tests (solo repo y prod)
alias_to_name = {a: a for a in ALIASES}
pat_txt = re.compile(r'(?:NevenX\.R|NEVEN\.R|NevenX\.J|NevenX\.P|NEVEN\.J|NEVEN\.P)\(\s*[\'"](' + alt + r')[\'"]', re.I)
pat_key = re.compile(r'["\'](' + "|".join(map(re.escape, DELETE)) + r')["\']\s*[:=]', re.I)
txt_hits = []
exts = (".md", ".r", ".py", ".jl", ".js", ".html", ".json", ".txt", ".qmd", ".cc", ".h", ".ps1", ".yaml", ".yml", ".jsonl")
for k in ("repo", "prod"):
    root = ROOTS[k]
    for dp, dn, fn in os.walk(root):
        parts = dp.split(os.sep)
        if ".git" in parts or "node_modules" in parts or "Releases" in parts:
            continue
        for f in fn:
            if not f.lower().endswith(exts):
                continue
            p = os.path.join(dp, f)
            try:
                if os.path.getsize(p) > 8_000_000:
                    continue
                t = open(p, encoding="utf8", errors="ignore").read()
            except Exception:
                continue
            for m in pat_txt.finditer(t):
                txt_hits.append((k, os.path.relpath(p, root), m.group(0)[:90]))
print("coincidencias de texto (llamada con alias):", len(txt_hits))
for h in txt_hits[:80]:
    print("  ", h)
