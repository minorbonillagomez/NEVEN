#!/usr/bin/env python3
"""Evalua el entorno de NEVEN antes de escribir una funcion nueva (solo lectura).

Responde: que motores usa NEVEN en esta maquina (R, Julia, Python), que version tienen,
y, para cada paquete pedido, si esta instalado y si la regla del motor permite usarlo.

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
try:  # misma lista que usa la regla CF-15 del lint
    import neven_lint
    JL_PERMITIDOS = sorted(neven_lint.JL_PAQUETES_PERMITIDOS)
except Exception:  # pragma: no cover - respaldo si falta el vendor
    JL_PERMITIDOS = sorted({"Statistics", "LinearAlgebra", "Random", "Dates", "Printf", "DataFrames",
                            "Distributions", "CairoMakie", "ColorSchemes", "Colors", "PackageCompiler",
                            "Pluto", "NEVEN", "Base", "Core", "Main"})

NOMBRE_R = re.compile(r"^[A-Za-z][A-Za-z0-9.]*$")
NOMBRE_JL = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
NOMBRE_PY = re.compile(r"^[A-Za-z_][A-Za-z0-9_.\-]*$")  # nombre de modulo o de distribucion pip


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
    info = {"ejecutable": exe, "version": None, "bibliotecas": [], "paquetes": {}}
    if not exe:
        return info
    codigo = ("cat('VERSION', R.version.string, '\\n'); for (l in .libPaths()) cat('LIB', l, '\\n'); "
              "for (p in commandArgs(TRUE)) { ok <- requireNamespace(p, quietly = TRUE); "
              "cat('PKG', p, ok, if (ok) as.character(packageVersion(p)) else '-', '\\n') }")
    rc, out, err = ejecutar([exe, "--vanilla", "-e", codigo] + paquetes)
    if rc != 0:
        info["error"] = (err or out)[-400:]
        return info
    for ln in out.splitlines():
        t = ln.split(" ")
        if ln.startswith("VERSION "):
            info["version"] = ln[8:].strip()
        elif ln.startswith("LIB "):
            info["bibliotecas"].append(ln[4:].strip())
        elif ln.startswith("PKG ") and len(t) >= 4:
            ok = t[2] == "TRUE"
            info["paquetes"][t[1]] = {"instalado": ok, "version": t[3] if ok else None,
                                      "permitido": True,
                                      "regla": "R: sin library() en el nivel superior (CF-08); usar requireNamespace dentro de la funcion",
                                      "instalar": "=R.Instalar(\"%s\") con confirmacion del usuario (CRAN)" % t[1]}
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


def evaluar_julia(exe, base, paquetes):
    sysimage = os.path.join(base, "neven_julia.dll")
    info = {"ejecutable": exe, "sysimage": sysimage if os.path.isfile(sysimage) else None, "version": None,
            "paquetes": {}, "permitidos_CF15": JL_PERMITIDOS}
    if not exe:
        return info
    # Sin comillas dobles: el codigo viaja como argumento de linea de comandos.
    codigo = ("println('V', '\\t', VERSION); for p in ARGS println('P', '\\t', p, '\\t', "
              "string(Base.find_package(p) !== nothing)) end")
    cmd = [exe] + (["-J", info["sysimage"]] if info["sysimage"] else []) + ["-e", codigo] + paquetes
    rc, out, err = ejecutar(cmd, timeout=300)
    if rc != 0:
        info["error"] = (err or out)[-400:]
        return info
    for ln in out.splitlines():
        t = ln.split("\t")
        if t[0] == "V" and len(t) > 1:
            info["version"] = t[1].strip()
        elif t[0] == "P" and len(t) > 2:
            permitido = t[1] in JL_PERMITIDOS
            info["paquetes"][t[1]] = {
                "instalado": t[2].strip() == "true", "permitido": permitido,
                "regla": ("Julia: solo stdlib y paquetes del entorno/sysimage de ControlJulia (CF-15)"
                          if permitido else
                          "NO permitido por CF-15: un using/import fuera de esa lista hace fallar la carga del archivo; "
                          "no se instala nada en Julia desde el SKILL (J.Instalar queda fuera de alcance)")}
    return info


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
    info = {"ejecutable": exe, "resuelto_como_el_motor": resuelto, "version": None, "paquetes": {}}
    codigo = ("import sys, importlib.util, importlib.metadata as m\n"
              "print('V\\t' + sys.version.split()[0])\n"
              "for p in sys.argv[1:]:\n"
              "    try: ok = importlib.util.find_spec(p.replace('-', '_')) is not None\n"
              "    except Exception: ok = False\n"
              "    try: v = m.version(p)\n"
              "    except Exception: v = ''\n"
              "    print('P\\t%s\\t%s\\t%s' % (p, ok, v))\n")
    rc, out, err = ejecutar([exe, "-c", codigo] + paquetes)
    if rc != 0:
        info["error"] = (err or out)[-400:]
        return info
    for ln in out.splitlines():
        t = ln.split("\t")
        if t[0] == "V" and len(t) > 1:
            info["version"] = t[1].strip()
        elif t[0] == "P" and len(t) > 2:
            ok = t[2] == "True"
            info["paquetes"][t[1]] = {"instalado": ok, "version": (t[3] or None) if len(t) > 3 else None,
                                      "permitido": True,
                                      "regla": "Python: importar dentro de la funcion o con try/except; la funcion no puede fallar la carga del archivo",
                                      "instalar": "=P.Instalar(\"%s\") con confirmacion del usuario (PyPI)" % t[1]}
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
            "J": "using/import solo de stdlib, entorno y sysimage (CF-15); nada de Pkg.add desde el SKILL; auxiliares con prefijo _",
            "P": "register_function al final; None explicito en opcionales; importar paquetes opcionales dentro de la funcion",
        },
    }
    json.dump(res, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
