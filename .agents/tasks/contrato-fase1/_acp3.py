import zipfile,re,os,subprocess
root=r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1"
pat=re.compile(r'(NevenX\.R\("?(?:AD_)?ACP[^)]{0,60}|\b[RJP]\.(?:AD_)?ACP(?:\.C)?\([^<]{0,80})',re.I)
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
                            if pat.search(m.group(1)): print("XLSX",os.path.relpath(p,root),nm.split('/')[-1],m.group(1)[:130])
            except: pass
        elif f.lower().endswith((".qmd",".r",".rmd",".ipynb",".jl",".py",".md")):
            try: t=open(p,encoding="utf8",errors="ignore").read()
            except: continue
            if re.search(r'\b[RJP]\.ACP\(|NevenX\.R\("ACP|NEVEN\.R\("ACP|"AD_ACP\.C"',t) and "docs" not in p.lower() and ".kiro" not in p and ".agents" not in p:
                print("TXT",os.path.relpath(p,root))
