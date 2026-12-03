import warnings; warnings.filterwarnings('ignore')
import os, re, json, csv, hashlib, sys, zipfile, collections
from openpyxl import load_workbook
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.utils import column_index_from_string as ci, get_column_letter as cl

D = r"F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\sin-rownames"
ROOTS = [r"F:\ANTIGRAVITY\2026\NEVEN", r"C:\NEVEN", r"F:\ordenar"]
EXC = re.compile(r"\\\.worktrees\\|\\node_modules\\|\\\.git\\")

# --- posiciones y defaults de TipoOutput
pos = {}
for ln in open(os.path.join(D, "_tipooutput_pos.tsv"), encoding="utf-8"):
    n, p, d, k = ln.rstrip("\n").split("\t")
    pos[n] = (int(p), d)
al = json.load(open(r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\sin-rownames\src\Install\functions\aliases.json", encoding="utf-8"))
a2f = al.get("alias_to_function", {})

# --- medicion del barrido: funcion -> TO -> set(kinds)
meas = collections.defaultdict(lambda: collections.defaultdict(set))
okto = collections.defaultdict(set); errto = collections.defaultdict(set)
rows = {}
for fn in ("barrido.csv", "barrido2.csv"):
    for r in csv.DictReader(open(os.path.join(D, fn), encoding="utf-8")):
        rows.setdefault(r["funcion"], {}) if fn == "barrido.csv" else None
override = set(r["funcion"] for r in csv.DictReader(open(os.path.join(D, "barrido2.csv"), encoding="utf-8")))
for fn in ("barrido.csv", "barrido2.csv"):
    for r in csv.DictReader(open(os.path.join(D, fn), encoding="utf-8")):
        f = r["funcion"]
        if fn == "barrido.csv" and f in override: continue
        try: to = int(float(r["TipoOutput"])) if r["TipoOutput"] not in ("", "NA") else None
        except: to = None
        if r["clase"] == "ERROR": errto[f].add(to); continue
        okto[f].add(to)
        if r["rownames"] in ("DEFECTO_1..n", "ENTEROS_NO_CONSECUTIVOS"): meas[f][to].add(r["rownames"])
measured_funcs = set(okto) | set(errto)

def classify(fn, to):
    """AFECTA / SIN_CAMBIO / NO_MEDIDA"""
    if fn not in measured_funcs: return "NO_MEDIDA(funcion no barrida)"
    if to in meas[fn]: return "AFECTA"
    if to in okto[fn]: return "SIN_CAMBIO"
    if to in errto[fn]: return "NO_MEDIDA(error en barrido)"
    return "NO_MEDIDA(TipoOutput fuera del barrido)"

CALL = re.compile(r"(?<![A-Za-z0-9_.])(?:_xll\.)?R\.([A-Za-z_][A-Za-z0-9_.]*)\(")
CALL_IND = re.compile(r"(?<![A-Za-z0-9_.])(?:_xll\.)?(NEVEN\.R(?:\.Call)?|NevenX\.R|NEVEN\.r)\(", re.I)

def split_args(s, start):
    """s[start-1] == '(' ; devuelve (args, end)"""
    depth = 1; i = start; cur = []; args = []; q = False
    while i < len(s):
        c = s[i]
        if c == '"':
            q = not q; cur.append(c)
        elif q: cur.append(c)
        elif c in "({[": depth += 1; cur.append(c)
        elif c in ")}]":
            depth -= 1
            if depth == 0: args.append("".join(cur)); return args, i
            cur.append(c)
        elif c == "," and depth == 1: args.append("".join(cur)); cur = []
        else: cur.append(c)
        i += 1
    args.append("".join(cur)); return args, i

REF = re.compile(r"(?:(?P<sh>'[^']+'|[A-Za-z0-9_\.]+)!)?\$?(?P<c1>[A-Z]{1,3})\$?(?P<r1>\d+)(?::\$?(?P<c2>[A-Z]{1,3})\$?(?P<r2>\d+))?(?P<spill>#)?")
def refs(text, default_sheet):
    out = []
    t = re.sub(r'"[^"]*"', '""', text)
    for m in REF.finditer(t):
        sh = (m.group("sh") or default_sheet).strip("'")
        c1, r1 = ci(m.group("c1")), int(m.group("r1"))
        c2 = ci(m.group("c2")) if m.group("c2") else c1
        r2 = int(m.group("r2")) if m.group("r2") else r1
        out.append((sh, min(c1, c2), min(r1, r2), max(c1, c2), max(r1, r2), bool(m.group("spill")), m.group(0)))
    return out

def parse_ref(rf):
    m = re.match(r"\$?([A-Z]+)\$?(\d+)(?::\$?([A-Z]+)\$?(\d+))?$", rf)
    c1, r1 = ci(m.group(1)), int(m.group(2))
    c2 = ci(m.group(3)) if m.group(3) else c1; r2 = int(m.group(4)) if m.group(4) else r1
    return c1, r1, c2, r2

files = []
for root in ROOTS:
    for dp, dn, fns in os.walk(root):
        if EXC.search(dp + "\\"): continue
        for f in fns:
            if f.startswith("~$"): continue
            if f.lower().endswith((".xlsx", ".xlsm", ".xls", ".xlsb")): files.append(os.path.join(dp, f))
byhash = collections.OrderedDict()
skipped = []
for p in files:
    if p.lower().endswith((".xls", ".xlsb")): skipped.append((p, "formato no soportado por openpyxl")); continue
    try: h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    except Exception as e: skipped.append((p, str(e))); continue
    byhash.setdefault(h, []).append(p)

report = {"files_total": len(files), "unique": len(byhash), "skipped": skipped, "books": []}
for h, paths in byhash.items():
    p = paths[0]
    try:
        wb = load_workbook(p, data_only=False, keep_vba=False)
        wv = load_workbook(p, data_only=True, keep_vba=False)
    except Exception as e:
        skipped.append((p, "no se pudo abrir: " + str(e)[:80])); continue
    book = {"paths": paths, "calls": [], "indirect": 0, "r_formulas": 0}
    cells = []  # (sheet,row,col,text,ref)
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if isinstance(v, ArrayFormula): cells.append((ws.title, c.row, c.column, v.text or "", v.ref))
                elif isinstance(v, str) and v.startswith("="): cells.append((ws.title, c.row, c.column, v, None))
    # texto de charts
    chart_refs = []
    try:
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.startswith("xl/charts/chart") and n.endswith(".xml"):
                    x = z.read(n).decode("utf-8", "ignore")
                    for f in re.findall(r"<c:f>([^<]+)</c:f>", x): chart_refs.append(f)
    except Exception: pass
    dn = {}
    try:
        for name, d in wb.defined_names.items(): dn[name] = d.attr_text
    except Exception: pass
    for (sh, r, c, text, ref) in cells:
        for m in CALL_IND.finditer(text):
            book["indirect"] += 1; book.setdefault("indirect_list", []).append({"hoja": sh, "celda": cl(c) + str(r), "formula": text[:200]})
        for m in CALL.finditer(text):
            name = m.group(1); fn = a2f.get(name, name)
            book["r_formulas"] += 1
            args, end = split_args(text, m.end())
            if fn in pos:
                ipos, dflt = pos[fn]
                a = args[ipos - 1].strip() if ipos - 1 < len(args) else ""
                if a == "":
                    try: to = int(float(dflt)); how = "defecto"
                    except: to = None; how = "defecto(no numerico)"
                elif re.fullmatch(r"-?\d+(\.\d+)?", a): to = int(float(a)); how = "literal"
                else:
                    mm = re.fullmatch(r"(?:(?P<sh>'[^']+'|[A-Za-z0-9_\.]+)!)?\$?(?P<c>[A-Z]{1,3})\$?(?P<r>\d+)", a)
                    to = None; how = "referencia/expresion: " + a[:40]
                    if mm:
                        shn = (mm.group("sh") or sh).strip("'")
                        try:
                            vv = wv[shn][mm.group("c") + mm.group("r")].value
                            if isinstance(vv, (int, float)) and float(vv) == int(vv): to = int(vv); how = "celda " + a + " = " + str(int(vv))
                            elif vv is None: how = "celda " + a + " vacia (usa defecto)"
                        except Exception: pass
            else: to = None; how = "sin parametro TipoOutput"
            cls = classify(fn, to) if (to is not None and fn in pos) else ("NO_APLICA" if fn not in pos else "INDETERMINADA")
            if fn not in pos and fn in measured_funcs: cls = "SIN_CAMBIO" if False else cls
            if cls in ("SIN_CAMBIO", "NO_APLICA") and not (ref and False): pass
            book["calls"].append({"hoja": sh, "celda": cl(c) + str(r), "col": c, "row": r, "ref": ref, "name": name, "fn": fn, "to": to, "to_how": how, "clase": cls, "formula": text[:160]})
    # para las AFECTA / INDETERMINADA / NO_MEDIDA: valor cacheado, ancho y referencias desplazadas
    for call in book["calls"]:
        if call["clase"] in ("SIN_CAMBIO", "NO_APLICA"): continue
        sh, r, c = call["hoja"], call["row"], call["col"]
        if call["ref"]:
            c1, r1, c2, r2 = parse_ref(call["ref"])
        else:
            c1, r1, c2, r2 = c, r, c, r
        call["ancho_guardado"] = c2 - c1 + 1; call["alto_guardado"] = r2 - r1 + 1
        wsv = wv[sh]
        a0 = wsv.cell(r, c).value; a1 = wsv.cell(r + 1, c).value if r2 > r1 else None
        b0 = wsv.cell(r, c + 1).value
        call["cache"] = {"ancla": str(a0)[:30] if a0 is not None else None, "debajo": str(a1)[:12] if a1 is not None else None, "derecha": str(b0)[:30] if b0 is not None else None}
        call["ids_en_cache"] = (a0 in (None, "") and str(a1) in ("1", "1.0")) and (b0 is not None)
        # referencias a columnas desplazadas: columnas c1+1..c2 (si ancho>1) y filas r1..r2 ; o a la derecha del ancla si no hay ref
        lo_c, hi_c = (c1 + 1, max(c2, c1 + 1)) if call["ancho_guardado"] > 1 else (c1 + 1, c1 + 1)
        hits = []
        for (sh2, r2_, c2_, t2, ref2) in cells:
            if (sh2, r2_, c2_) == (sh, r, c): continue
            for (rs, rc1, rr1, rc2, rr2, spill, raw) in refs(t2, sh2):
                if rs != sh: continue
                if spill and rc1 == c1 and rr1 == r1: hits.append((sh2, cl(c2_) + str(r2_), raw + " (spill)")); continue
                if rc2 >= lo_c and rc1 <= hi_c and rr2 >= r1 and rr1 <= (r2 if call["alto_guardado"] > 1 else r1 + 200):
                    hits.append((sh2, cl(c2_) + str(r2_), raw))
        call["refs_desplazadas"] = hits[:12]; call["n_refs_desplazadas"] = len(hits)
        crh = []
        for f in chart_refs:
            for (rs, rc1, rr1, rc2, rr2, spill, raw) in refs(f, ""):
                if rs == sh and rc2 >= lo_c and rc1 <= hi_c and rr2 >= r1 and rr1 <= r2: crh.append(f)
        call["charts"] = crh[:5]
        dnh = []
        for name, txt in dn.items():
            for (rs, rc1, rr1, rc2, rr2, spill, raw) in refs(txt or "", ""):
                if rs == sh and rc2 >= lo_c and rc1 <= hi_c and rr2 >= r1 and rr1 <= r2: dnh.append(name)
        call["nombres_definidos"] = dnh
    report["books"].append(book)
json.dump(report, open(os.path.join(D, "libros.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("archivos", len(files), "unicos", len(byhash), "omitidos", len(skipped))
print("formulas R.*", sum(b["r_formulas"] for b in report["books"]), "indirectas", sum(b["indirect"] for b in report["books"]))
cc = collections.Counter(c["clase"] for b in report["books"] for c in b["calls"]); print(cc)