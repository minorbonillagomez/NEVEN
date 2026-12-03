import zipfile,re,os,sys
root=r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1"
names="AD_ClusteringJerarquico.C AD_Correlacion.C GR_Histograma.C GR_BoxPlot.C GR_Scatter.C GR_Correlaciones.C GR_Barras.C MR_Davidson_MacKinnon MR_FGLS MR_HECKIT MR_Newey_West MR_RESET ST_ECM ST_VAR Clustering HClust Correlacion Cor Histograma Hist BoxPlot Box Scatter Dispersion Correlaciones CorrPlot Barras BarChart Davidson MacKinnon FGLS GLS Heckit Heckman NeweyWest HAC RESET ECM Cointegracion ErrorCorrection VAR VectorAR".split()
pat=re.compile(r'(?:NevenX\.R|NEVEN\.R|\bR|\bNevenX|NEVEN\.x)[.(]\s*"?('+"|".join(map(re.escape,names))+r')"?\s*[,(]',re.I)
n=0
for dp,dn,fn in os.walk(root):
    if ".git" in dp: continue
    for f in fn:
        p=os.path.join(dp,f)
        if f.lower().endswith((".xlsx",".xlsm")):
            try:
                z=zipfile.ZipFile(p)
                for nm in z.namelist():
                    if nm.startswith("xl/worksheets/sheet"):
                        t=z.read(nm).decode("utf8","ignore")
                        for m in re.finditer(r"<f[^>]*>([^<]*)</f>",t):
                            fx=m.group(1)
                            if re.search(r'\b('+"|".join(map(re.escape,names))+r')\b',fx,re.I) and re.search(r'(NevenX|NEVEN|\bR\.|\bJ\.|\bP\.)',fx):
                                print("XLSX",os.path.relpath(p,root),fx[:140]); n+=1
            except Exception as e: pass
        elif f.lower().endswith((".qmd",".md",".r",".py",".jl",".html",".js",".txt")) and "docs" not in dp.lower().split(os.sep)[-1:]:
            try: t=open(p,encoding="utf8",errors="ignore").read()
            except: continue
            for m in re.finditer(r'(?:NevenX\.R|NEVEN\.R)\(\s*"('+"|".join(map(re.escape,names))+r')"',t,re.I):
                print("TXT",os.path.relpath(p,root),m.group(0)[:100]); n+=1
print("total",n)
