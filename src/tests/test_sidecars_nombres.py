"""Sidecars JSON: function_name_xll existe como funcion registrada en el motor del sidecar, `file` es un
basename y `id` es unico (INV-SJ-01..03). Excel no distingue mayusculas, asi que la comparacion tampoco.

PENDIENTES se completa en FEAT-004 (Python): TM_TextAnalysis apunta a la funcion R TM_TextMining y
MT_Cholesky_Python a PM_Cholesky, que no esta registrada en Python. Cuando FEAT-004 los arregle, el test
test_pendientes_siguen_pendientes falla y obliga a vaciar el diccionario.
"""
import json
import os
import sys

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(SRC, "scripts"))
import neven_lint  # noqa: E402

SIDECAR_DIRS = [os.path.join(SRC, "Install", "functions"), os.path.join(SRC, "functions")]
MOTOR = {"r": "R", "julia": "J", "python": "P"}
PENDIENTES = {
    "TM_TextAnalysis.json": "function_name_xll apunta a la funcion R TM_TextMining; el sidecar es Python",
    "MT_Cholesky_Python.json": "PM_Cholesky no esta registrada en Python (sin register_function)",
}


def _sidecars():
    out = {}
    for d in SIDECAR_DIRS:
        if not os.path.isdir(d):
            continue
        for n in sorted(os.listdir(d)):
            if n.lower().endswith(".json") and n != "aliases.json":
                with open(os.path.join(d, n), encoding="utf-8") as f:
                    j = json.load(f)
                if isinstance(j, dict):
                    out[n] = j
    return out


def _funciones_registradas():
    lib = os.path.join(SRC, "libreria")
    funcs = neven_lint.collect([os.path.join(lib, d) for d in ("R", "JULIA", "PYTHON")], [], "", "")[0]
    reg = {"R": set(), "J": set(), "P": set()}
    for f in funcs:
        if f["kind"] in ("excel", "alias", "studio"):
            reg[f["motor"]].add(f["name"].lower())
    return reg


def _huecos():
    reg = _funciones_registradas()
    huecos = {}
    for n, j in _sidecars().items():
        xll = j.get("function_name_xll")
        if not xll or xll.startswith("NEVEN."):
            continue
        motores = [MOTOR.get(str(x).lower(), "R") for x in (j.get("languages") or ["r"])]
        if not any(xll.lower() in reg[m] for m in motores):
            huecos[n] = xll
    return huecos


def test_function_name_xll_existe_en_el_motor_del_sidecar():
    huecos = {n: x for n, x in _huecos().items() if n not in PENDIENTES}
    assert huecos == {}, huecos


def test_pendientes_siguen_pendientes():
    huecos = _huecos()
    resueltos = sorted(n for n in PENDIENTES if n not in huecos)
    assert resueltos == [], "ya estan resueltos, quitarlos de PENDIENTES: %s" % resueltos


def test_file_es_solo_basename():
    malos = {n: j["file"] for n, j in _sidecars().items()
             if j.get("file") and j["file"] != os.path.basename(j["file"].replace("\\", "/"))}
    assert malos == {}, malos


def test_id_unico_entre_sidecars():
    vistos = {}
    for n, j in _sidecars().items():
        i = j.get("id")
        assert i, "%s sin id" % n
        assert i not in vistos, "id %r repetido en %s y %s" % (i, vistos[i], n)
        vistos[i] = n
