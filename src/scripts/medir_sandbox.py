# -*- coding: utf-8 -*-
"""medir_sandbox.py - mide cuanto codigo LEGITIMO bloquearia sandbox_guard (A-10, solo lectura).

Pasa por sandbox_guard.check_code(codigo, lenguaje) un corpus de codigo que hoy funciona y
escribe un informe Markdown con: casos por fuente, cuales se bloquean, la regla que los
bloquea y una propuesta de excepcion acotada. No modifica ningun archivo del proyecto ni de
C:\\NEVEN (solo escribe el informe indicado en --out).

Uso (desde src): python scripts/medir_sandbox.py [--out RUTA.md] [--anyplot RUTA]
"""
import argparse
import ast
import collections
import glob
import json
import os
import re
import sys

SRC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(SRC, "startup"))
sys.path.insert(0, os.path.join(SRC, "ControlPython", "startup"))
import sandbox_guard as SG  # noqa: E402

EXT_LANG = {".R": "r", ".r": "r", ".jl": "julia", ".py": "python"}
OUT_DEFECTO = r"F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\agente-skill-integracion\sandbox-medicion.md"


def _leer(p):
    with open(p, "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def corpus_ejemplos():
    out = []
    base = os.path.join(SRC, "libreria", "EJEMPLOS")
    for p in glob.glob(os.path.join(base, "**", "*"), recursive=True):
        lang = EXT_LANG.get(os.path.splitext(p)[1])
        if lang and os.path.isfile(p):
            out.append(("ejemplos", os.path.relpath(p, SRC), lang, _leer(p)))
    return out


def corpus_snippets():
    out = []
    html = _leer(os.path.join(SRC, "TaskPane", "taskpane.html"))
    js = _leer(os.path.join(SRC, "TaskPane", "taskpane.js"))
    for nombre, texto in (("taskpane.html", html), ("taskpane.js", js)):
        for lang, cod in re.findall(r"^\s*(r|python|julia):\s*'((?:[^'\\]|\\.)*)'", texto, re.M):
            out.append(("snippets Run Script", nombre + ":" + lang, lang,
                        cod.replace("\\n", "\n").replace('\\"', '"')))
    return out


def _codigos_ast(path):
    try:
        tree = ast.parse(_leer(path))
    except SyntaxError:
        return []
    res = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if (isinstance(k, ast.Constant) and k.value == "code" and isinstance(v, ast.Constant)
                        and isinstance(v.value, str)):
                    res.append(v.value)
        if isinstance(n, ast.keyword) and n.arg == "code" and isinstance(n.value, ast.Constant) \
                and isinstance(n.value.value, str):
            res.append(n.value.value)
    return res


def corpus_tests():
    """Codigos que las pruebas existentes mandan a /api/r|python|julia (se prueban en los 3 lenguajes)."""
    out = []
    archivos = glob.glob(os.path.join(SRC, "TaskPane", "tests", "test_http_server_*.py"))
    archivos.append(os.path.join(SRC, "tests", "test_sec_01_03_http_security.py"))
    for p in archivos:
        for i, cod in enumerate(_codigos_ast(p)):
            for lang in ("r", "python", "julia"):
                out.append(("pruebas existentes", "%s#%d" % (os.path.basename(p), i), lang, cod))
    return out


def corpus_datalab():
    """Valores de parametros de texto de los sidecars de Data Lab (por validar_entradas)."""
    out = []
    for p in glob.glob(os.path.join(SRC, "Install", "functions", "*.json")):
        try:
            d = json.loads(_leer(p))
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        for prm in d.get("parameters", []) or []:
            vals = []
            if isinstance(prm.get("default"), str):
                vals.append(prm["default"])
            for o in prm.get("options", []) or []:
                v = o.get("value") if isinstance(o, dict) else o
                if isinstance(v, str):
                    vals.append(v)
            for v in vals:
                out.append(("parametros Data Lab", "%s:%s" % (os.path.basename(p), prm.get("name")), "r", v))
    return out


def corpus_anyplot(base):
    out = []
    if not base or not os.path.isdir(base):
        return out
    for p in glob.glob(os.path.join(base, "plots", "**", "*"), recursive=True):
        lang = EXT_LANG.get(os.path.splitext(p)[1])
        if lang and os.path.isfile(p):
            out.append(("galeria de graficos (anyplot)", os.path.relpath(p, base), lang, _leer(p)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_DEFECTO)
    ap.add_argument("--anyplot", default=r"C:\NEVEN\external\anyplot")
    a = ap.parse_args(argv)
    casos = (corpus_ejemplos() + corpus_snippets() + corpus_tests() + corpus_datalab()
             + corpus_anyplot(a.anyplot))
    por_fuente = collections.OrderedDict()
    por_fl = collections.OrderedDict()
    bloqueos = []
    for fuente, ident, lang, cod in casos:
        tot, blo = por_fuente.get(fuente, (0, 0))
        rz = list(SG.razones(cod, lang))
        por_fuente[fuente] = (tot + 1, blo + (1 if rz else 0))
        t2, b2 = por_fl.get((fuente, lang), (0, 0))
        por_fl[(fuente, lang)] = (t2 + 1, b2 + (1 if rz else 0))
        if rz:
            bloqueos.append((fuente, ident, lang, rz))
    todas = collections.Counter((l, x) for _f, _i, l, w in bloqueos for x in set(w))   # cada regla en cada caso
    solo = collections.Counter((l, w[0]) for _f, _i, l, w in bloqueos if len(set(w)) == 1)
    L = []
    L.append("# Medicion de la sandbox de Python (A-10, F1-7)\n")
    L.append("Corpus de codigo legitimo pasado por `sandbox_guard.check_code(codigo, lenguaje)` sin excepciones "
             "(`EXCEPCIONES` vacia: %d entradas). Solo lectura.\n" % len(SG.EXCEPCIONES))
    L.append("Nota: `src\\Ejemplos` (ruta del plan) no existe en el repo; los ejemplos de scripts estan en "
             "`src\\libreria\\EJEMPLOS`. El catalogo anyplot es un submodulo no extraido en el worktree y se "
             "lee de `%s` (solo lectura)%s.\n" % (a.anyplot, "" if os.path.isdir(a.anyplot) else " (NO encontrado)"))
    L.append("## Casos por fuente\n")
    L.append("| Fuente | Casos | Bloqueados |\n|---|---:|---:|")
    for f, (t, b) in por_fuente.items():
        L.append("| %s | %d | %d |" % (f, t, b))
    L.append("| **Total** | **%d** | **%d** |\n" % (sum(t for t, _ in por_fuente.values()),
                                                   sum(b for _, b in por_fuente.values())))
    L.append("## Casos por fuente y lenguaje\n")
    L.append("| Fuente | Lenguaje | Casos | Bloqueados |\n|---|---|---:|---:|")
    for (f, l), (t, b) in por_fl.items():
        L.append("| %s | %s | %d | %d |" % (f, l, t, b))
    L.append("")
    L.append("## Reglas que bloquean casos legitimos\n")
    if not bloqueos:
        L.append("Ninguna.\n")
    else:
        L.append("| Lenguaje | Regla (motivo) | Casos donde aparece | Casos donde es la UNICA |\n|---|---|---:|---:|")
        for (l, w), n in todas.most_common():
            L.append("| %s | %s | %d | %d |" % (l, w, n, solo.get((l, w), 0)))
        L.append("\n## Casos bloqueados (hasta 8 por regla)\n")
        vistos = collections.Counter()
        for f, i, l, w in bloqueos:
            if vistos[(l, w[0])] >= 8:
                continue
            vistos[(l, w[0])] += 1
            L.append("- `%s` (%s, %s): %s" % (i, f, l, " | ".join(dict.fromkeys(w))))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("casos=%d bloqueados=%d informe=%s" % (len(casos), len(bloqueos), a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
