#!/usr/bin/env python3
"""Lista las funciones que NEVEN registra en Excel, por motor, con su estado.

Reusa los parsers de neven_lint.py (R, Julia, Python) y las reglas de ocultacion
de src/Core/include/excel_visibility.h (se leen del header; si el arbol no lo
tiene, p. ej. e14844f, se aplican solo los filtros que ya existian en
excel_api_functions.cc).

Estados: nuevo (nombre vigente), viejo (alias de un nombre nuevo, o nombre de
IsLegacyAlias), viejo-no-registrado (alias Python que no se registra), oculto (no
aparece en Excel pero sigue invocable por nombre), no-registrado (Python sin
register_function).

macro_type: tipo que el XLL pasa a xlfRegister para las registradas: 1 (en el
Asistente de funciones) o 0 (nombre viejo de IsLegacyAlias: invocable desde la
celda, fuera del Asistente). None si no se registra.

Funciones de usuario: --usuario DIR (repetible) busca recursivamente los archivos usr_*.R, usr_*.jl y usr_*.py
(la convencion del SKILL neven-crear-funcion, que despliega en C:\\NEVEN\\functions). Esas funciones se listan con
origen "usuario" y se cuentan aparte: los conteos por motor y los totales siguen siendo solo los de la biblioteca de
NEVEN; las de usuario van en usuario_visibles_en_asistente y total_visibles_con_usuario. Una funcion de usuario cuyo
nombre ya existe en la biblioteca no se repite.
Uso: python listar_funciones_excel.py --repo-root . [--out DIR] [--usuario DIR ...]
Escribe DIR/registro_final.md y DIR/registro_final.json si se da --out.
"""
import argparse
import ast
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neven_lint  # noqa: E402

HEADER_REL = os.path.join("src", "Core", "include", "excel_visibility.h")
# Filtros que excel_api_functions.cc ya aplicaba antes de excel_visibility.h (e14844f).
LEGACY_RULES = dict(
    contains=["R4XCL_INT"],
    names=["BERT.graphics.device", "NEVEN.last.plot", "Extraer_outputs", "AD_plot_rolcor_estim_heatmap"],
    prefixes=[".neven_", "_neven_"],
    suffixes=[],
    underscore=True,
    names_p=[],
    prefixes_p=[],
)


# Funciones de R4XCL-0-*.R (archivos que el lint trata como internos) que el XLL registra en Excel de todos modos y que
# el lint no reconoce por si mismo. Vacio desde que R.Referencias (antes UT_Referencias, con prefijo de familia) esta en
# neven_lint.R_REGISTERED_ZERO_FILE: ya se lista como funcion de la biblioteca y UT_Referencias como su alias oculto.
INTERNAS_REGISTRADAS = set()
def parse_header_rules(header_path):
    """Extrae las reglas de IsHiddenFromExcel del header C++. None si no existe."""
    if not os.path.isfile(header_path):
        return None
    text = open(header_path, encoding="utf-8", errors="replace").read()
    m = re.search(r"inline bool IsHiddenFromExcel\([^)]*\)\s*\{", text)
    if not m:
        raise ValueError("IsHiddenFromExcel no encontrada en " + header_path)
    depth, i = 1, m.end()
    while depth and i < len(text):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    body = text[m.end():i - 1]
    k = body.find('if (prefix == "P")')
    general, pblock = (body, "") if k < 0 else (body[:k], body[k:])

    def grab(src):
        return dict(
            contains=re.findall(r'name\.find\("([^"]+)"\)', src),
            names=re.findall(r'name == "([^"]+)"', src),
            prefixes=re.findall(r'StartsWith\(name, "([^"]+)"\)', src),
            suffixes=re.findall(r'EndsWith\(name, "([^"]+)"\)', src),
            underscore="name[0] == '_'" in src,
        )

    g, p = grab(general), grab(pblock)
    return dict(contains=g["contains"], names=g["names"], prefixes=g["prefixes"], suffixes=g["suffixes"],
                underscore=g["underscore"], names_p=p["names"], prefixes_p=p["prefixes"])


def parse_legacy_aliases(header_path):
    """{motor: set} de IsLegacyAlias del header; None si el arbol no la tiene (base anterior)."""
    return neven_lint.legacy_aliases_from_header(header_path)


def is_hidden(rules, motor, name):
    if not name:
        return True
    if any(c in name for c in rules["contains"]) or name in rules["names"]:
        return True
    if any(name.startswith(x) for x in rules["prefixes"]) or any(name.endswith(x) for x in rules["suffixes"]):
        return True
    if rules["underscore"] and name[0] == "_":
        return True
    if motor == "P" and (name in rules["names_p"] or any(name.startswith(x) for x in rules["prefixes_p"])):
        return True
    return False


def case_collisions(names):
    """Nombres (misma grafia por motor) que Excel no puede registrar por chocar solo en mayusculas.
    Igual que ComputeHiddenFlags: se registra el de inicial mayuscula, o el primero si ninguno la tiene."""
    groups = {}
    for n in names:
        groups.setdefault(n.lower(), []).append(n)
    hidden = set()
    for grp in groups.values():
        uniq = list(dict.fromkeys(grp))
        if len(uniq) < 2:
            continue
        keep = next((n for n in uniq if n[:1].isupper()), uniq[0])
        hidden.update(n for n in uniq if n != keep)
    return hidden


def _decode_u(s):
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)


def r_categories(lib):
    cats = {}
    for fn in sorted(os.listdir(lib)):
        if not fn.lower().endswith(".r"):
            continue
        text = neven_lint.read_text(os.path.join(lib, fn))
        for m in re.finditer(r'attr\(\s*`?([A-Za-z.][A-Za-z0-9._]*)`?\s*,\s*"category"\s*\)\s*<-\s*"([^"]*)"', text):
            cats[m.group(1)] = _decode_u(m.group(2))
    return cats


def jl_categories(lib):
    cats = {}
    path = os.path.join(lib, "J4XCL-0-Categorias.jl")
    if os.path.isfile(path):
        for m in re.finditer(r'"([^"]+)"\s*=>\s*"([^"]*)"', neven_lint.read_text(path)):
            cats[m.group(1)] = _decode_u(m.group(2))
    return cats


def jl_alias_targets(lib):
    """Destino de los alias Julia de una linea: `Viejo(a...) = Nuevo(a...)` o `@neven_alias Viejo Nuevo`."""
    out = {}
    for fn in sorted(os.listdir(lib)):
        if fn.lower().endswith(".jl"):
            for m in re.finditer(r"^([A-Za-z_][A-Za-z0-9_!]*)\([^()]*\.\.\.\)\s*=\s*([A-Za-z_][A-Za-z0-9_!]*)\(",
                                 neven_lint.read_text(os.path.join(lib, fn)), re.M):
                out[m.group(1)] = m.group(2)
            for m in re.finditer(r"^@neven_alias\s+([A-Za-z_][A-Za-z0-9_!]*)\s+([A-Za-z_][A-Za-z0-9_!]*)",
                                 neven_lint.read_text(os.path.join(lib, fn)), re.M):
                out[m.group(1)] = m.group(2)
    return out


def py_categories(lib):
    cats = {}
    for fn in sorted(os.listdir(lib)):
        if not fn.lower().endswith(".py"):
            continue
        try:
            tree = ast.parse(neven_lint.read_text(os.path.join(lib, fn)))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                f = node.func
                name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
                a = node.args
                if name == "register_function" and len(a) > 2 and isinstance(a[0], ast.Constant) \
                        and isinstance(a[2], ast.Constant) and isinstance(a[2].value, str):
                    cats[a[0].value] = a[2].value
    return cats


def user_functions(user_dirs):
    """Funciones publicas de los archivos usr_* de user_dirs: [{motor, name, file, path}], sin repetir (motor, nombre)."""
    out, seen = [], set()
    for d in user_dirs:
        for root, _dirs, files in os.walk(d):
            for fn in sorted(files):
                ext = os.path.splitext(fn)[1].lower()
                if not fn.startswith(neven_lint.USER_FUNCTION_PREFIX) or ext not in neven_lint.EXTRACT:
                    continue
                motor, extract = neven_lint.EXTRACT[ext]
                path = os.path.join(root, fn)
                for f in extract(path):
                    if f["kind"] in ("interna", "alias", "studio") or (motor, f["name"]) in seen:
                        continue
                    seen.add((motor, f["name"]))
                    out.append(dict(motor=motor, name=f["name"], file=fn, path=path))
    return out
def build_registry(repo_root, user_dirs=()):
    lib = os.path.join(repo_root, "src", "libreria")
    rules = parse_header_rules(os.path.join(repo_root, HEADER_REL))
    fuente_reglas = "excel_visibility.h" if rules else "filtros previos de excel_api_functions.cc (sin header)"
    rules = rules or LEGACY_RULES
    legacy = parse_legacy_aliases(os.path.join(repo_root, HEADER_REL))
    code_dirs = [os.path.join(lib, "R"), os.path.join(lib, "JULIA"), os.path.join(lib, "PYTHON")]
    funcs = []
    for p in neven_lint.list_code_files(code_dirs):
        motor, fn = neven_lint.EXTRACT[os.path.splitext(p)[1].lower()]
        funcs.extend(fn(p))
    jl_targets = jl_alias_targets(code_dirs[1])
    cats = {"R": r_categories(code_dirs[0]), "J": jl_categories(code_dirs[1]), "P": py_categories(code_dirs[2])}
    rows, internas = [], {"R": 0, "J": 0, "P": 0}
    seen = set()
    for f in funcs:
        motor, name, kind = f["motor"], f["name"], f["kind"]
        if kind == "interna" and (motor, name) in INTERNAS_REGISTRADAS:
            kind = "excel"
        if kind == "interna" or name == "<error de sintaxis>":
            internas[motor] += 1
            continue
        if (motor, name) in seen:  # misma funcion definida en varios ficheros: una sola entrada
            continue
        seen.add((motor, name))
        target = f.get("target") or (jl_targets.get(name) if motor == "J" and kind == "alias" else None)
        cat = cats[motor].get(name) or (cats[motor].get(target) if target else None) or ""
        if motor == "J" and not cat:
            cat = "Julia"  # defecto de NEVEN.ListFunctions
        rows.append(dict(motor=motor, nombre=name, excel=f"{motor}.{name}", archivo=f["file"], tipo=kind,
                         alias_de=target, categoria=cat, estado=None, origen="biblioteca"))
    for motor in ("R", "J", "P"):
        mrows = [r for r in rows if r["motor"] == motor]
        vis = []
        for r in mrows:
            if r["tipo"] == "sin_registro" or (r["tipo"] == "alias" and motor == "P" and not _py_registered(funcs, r)):
                r["estado"] = "viejo-no-registrado" if r["tipo"] == "alias" else "no-registrado"
            elif is_hidden(rules, motor, r["nombre"]):
                r["estado"] = "oculto"
            else:
                vis.append(r)
        hidden_case = case_collisions([r["nombre"] for r in vis]) if fuente_reglas == "excel_visibility.h" else set()
        for r in vis:
            if r["nombre"] in hidden_case:
                r["estado"] = "oculto"
            else:
                old = r["tipo"] == "alias" or (legacy is not None and r["nombre"] in legacy[motor])
                r["estado"] = "viejo" if old else "nuevo"
        for r in mrows:
            r["macro_type"] = None
            if r["estado"] in ("nuevo", "viejo"):
                r["macro_type"] = 0 if legacy is not None and r["nombre"] in legacy[motor] else 1
    conteo = {}
    for motor in ("R", "J", "P"):
        c = {}
        for r in rows:
            if r["motor"] == motor:
                c[r["estado"]] = c.get(r["estado"], 0) + 1
        c["registradas_en_excel"] = c.get("nuevo", 0) + c.get("viejo", 0)
        c["visibles_en_asistente"] = sum(1 for r in rows if r["motor"] == motor and r["macro_type"] == 1)
        c["alias_ocultos_macro0"] = sum(1 for r in rows if r["motor"] == motor and r["macro_type"] == 0)
        c["internas_no_listadas"] = internas[motor]
        conteo[motor] = c
    conteo["total_registradas_en_excel"] = sum(conteo[m]["registradas_en_excel"] for m in ("R", "J", "P"))
    conteo["total_visibles_en_asistente"] = sum(conteo[m]["visibles_en_asistente"] for m in ("R", "J", "P"))
    conteo["total_alias_ocultos_macro0"] = sum(conteo[m]["alias_ocultos_macro0"] for m in ("R", "J", "P"))
    lib_names = {(r["motor"], r["nombre"]) for r in rows}
    for u in user_functions(user_dirs):
        if (u["motor"], u["name"]) in lib_names:
            continue
        hidden = is_hidden(rules, u["motor"], u["name"])
        rows.append(dict(motor=u["motor"], nombre=u["name"], excel=f"{u['motor']}.{u['name']}", archivo=u["file"],
                         tipo="excel", alias_de=None, categoria=cats[u["motor"]].get(u["name"]) or "", origen="usuario",
                         estado="oculto" if hidden else "nuevo", macro_type=None if hidden else 1))
    rows.sort(key=lambda r: (r["motor"], r["nombre"].lower(), r["nombre"]))
    for motor in ("R", "J", "P"):
        conteo[motor]["usuario_visibles_en_asistente"] = sum(
            1 for r in rows if r["motor"] == motor and r["origen"] == "usuario" and r["macro_type"] == 1)
    conteo["total_usuario_visibles"] = sum(conteo[m]["usuario_visibles_en_asistente"] for m in ("R", "J", "P"))
    conteo["total_visibles_con_usuario"] = conteo["total_visibles_en_asistente"] + conteo["total_usuario_visibles"]
    return dict(reglas_ocultacion=fuente_reglas, alias_ocultos=legacy is not None, conteo=conteo, funciones=rows,
                lista_alias={m: sorted(v) for m, v in legacy.items()} if legacy is not None else None)


def verificar_alias(reg):
    """Errores de la lista IsLegacyAlias frente al registro. Cada error: {id, motivo}.

    - nombre_final_en_lista: un nombre del catalogo final (estado nuevo de codigo, o destino de un alias)
      esta en la lista y quedaria fuera del Asistente;
    - alias_con_macro_1: un alias registrado no esta en la lista (se veria en el Asistente);
    - en_lista_sin_alias: un nombre de la lista no es un alias registrado ni un extra documentado
      (neven_lint.LEGACY_EXTRAS).
    Sin lista (arbol sin IsLegacyAlias) devuelve [].
    """
    lista = reg.get("lista_alias")
    if lista is None:
        return []
    errores = []
    filas = {(r["motor"], r["nombre"]): r for r in reg["funciones"]}
    destinos = {(r["motor"], r["alias_de"]) for r in reg["funciones"] if r["tipo"] == "alias" and r["alias_de"]}
    for motor in ("R", "J", "P"):
        for name in lista.get(motor, []):
            key = (motor, name)
            r = filas.get(key)
            extra = key in neven_lint.LEGACY_EXTRAS
            if key in destinos and not extra:
                errores.append(dict(id=f"{motor}:{name}", motivo="nombre_final_en_lista (destino de un alias)"))
            elif r is not None and r["tipo"] != "alias" and not extra:
                errores.append(dict(id=f"{motor}:{name}", motivo="nombre_final_en_lista"))
            elif r is None or r["estado"] not in ("nuevo", "viejo"):
                errores.append(dict(id=f"{motor}:{name}", motivo="en_lista_sin_alias (no se registra en Excel)"))
    for r in reg["funciones"]:
        if r["tipo"] == "alias" and r["estado"] == "viejo" and r["macro_type"] != 0:
            errores.append(dict(id=f"{r['motor']}:{r['nombre']}", motivo="alias_con_macro_1"))
    return errores


def verificar_nombres_visibles(reg):
    """CF-16 aplicada al registro: ninguna funcion visible en el Asistente (macro type 1) puede llevar prefijo de
    familia (neven_lint.FAMILY_PREFIXES), sufijo .C/.D/.Studio/_Studio ni inicial en minuscula (patron
    neven_lint.NAME_PATTERN). Un nombre viejo que queda fuera de IsLegacyAlias aparece aqui. Devuelve [{id, motivo}]."""
    errores = []
    for r in reg["funciones"]:
        if r.get("macro_type") != 1 or (r["motor"], r["nombre"]) in INTERNAS_REGISTRADAS:
            continue
        n = r["nombre"]
        if n.startswith(neven_lint.FAMILY_PREFIXES):
            motivo = "prefijo_de_familia"
        elif n.endswith((".C", ".D", ".Studio", "_Studio")):
            motivo = "sufijo"
        elif not neven_lint.cf16_ok(n):
            motivo = "inicial_en_minuscula" if n[:1].islower() else "patron_motor_procedimiento"
        else:
            continue
        errores.append(dict(id=f"{r['motor']}:{n}", motivo=motivo))
    return errores
def _py_registered(funcs, row):
    return any(f["motor"] == "P" and f["name"] == row["nombre"] and f.get("registered") for f in funcs)


def render_md(reg):
    out = ["# Registro final de funciones en Excel", "",
           f"Reglas de ocultacion: {reg['reglas_ocultacion']}.", "",
           "| Motor | nuevo | viejo (alias) | oculto | no registrado | internas no listadas | Registradas en Excel "
           "| Visibles en el Asistente (macro 1) | Alias ocultos (macro 0) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for m in ("R", "J", "P"):
        c = reg["conteo"][m]
        nr = c.get("no-registrado", 0) + c.get("viejo-no-registrado", 0)
        out.append(f"| {m} | {c.get('nuevo', 0)} | {c.get('viejo', 0)} | {c.get('oculto', 0)} | {nr} | "
                   f"{c['internas_no_listadas']} | {c['registradas_en_excel']} | {c['visibles_en_asistente']} | "
                   f"{c['alias_ocultos_macro0']} |")
    out += ["", f"Total registradas en Excel: {reg['conteo']['total_registradas_en_excel']} "
                f"(visibles en el Asistente: {reg['conteo']['total_visibles_en_asistente']}; "
                f"alias ocultos con macro type 0: {reg['conteo']['total_alias_ocultos_macro0']}). "
                f"Funciones de usuario visibles (columna Origen = usuario, no incluidas en las cifras anteriores): "
                f"{reg['conteo']['total_usuario_visibles']}; visibles con las de usuario: "
                f"{reg['conteo']['total_visibles_con_usuario']}.", ""]
    for m in ("R", "J", "P"):
        out += [f"## Motor {m} ({reg['conteo'][m]['registradas_en_excel']} registradas)", "",
                "| Funcion en Excel | Origen | Estado | Macro | Alias de | Categoria | Archivo |", "|---|---|---|---|---|---|---|"]
        for r in reg["funciones"]:
            if r["motor"] == m:
                mt = "" if r["macro_type"] is None else r["macro_type"]
                out.append(f"| {r['excel']} | {r['origen']} | {r['estado']} | {mt} | {r['alias_de'] or ''} | {r['categoria']} | "
                           f"{r['archivo']} |")
        out.append("")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lista de funciones registradas en Excel por motor")
    ap.add_argument("--repo-root", default=neven_lint.REPO)
    ap.add_argument("--out", help="directorio donde escribir registro_final.md y registro_final.json")
    ap.add_argument("--usuario", action="append", default=[], metavar="DIR",
                    help="directorio con funciones de usuario (archivos usr_*); repetible. Se marcan origen=usuario")
    a = ap.parse_args(argv)
    reg = build_registry(os.path.abspath(a.repo_root), [os.path.abspath(d) for d in a.usuario])
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "registro_final.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(reg, f, ensure_ascii=False, indent=1, sort_keys=True)
        with open(os.path.join(a.out, "registro_final.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(render_md(reg))
    c = reg["conteo"]
    print("reglas:", reg["reglas_ocultacion"])
    for m in ("R", "J", "P"):
        print(m, json.dumps(c[m], sort_keys=True))
    print("total registradas en Excel:", c["total_registradas_en_excel"],
          "| visibles en el Asistente:", c["total_visibles_en_asistente"],
          "| alias ocultos (macro type 0):", c["total_alias_ocultos_macro0"])
    if a.usuario:
        print("funciones de usuario visibles:", c["total_usuario_visibles"],
              "| visibles con las de usuario:", c["total_visibles_con_usuario"])
    errores = verificar_alias(reg)
    for e in errores:
        print("ERROR lista IsLegacyAlias:", e["id"], e["motivo"], file=sys.stderr)
    nombres = verificar_nombres_visibles(reg)
    for e in nombres:
        print("ERROR nombre visible en el Asistente (CF-16):", e["id"], e["motivo"], file=sys.stderr)
    return 1 if (errores or nombres) else 0


if __name__ == "__main__":
    sys.exit(main())
