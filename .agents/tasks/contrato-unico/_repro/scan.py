import openpyxl, glob, re, os, collections, json
from openpyxl.worksheet.formula import ArrayFormula
root=r"F:\ANTIGRAVITY\2026\NEVEN\src\libreria\EJEMPLOS"
pat=re.compile(r"(?:_xll\.)?\b([RJP])\.([A-Za-z_][\w\.]*)\(")
def split_args(s,i):
    # s[i] is '(' ; return list of args and end
    depth=0; cur=''; args=[]; j=i; instr=False
    while j < len(s):
        ch=s[j]
        if ch=='"': instr=not instr
        if not instr:
            if ch in '({': depth+=1
            elif ch in ')}':
                depth-=1
                if depth==0: args.append(cur); return args
            elif ch==',' and depth==1: args.append(cur); cur=''; j+=1; continue
        if depth>=1 and not (depth==1 and ch=='(' and cur=='' and j==i): cur+=ch
        j+=1
    return args
rows=[]
for f in sorted(glob.glob(os.path.join(root,'**','*.xls[xm]'),recursive=True)):
    try:
        wf=openpyxl.load_workbook(f,data_only=False); wv=openpyxl.load_workbook(f,data_only=True)
    except Exception as e: print('ERR',f,e); continue
    for ws in wf:
        for row in ws.iter_rows():
            for c in row:
                v=c.value
                txt = v.text if isinstance(v,ArrayFormula) else v
                if not isinstance(txt,str) or not txt.startswith('=') and not isinstance(v,ArrayFormula): continue
                for m in pat.finditer(txt):
                    args=split_args(txt,m.end()-1)
                    args=[a.strip() for a in args]
                    empt=[k+1 for k,a in enumerate(args) if a=='']
                    last=len(args)
                    inter=[k for k in empt if k<last]
                    trail = bool(args) and args[-1]==''
                    cached=wv[ws.title][c.coordinate].value
                    scal=[k+1 for k,a in enumerate(args) if a and not re.search(r"[A-Za-z]+\$?\d|!|:",a)]
                    rows.append(dict(file=os.path.basename(f),cell=f"{ws.title}!{c.coordinate}",eng=m.group(1),fn=m.group(2),nargs=len(args),empty=empt,scalars_literal=scal,cached=str(cached)[:60],f=txt[:160]))
print('total',len(rows))
emp=[r for r in rows if r['empty']]
print('con huecos',len(emp), collections.Counter((r['eng'],r['fn']) for r in emp))
bad=[r for r in rows if re.search(r'parse error|exception|#VALUE|#N/A|#NAME|Error|error',r['cached'] or '')]
print('cache con error',len(bad))
for r in bad[:40]: print(' ',r['file'],r['cell'],r['f'][:110],'=>',r['cached'])
print('--- huecos: valores en cache')
for r in emp[:60]: print(' ',r['file'],r['cell'],r['empty'],r['f'][:100],'=>',r['cached'])
json.dump(rows,open(r"F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\contrato-unico\_repro\formulas_directas.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
