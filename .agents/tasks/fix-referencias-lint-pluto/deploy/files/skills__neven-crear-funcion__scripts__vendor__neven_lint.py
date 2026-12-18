#!/usr/bin/env python
"""Lint de conformidad al contrato unico de funciones de NEVEN (modo informe y modo --enforce).

Uso (desde la raiz del repositorio):
    python src/scripts/neven_lint.py
    python src/scripts/neven_lint.py --prod-dir C:\\NEVEN\\functions \\
        --out-json .agents/tasks/contrato-unico/linea-base.json \\
        --out-md   .agents/tasks/contrato-unico/linea-base.md

Analisis estatico sobre ficheros: no arranca R, Julia, Python embebido ni Excel.
Mide las reglas CF-01..CF-17 (report.md, seccion 5.9) ajustadas a las decisiones
D1-D6 de decisiones.md. En modo informe el codigo de salida es siempre 0, salvo
que el propio script no pueda ejecutarse (2).

Modo --enforce (Fase 1, C5): compara las violaciones actuales de CF-01..CF-10, CF-12 y CF-16
con la lista blanca (CF-13, CF-14 y CF-15 se exigen sin lista blanca) src/scripts/neven_lint_allowlist.json (generada desde la linea base
con --write-allowlist). Sale con 1 si hay una violacion que no esta en la lista blanca,
es decir, una funcion, sidecar, alias o fichero nuevo que incumple el contrato. CF-11
(heuristica de tests) no se hace cumplir. CF-10 solo se evalua con --prod-dir.
    python src/scripts/neven_lint.py --enforce
    python src/scripts/neven_lint.py --write-allowlist --prod-dir C:\\NEVEN\\functions

Firma estandar (D1-D3): SetDatosX, SetDatosY, Escala, Categorica, Filtro,
TipoOutput, SetDatosPredecir en las posiciones 1 a 7, siempre reservadas; los
parametros propios de cada funcion solo desde la posicion 8.
"""
import argparse
import ast
import json
import os
import re
import sys
from collections import defaultdict

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(SRC)

STD = ["SetDatosX", "SetDatosY", "Escala", "Categorica", "Filtro", "TipoOutput", "SetDatosPredecir"]
SYNONYMS = {
    "SetDatosX": ["data_X", "datos_X", "Matriz", "Datos", "data", "datos", "matriz", "VectorX"],
    "SetDatosY": ["data_Y", "datos_Y", "VectorY"],
    "Escala": ["CentrarDatos"],
    "TipoOutput": ["TipoOutPut", "tipo_output"],
    "SetDatosPredecir": ["nuevos_datos"],
}
SYN_TO_STD = {s: k for k, v in SYNONYMS.items() for s in v}
MAX_ARITY = 16
# CF-16: patron <MOTOR>.<PROCEDIMIENTO>. El nombre publico (sin el prefijo del motor) es
# PascalCase alfanumerico, sin prefijo de familia ni sufijo.
NAME_PATTERN = re.compile(r"^[A-Z][A-Za-z0-9]*$")
FAMILY_PREFIXES = ("AD_", "MR_", "ST_", "MM_", "JM_", "JML_", "JO_", "JC_", "DB_", "DS_", "FX_", "GR_", "MP_",
                   "TM_", "UT_", "UC_", "RG_", "PM_")
# Funciones que el XLL no muestra en Excel (Core/include/excel_visibility.h, FEAT-005): no se miden en CF-16.
HIDDEN_SUFFIXES = (".Studio", "_Studio")
HIDDEN_PREFIXES = ("NEVEN.pluto_", "UT_INSTALACION_", "UC_Ejemplo")
HIDDEN_NAMES = {"r_object_to_slots", "AD_prueba", "GraficoInteractivo", "GR_GraficoInteractivo"}
HIDDEN_NAMES_P = {"render_plot", "check_package", "get_available_packages"}
HIDDEN_PREFIXES_P = ("quarto_", "ai_")


def is_hidden_from_excel(motor, name):
    """True si la funcion no se muestra en Excel (misma lista que excel_visibility.h)."""
    if name.endswith(HIDDEN_SUFFIXES) or name.startswith(HIDDEN_PREFIXES) or name in HIDDEN_NAMES:
        return True
    return motor == "P" and (name in HIDDEN_NAMES_P or name.startswith(HIDDEN_PREFIXES_P))


# Nombres viejos (alias) que el XLL registra con macro type 0: invocables desde celdas, fuera del
# Asistente de funciones. La lista vive solo en IsLegacyAlias (excel_visibility.h); aqui se lee del header.
VISIBILITY_HEADER_REL = os.path.join("src", "Core", "include", "excel_visibility.h")
# Nombres de la lista que no son alias de codigo: JML_Clasificacion es la funcion real detras de J.Clasificacion;
# JM_Algebra, JM_Calculo y MM_Algebra.C son funciones reales de nombre viejo (su nombre nuevo se dividio en varias funciones).
LEGACY_EXTRAS = {("J", "JML_Clasificacion"), ("J", "JM_Algebra"), ("J", "JM_Calculo"), ("R", "MM_Algebra.C")}
_LEGACY_CACHE = {}


def legacy_aliases_from_header(header_path):
    """{motor: set(nombres)} de IsLegacyAlias en excel_visibility.h; None si el header o la funcion no existen."""
    header_path = os.path.abspath(header_path)
    if header_path in _LEGACY_CACHE:
        return _LEGACY_CACHE[header_path]
    out = None
    if os.path.isfile(header_path):
        text = read_text(header_path)
        m = re.search(r"inline bool IsLegacyAlias\([^)]*\)\s*\{", text)
        if m:
            out = {"R": set(), "J": set(), "P": set()}
            for sm in re.finditer(r"static const std::set<std::string> kLegacy([RJP])\s*=\s*\{(.*?)\};", text[m.end():], re.S):
                out[sm.group(1)] = set(re.findall(r'"([^"]+)"', sm.group(2)))
    _LEGACY_CACHE[header_path] = out
    return out


def is_legacy_alias(motor, name, legacy=None):
    """True si el nombre esta en IsLegacyAlias (registrado con macro type 0)."""
    if legacy is None:
        legacy = legacy_aliases_from_header(os.path.join(REPO, VISIBILITY_HEADER_REL)) or {}
    return name in legacy.get(motor, ())


def cf16_ok(name):
    return bool(NAME_PATTERN.match(name)) and not name.startswith(FAMILY_PREFIXES)


RULES = {
    "CF-01": "Nombre publico unico por motor; sin colision entre alias y funcion real",
    "CF-02": "Firma estandar: las 7 posiciones fijas en orden (D1-D3); extras solo desde la 8",
    "CF-03": "TipoOutput existe, con ese nombre y default 0",
    "CF-04": "Metadato minimo: descripcion, categoria y tipo_outputs (y registro en Python)",
    "CF-05": "Sidecar: function_name_xll existe como funcion en el codigo (sin distinguir mayusculas, como Excel; NEVEN.* son del XLL)",
    "CF-06": "Alias: el destino existe como funcion real",
    "CF-07": ".R de libreria: ASCII sin BOM y llaves balanceadas (INV-NX-01/02)",
    "CF-08": ".R de libreria: sin library()/require() en nivel top-level (INV-LR-02)",
    "CF-09": "Aridad <= 16 argumentos",
    "CF-10": "La funcion de produccion esta versionada en src/libreria",
    "CF-11": "Test dorado: el nombre de la funcion aparece en algun test del repositorio (heuristica)",
    "CF-12": "Documentos: sin =NEVEN.x(\"Nombre\", ...) ni cita a _function_aliases",
    "CF-13": "Ayuda de la funcion y de cada argumento <= 255 caracteres (limite de xlfRegister; sin lista blanca)",
    "CF-14": "Graficos: sin BERT.graphics.device ni dispositivos graficos (png, pdf, ggsave, savefig...) fuera del helper del visor; sin lista blanca",
    "CF-15": "Julia: todo using/import de los .jl de la libreria es stdlib o paquete del entorno/sysimage de NEVEN; sin lista blanca",
    "CF-16": "Nombre publico <MOTOR>.<PROCEDIMIENTO>: PascalCase alfanumerico, sin prefijo de familia ni sufijo (.C/.D/_Studio); excluye alias y ocultos",
    "CF-17": "Ayuda de funciones visibles: sin parametros genericos (a, x1, args, ParametroN), descripcion de 3 a 30 palabras no generica, ayuda no vacia y <= 255 por parametro, etiquetas R = formals en nombre y orden, alias heredan",
}
HELP_MAX = 255
R_INTERNAL_NAMES = {"Extraer_outputs", "AD_plot_rolcor_estim_heatmap"}
# Funciones de archivos R4XCL-0-* que el XLL registra en Excel (comprobado en el registro de arranque de neven.log): se tratan
# como funciones de la biblioteca y no como internas. UT_Referencias (nombre anterior) es su alias `Viejo <- Nuevo`.
R_REGISTERED_ZERO_FILE = {"Referencias"}
# Prefijo de los archivos de funciones de usuario (SKILL neven-crear-funcion); misma regla que listar_funciones_excel.user_functions.
USER_FUNCTION_PREFIX = "usr_"
# CF-14 (D11): los graficos salen por el helper del visor (.neven_visor / _neven_visor / neven_visor).
# Solo los helpers pueden abrir un dispositivo grafico; las funciones .Studio no salen a Excel.
CF14_HELPERS = {"R4XCL-0-Visor.R", "J4XCL-Visor.jl", "neven_visor.py"}
CF14_TOKEN = re.compile(
    r"(?<![\w.$])(?:png|jpeg|svg|bmp|tiff|pdf|dev\.new|ggsave)\("
    r"|(?<![\w$])(?:[A-Za-z_][\w]*\.)?savefig\("
    r"|(?<![\w$])plt\.show\("
    r"|BERT\.graphics\.device")
FAMILY_PREFIX = re.compile(r"^[A-Z]{2,3}_")


# ---------------------------------------------------------------- utilidades de texto
def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def read_text(path):
    return read_bytes(path).decode("utf-8", errors="replace").lstrip("\ufeff")


def skip_string_or_comment(text, i, comment_chars=("#",)):
    """Si en text[i] empieza una cadena o comentario devuelve el indice siguiente, si no None."""
    c = text[i]
    if c in comment_chars:
        j = text.find("\n", i)
        return len(text) if j < 0 else j
    if c in "\"'`":
        if text.startswith('"""', i):
            j = text.find('"""', i + 3)
            return len(text) if j < 0 else j + 3
        j = i + 1
        while j < len(text):
            if text[j] == "\\":
                j += 2
                continue
            if text[j] == c:
                return j + 1
            j += 1
        return len(text)
    return None


def match_paren(text, open_idx, open_c="(", close_c=")", comment_chars=("#",)):
    depth = 0
    i = open_idx
    n = len(text)
    while i < n:
        nxt = skip_string_or_comment(text, i, comment_chars)
        if nxt is not None:
            i = nxt
            continue
        c = text[i]
        if c == open_c:
            depth += 1
        elif c == close_c:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def split_top(text, seps=(",",)):
    parts, depth, cur, i = [], 0, [], 0
    n = len(text)
    while i < n:
        nxt = skip_string_or_comment(text, i)
        if nxt is not None:
            cur.append(text[i:nxt])
            i = nxt
            continue
        c = text[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        if depth == 0 and c in seps:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    parts.append("".join(cur))
    return [p.strip() for p in parts if p.strip()]


def parse_params(arglist):
    out = []
    for p in split_top(arglist, seps=(",", ";")):
        p = re.sub(r"\s+", " ", p)
        default = None
        m = re.match(r"^([^=:]+?)\s*(?:::[^=]+)?\s*=\s*(.+)$", p)
        if m and not p.startswith("..."):
            name, default = m.group(1).strip(), m.group(2).strip()
        else:
            name = p.split("::")[0].strip()
        out.append({"name": name, "default": default})
    return out


def num_default(d):
    if d is None:
        return None
    s = d.strip().rstrip("L").strip()
    try:
        return float(s)
    except ValueError:
        return None


def braces_balanced_r(text):
    """Cuenta { y } de R ignorando cadenas, comentarios y cadenas crudas."""
    o = c = 0
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch in "rR" and i + 1 < n and text[i + 1] in "\"'" and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in "._")):
            m = re.match(r"[rR](['\"])(-*)([\(\[\{])", text[i:])
            if m:
                close = {"(": ")", "[": "]", "{": "}"}[m.group(3)] + m.group(2) + m.group(1)
                j = text.find(close, i + len(m.group(0)))
                i = n if j < 0 else j + len(close)
                continue
        nxt = skip_string_or_comment(text, i)
        if nxt is not None:
            i = nxt
            continue
        if ch == "{":
            o += 1
        elif ch == "}":
            c += 1
        i += 1
    return o, c


# ---------------------------------------------------------------- extraccion por motor
def _r_literal_value(lit):
    """Valor aproximado de un literal de cadena de R: sin comillas y sin barras de escape."""
    return re.sub(r"\\(.)", r"\1", lit[1:-1])


def _r_string_literals(text):
    out, i = [], 0
    while i < len(text):
        c = text[i]
        if c == "#":
            j = text.find("\n", i)
            i = len(text) if j < 0 else j
        elif c in "\"'":
            j = skip_string_or_comment(text, i)
            out.append(_r_literal_value(text[i:j]))
            i = j
        else:
            i += 1
    return out


def r_help_lengths(text, name):
    """Longitudes de la ayuda declarada en attr(f, "description"): [(elemento, caracteres)].
    Detalle (o una cadena suelta) es la descripcion de la funcion; el resto, la ayuda de cada argumento.
    Solo mide literales de cadena; una expresion no literal queda para la barrida con Rscript."""
    m = re.search(r"attr\(\s*`?" + re.escape(name) + r"`?\s*,\s*[\"']description[\"']\s*\)\s*(?:<-|=)\s*", text)
    if not m:
        return []
    i = m.end()
    if text.startswith("list(", i):
        close = match_paren(text, i + 4)
        if close < 0:
            return []
        out = []
        for item in split_top(text[i + 5:close]):
            k = re.match(r"^`?([A-Za-z.][A-Za-z0-9._]*)`?\s*=\s*(.*)$", item, re.S)
            if not k:
                continue
            lits = _r_string_literals(k.group(2))
            if lits:
                out.append(("<funcion>" if k.group(1) == "Detalle" else k.group(1), len("".join(lits))))
        return out
    if i < len(text) and text[i] in "\"'":
        j = skip_string_or_comment(text, i)
        return [("<funcion>", len(_r_literal_value(text[i:j])))]
    return []


def r_functions(path):
    text = read_text(path)
    fname = os.path.basename(path)
    out = []
    for m in re.finditer(r"^(`?)([A-Za-z.][A-Za-z0-9._]*)\1\s*(?:<-|=)\s*function\s*\(", text, re.M):
        name = m.group(2)
        open_idx = m.end() - 1
        close_idx = match_paren(text, open_idx)
        if close_idx < 0:
            continue
        params = parse_params(text[open_idx + 1:close_idx])
        e = re.escape(name)
        pre = r"attr\(\s*`?" + e + r"`?\s*,\s*"
        has_desc = bool(re.search(pre + r"(?:DialogosXCL\$Descripcion|[\"']description[\"'])", text))
        has_cat = bool(re.search(pre + r"(?:DialogosXCL\$Categoria|[\"']category[\"'])", text))
        has_to = bool(re.search(pre + r"[\"']tipo_outputs[\"']", text))
        helps = r_help_lengths(text, name)
        dinfo = r_description_info(text, name, r_dialogos(os.path.dirname(path)))
        if name.startswith((".", "_")) or name.startswith("R4XCL_INT") or name in R_INTERNAL_NAMES \
                or (fname.startswith("R4XCL-0-") and name not in R_REGISTERED_ZERO_FILE):
            kind = "interna"
        elif name.endswith(".Studio"):
            kind = "studio"
        else:
            kind = "excel"
        out.append(dict(motor="R", name=name, file=fname, kind=kind, params=params,
                        has_desc=has_desc, has_cat=has_cat, has_to=has_to, registered=True, helps=helps, desc_info=dinfo))
    # Alias R de una linea (`Viejo <- Nuevo`, D6): el nombre viejo sigue registrado en Excel como alias.
    defs = {f["name"]: f for f in out if f["kind"] in ("excel", "studio")}
    for m in re.finditer(r"^(`?)([A-Za-z.][A-Za-z0-9._]*)\1\s*<-\s*(`?)([A-Za-z.][A-Za-z0-9._]*)\3\s*(?:#.*)?$", text, re.M):
        alias, tgt = m.group(2), m.group(4)
        if tgt in defs and alias != tgt:
            # el alias hereda la ayuda solo si va despues del ultimo attr() del destino
            attrs = [a.start() for a in re.finditer(r"attr\(\s*`?" + re.escape(tgt) + r"`?\s*,", text)]
            out.append(dict(motor="R", name=alias, file=fname, kind="alias", target=tgt, params=defs[tgt]["params"],
                            has_desc=False, has_cat=False, has_to=False, registered=True, helps=[],
                            alias_antes_attr=bool(attrs) and m.start() < max(attrs)))
    return out


def jl_functions(path):
    text = read_text(path)
    fname = os.path.basename(path)
    lines = text.split("\n")
    out = []
    pos = 0
    starts = []
    for ln in lines:
        starts.append(pos)
        pos += len(ln) + 1
    for idx, ln in enumerate(lines):
        # @neven_alias Viejo Nuevo equivale a la linea Viejo(a...) = Nuevo(a...)
        ma = re.match(r"^@neven_alias\s+([A-Za-z_][A-Za-z0-9_!]*)\s+([A-Za-z_][A-Za-z0-9_!]*)", ln)
        if ma:
            ln = "%s(a...) = %s(a...)" % (ma.group(1), ma.group(2))
        m = re.match(r"^function\s+([A-Za-z_][A-Za-z0-9_!]*)\s*\(", ln)
        short = False
        if not m:
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_!]*)\(([^()]*)\)\s*=(?!=)", ln)
            short = True
        if not m:
            continue
        name = m.group(1)
        if short:
            params = parse_params(m.group(2))
        else:
            open_idx = starts[idx] + m.end() - 1
            close_idx = match_paren(text, open_idx)
            if close_idx < 0:
                continue
            params = parse_params(text[open_idx + 1:close_idx])
        j = idx - 1
        has_doc = j >= 0 and lines[j].rstrip().endswith('"""')
        doc = jl_docstring(lines, j) if has_doc else None
        if name.startswith("_"):
            kind = "interna"
        elif short and any("..." in p["name"] for p in params):
            kind = "alias"
        elif fname.endswith(".Studio.jl"):
            kind = "studio"
        else:
            kind = "excel"
        out.append(dict(motor="J", name=name, file=fname, kind=kind, params=params,
                        has_desc=has_doc, has_cat=False, has_to=False, registered=True, doc=doc))
    # Varios metodos de la misma funcion en un fichero son una sola funcion: se conserva el de mas argumentos
    merged = {}
    for f in out:
        g = merged.get(f["name"])
        if g is None:
            merged[f["name"]] = f
        else:
            keep = f if len(f["params"]) > len(g["params"]) else g
            keep["has_desc"] = f["has_desc"] or g["has_desc"]
            keep["doc"] = f.get("doc") or g.get("doc")
            merged[f["name"]] = keep
    return list(merged.values())


def py_functions(path):
    text = read_text(path)
    fname = os.path.basename(path)
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return [dict(motor="P", name="<error de sintaxis>", file=fname, kind="interna", params=[],
                     has_desc=False, has_cat=False, has_to=False, registered=False)]
    regs = {}
    helps_py = {}
    pydesc = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            fn = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
            if fn == "register_function" and node.args and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, str):
                a = node.args
                desc = a[1].value if len(a) > 1 and isinstance(a[1], ast.Constant) else None
                cat = a[2].value if len(a) > 2 and isinstance(a[2], ast.Constant) else None
                regs[a[0].value] = (bool(desc), bool(cat))
                hl = [] if not isinstance(desc, str) else [("<funcion>", len(desc))]
                rargs = []
                if len(a) > 3 and isinstance(a[3], ast.List):
                    for el in a[3].elts:
                        if isinstance(el, ast.Dict):
                            d = {k.value: v.value for k, v in zip(el.keys, el.values)
                                 if isinstance(k, ast.Constant) and isinstance(v, ast.Constant)}
                            if isinstance(d.get("description"), str):
                                hl.append((str(d.get("name", "?")), len(d["description"])))
                            rargs.append((str(d.get("name", "?")), d.get("description") if isinstance(d.get("description"), str) else ""))
                helps_py[a[0].value] = hl
                pydesc[a[0].value] = (desc if isinstance(desc, str) else ("" if desc is None else None), rargs)
    out = []
    defs = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs[node.name] = node
    # Alias de una linea (`Viejo = Nuevo`, D6): el nombre viejo sigue disponible; se registra o no segun la decision del plan
    alias_py = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and isinstance(node.value, ast.Name) and node.value.id in defs and node.targets[0].id != node.value.id:
            alias_py[node.targets[0].id] = node.value.id
    names = list(defs)
    for r in list(regs) + list(alias_py):
        if r not in defs and r not in names:
            names.append(r)
    for name in names:
        node = defs.get(name) or defs.get(alias_py.get(name))
        params = []
        if node is not None:
            a = node.args
            pos = list(a.posonlyargs) + list(a.args)
            dfl = [None] * (len(pos) - len(a.defaults)) + list(a.defaults)
            for p, d in zip(pos, dfl):
                params.append({"name": p.arg, "default": None if d is None else ast.get_source_segment(text, d)})
            for p, d in zip(a.kwonlyargs, a.kw_defaults):
                params.append({"name": p.arg, "default": None if d is None else ast.get_source_segment(text, d)})
            if a.vararg:
                params.append({"name": "*" + a.vararg.arg, "default": None})
        registered = name in regs
        if name in alias_py:
            desc, cat = regs.get(name, (False, False))
            out.append(dict(motor="P", name=name, file=fname, kind="alias", target=alias_py[name], params=params,
                            has_desc=desc, has_cat=cat, has_to=False, registered=registered,
                            helps=helps_py.get(name, [])))
            continue
        if fname in CF14_HELPERS and not registered:
            continue  # helper interno del visor: no es una funcion de Excel
        if name.startswith("_"):
            if not registered:
                continue
            kind = "excel"
        elif fname.endswith(".Studio.py"):
            kind = "studio"
        else:
            kind = "excel" if registered else "sin_registro"
        desc, cat = regs.get(name, (False, False))
        out.append(dict(motor="P", name=name, file=fname, kind=kind, params=params,
                        has_desc=desc, has_cat=cat, has_to=False, registered=registered,
                        helps=helps_py.get(name, []), py_reg=pydesc.get(name)))
    return out


# ---------------------------------------------------------------------------
# CF-17: ayuda de las funciones visibles (analisis estatico de lo declarado)
# ---------------------------------------------------------------------------
CF17_PARAM_GENERICO = re.compile(r"^(?:a|x|x\d+|args|kwargs|\.\.\.|parametro\d*)$", re.I)
CF17_DESC_GENERICA = {"exported function", "exported r functions", "function", "funcion", "descripcion",
                      "description", "argument", "argumento"}
CF17_MIN_PALABRAS, CF17_MAX_PALABRAS = 3, 30
_DIAL_CACHE = {}


def _r_decode(lit):
    """Valor de un literal de cadena de R: sin comillas, con \\uXXXX y escapes simples resueltos."""
    s = lit[1:-1]
    s = re.sub(r"\\u\{?([0-9a-fA-F]{4})\}?", lambda m: chr(int(m.group(1), 16)), s)
    return re.sub(r"\\(.)", lambda m: " " if m.group(1) in "nrt" else m.group(1), s)


def r_dialogos(lib_dir):
    """Textos de DialogosXCL (R4XCL_INT_DIALOGOS en R4XCL-0-Interno-2.R): clave -> cadena literal."""
    path = os.path.join(lib_dir, "R4XCL-0-Interno-2.R")
    if path not in _DIAL_CACHE:
        d = {}
        if os.path.isfile(path):
            text = read_text(path)
            m = re.search(r"R4XCL_INT_DIALOGOS\s*<-\s*function\s*\(\s*\)\s*\{", text)
            if m:
                for k in re.finditer(r"^\s*([A-Za-z_][A-Za-z0-9._]*)\s*=\s*(\"(?:[^\"\\]|\\.)*\")", text[m.end():], re.M):
                    d.setdefault(k.group(1), _r_decode(k.group(2)))
        _DIAL_CACHE[path] = d
    return _DIAL_CACHE[path]


def _r_value(expr, dial):
    """Texto de una expresion R simple (literal o DialogosXCL$Clave); None si no se puede resolver."""
    e = expr.strip()
    if re.fullmatch(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'", e, re.S):
        return _r_decode(e)
    m = re.fullmatch(r"DialogosXCL\$`?([A-Za-z_][A-Za-z0-9._]*)`?", e)
    if m:
        return dial.get(m.group(1))
    return None


def r_description_info(text, name, dial):
    """attr(f, "description"): None si no existe; si es una lista, [(etiqueta o None, texto o None)] en orden;
    si es una cadena, una lista de un solo elemento sin etiqueta; otra forma queda sin resolver (items=None)."""
    m = re.search(r"attr\(\s*`?" + re.escape(name) + r"`?\s*,\s*(?:[\"']description[\"']|DialogosXCL\$Descripcion)\s*\)"
                  r"\s*(?:<-|=)\s*", text)
    if not m:
        return None
    i = m.end()
    if text.startswith("list(", i):
        close = match_paren(text, i + 4)
        if close < 0:
            return dict(items=None)
        items = []
        for it in split_top(text[i + 5:close]):
            k = re.match(r"^`?([A-Za-z.][A-Za-z0-9._]*)`?\s*=\s*(.*)$", it, re.S)
            items.append((k.group(1), _r_value(k.group(2), dial)) if k else (None, _r_value(it, dial)))
        return dict(items=items)
    if i < len(text) and text[i] in "\"'":
        j = skip_string_or_comment(text, i)
        return dict(items=[(None, _r_decode(text[i:j]))])
    return dict(items=None)


def jl_docstring(lines, j):
    """Texto del docstring que termina en la linea j (con triple comilla), o None."""
    last = lines[j].strip()
    if last.startswith('"""') and last.endswith('"""') and len(last) >= 6:
        return last[3:-3]
    k = j - 1
    while k >= 0 and not lines[k].lstrip().startswith('"""'):
        k -= 1
    if k < 0:
        return None
    first = lines[k].lstrip()[3:]
    return "\n".join([first] + lines[k + 1:j] + [last[:-3]])


def jl_doc_info(doc):
    """Resumen (texto antes del primer encabezado, sin codigo ni firma) y bloque Arguments de un docstring."""
    resumen, args, hay, en_args, fence = [], {}, False, False, False
    for ln in doc.split("\n"):
        if ln.strip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        h = re.match(r"^\s*#+\s*(.*?)\s*$", ln)
        if h:
            en_args = bool(re.match(r"^(Arguments|Argumentos)$", h.group(1), re.I))
            hay = hay or en_args
            resumen.append(None)  # marca el fin del resumen
            continue
        if en_args:
            b = re.match(r"^\s*[-*]\s*`?([^\s`:]+)`?\s*[:\-]\s*(.+)$", ln)
            if b:
                args[b.group(1)] = b.group(2).strip()
            continue
        if None not in resumen and not ln.startswith("    "):
            resumen.append(ln)
    texto = re.sub(r"\s+", " ", " ".join(x for x in resumen if x)).strip()
    return dict(resumen=texto, args=args, hay_args=hay)


def _p_generico(name):
    n = name.lstrip("*")
    if n.endswith("..."):
        n = n[:-3] or "..."
    return bool(CF17_PARAM_GENERICO.match(n))


def _largo16(s):
    return len(s.encode("utf-16-le")) // 2


def _desc_motivos(texto, mot):
    """Descripcion de la funcion: presente, 3-30 palabras, no generica."""
    if not texto or not texto.strip():
        mot["descripcion_ausente"] = True
        return
    t = texto.strip()
    if t.rstrip(".").lower() in CF17_DESC_GENERICA:
        mot["descripcion_generica"] = t
        return
    n = len(t.split())
    if n < CF17_MIN_PALABRAS or n > CF17_MAX_PALABRAS:
        mot["descripcion_palabras"] = n


def cf17_motivos(f):
    """Motivos de incumplimiento de CF-17 de una funcion visible: {motivo: detalle}. Vacio si cumple."""
    mot = {}
    if f["kind"] == "alias":
        if f.get("alias_antes_attr"):
            mot["alias_antes_del_attr"] = f.get("target")
        return mot
    nombres = [p["name"] for p in f["params"]]
    gen = [n for n in nombres if _p_generico(n)]
    if gen:
        mot["parametro_generico"] = gen
    motor = f["motor"]
    ayudas = None  # etiqueta -> texto (None = sin resolver)
    if motor == "R":
        di = f.get("desc_info")
        if di is None:
            mot["descripcion_ausente"] = True
            ayudas = {}
        elif di["items"] is not None:
            items = di["items"]
            formales = set(nombres)
            k = next((n for n, (lab, _) in enumerate(items) if lab not in formales), None)
            if k is None:
                mot["descripcion_ausente"] = True
                resto = items
            else:
                texto = items[k][1]
                if texto is not None:
                    _desc_motivos(texto, mot)
                resto = items[:k] + items[k + 1:]
            etiquetas = [lab for lab, _ in resto]
            if len(items) > 1 or k is None:
                if etiquetas != nombres:
                    mot["etiquetas_distintas_de_formals"] = dict(etiquetas=etiquetas, formals=nombres)
            ayudas = {lab: v for lab, v in resto if lab is not None}
    elif motor == "J":
        doc = f.get("doc")
        if not doc:
            mot["descripcion_ausente"] = True
            ayudas = {}
        else:
            info = jl_doc_info(doc)
            _desc_motivos(info["resumen"], mot)
            ayudas = info["args"]
    elif motor == "P":
        reg = f.get("py_reg")
        if reg is None:
            return mot
        desc, rargs = reg
        if desc is not None:
            _desc_motivos(desc, mot)
        ayudas = dict(rargs)
        faltan = [n for n in nombres if n.lstrip("*") not in ayudas and not n.startswith("*")]
        if faltan:
            mot["argumentos_sin_registrar"] = faltan
    if ayudas is not None:
        vacias, largas = [], []
        for n in nombres:
            if motor == "P" and (n.startswith("*") or n not in ayudas):
                continue  # los omitidos se informan aparte
            if n not in ayudas:
                vacias.append(n)
                continue
            v = ayudas[n]
            if v is None:
                continue  # texto no resoluble por analisis estatico: lo mide simular_registro.py
            if not v.strip() or v.strip().lower() in CF17_DESC_GENERICA:
                vacias.append(n)
            elif _largo16(v) > HELP_MAX:
                largas.append(n)
        if vacias:
            mot["ayuda_vacia_o_generica"] = vacias
        if largas:
            mot["ayuda_mayor_255"] = largas
    return mot


EXTRACT = {".r": ("R", r_functions), ".jl": ("J", jl_functions), ".py": ("P", py_functions)}


def list_code_files(dirs):
    files = []
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name)
            if os.path.isfile(p) and os.path.splitext(name)[1].lower() in EXTRACT:
                files.append(p)
    return files


# ---------------------------------------------------------------- carga de datos
def load_sidecars(dirs):
    out = {}
    bad = []
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            if not name.lower().endswith(".json") or name == "aliases.json":
                continue
            try:
                j = json.loads(read_text(os.path.join(d, name)))
            except ValueError:
                bad.append(name)
                continue
            if isinstance(j, dict):
                out.setdefault(name, j)
    return out, bad


def load_aliases(path):
    if not os.path.isfile(path):
        return {}
    try:
        return dict(json.loads(read_text(path)).get("alias_to_function", {}))
    except ValueError:
        return {}


def load_r_alias_table(path):
    if not path or not os.path.isfile(path):
        return {}
    text = read_text(path)
    m = re.search(r"\.neven_aliases\s*<-\s*list\(", text)
    if not m:
        return {}
    end = match_paren(text, m.end() - 1)
    body = text[m.end():end]
    return {a: b for a, b in re.findall(r'"([^"]+)"\s*=\s*"([^"]+)"', body)}


# ---------------------------------------------------------------- reglas
def fid(f):
    return f"{f['motor']}:{f['name']}"


def sig_check(params):
    names = [p["name"] for p in params]
    ok = names[:len(STD)] == STD
    issues = []
    for i, s in enumerate(STD):
        if len(names) <= i:
            issues.append(f"falta pos{i + 1} {s}")
        elif names[i] != s:
            issues.append(f"pos{i + 1} es '{names[i]}' (esperado {s})")
    std_of = [SYN_TO_STD.get(n, n) for n in names]
    y_first = False
    if "SetDatosY" in std_of:
        iy = std_of.index("SetDatosY")
        ix = std_of.index("SetDatosX") if "SetDatosX" in std_of else None
        y_first = (ix is None and iy == 0) or (ix is not None and iy < ix)
    nonstd = sorted({n for n in names if n in SYN_TO_STD})
    present = [s for s in std_of if s in STD]
    order_ok = present == sorted(present, key=STD.index)
    return dict(ok=ok, issues=issues, y_primero=y_first, nombres_no_estandar=nonstd,
                subconjunto_en_orden=(not ok and order_ok and not nonstd and not y_first and len(present) > 0),
                posicion_tipooutput=(names.index("TipoOutput") + 1 if "TipoOutput" in names else None))


def cf14_hits(path, raw):
    """Llamadas prohibidas por CF-14 (ficheros de libreria que no son helpers del visor ni .Studio)."""
    name = os.path.basename(path)
    if name in CF14_HELPERS or ".Studio." in name:
        return []
    hits = []
    for n, ln in enumerate(raw.decode("utf-8", errors="replace").lstrip("\ufeff").split("\n"), 1):
        if ln.lstrip().startswith("#"):
            continue
        m = CF14_TOKEN.search(ln)
        if m:
            hits.append(f"{m.group(0)}@{n}")
    return hits


# CF-15 (biblioteca distribuida de NEVEN, src/libreria/JULIA): paquetes que se pueden suponer en cualquier maquina:
# stdlib de Julia 1.12 + entorno por defecto (~/.julia/environments/v1.12) + sysimage (build-julia-sysimage.jl)
# + el modulo NEVEN de startup.jl. El motivo es la portabilidad: un using de un paquete que el usuario no tiene deja
# sin funciones a todo el fichero. No es un limite de ControlJulia, que usa el entorno y el depot del usuario, ni
# alcanza a las funciones de usuario (neven-crear-funcion las revisa con otra regla).
JL_STDLIB = {
    "ArgTools", "Artifacts", "Base64", "CRC32c", "Dates", "DelimitedFiles", "Distributed", "Downloads", "FileWatching",
    "Future", "InteractiveUtils", "LazyArtifacts", "LibCURL", "LibGit2", "Libdl", "LinearAlgebra", "Logging", "Markdown",
    "Mmap", "NetworkOptions", "Pkg", "Printf", "Profile", "REPL", "Random", "SHA", "Serialization", "SharedArrays",
    "Sockets", "SparseArrays", "Statistics", "StyledStrings", "TOML", "Tar", "Test", "UUIDs", "Unicode",
}
# Pluto y PackageCompiler NO estan en esta lista: NEVEN no los instala (los instala el usuario). Pluto corre en
# su propio proceso con el entorno @pluto; PackageCompiler solo lo necesita quien reconstruya la sysimage.
JL_ENTORNO = {"CairoMakie", "ColorSchemes", "Colors", "DataFrames", "Distributions", "NEVEN"}
JL_PAQUETES_PERMITIDOS = JL_STDLIB | JL_ENTORNO | {"Base", "Core", "Main"}
RE_JL_USING = re.compile(r"^\s*(?:using|import)\s+([^#\n]+)")
def jl_paquetes(raw):
    """Paquetes raiz de los using/import de un .jl (ignora comentarios y modulos relativos como `using .X`)."""
    pk = set()
    for ln in raw.decode("utf-8", errors="replace").lstrip("\ufeff").split("\n"):
        for sent in ln.split(";"):
            m = RE_JL_USING.match(sent)
            if not m:
                continue
            for item in m.group(1).split(":")[0].split(","):
                tok = item.strip().split(" ")[0]
                if tok and not tok.startswith("."):
                    pk.add(tok.split(".")[0])
    return pk
def collect(dirs, sidecar_dirs, alias_path, dispatcher_path):
    files = list_code_files(dirs)
    funcs = []
    file_info = []
    for p in files:
        ext = os.path.splitext(p)[1].lower()
        motor, fn = EXTRACT[ext]
        funcs.extend(fn(p))
        b = read_bytes(p)
        info = dict(file=os.path.basename(p), motor=motor)
        if motor == "R":
            text = b.decode("utf-8", errors="replace").lstrip("\ufeff")
            o, c = braces_balanced_r(text)
            info.update(
                bom=b[:3] == b"\xef\xbb\xbf",
                bytes_no_ascii=sum(1 for x in b if x > 127),
                llaves_abre=o, llaves_cierra=c,
                toplevel_library=[ln.strip()[:80] for ln in text.split("\n")
                                  if re.match(r"^(suppressPackageStartupMessages\(\s*)?(library|require)\(", ln)],
                indented_library=sum(1 for ln in text.split("\n")
                                     if re.match(r"^\s+(suppressPackageStartupMessages\(\s*)?(library|require)\(", ln)),
            )
        info["graficos_prohibidos"] = cf14_hits(p, b)
        if motor == "J":
            info["paquetes_no_disponibles"] = sorted(jl_paquetes(b) - JL_PAQUETES_PERMITIDOS)
        file_info.append(info)
    sidecars, bad_json = load_sidecars(sidecar_dirs)
    aliases = load_aliases(alias_path)
    r_table = load_r_alias_table(dispatcher_path)
    return funcs, file_info, sidecars, bad_json, aliases, r_table


def result(aplicables, cumplen, no_cumplen, detalle=None, nota=None):
    r = dict(aplicables=len(aplicables), cumplen=len(cumplen), no_cumplen=len(no_cumplen),
             lista_cumplen=sorted(cumplen), lista_no_cumplen=sorted(no_cumplen))
    if detalle is not None:
        r["detalle"] = detalle
    if nota:
        r["nota"] = nota
    return r


def add_legacy_alias_check(r01, repo_root):
    """CF-01 (sin colision entre alias y funcion real) tambien exige que IsLegacyAlias liste exactamente
    los alias registrados: ningun nombre del catalogo final con macro type 0 y ningun alias con macro type 1.
    La comprobacion vive en listar_funciones_excel.verificar_alias (importacion diferida: ese modulo importa este)."""
    import listar_funciones_excel as lfe
    errores = lfe.verificar_alias(lfe.build_registry(repo_root))
    if not errores:
        return
    ids = sorted({e["id"] for e in errores})
    r01["lista_no_cumplen"] = sorted(set(r01["lista_no_cumplen"]) | set(ids))
    r01["lista_cumplen"] = sorted(set(r01["lista_cumplen"]) - set(ids))
    r01["no_cumplen"], r01["cumplen"] = len(r01["lista_no_cumplen"]), len(r01["lista_cumplen"])
    r01["aplicables"] = len(set(r01["lista_cumplen"]) | set(r01["lista_no_cumplen"]))
    r01.setdefault("detalle", {})["alias_macro_type"] = {e["id"]: e["motivo"] for e in errores}


def run_rules(funcs, file_info, sidecars, bad_json, aliases, r_table, prod_dir, versioned_dirs, test_text, docs,
              legacy=None):
    rules = {}
    by_motor_name = defaultdict(list)
    for f in funcs:
        if f["kind"] in ("excel", "studio", "alias", "sin_registro"):
            by_motor_name[(f["motor"], f["name"].lower())].append(f)
    r_real = {f["name"].lower() for f in funcs if f["motor"] == "R" and f["kind"] in ("excel", "studio")}
    all_alias = dict(aliases)
    for k, v in r_table.items():
        all_alias.setdefault(k, v)

    # CF-01
    pub = [f for f in funcs if f["kind"] in ("excel", "studio", "alias", "sin_registro")]
    bad, det = set(), {"duplicados": {}, "alias_que_son_funcion": {}}
    for (motor, low), lst in by_motor_name.items():
        # `instalar <- Instalar`: el alias que solo difiere del destino en mayusculas no es un duplicado (Excel no distingue
        # mayusculas; el XLL registra una sola, ver Core/include/excel_visibility.h)
        reales = [f for f in lst if f["kind"] != "alias"]
        if len(reales) == 1 and all(f["kind"] == "alias" and f.get("target", "").lower() == low for f in lst if f is not reales[0]):
            continue
        if len(lst) > 1:
            for f in lst:
                bad.add(fid(f))
            det["duplicados"][f"{motor}:{low}"] = [f"{x['file']}" for x in lst]
    for a, tgt in all_alias.items():
        if a.lower() in r_real:
            for f in pub:
                if f["motor"] == "R" and f["name"].lower() == a.lower():
                    bad.add(fid(f))
            det["alias_que_son_funcion"][a] = tgt
    ids = {fid(f) for f in pub}
    rules["CF-01"] = result(ids, ids - bad, bad, det)

    # CF-02, CF-03, CF-09 sobre funciones de Excel
    exc = [f for f in funcs if f["kind"] == "excel"]
    sigs, ok2, ko2, ok3, ko3, ok9, ko9 = {}, set(), set(), set(), set(), set(), set()
    cat = defaultdict(list)
    for f in exc:
        s = sig_check(f["params"])
        sigs[fid(f)] = s
        (ok2 if s["ok"] else ko2).add(fid(f))
        if s["y_primero"]:
            cat["y_primero"].append(fid(f))
        for n in s["nombres_no_estandar"]:
            cat[f"nombre_no_estandar:{n}"].append(fid(f))
        if s["subconjunto_en_orden"]:
            cat["subconjunto_en_orden_(opcion_B)"].append(fid(f))
        names = [p["name"] for p in f["params"]]
        if "TipoOutput" in names:
            d = next(p["default"] for p in f["params"] if p["name"] == "TipoOutput")
            v = num_default(d)
            if v == 0:
                ok3.add(fid(f))
            else:
                ko3.add(fid(f))
                cat[f"TipoOutput_default:{d}"].append(fid(f))
        else:
            ko3.add(fid(f))
            alt = [n for n in names if SYN_TO_STD.get(n) == "TipoOutput"]
            cat["sin_TipoOutput" if not alt else "TipoOutput_con_otro_nombre:" + alt[0]].append(fid(f))
        (ok9 if len(f["params"]) <= MAX_ARITY else ko9).add(fid(f))
    ids = {fid(f) for f in exc}
    tipo_pos = defaultdict(int)
    for k, s in sigs.items():
        tipo_pos[str(s["posicion_tipooutput"])] += 1
    rules["CF-02"] = result(ids, ok2, ko2, dict(categorias={k: sorted(v) for k, v in sorted(cat.items())
                                                           if not k.startswith("TipoOutput_default") and k != "sin_TipoOutput"
                                                           and not k.startswith("TipoOutput_con")},
                                                posicion_de_TipoOutput=dict(sorted(tipo_pos.items())),
                                                por_funcion={k: v["issues"][:3] for k, v in sigs.items() if not v["ok"]}))
    rules["CF-03"] = result(ids, ok3, ko3, dict(causas={k: sorted(v) for k, v in sorted(cat.items())
                                                        if k.startswith("TipoOutput") or k == "sin_TipoOutput"}))

    # CF-04
    meta = [f for f in funcs if f["kind"] in ("excel", "sin_registro")]
    sc_by_xll = {}
    for n, j in sidecars.items():
        if j.get("function_name_xll"):
            sc_by_xll[j["function_name_xll"]] = j
    ok4, ko4 = set(), set()
    cnt = dict(descripcion=0, categoria=0, tipo_outputs=0, sin_registro_python=0)
    for f in meta:
        sc = sc_by_xll.get(f["name"])
        has_to = f["has_to"] or bool(sc and sc.get("tipo_outputs"))
        has_cat = f["has_cat"] or bool(sc and (sc.get("family") or sc.get("category")))
        cnt["descripcion"] += f["has_desc"]
        cnt["categoria"] += has_cat
        cnt["tipo_outputs"] += has_to
        if f["kind"] == "sin_registro":
            cnt["sin_registro_python"] += 1
        good = f["has_desc"] and has_cat and has_to and f["kind"] == "excel"
        (ok4 if good else ko4).add(fid(f))
    ids = {fid(f) for f in meta}
    rules["CF-04"] = result(ids, ok4, ko4, cnt,
                            "categoria cuenta tambien 'family' del sidecar; tipo_outputs tambien el del sidecar")
    rules["CF-09"] = result({fid(f) for f in exc}, ok9, ko9)

    # CF-05
    names_by_lang = defaultdict(set)
    for f in funcs:
        names_by_lang[f["motor"]].add(f["name"])
    lang_map = {"r": "R", "julia": "J", "python": "P"}
    ok5, ko5, det5 = set(), set(), {}
    app5 = []
    for n, j in sorted(sidecars.items()):
        xll = j.get("function_name_xll")
        if not xll:
            continue
        app5.append(n)
        langs = [lang_map.get(str(x).lower(), "R") for x in (j.get("languages") or ["r"])]
        low = {x.lower() for m in names_by_lang for x in names_by_lang[m]}  # cualquier motor
        if xll.startswith("NEVEN.") or xll.lower() in low:
            ok5.add(n)
        else:
            ko5.add(n)
            det5[n] = xll
    sin_xll = sorted(n for n, j in sidecars.items() if not j.get("function_name_xll"))
    rules["CF-05"] = result(app5, ok5, ko5, dict(fantasmas={k: det5[k] for k in sorted(det5)},
                                                 sidecars_sin_function_name_xll=sin_xll,
                                                 json_invalido=bad_json))

    # CF-06
    r_names = {x.lower() for x in names_by_lang["R"]}
    ok6, ko6, det6 = set(), set(), {}
    for a, t in sorted(aliases.items()):
        if t in names_by_lang["R"]:  # sensible a mayusculas: el dispatcher usa exists()
            ok6.add(a)
        else:
            ko6.add(a)
            det6[a] = t
    solo_json = sorted(set(aliases) - set(r_table)) if r_table else []
    solo_r = sorted(set(r_table) - set(aliases)) if aliases else []
    dif = sorted(a for a in set(aliases) & set(r_table) if aliases[a] != r_table[a])
    rules["CF-06"] = result(list(aliases), ok6, ko6,
                            dict(fantasmas={k: det6[k] for k in sorted(det6)},
                                 alias_json_total=len(aliases), alias_tabla_R_total=len(r_table),
                                 solo_en_aliases_json=solo_json, solo_en_tabla_R=solo_r,
                                 destino_distinto_json_vs_R=dif))

    # CF-07, CF-08
    rf = [i for i in file_info if i["motor"] == "R"]
    ok7, ko7, ok8, ko8 = set(), set(), set(), set()
    d7 = dict(con_bom=[], con_bytes_no_ascii=[], llaves_desbalanceadas=[])
    for i in rf:
        bal = i["llaves_abre"] == i["llaves_cierra"]
        if i["bom"]:
            d7["con_bom"].append(i["file"])
        if i["bytes_no_ascii"]:
            d7["con_bytes_no_ascii"].append(i["file"])
        if not bal:
            d7["llaves_desbalanceadas"].append(f"{i['file']} ({i['llaves_abre']}/{i['llaves_cierra']})")
        (ok7 if (not i["bom"] and not i["bytes_no_ascii"] and bal) else ko7).add(i["file"])
        (ko8 if i["toplevel_library"] else ok8).add(i["file"])
    d7["solo_criterio_bom_y_llaves_cumplen"] = sum(1 for i in rf if not i["bom"] and i["llaves_abre"] == i["llaves_cierra"])
    rules["CF-07"] = result([i["file"] for i in rf], ok7, ko7, d7)
    d8 = {i["file"]: i["toplevel_library"][:3] for i in rf if i["toplevel_library"]}
    d8["_ficheros_con_library_o_require_indentado_(dentro_de_funciones, no medido como violacion)"] = sorted(
        i["file"] for i in rf if i["indented_library"])
    rules["CF-08"] = result([i["file"] for i in rf], ok8, ko8, d8)

    # CF-10
    if prod_dir and os.path.isdir(prod_dir):
        # Las funciones de usuario (usr_*, convencion del SKILL neven-crear-funcion y de listar_funciones_excel.py --usuario)
        # viven solo en produccion por diseno: CF-10 no se les aplica.
        todo_prod = [n for n in sorted(os.listdir(prod_dir))
                     if os.path.splitext(n)[1].lower() in EXTRACT and os.path.isfile(os.path.join(prod_dir, n))]
        prod_code = [n for n in todo_prod if not n.startswith(USER_FUNCTION_PREFIX)]
        ok10, ko10, drift = set(), set(), []
        for n in prod_code:
            hit = [os.path.join(d, n) for d in versioned_dirs if os.path.isfile(os.path.join(d, n))]
            if hit:
                ok10.add(n)
                if read_bytes(hit[0]) != read_bytes(os.path.join(prod_dir, n)):
                    drift.append(n)
            else:
                ko10.add(n)
        rules["CF-10"] = result(prod_code, ok10, ko10, dict(versionados_pero_difieren_de_produccion=drift,
                                                              excluidos_funciones_de_usuario_usr_=[n for n in todo_prod if n.startswith(USER_FUNCTION_PREFIX)]))
    else:
        rules["CF-10"] = result([], [], [], None, "sin directorio de produccion: no medible")

    # CF-11
    ok11, ko11 = set(), set()
    for f in exc:
        if re.search(r"(?<![A-Za-z0-9_.])" + re.escape(f["name"]) + r"(?![A-Za-z0-9_])", test_text):
            ok11.add(fid(f))
        else:
            ko11.add(fid(f))
    rules["CF-11"] = result({fid(f) for f in exc}, ok11, ko11, None,
                            "heuristica: el nombre aparece en src/tests o src/TaskPane/tests; no prueba TipoOutput=0/1")

    # CF-12
    ok12, ko12, d12 = set(), set(), {}
    for rel, hits in docs.items():
        if hits:
            ko12.add(rel)
            d12[rel] = hits
        else:
            ok12.add(rel)
    rules["CF-12"] = result(list(docs), ok12, ko12,
                            dict(coincidencias_total=sum(v["nevenx_con_nombre"] + v["function_aliases"] for v in d12.values()),
                                 por_fichero=d12))
    # CF-13
    reg = [f for f in funcs if f["kind"] in ("excel", "studio")]
    ko13, det13 = set(), {}
    for f in reg:
        for item, n in f.get("helps", []):
            if n > HELP_MAX:
                ko13.add(f"{fid(f)}:{item}")
                det13[f"{fid(f)}:{item}"] = n
    ids13 = {f"{fid(f)}:{item}" for f in reg for item, _ in f.get("helps", [])}
    rules["CF-13"] = result(ids13, ids13 - ko13, ko13, dict(caracteres=det13),
                            "limite de xlfRegister; mide literales de cadena (la barrida con Rscript cubre las dinamicas)")
    # CF-14
    f14 = [i for i in file_info if i["file"] not in CF14_HELPERS and ".Studio." not in i["file"]]
    ko14 = {i["file"] for i in f14 if i.get("graficos_prohibidos")}
    rules["CF-14"] = result([i["file"] for i in f14], {i["file"] for i in f14} - ko14, ko14,
                            dict(llamadas={i["file"]: i["graficos_prohibidos"] for i in f14 if i.get("graficos_prohibidos")}),
                            "todo grafico sale por el helper del visor; excepciones: helpers y funciones .Studio")
    # CF-15
    f15 = [i for i in file_info if i["motor"] == "J"]
    ko15 = {i["file"] for i in f15 if i.get("paquetes_no_disponibles")}
    rules["CF-15"] = result([i["file"] for i in f15], {i["file"] for i in f15} - ko15, ko15,
                            dict(paquetes={i["file"]: i["paquetes_no_disponibles"] for i in f15 if i.get("paquetes_no_disponibles")}),
                            "un using/import de un paquete ausente del entorno hace fallar la carga del fichero completo")
    # CF-16: nombre publico <MOTOR>.<PROCEDIMIENTO>
    # los alias viejos (IsLegacyAlias, macro type 0) no figuran en el Asistente: no se miden
    vis = [f for f in exc if not is_hidden_from_excel(f["motor"], f["name"]) and not is_legacy_alias(f["motor"], f["name"], legacy)]
    ko16 = {fid(f) for f in vis if not cf16_ok(f["name"])}
    ids16 = {fid(f) for f in vis}
    rules["CF-16"] = result(ids16, ids16 - ko16, ko16, None,
                            "los alias (nombre viejo) y las funciones ocultas no se miden; la lista blanca solo encoge")
    # CF-17: ayuda de las funciones visibles (el nombre viejo, alias, hereda la del destino)
    ko17, det17 = set(), {}
    ids17 = {fid(f) for f in vis}
    alias17 = [f for f in funcs if f["kind"] == "alias" and f["motor"] == "R" and not is_hidden_from_excel("R", f["name"])]
    ids17 |= {fid(f) for f in alias17}
    for f in vis + alias17:
        motivos = cf17_motivos(f)
        if motivos:
            ko17.add(fid(f))
            det17[fid(f)] = motivos
    rules["CF-17"] = result(ids17, ids17 - ko17, ko17, dict(motivos=det17),
                            "analisis estatico de lo declarado; los textos que dependen de codigo en ejecucion los mide simular_registro.py")
    # info de decisiones
    info = dict(
        D1_funciones_con_CentrarDatos=sorted({fid(f) for f in exc if any(p["name"] == "CentrarDatos" for p in f["params"])}),
        D1_funciones_con_Escala=sorted({fid(f) for f in exc if any(p["name"] == "Escala" for p in f["params"])}),
        D2_y_primero=sorted(k for k, v in sigs.items() if v["y_primero"]),
        D3_posicion_de_TipoOutput=dict(sorted(tipo_pos.items())),
        D6_nombres_con_prefijo_de_familia_o_sufijo_C=sorted(
            {fid(f) for f in exc if FAMILY_PREFIX.match(f["name"]) or f["name"].endswith(".C")}),
    )
    return rules, info, sigs


DOC_EXT = {".md", ".mdx", ".tex", ".js", ".html", ".py", ".r", ".jl", ".qmd", ".txt", ".json", ".yaml", ".yml", ".ps1"}
DOC_SKIP = {"node_modules", "Dist", "Build", "_deps", ".git", ".agents", "__pycache__", "Releases", "external"}
RE_NEVENX = re.compile(r"NEVEN\.[rjpRJP]\(\s*\"[A-Za-z_][\w.]*\"\s*,")
SELF = {"neven_lint.py", "test_neven_lint.py"}


def scan_docs(repo_root):
    out = {}
    for sub in ("docs", "Install", "libreria", "TaskPane", "startup"):
        base = os.path.join(repo_root, "src", sub)
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in DOC_SKIP]
            for fn in files:
                if fn in SELF or os.path.splitext(fn)[1].lower() not in DOC_EXT:
                    continue
                p = os.path.join(root, fn)
                try:
                    if os.path.getsize(p) > 3_000_000:
                        continue
                    t = read_text(p)
                except OSError:
                    continue
                rel = os.path.relpath(p, repo_root).replace("\\", "/")
                a = len(RE_NEVENX.findall(t))
                b = t.count("_function_aliases")
                out[rel] = dict(nevenx_con_nombre=a, function_aliases=b) if (a or b) else {}
    return out


def read_tests(repo_root):
    parts = []
    for sub in ("tests", os.path.join("TaskPane", "tests")):
        base = os.path.join(repo_root, "src", sub)
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in DOC_SKIP]
            for fn in files:
                if fn in SELF:
                    continue
                if os.path.splitext(fn)[1].lower() in (".py", ".cc", ".h", ".R"):
                    try:
                        parts.append(read_text(os.path.join(root, fn)))
                    except OSError:
                        pass
    return "\n".join(parts)


def r5_info(file_info_dirs):
    """D5: ficheros .R que usan R4XCL_Error y ficheros que ya usan #NEVEN!."""
    a, b = [], []
    for p in list_code_files(file_info_dirs):
        t = read_text(p)
        if "R4XCL_Error" in t:
            a.append(os.path.basename(p))
        if "#NEVEN!" in t:
            b.append(os.path.basename(p))
    return dict(D5_ficheros_con_R4XCL_Error=a, D5_ficheros_con_formato_NEVEN=b)


# ---------------------------------------------------------------- ejecucion
def analyze(source="repo", prod_dir=None, repo_root=REPO, with_docs=True):
    lib = os.path.join(repo_root, "src", "libreria")
    if source == "repo":
        code_dirs = [os.path.join(lib, "R"), os.path.join(lib, "JULIA"), os.path.join(lib, "PYTHON")]
        sc_dirs = [os.path.join(repo_root, "src", "Install", "functions"), os.path.join(repo_root, "src", "functions")]
        alias_path = os.path.join(repo_root, "src", "Install", "functions", "aliases.json")
        disp = os.path.join(lib, "R", "R4XCL-0-NevenX.R")
        versioned = code_dirs
        label = "repo (src/libreria + sidecars en src/Install/functions y src/functions)"
    else:
        code_dirs = sc_dirs = versioned = [source]
        alias_path = os.path.join(source, "aliases.json")
        disp = os.path.join(source, "R4XCL-0-NevenX.R")
        label = f"directorio plano {source}"
    funcs, file_info, sidecars, bad_json, aliases, r_table = collect(code_dirs, sc_dirs, alias_path, disp)
    docs = scan_docs(repo_root) if with_docs else {}
    tests = read_tests(repo_root)
    vdirs = [os.path.join(lib, "R"), os.path.join(lib, "JULIA"), os.path.join(lib, "PYTHON")]
    legacy = legacy_aliases_from_header(os.path.join(repo_root, VISIBILITY_HEADER_REL))
    rules, info, sigs = run_rules(funcs, file_info, sidecars, bad_json, aliases, r_table,
                                  prod_dir if source == "repo" else None, vdirs, tests, docs, legacy=legacy)
    if source == "repo" and legacy is not None:
        add_legacy_alias_check(rules["CF-01"], repo_root)
    info.update(r5_info(code_dirs))
    conteo = defaultdict(lambda: defaultdict(int))
    for f in funcs:
        conteo[f["motor"]][f["kind"]] += 1
    return dict(
        fuente=label,
        conteo_funciones={m: dict(v) for m, v in conteo.items()},
        ficheros_codigo=len(file_info),
        sidecars=len(sidecars),
        aliases=len(aliases),
        reglas=rules,
        decisiones=info,
        firmas={k: dict(v) for k, v in sigs.items()},
    )


def render_md(res, prod=None):
    L = ["# Linea base del lint de conformidad (CF-01..CF-17), modo informe", ""]
    L.append(f"Fuente: {res['fuente']}. Generado por `src/scripts/neven_lint.py`. No falla: solo informa.")
    L.append("")
    L.append("Firma estandar (D1-D3): " + ", ".join(f"{i + 1} {s}" for i, s in enumerate(STD)) + "; extras desde la posicion 8.")
    L.append("")
    L.append("## Conteo de funciones por motor y tipo")
    L.append("")
    for m, d in sorted(res["conteo_funciones"].items()):
        L.append(f"- {m}: " + ", ".join(f"{k}={v}" for k, v in sorted(d.items())))
    L.append(f"- Ficheros de codigo: {res['ficheros_codigo']}; sidecars: {res['sidecars']}; aliases (aliases.json): {res['aliases']}")
    L.append("")
    L.append("## Resumen por regla")
    L.append("")
    head = "| Regla | Descripcion | Aplicables | Cumplen | No cumplen |"
    sep = "|---|---|---|---|---|"
    if prod:
        head += " Produccion: aplicables | cumplen | no cumplen |"
        sep += "---|---|---|"
    L += [head, sep]
    for k in sorted(res["reglas"]):
        r = res["reglas"][k]
        row = f"| {k} | {RULES[k]} | {r['aplicables']} | {r['cumplen']} | {r['no_cumplen']} |"
        if prod:
            p = prod["reglas"][k]
            row += f" {p['aplicables']} | {p['cumplen']} | {p['no_cumplen']} |"
        L.append(row)
    L.append("")
    r5 = res["reglas"]["CF-05"]["detalle"]["fantasmas"]
    r6 = res["reglas"]["CF-06"]["detalle"]["fantasmas"]
    L.append(f"## Sidecars fantasma (CF-05): {len(r5)}")
    L.append("")
    L += [f"- `{k}` -> function_name_xll `{v}`" for k, v in r5.items()] or ["- ninguno"]
    L.append("")
    L.append(f"## Aliases fantasma (CF-06): {len(r6)}")
    L.append("")
    L += [f"- `{k}` -> `{v}`" for k, v in r6.items()] or ["- ninguno"]
    L.append("")
    for k in sorted(res["reglas"]):
        r = res["reglas"][k]
        L.append(f"## {k}: {RULES[k]}")
        L.append("")
        L.append(f"Aplicables {r['aplicables']}; cumplen {r['cumplen']}; no cumplen {r['no_cumplen']}.")
        if r.get("nota"):
            L.append(f"Nota: {r['nota']}")
        L.append("")
        if k == "CF-12":
            d = r["detalle"]
            L.append(f"Coincidencias totales: {d['coincidencias_total']}.")
            for rel, h in sorted(d["por_fichero"].items()):
                L.append(f"- {rel}: NEVEN.x(\"Nombre\",...) {h['nevenx_con_nombre']}, _function_aliases {h['function_aliases']}")
            L.append("")
            continue
        if k in ("CF-02", "CF-03"):
            d = res["reglas"][k]["detalle"]
            for kk, vv in d.items():
                if kk == "por_funcion":
                    continue
                if isinstance(vv, dict):
                    L.append(f"- {kk}:")
                    for a, b in vv.items():
                        L.append(f"  - {a}: " + (", ".join(b) if isinstance(b, list) else str(b)))
            L.append("")
        elif r.get("detalle") and k not in ("CF-05", "CF-06"):
            L.append("Detalle: `" + json.dumps(r["detalle"], ensure_ascii=False)[:1500] + "`")
            L.append("")
        elif k == "CF-06":
            d = r["detalle"]
            L.append(f"Totales: aliases.json {d['alias_json_total']}, tabla R {d['alias_tabla_R_total']}; "
                     f"solo en JSON: {d['solo_en_aliases_json']}; solo en tabla R: {d['solo_en_tabla_R']}; "
                     f"destino distinto: {d['destino_distinto_json_vs_R']}")
            L.append("")
        elif k == "CF-05":
            d = r["detalle"]
            L.append(f"Sidecars sin function_name_xll (solo Studio/DataLab): {d['sidecars_sin_function_name_xll']}; "
                     f"JSON invalido: {d['json_invalido']}")
            L.append("")
        L.append("Cumplen: " + (", ".join(f"`{x}`" for x in r["lista_cumplen"]) or "ninguno"))
        L.append("")
        L.append("No cumplen: " + (", ".join(f"`{x}`" for x in r["lista_no_cumplen"]) or "ninguno"))
        L.append("")
    L.append("## Indicadores por decision (D1-D6)")
    L.append("")
    for k, v in res["decisiones"].items():
        if isinstance(v, dict):
            L.append(f"- {k}: {v}")
        else:
            L.append(f"- {k} ({len(v)}): " + (", ".join(f"`{x}`" for x in v) or "ninguno"))
    L.append("")
    L.append("D4 (encabezado en la primera fila) no es medible por analisis estatico; se verificara con los tests dorados (CF-11).")
    L.append("")
    return "\n".join(L)


ENFORCED = ["CF-01", "CF-02", "CF-03", "CF-04", "CF-05", "CF-06", "CF-07", "CF-08", "CF-09", "CF-10", "CF-12", "CF-13", "CF-14", "CF-15", "CF-16", "CF-17"]
SIN_LISTA_BLANCA = {"CF-13", "CF-14", "CF-15"}  # romper el registro hace que la funcion no exista: no admite excepciones
DEFAULT_ALLOWLIST = os.path.join(SRC, "scripts", "neven_lint_allowlist.json")


def violations(res):
    """Violaciones por regla (ids de funcion, sidecar, alias o fichero) de las reglas que se hacen cumplir."""
    return {k: sorted(res["reglas"][k]["lista_no_cumplen"]) for k in ENFORCED}


def build_allowlist(res):
    return dict(
        version=1,
        nota=("Violaciones existentes en la linea base. Una violacion fuera de esta lista hace fallar "
              "neven_lint.py --enforce. Solo debe encogerse: no se agregan entradas para funciones nuevas."),
        reglas=violations(res),
    )


def enforce(res, allowlist):
    """Devuelve (nuevas, obsoletas): violaciones no permitidas y entradas de la lista que ya cumplen."""
    allowed = allowlist.get("reglas", {})
    nuevas, obsoletas = {}, {}
    for k, cur in violations(res).items():
        ok = set() if k in SIN_LISTA_BLANCA else set(allowed.get(k, []))
        n = [x for x in cur if x not in ok]
        o = sorted(ok - set(cur))
        if n:
            nuevas[k] = n
        if o:
            obsoletas[k] = o
    return nuevas, obsoletas


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lint de conformidad al contrato unico de funciones de NEVEN (modo informe o --enforce)")
    ap.add_argument("--enforce", action="store_true",
                    help="falla (1) si hay violaciones fuera de la lista blanca")
    ap.add_argument("--allowlist", default=DEFAULT_ALLOWLIST)
    ap.add_argument("--write-allowlist", action="store_true",
                    help="genera la lista blanca desde el estado actual (linea base)")
    ap.add_argument("--prod-dir", help="directorio de produccion (p. ej. C:\\NEVEN\\functions): activa CF-10 y la columna de produccion")
    ap.add_argument("--repo-root", default=REPO)
    ap.add_argument("--out-json")
    ap.add_argument("--out-md")
    a = ap.parse_args(argv)
    try:
        res = analyze("repo", a.prod_dir, a.repo_root)
        prod = analyze(a.prod_dir, None, a.repo_root) if a.prod_dir and os.path.isdir(a.prod_dir) else None
    except Exception as e:  # pragma: no cover
        print(f"neven_lint: error interno: {e!r}", file=sys.stderr)
        return 2
    if a.write_allowlist:
        with open(a.allowlist, "w", encoding="utf-8", newline="\n") as f:
            json.dump(build_allowlist(res), f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
        print(f"neven_lint: lista blanca escrita en {a.allowlist}")
    if a.enforce:
        try:
            with open(a.allowlist, encoding="utf-8") as f:
                allow = json.load(f)
        except (OSError, ValueError) as e:
            print(f"neven_lint: no se pudo leer la lista blanca {a.allowlist}: {e}", file=sys.stderr)
            return 2
        nuevas, obsoletas = enforce(res, allow)
        for k, v in sorted(obsoletas.items()):
            print(f"neven_lint: {k}: {len(v)} entradas de la lista blanca ya cumplen (se pueden quitar)")
        if nuevas:
            for k, v in sorted(nuevas.items()):
                print(f"neven_lint: {k} ({RULES[k]}): " + ", ".join(v), file=sys.stderr)
            print("neven_lint: FALLA --enforce: violaciones nuevas fuera de la lista blanca", file=sys.stderr)
            return 1
        print("neven_lint: --enforce OK, sin violaciones nuevas")
        return 0
    md = render_md(res, prod)
    payload = dict(modo="informe", repositorio=res, produccion=prod)
    if a.out_json:
        os.makedirs(os.path.dirname(os.path.abspath(a.out_json)), exist_ok=True)
        with open(a.out_json, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1, sort_keys=True)
    if a.out_md:
        os.makedirs(os.path.dirname(os.path.abspath(a.out_md)), exist_ok=True)
        with open(a.out_md, "w", encoding="utf-8") as f:
            f.write(md)
    if not a.out_md:
        sys.stdout.buffer.write(md.encode("utf-8", errors="replace") + b"\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
