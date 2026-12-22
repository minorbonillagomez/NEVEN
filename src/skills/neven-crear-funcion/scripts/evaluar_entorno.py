#!/usr/bin/env python3
"""Evalua el entorno de NEVEN antes de escribir una funcion nueva (solo lectura).

Responde: que motores usa NEVEN en esta maquina (R, Julia, Python), que version tienen,
y, para cada paquete pedido, si esta instalado y como se puede usar. En Julia informa el estado
(stdlib, instalado o ausente; "imagen" solo si existe neven_julia.dll) y la version, con el mismo entorno que ControlJulia.

Uso:
    python evaluar_entorno.py --paquetes R:MASS,car J:DataFrames P:numpy
    python evaluar_entorno.py                       # solo motores y restricciones

Salida: JSON en stdout. Codigo de salida 0 siempre que el script corra; la decision
(usar, instalar con confirmacion, alternativa, detenerse) la toma quien lo lee con
references/librerias.md.

Garantias: no escribe nada, no usa la red, no instala nada. Del archivo neven-config.json
lee solo NEVEN.functionsDirectory y NEVEN.<Motor>.home; descarta el resto (perfiles de IA,
conexiones y otras credenciales no se leen ni se imprimen).
Solo biblioteca estandar de Python 3.8+.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "vendor"))
try:  # lista de CF-15 del lint (biblioteca de NEVEN); para funciones de usuario manda el estado de cada paquete
    import neven_lint
    JL_PERMITIDOS = sorted(neven_lint.JL_PAQUETES_PERMITIDOS)
    JL_STDLIB = set(neven_lint.JL_STDLIB)
except Exception:  # pragma: no cover - respaldo si falta el vendor
    JL_PERMITIDOS = sorted({"Statistics", "LinearAlgebra", "Random", "Dates", "Printf", "DataFrames",
                            "Distributions", "CairoMakie", "ColorSchemes", "Colors",
                            "NEVEN", "Base", "Core", "Main"})
    JL_STDLIB = {"Statistics", "LinearAlgebra", "Random", "Dates", "Printf"}

NOMBRE_R = re.compile(r"^[A-Za-z][A-Za-z0-9.]*$")
NOMBRE_JL = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
NOMBRE_PY = re.compile(r"^[A-Za-z_][A-Za-z0-9_.\-]*$")  # nombre de modulo o de distribucion pip
MAX_INVENTARIO = 2000  # tope de paquetes listados por motor; si hay mas se informa truncado
def cerrar_inventario(info, filas):
    """filas: [(nombre, version, origen)]. Deja inventario ordenado, total real y bandera truncado."""
    filas = sorted(set(filas), key=lambda f: (f[0].lower(), f[2]))
    info["total"] = len(filas)
    info["truncado"] = len(filas) > MAX_INVENTARIO
    info["inventario"] = [{"nombre": n, "version": v or None, "origen": o} for n, v, o in filas[:MAX_INVENTARIO]]


def leer_config(base):
    """Lee solo functionsDirectory y los home de cada motor."""
    ruta = os.path.join(base, "neven-config.json")
    salida = {"functionsDirectory": os.path.join(base, "functions"), "R": "", "Julia": "", "Python": ""}
    try:
        with open(ruta, encoding="utf-8-sig") as f:
            nodo = json.load(f).get("NEVEN", {})
    except (OSError, ValueError):
        return salida, "no se pudo leer neven-config.json (se usan valores por defecto)"
    if isinstance(nodo.get("functionsDirectory"), str) and nodo["functionsDirectory"]:
        salida["functionsDirectory"] = nodo["functionsDirectory"]
    for m in ("R", "Julia", "Python"):
        h = nodo.get(m, {}).get("home") if isinstance(nodo.get(m), dict) else ""
        salida[m] = h if isinstance(h, str) else ""
    return salida, None


def ejecutar(cmd, timeout=120):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)
    return p.returncode, p.stdout.decode("utf-8", errors="replace"), p.stderr.decode("utf-8", errors="replace")


# ---------------------------------------------------------------- R
def buscar_r(base, cfg):
    """Ruta de Rscript.exe del R que usa NEVEN. Devuelve (ruta, como_se_encontro)."""
    log = os.path.join(base, "neven.log")
    try:
        with open(log, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 5 * 1024 * 1024))
            texto = f.read().decode("utf-8", errors="replace")
        ult = re.findall(r'ControlR\.exe"? -p \S+ -r "([^"]+)"', texto)
        if ult:
            for sub in ("bin", os.path.join("bin", "x64")):
                r = os.path.join(ult[-1], sub, "Rscript.exe")
                if os.path.isfile(r):
                    return r, "ultima linea 'ControlR.exe ... -r' de neven.log"
    except OSError:
        pass
    if cfg["R"]:
        r = os.path.join(cfg["R"], "bin", "Rscript.exe")
        if os.path.isfile(r):
            return r, "NEVEN.R.home de neven-config.json"
    cand = sorted(glob.glob(r"C:\Program Files\R\R-*\bin\Rscript.exe"))
    if cand:
        return cand[-1], "mayor R-* en C:\\Program Files\\R (respaldo, no confirmado por neven.log)"
    r = shutil.which("Rscript")
    return (r, "Rscript del PATH (respaldo)") if r else (None, "no se encontro Rscript")


def evaluar_r(exe, paquetes):
    info = {"ejecutable": exe, "version": None, "bibliotecas": [], "paquetes": {}, "inventario": [], "total": 0,
            "truncado": False}
    if not exe:
        return info
    codigo = ("cat('VERSION', R.version.string, '\\n'); for (l in .libPaths()) cat('LIB', l, '\\n'); "
              "for (p in commandArgs(TRUE)) { ok <- requireNamespace(p, quietly = TRUE); "
              "cat('PKG', p, ok, if (ok) as.character(packageVersion(p)) else '-', '\\n') }; "
              "ip <- installed.packages(lib.loc = .libPaths())[, c('Package', 'Version', 'LibPath'), drop = FALSE]; "
              "for (i in seq_len(nrow(ip))) cat('INV\\t', ip[i, 1], '\\t', ip[i, 2], '\\t', ip[i, 3], '\\n', sep = '')")
    # Sin --vanilla: implica --no-environ y omite R_LIBS_USER, el usuario no veria sus paquetes (ControlR no lo usa).
    rc, out, err = ejecutar([exe, "--no-save", "--no-restore", "-e", codigo] + paquetes)
    if rc != 0:
        info["error"] = (err or out)[-400:]
        return info
    filas = []
    for ln in out.splitlines():
        t = ln.split(" ")
        if ln.startswith("INV\t"):
            f = ln.rstrip("\r").split("\t")
            if len(f) >= 4 and f[1]:
                filas.append((f[1], f[2], f[3]))
        elif ln.startswith("VERSION "):
            info["version"] = ln[8:].strip()
        elif ln.startswith("LIB "):
            info["bibliotecas"].append(ln[4:].strip())
        elif ln.startswith("PKG ") and len(t) >= 4:
            ok = t[2] == "TRUE"
            info["paquetes"][t[1]] = {"instalado": ok, "version": t[3] if ok else None,
                                      "permitido": True,
                                      "regla": "R: sin library() en el nivel superior (CF-08); usar requireNamespace dentro de la funcion",
                                      "instalar": "=R.Instalar(\"%s\") con confirmacion del usuario (CRAN)" % t[1]}
    cerrar_inventario(info, filas)
    return info


# ---------------------------------------------------------------- Julia
def buscar_julia(base, cfg):
    cand = []
    if cfg["Julia"]:
        cand.append(os.path.join(cfg["Julia"], "bin", "julia.exe"))
    for c in cand:
        if os.path.isfile(c):
            return c, "NEVEN.Julia.home de neven-config.json"
    r = shutil.which("julia")
    return (r, "julia del PATH (respaldo)") if r else (None, "no se encontro julia")


# NEVEN no requiere la imagen de Julia (neven_julia.dll): sin ella no existe el estado "imagen". Se conserva solo si el
# archivo existe en la instalacion (optimizacion opcional).
ESTADOS_JULIA = ("stdlib", "instalado", "ausente")
ESTADO_IMAGEN = "imagen"
# Modulos que siempre estan: no son paquetes que se instalen ni se carguen con Base.require.
JL_INTEGRADOS = {"Base": "stdlib", "Core": "stdlib", "Main": "stdlib", "NEVEN": "stdlib"}  # NEVEN: modulo que carga startup.jl

# Mismo entorno que ControlJulia: julia sin fijar JULIA_PROJECT, JULIA_LOAD_PATH ni JULIA_DEPOT_PATH (se hereda el del
# proceso), con -J neven_julia.dll solo si ese archivo existe. Estado de cada paquete: stdlib (carpeta Sys.STDLIB),
# instalado (el entorno lo encuentra) o ausente; "imagen" solo si existe la imagen opcional y el modulo ya esta cargado.
# La version sale del modulo cargado o del Project.toml del paquete; no se carga ningun paquete.
CODIGO_JULIA = r'''
println("V\t", VERSION)
for p in ARGS
    id = Base.identify_package(p)
    ruta = id === nothing ? nothing : Base.locate_package(id)
    std = ruta !== nothing && startswith(normpath(ruta), normpath(Sys.STDLIB))
    mods = [m for (k, m) in Base.loaded_modules if k.name == p]
    ver = ""
    if std
        ver = string(VERSION)
    elseif !isempty(mods)
        v = pkgversion(mods[1])
        v === nothing || (ver = string(v))
    elseif ruta !== nothing
        f = joinpath(dirname(dirname(ruta)), "Project.toml")
        if isfile(f)
            m = match(r"^version\s*=\s*\"([^\"]+)\""m, read(f, String))
            m === nothing || (ver = String(m.captures[1]))
        end
    end
    estado = std ? "stdlib" : !isempty(mods) ? "imagen" : id !== nothing ? "instalado" : "ausente"
    println("P\t", p, "\t", estado, "\t", ver)
end
# Inventario de solo lectura: entorno activo (Pkg.dependencies) y stdlib; no instala nada.
try
    import Pkg
    for (_, d) in Pkg.dependencies()
        d.name === nothing || println("I\t", d.name, "\t", d.version === nothing ? "" : string(d.version), "\tentorno")
    end
catch e
    println("E\t", sprint(showerror, e))
end
try
    for n in readdir(Sys.STDLIB)
        isdir(joinpath(Sys.STDLIB, n)) && println("I\t", n, "\t", VERSION, "\tstdlib")
    end
catch
end
'''


def evaluar_julia(exe, base, paquetes):
    sysimage = os.path.join(base, "neven_julia.dll")
    info = {"ejecutable": exe, "sysimage": sysimage if os.path.isfile(sysimage) else None, "version": None,
            "paquetes": {}, "permitidos_nivel_superior": JL_PERMITIDOS, "inventario": [], "total": 0, "truncado": False}
    if not exe:
        return info
    cmd = [exe] + (["-J", info["sysimage"]] if info["sysimage"] else []) + ["-e", CODIGO_JULIA] + paquetes
    rc, out, err = ejecutar(cmd, timeout=300)
    if rc != 0:
        info["error"] = (err or out)[-400:]
        return info
    filas = []
    for ln in out.splitlines():
        t = ln.rstrip("\r").split("\t")
        if t[0] == "V" and len(t) > 1:
            info["version"] = t[1].strip()
        elif t[0] == "I" and len(t) > 3 and t[1]:
            filas.append((t[1], t[2].strip(), t[3].strip()))
        elif t[0] == "E" and len(t) > 1:
            info["aviso_inventario"] = t[1][-300:]
        elif t[0] == "P" and len(t) > 2:
            nombre = t[1]
            estado = JL_INTEGRADOS.get(nombre, t[2].strip())
            if estado == ESTADO_IMAGEN and not info["sysimage"]:
                estado = "instalado"  # sin imagen no hay paquetes "de la imagen"
            if nombre in JL_STDLIB and estado in ("imagen", "instalado"):
                estado = "stdlib"  # p. ej. Statistics, que en Julia 1.12 vive en el depot y no en Sys.STDLIB
            ver = (t[3].strip() if len(t) > 3 else "") or None
            info["paquetes"][nombre] = {"estado": estado, "version": ver, "instalado": estado != "ausente",
                                        "permitido_nivel_superior": estado in ("imagen", "stdlib"),
                                        "regla": REGLA_JULIA[estado]}
    cerrar_inventario(info, filas)
    return info


REGLA_JULIA = {
    "stdlib": "Julia: biblioteca estandar; using en el nivel superior sin problema",
    "imagen": "Julia: paquete de la imagen opcional (neven_julia.dll); using en el nivel superior sin problema (carga en milisegundos)",
    "instalado": ("Julia: instalado en el entorno del usuario (no es de la stdlib); usarlo con carga perezosa "
                  "dentro de la funcion (Base.identify_package, Base.require, Base.invokelatest). Un using en el nivel "
                  "superior suma segundos a cada arranque de Excel"),
    "ausente": ("Julia: no esta instalado. El SKILL y NEVEN no instalan paquetes de Julia: la funcion usa carga perezosa y "
                "devuelve un mensaje que pide al usuario instalarlo; decirle el comando, cuanto tarda y ocupa, y que la "
                "instalacion es suya (references/librerias.md)"),
}


# ---------------------------------------------------------------- Python
def buscar_python(cfg):
    """python.exe del motor: junto a python3.dll (como package_manager.py), segun el PATH."""
    if cfg["Python"]:
        c = os.path.join(cfg["Python"], "python.exe")
        if os.path.isfile(c):
            return c, "NEVEN.Python.home de neven-config.json", True
    for d in os.environ.get("PATH", "").split(os.pathsep):
        if d and os.path.isfile(os.path.join(d, "python3.dll")) and os.path.isfile(os.path.join(d, "python.exe")):
            return os.path.join(d, "python.exe"), "python.exe junto al primer python3.dll del PATH", True
    return sys.executable, ("no se pudo resolver el interprete del motor; se uso el que ejecuta este script. "
                            "Compruebe en Excel con =P.Verificar(\"paquete\")"), False


def evaluar_python(exe, resuelto, paquetes):
    info = {"ejecutable": exe, "resuelto_como_el_motor": resuelto, "version": None, "paquetes": {}, "inventario": [],
            "total": 0, "truncado": False}
    codigo = ("import sys, importlib.util, importlib.metadata as m\n"
              "print('V\\t' + sys.version.split()[0])\n"
              "for p in sys.argv[1:]:\n"
              "    try: ok = importlib.util.find_spec(p.replace('-', '_')) is not None\n"
              "    except Exception: ok = False\n"
              "    try: v = m.version(p)\n"
              "    except Exception: v = ''\n"
              "    print('P\\t%s\\t%s\\t%s' % (p, ok, v))\n"
              "for d in m.distributions():\n"
              "    try: n = d.metadata['Name']\n"
              "    except Exception: n = None\n"
              "    q = getattr(d, '_path', None)\n"
              "    if n: print('I\\t%s\\t%s\\t%s' % (n, d.version or '', str(q.parent) if q else ''))\n")
    rc, out, err = ejecutar([exe, "-c", codigo] + paquetes)
    if rc != 0:
        info["error"] = (err or out)[-400:]
        return info
    filas = []
    for ln in out.splitlines():
        t = ln.rstrip("\r").split("\t")
        if t[0] == "V" and len(t) > 1:
            info["version"] = t[1].strip()
        elif t[0] == "I" and len(t) > 3 and t[1]:
            filas.append((t[1], t[2].strip(), t[3].strip()))
        elif t[0] == "P" and len(t) > 2:
            ok = t[2] == "True"
            info["paquetes"][t[1]] = {"instalado": ok, "version": (t[3] or None) if len(t) > 3 else None,
                                      "permitido": True,
                                      "regla": "Python: importar dentro de la funcion o con try/except; la funcion no puede fallar la carga del archivo",
                                      "instalar": "=P.Instalar(\"%s\") con confirmacion del usuario (PyPI)" % t[1]}
    cerrar_inventario(info, filas)
    return info


def parsear_paquetes(tokens):
    """['R:MASS,car', 'J:DataFrames'] -> {'R': [...], 'J': [...], 'P': [...]} validando los nombres."""
    res = {"R": [], "J": [], "P": []}
    rx = {"R": NOMBRE_R, "J": NOMBRE_JL, "P": NOMBRE_PY}
    for tok in tokens:
        if ":" not in tok:
            raise ValueError("formato esperado Motor:paquete[,paquete] (R, J o P); recibido %r" % tok)
        m, lista = tok.split(":", 1)
        m = m.upper()
        if m not in res:
            raise ValueError("motor desconocido %r (use R, J o P)" % m)
        for p in [x for x in lista.split(",") if x]:
            if not rx[m].match(p):
                raise ValueError("nombre de paquete no valido para %s: %r" % (m, p))
            res[m].append(p)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="Evalua motores y librerias de NEVEN (solo lectura)")
    ap.add_argument("--base", default=r"C:\NEVEN", help="carpeta de instalacion de NEVEN")
    ap.add_argument("--paquetes", nargs="*", default=[], help="R:MASS,car J:DataFrames P:numpy")
    a = ap.parse_args(argv)
    try:
        pk = parsear_paquetes(a.paquetes)
    except ValueError as e:
        print("evaluar_entorno: " + str(e), file=sys.stderr)
        return 2
    cfg, aviso = leer_config(a.base)
    r_exe, r_como = buscar_r(a.base, cfg)
    j_exe, j_como = buscar_julia(a.base, cfg)
    p_exe, p_como, p_ok = buscar_python(cfg)
    res = {
        "base": a.base,
        "functionsDirectory": cfg["functionsDirectory"],
        "functionsDirectory_existe": os.path.isdir(cfg["functionsDirectory"]),
        "aviso_config": aviso,
        "motores": {
            "R": dict(evaluar_r(r_exe, pk["R"]), como_se_encontro=r_como),
            "J": dict(evaluar_julia(j_exe, a.base, pk["J"]), como_se_encontro=j_como),
            "P": dict(evaluar_python(p_exe, p_ok, pk["P"]), como_se_encontro=p_como),
        },
        "restricciones": {
            "R": "ASCII sin BOM (tildes con \\uXXXX), sin library()/require() en el nivel superior (CF-07, CF-08); requireNamespace dentro de la funcion",
            "J": "using/import en el nivel superior solo de stdlib; todo otro paquete (no hay paquetes de la imagen), con carga perezosa dentro de la funcion (Base.identify_package, Base.require, Base.invokelatest); el SKILL y NEVEN no instalan paquetes de Julia (los instala el usuario); auxiliares con prefijo _",
            "P": "register_function al final; None explicito en opcionales; importar paquetes opcionales dentro de la funcion",
        },
    }
    json.dump(res, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
