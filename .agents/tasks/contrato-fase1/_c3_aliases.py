import re
W = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src" + "\\"

DELETE = set("Clustering Correlacion Cor Histograma Hist BoxPlot Box Scatter Dispersion Correlaciones CorrPlot Barras BarChart".split())
# alias -> nuevo destino (None = quitar porque el alias coincide con la funcion real o se borra)
REDIRECT = {
    "ACP": None,              # ahora ACP es la funcion (D6, F1-2)
    "PCA": "ACP",
    "HClust": "Jerarquico",
    "Davidson": "DavidsonMacKinnon",
    "MacKinnon": "DavidsonMacKinnon",
    "FGLS": None,
    "GLS": "FGLS",
    "Heckit": None,
    "Heckman": "Heckit",
    "NeweyWest": None,
    "HAC": "NeweyWest",
    "RESET": None,
    "ECM": None,
    "Cointegracion": "ECM",
    "ErrorCorrection": "ECM",
    "VAR": None,
    "VectorAR": "VAR",
}
NUEVOS = {"AD_ACP.C": "ACP"}   # el nombre largo pasa a alias (D6)

# ---------------- NevenX.R (ASCII, sin BOM, INV-NX-01) ----------------
p = W + r"libreria\R\R4XCL-0-NevenX.R"
t = open(p, "rb").read().decode("ascii")
eol = "\r\n" if "\r\n" in t else "\n"
lines = t.split(eol)
out = []
inside = False
rx = re.compile(r'^(\s*)"([^"]+)"(\s*)=(\s*)"([^"]+)"(,?)\s*$')
for ln in lines:
    if ".neven_aliases <- list(" in ln:
        inside = True
        out.append(ln)
        continue
    if inside:
        if ln.strip() == ")":
            inside = False
            out.append(ln)
            continue
        m = rx.match(ln)
        if m:
            ind, name, sp1, sp2, dest, comma = m.groups()
            if name in DELETE:
                continue
            if name in REDIRECT:
                nd = REDIRECT[name]
                if nd is None:
                    if name == "ACP":
                        out.append(f'{ind}"AD_ACP.C"      = "ACP"{comma}')
                    continue
                out.append(f'{ind}"{name}"{sp1}={sp2}"{nd}"{comma}')
                continue
        elif ln.strip().startswith("# --- Graficos"):
            continue
    out.append(ln)
t2 = eol.join(out)
t2 = t2.replace('# Ejemplo: =NEVEN.R("ACP", ...) equivale a =NEVEN.R("AD_ACP.C", ...)',
                '# Ejemplo: =NevenX.R("PCA", ...) equivale a =NevenX.R("ACP", ...)')
t2.encode("ascii")
open(p, "wb").write(t2.encode("ascii"))

# ---------------- aliases.json ----------------
p = W + r"Install\functions\aliases.json"
t = open(p, "rb").read().decode("utf8")
eol = "\r\n" if "\r\n" in t else "\n"
lines = t.split(eol)
out = []
section = None
rxa = re.compile(r'^(\s*)"([^"]+)":\s*"([^"]+)"(,?)\s*$')
rxf = re.compile(r'^(\s*)"([^"]+)":\s*\[(.*)\](,?)\s*$')
FUNC_RENAME = {"AD_ClusteringJerarquico.C": "Jerarquico", "MR_Newey_West": "NeweyWest", "MR_FGLS": "FGLS",
               "MR_HECKIT": "Heckit", "MR_Davidson_MacKinnon": "DavidsonMacKinnon", "ST_ECM": "ECM", "ST_VAR": "VAR",
               "AD_ACP.C": "ACP"}
FUNC_DROP = {"AD_Correlacion.C", "GR_Histograma.C", "GR_BoxPlot.C", "GR_Scatter.C", "GR_Correlaciones.C", "GR_Barras.C", "MR_RESET"}
for ln in lines:
    if '"alias_to_function"' in ln:
        section = "a"
    elif '"function_to_aliases"' in ln:
        section = "f"
    if section == "a":
        m = rxa.match(ln)
        if m:
            ind, name, dest, comma = m.groups()
            if name in DELETE:
                continue
            if name in REDIRECT:
                nd = REDIRECT[name]
                if nd is None:
                    if name == "ACP":
                        out.append(f'{ind}"AD_ACP.C": "ACP"{comma}')
                    continue
                out.append(f'{ind}"{name}": "{nd}"{comma}')
                continue
    elif section == "f":
        m = rxf.match(ln)
        if m:
            ind, fn, items, comma = m.groups()
            if fn in FUNC_DROP:
                continue
            if fn in FUNC_RENAME:
                names = [x.strip().strip('"') for x in items.split(",")]
                names = [n for n in names if n not in DELETE and n != FUNC_RENAME[fn]]
                if fn == "AD_ACP.C":
                    names = ["AD_ACP.C", "PCA"]
                out.append(f'{ind}"{FUNC_RENAME[fn]}": [' + ", ".join(f'"{n}"' for n in names) + f']{comma}')
                continue
    out.append(ln)
t2 = eol.join(out)
# la ultima entrada de cada mapa no debe llevar coma: normalizar
t2 = re.sub(r',(\s*\n\s*[}\]])', r'\1', t2)
t2 = t2.replace("\r\n", "\n").replace("\n", eol)
import json
d = json.loads(t2)
open(p, "wb").write(t2.encode("utf8"))
print("alias_to_function:", len(d["alias_to_function"]), "function_to_aliases:", len(d["function_to_aliases"]))
# coherencia: cada alias aparece en la tabla inversa
inv = {a: f for f, al in d["function_to_aliases"].items() for a in al}
for a, f in d["alias_to_function"].items():
    if inv.get(a) != f:
        print("INCOHERENTE", a, f, inv.get(a))
for a, f in inv.items():
    if d["alias_to_function"].get(a) != f:
        print("INCOHERENTE inversa", a, f)
