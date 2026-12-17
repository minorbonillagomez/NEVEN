#!/usr/bin/env python3
"""Simula el registro de funciones en Excel (xlfRegister) sin abrir Excel.

Carga la libreria (R, Julia y Python) en cada motor sobre una copia de src/libreria, pide a cada
motor la lista de funciones como lo hace el XLL (NEVEN$list.functions, NEVEN.ListFunctions y
list_functions), se queda con las funciones visibles (las mismas reglas de ocultacion que
listar_funciones_excel.py) y aplica las reglas de texto de excel_registration_text.h, que se
comprueban primero contra los casos dorados de src/tests/data/registro_reglas.json.

Por cada funcion visible emite pxArgumentText, pxFunctionHelp y pxArgumentHelp1..n y reporta:
nombre de argumento generico, ayuda de funcion o de argumento vacia o generica, falta de relleno
en el ultimo argumento, texto de mas de 255 caracteres, mas de 16 argumentos y acentos corruptos.

Uso: python simular_registro.py [--repo-root .] [--out DIR] [--solo R,J,P] [--estricto]
Sin --estricto sale con 0 aunque haya hallazgos (informe); con --estricto sale con 1 si los hay.
Sale con 2 si un motor no se pudo ejecutar o las reglas no coinciden con los casos dorados.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import listar_funciones_excel  # noqa: E402
import neven_lint  # noqa: E402
import ortografia_ayuda  # noqa: E402

REGLAS_JSON = os.path.join(neven_lint.SRC, "tests", "data", "registro_reglas.json")
MAX_ANCHO = 255          # xlfRegister: limite de cada texto
MAX_AYUDA = 253          # ayuda de funcion y de argumento (255 menos 2 de relleno)
MAX_ARGUMENTOS = 16      # el tipo de registro fija 16 argumentos
GENERICAS = {"exported function", "exported r functions", "function", "funcion", "descripcion",
             "description", "argument", "argumento"}
MOJIBAKE = re.compile("\ufffd|[\u00c3\u00c2][^\\sA-Za-z0-9.,;:()\"']|\u00e2\u20ac|(?<=[A-Za-z])\\?(?=[a-z])")
RELLENO = "  "

JULIA_FALLBACK = r"C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32\bin\julia.exe"
SYSIMAGE = r"C:\NEVEN\neven_julia.dll"


# ---------------------------------------------------------------------------
# Reglas de texto (reflejo de Core/include/excel_registration_text.h)
# ---------------------------------------------------------------------------
def largo_ancho(texto):
    """Largo en unidades UTF-16, lo que Excel cuenta como caracteres."""
    return len(texto.encode("utf-16-le", errors="surrogatepass")) // 2


def recortar(texto, maximo):
    if largo_ancho(texto) <= maximo:
        return texto
    presupuesto, usado, fin = maximo - 3, 0, 0
    for i, ch in enumerate(texto):
        w = 2 if ord(ch) > 0xFFFF else 1
        if usado + w > presupuesto:
            break
        usado += w
        fin = i + 1
    return texto[:fin] + "..."


def una_linea(texto):
    return "".join(" " if c in "\r\n\t" else c for c in texto).strip(" ")


def ayuda_funcion(descripcion, nombre):
    s = una_linea(descripcion or "") or nombre
    return recortar(s, MAX_AYUDA)


def ayuda_argumento(descripcion, nombre):
    s = una_linea(descripcion or "") or nombre
    return recortar(s, MAX_AYUDA)


def texto_argumentos(nombres):
    out = ""
    for n in nombres:
        cand = n if not out else out + ", " + n
        if largo_ancho(cand) > MAX_ANCHO:
            break
        out = cand
    return out


def construir_textos(nombre, descripcion, nombres, descripciones):
    n = min(len(nombres), MAX_ARGUMENTOS)
    omitidos = len(nombres) - n
    nombres = list(nombres[:n])
    ayudas = [ayuda_argumento(descripciones[i] if i < len(descripciones) else "", nombres[i]) for i in range(n)]
    if ayudas:
        ayudas[-1] += RELLENO
    return dict(argumentos=texto_argumentos(nombres), ayuda_funcion=ayuda_funcion(descripcion, nombre),
                ayuda_argumentos=ayudas, omitidos=omitidos)


def verificar_casos_dorados(ruta=REGLAS_JSON):
    """Aplica las reglas a registro_reglas.json. Devuelve la lista de casos que no coinciden."""
    with open(ruta, encoding="utf-8") as fh:
        casos = json.load(fh)["casos"]
    mal = []
    for c in casos:
        t = c["tipo"]
        if t == "ayuda_funcion":
            obtenido = ayuda_funcion(c["entrada"], c["nombre"])
        elif t == "ayuda_argumento":
            obtenido = ayuda_argumento(c["entrada"], c["nombre"])
        elif t == "texto_argumentos":
            obtenido = texto_argumentos(c["nombres"])
        elif t == "completo":
            r = construir_textos(c["nombre"], c["descripcion"], c["nombres"], c["descripciones"])
            obtenido = dict(argumentos=r["argumentos"], ayuda_funcion=r["ayuda_funcion"],
                            ayuda_argumentos=r["ayuda_argumentos"], omitidos=r["omitidos"])
        else:
            mal.append((c["id"], "tipo desconocido " + t))
            continue
        if obtenido != c["esperado"]:
            mal.append((c["id"], obtenido))
    return mal


# ---------------------------------------------------------------------------
# Evaluacion de una funcion
# ---------------------------------------------------------------------------
def _generico(nombre):
    return neven_lint._p_generico(nombre)


def _es_generica(texto, nombre=None):
    t = (texto or "").strip().rstrip(".").lower()
    return t in GENERICAS or (nombre is not None and t == nombre.lower())


def evaluar(motor, nombre, descripcion, args):
    """args: lista de (nombre, ayuda). Devuelve (textos, hallazgos {motivo: detalle})."""
    nombres = [a[0] for a in args]
    descs = [a[1] or "" for a in args]
    excel = f"{motor}.{nombre}"
    textos = construir_textos(excel, descripcion, nombres, descs)
    h = {}
    gen = [n for n in nombres if _generico(n)]
    if gen:
        h["nombre_generico"] = gen
    if not (descripcion or "").strip() or _es_generica(descripcion):
        h["ayuda_funcion_vacia_o_generica"] = (descripcion or "").strip()
    vacias = [n for n, d in args if not (d or "").strip() or _es_generica(d, n)]
    if vacias:
        h["ayuda_argumento_vacia_o_generica"] = vacias
    largos = [f"pxFunctionHelp:{largo_ancho(descripcion or '')}"] if largo_ancho(descripcion or "") > MAX_ANCHO else []
    largos += [f"{n}:{largo_ancho(d or '')}" for n, d in args if largo_ancho(d or "") > MAX_ANCHO]
    if largos:
        h["texto_mayor_255"] = largos
    if len(nombres) > MAX_ARGUMENTOS:
        h["mas_de_16_argumentos"] = len(nombres)
    if textos["ayuda_argumentos"] and not textos["ayuda_argumentos"][-1].endswith(RELLENO):
        h["falta_relleno_ultimo_argumento"] = True
    todos = [descripcion or "", textos["argumentos"]] + nombres + descs
    corruptos = [t[:60] for t in todos if MOJIBAKE.search(t)]
    if corruptos:
        h["acento_corrupto"] = corruptos
    sin_tilde = sorted({f"{w}->{ok}" for t in [descripcion or ""] + descs for w, ok in ortografia_ayuda.palabras_sin_tilde(t)})
    if sin_tilde:
        h["palabra_sin_tilde"] = sin_tilde
    sin_signo = [t[:60] for t in [descripcion or ""] + descs if ortografia_ayuda.signos_sin_apertura(t)]
    if sin_signo:
        h["signo_sin_apertura"] = sin_signo
    finales = [textos["argumentos"], textos["ayuda_funcion"]] + textos["ayuda_argumentos"]
    if any(largo_ancho(t) > MAX_ANCHO for t in finales):
        h["texto_final_mayor_255"] = True
    return textos, h


# ---------------------------------------------------------------------------
# Motores
# ---------------------------------------------------------------------------
R_RUNNER = r'''
options(warn = -1)
args <- commandArgs(TRUE); dir <- args[1]; startup <- args[2]; out <- args[3]
# args[4] == "1": ControlR anterior a depuracion-2, que ignora una description de una sola cadena
legacy <- length(args) >= 4L && identical(args[4], "1")
Sys.setenv(NEVEN_HOME = dirname(dir))
jstr <- function(s) {
  s <- enc2utf8(as.character(s)); if (length(s) == 0L || is.na(s[1L])) s <- ""
  s <- iconv(s[1L], "UTF-8", "UTF-8", sub = "\ufffd")
  cp <- utf8ToInt(s); if (length(cp) == 0L) return('""')
  p <- vapply(cp, function(c) {
    if (c == 34L) "\\\"" else if (c == 92L) "\\\\" else if (c < 32L) sprintf("\\u%04x", c)
    else if (c < 127L) intToUtf8(c) else if (c < 65536L) sprintf("\\u%04x", c)
    else { d <- c - 65536L; sprintf("\\u%04x\\u%04x", 55296L + bitwShiftR(d, 10L), 56320L + bitwAnd(d, 1023L)) }
  }, "")
  paste0('"', paste(p, collapse = ""), '"')
}
errores <- character()
for (f in list.files(dir, pattern = "\\.[Rr]$", full.names = TRUE)) {
  tryCatch(suppressMessages(suppressWarnings(capture.output(source(f, local = FALSE, encoding = "UTF-8")))),
           error = function(e) errores <<- c(errores, paste0(basename(f), ": ", substr(conditionMessage(e), 1, 200))))
}
lin <- readLines(startup, encoding = "UTF-8", warn = FALSE)
fin <- grep("NEVEN R startup complete", lin, fixed = TRUE)[1L]
ex <- parse(text = lin[seq_len(fin - 1L)], keep.source = FALSE)
for (e in ex) {
  if (is.call(e) && as.character(e[[1L]])[1L] %in% c("<-", "=") &&
      grepl("^NEVEN(\\$(align\\.description|list\\.functions))?$", paste(deparse(e[[2L]]), collapse = ""))) eval(e, globalenv())
}
fl <- NEVEN$list.functions()
items <- vapply(fl, function(e) {
  an <- vapply(e$arguments, function(a) jstr(a$name), "")
  dd <- e$attributes$description
  if (legacy && !is.list(dd) && length(dd) == 1L) dd <- NULL
  ds <- vapply(dd, function(d) jstr(d), "")
  paste0('{"name":', jstr(e$name), ',"args":[', paste(an, collapse = ","), '],"description":[', paste(ds, collapse = ","),
         '],"category":', jstr(e$attributes$category), '}')
}, "")
er <- paste(vapply(errores, jstr, ""), collapse = ",")
writeLines(paste0('{"funciones":[', paste(items, collapse = ","), '],"errores_carga":[', er, ']}'), out, useBytes = TRUE)
'''

JULIA_RUNNER = r'''
fdir = ARGS[1]; startup = ARGS[2]; out = ARGS[3]
ENV["NEVEN_HOME"] = dirname(fdir)
include(startup)
function jstr(s)
    io = IOBuffer(); print(io, '"')
    for c in String(s)
        u = UInt32(c)
        if c == '"'; print(io, "\\\"")
        elseif c == '\\'; print(io, "\\\\")
        elseif u < 32 || (u >= 127 && u < 65536); print(io, "\\u", string(u, base=16, pad=4))
        elseif u >= 65536
            d = u - 0x10000
            print(io, "\\u", string(0xD800 + (d >> 10), base=16, pad=4), "\\u", string(0xDC00 + (d & 0x3FF), base=16, pad=4))
        else print(io, c) end
    end
    print(io, '"'); String(take!(io))
end
errs = String[]
for f in sort(filter(x -> endswith(x, ".jl"), readdir(fdir)), by=lowercase)
    ok = try; NEVEN.ReadScriptFile(joinpath(fdir, f)); catch e; false; end
    ok === true || push!(errs, f)
end
lst = NEVEN.ListFunctions()
items = String[]
for e in lst
    args = String[]; descs = String[]
    for a in e[4:end]
        p = split(a, '\x1f'; limit=2)
        push!(args, jstr(p[1])); push!(descs, length(p) > 1 ? jstr(p[2]) : jstr(""))
    end
    push!(items, string("{\"name\":", jstr(e[1]), ",\"args\":[", join(args, ","), "],\"description\":[", join(vcat([jstr(e[2])], descs), ","),
                        "],\"category\":", jstr(e[3]), "}"))
end
open(out, "w") do io
    print(io, "{\"funciones\":[", join(items, ","), "],\"errores_carga\":[", join(jstr.(errs), ","), "]}")
end
'''

PY_RUNNER = r'''
import sys, os, json, io, contextlib
fdir, startup, out = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, fdir)
g = {"__name__": "__main__", "__file__": startup}
src = open(startup, encoding="utf-8").read()
buf = io.StringIO()
errs = []
with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
    exec(compile(src, "startup.py", "exec"), g)
    for f in sorted(os.listdir(fdir), key=str.lower):
        if f.lower().endswith(".py"):
            if not g["read_script_file"](os.path.join(fdir, f)):
                errs.append(f)
res = []
for e in g["list_functions"]():
    args = e.get("arguments", [])
    res.append({"name": e["name"], "args": [a.get("name", "") for a in args],
                "description": [e.get("description", "")] + [a.get("description", "") for a in args],
                "category": e.get("category", "")})
json.dump({"funciones": res, "errores_carga": errs}, open(out, "w", encoding="utf-8"), ensure_ascii=True)
'''


def _buscar_rscript():
    r = shutil.which("Rscript")
    if r:
        return r
    c = sorted(glob.glob(r"C:\Program Files\R\R-*\bin\Rscript.exe"))
    return c[-1] if c else None


def _buscar_julia():
    return shutil.which("julia") or (JULIA_FALLBACK if os.path.isfile(JULIA_FALLBACK) else None)


def ejecutar_motor(motor, repo_root, trabajo, exe=None, sysimage=SYSIMAGE, timeout=900, startup_r=None, controlr_base=False):
    """Corre el motor sobre la copia de la libreria y devuelve el dict del runner."""
    src = os.path.join(repo_root, "src")
    sub = dict(R="R", J="JULIA", P="PYTHON")[motor]
    copia = os.path.join(trabajo, "libreria", sub)
    if not os.path.isdir(copia):
        shutil.copytree(os.path.join(src, "libreria", sub), copia,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    salida = os.path.join(trabajo, f"salida_{motor}.json")
    if motor == "R":
        exe = exe or _buscar_rscript()
        runner = os.path.join(trabajo, "runner.R")
        open(runner, "w", encoding="ascii", newline="\n").write(R_RUNNER)
        cmd = [exe, "--vanilla", runner, copia, startup_r or os.path.join(src, "startup", "startup.r"), salida,
               "1" if controlr_base else "0"]
    elif motor == "J":
        exe = exe or _buscar_julia()
        runner = os.path.join(trabajo, "runner.jl")
        open(runner, "w", encoding="ascii", newline="\n").write(JULIA_RUNNER)
        cmd = [exe] + (["-J", sysimage] if sysimage and os.path.isfile(sysimage) else []) + \
              [runner, copia, os.path.join(src, "startup", "startup.jl"), salida]
    else:
        exe = exe or sys.executable
        runner = os.path.join(trabajo, "runner.py")
        open(runner, "w", encoding="ascii", newline="\n").write(PY_RUNNER)
        cmd = [exe, runner, copia, os.path.join(src, "startup", "startup.py"), salida]
    if not exe:
        raise RuntimeError(f"motor {motor}: no se encontro el ejecutable")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    p = subprocess.run(cmd, capture_output=True, timeout=timeout, env=env)
    if p.returncode != 0 or not os.path.isfile(salida):
        raise RuntimeError(f"motor {motor}: fallo (codigo {p.returncode}): "
                           + (p.stderr or p.stdout).decode("utf-8", errors="replace")[-600:])
    with open(salida, encoding="utf-8") as fh:
        return json.load(fh)


def visibles(repo_root):
    """{motor: {nombre: macro_type}} de las funciones que el XLL registra en Excel (nuevo o viejo).
    macro_type 1: en el Asistente de funciones; 0: alias viejo de IsLegacyAlias, invocable pero oculto."""
    reg = listar_funciones_excel.build_registry(repo_root)
    out = {"R": {}, "J": {}, "P": {}}
    for r in reg["funciones"]:
        if r["estado"] in ("nuevo", "viejo"):
            out[r["motor"]][r["nombre"]] = r["macro_type"]
    return out


def simular(repo_root, motores=("R", "J", "P"), exes=None, sysimage=SYSIMAGE, startup_r=None, controlr_base=False):
    """Devuelve dict(motor -> dict(funciones=[...], errores_carga=[...], faltan=[...]))."""
    exes = exes or {}
    vis = visibles(repo_root)
    res = {}
    with tempfile.TemporaryDirectory(prefix="neven_simreg_") as trabajo:
        for m in motores:
            crudo = ejecutar_motor(m, repo_root, trabajo, exes.get(m), sysimage,
                                   startup_r=startup_r, controlr_base=controlr_base)
            presentes = set()
            filas = []
            for f in sorted(crudo["funciones"], key=lambda x: (x["name"].lower(), x["name"])):
                if f["name"] not in vis[m]:
                    continue
                presentes.add(f["name"])
                desc = f["description"]
                args = [(n, desc[1 + i] if 1 + i < len(desc) else "") for i, n in enumerate(f["args"])]
                textos, hall = evaluar(m, f["name"], desc[0] if desc else "", args)
                if vis[m][f["name"]] == 1:
                    # CF-16 sobre lo que el motor registra: un nombre visible en el Asistente no lleva prefijo de familia,
                    # sufijo ni minuscula inicial (los nombres viejos van como alias con macro type 0)
                    err = [e for e in listar_funciones_excel.verificar_nombres_visibles(
                        dict(funciones=[dict(motor=m, nombre=f["name"], macro_type=1)]))]
                    if err:
                        hall["nombre_visible_no_cf16"] = err[0]["motivo"]
                filas.append(dict(excel=f"{m}.{f['name']}", macro_type=vis[m][f["name"]],
                                  categoria=f.get("category", ""), n_argumentos=len(args),
                                  pxArgumentText=textos["argumentos"], pxFunctionHelp=textos["ayuda_funcion"],
                                  pxArgumentHelp=textos["ayuda_argumentos"], hallazgos=hall))
            res[m] = dict(funciones=filas, errores_carga=crudo.get("errores_carga", []),
                          faltan_en_el_motor=sorted(set(vis[m]) - presentes))
    return res


# ---------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------
def resumen(res):
    out = {}
    for m, d in res.items():
        con = [f for f in d["funciones"] if f["hallazgos"]]
        motivos = {}
        for f in con:
            for k in f["hallazgos"]:
                motivos[k] = motivos.get(k, 0) + 1
        # los alias viejos (macro type 0) se registran pero no figuran en el Asistente: no cuentan como visibles
        ocultos = sum(1 for f in d["funciones"] if f.get("macro_type", 1) == 0)
        out[m] = dict(visibles=len(d["funciones"]) - ocultos, alias_ocultos=ocultos, registradas=len(d["funciones"]),
                      con_hallazgos=len(con), sin_hallazgos=len(d["funciones"]) - len(con),
                      motivos=dict(sorted(motivos.items())), errores_carga=len(d["errores_carga"]),
                      faltan_en_el_motor=len(d["faltan_en_el_motor"]))
    return out


def render_md(res):
    L = ["# Simulacion del registro en Excel (xlfRegister)", "",
         "| Motor | Visibles (macro 1) | Alias ocultos (macro 0) | Registradas | Con hallazgos | Sin hallazgos "
         "| Errores de carga |", "|---|---|---|---|---|---|---|"]
    rs = resumen(res)
    for m, r in rs.items():
        L.append(f"| {m} | {r['visibles']} | {r['alias_ocultos']} | {r['registradas']} | {r['con_hallazgos']} | "
                 f"{r['sin_hallazgos']} | {r['errores_carga']} |")
    L.append("")
    for m, d in res.items():
        L += [f"## Motor {m}", ""]
        if d["errores_carga"]:
            L += ["Archivos con error de carga: " + ", ".join(d["errores_carga"]), ""]
        if d["faltan_en_el_motor"]:
            L += ["Registradas que el motor no lista: " + ", ".join(d["faltan_en_el_motor"]), ""]
        L += ["| Funcion | Macro | Args | pxArgumentText | pxFunctionHelp | Hallazgos |", "|---|---|---|---|---|---|"]
        for f in d["funciones"]:
            h = "; ".join(f"{k}={json.dumps(v, ensure_ascii=False)[:80]}" for k, v in f["hallazgos"].items())
            L.append("| " + " | ".join(x.replace("|", "\\|") for x in
                                       (f["excel"], str(f.get("macro_type", 1)), str(f["n_argumentos"]), f["pxArgumentText"], f["pxFunctionHelp"], h)) + " |")
        L.append("")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Simula el registro de funciones en Excel sin abrir Excel")
    ap.add_argument("--repo-root", default=neven_lint.REPO)
    ap.add_argument("--out", help="directorio donde escribir simulacion_registro.json y .md")
    ap.add_argument("--solo", default="R,J,P", help="motores a simular, p. ej. R,P")
    ap.add_argument("--rscript")
    ap.add_argument("--julia")
    ap.add_argument("--python")
    ap.add_argument("--sysimage", default=SYSIMAGE)
    ap.add_argument("--estricto", action="store_true", help="sale con 1 si hay hallazgos")
    ap.add_argument("--startup-r", help="startup.r a usar en el motor R (por defecto el del repo), p. ej. el de produccion")
    ap.add_argument("--controlr-base", action="store_true",
                    help="emula el ControlR anterior a esta rama: ignora una description de una sola cadena")
    a = ap.parse_args(argv)
    mal = verificar_casos_dorados()
    if mal:
        print("simular_registro: las reglas no coinciden con registro_reglas.json:", mal, file=sys.stderr)
        return 2
    motores = tuple(m for m in a.solo.upper().split(",") if m in ("R", "J", "P"))
    exes = {k: v for k, v in (("R", a.rscript), ("J", a.julia), ("P", a.python)) if v}
    try:
        res = simular(os.path.abspath(a.repo_root), motores, exes, a.sysimage,
                      startup_r=a.startup_r, controlr_base=a.controlr_base)
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as e:
        print(f"simular_registro: error de ejecucion: {e}", file=sys.stderr)
        return 2
    rs = resumen(res)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "simulacion_registro.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(dict(resumen=rs, motores=res), f, ensure_ascii=False, indent=1, sort_keys=True)
        with open(os.path.join(a.out, "simulacion_registro.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(render_md(res))
    for m, r in rs.items():
        print(m, json.dumps(r, ensure_ascii=False, sort_keys=True))
    hay = any(r["con_hallazgos"] for r in rs.values())
    return 1 if (hay and a.estricto) else 0


if __name__ == "__main__":
    sys.exit(main())
