"""Alias de NevenX.R (.neven_aliases) y aliases.json: misma tabla, inversa coherente, destinos reales (D6).
Un alias nunca es una funcion real (si el nombre pasa a ser funcion, se retira de las dos tablas) y todo destino
existe como funcion R definida con function(). Los nombres viejos que ahora son `Viejo <- Nuevo` pueden ser alias.
"""
import json
import os
import sys

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(SRC, "scripts"))
import neven_lint  # noqa: E402

LIB_R = os.path.join(SRC, "libreria", "R")


def _tabla_r():
    return neven_lint.load_r_alias_table(os.path.join(LIB_R, "R4XCL-0-NevenX.R"))


def _json():
    with open(os.path.join(SRC, "Install", "functions", "aliases.json"), encoding="utf-8") as f:
        return json.load(f)


def _funciones_r():
    funcs = neven_lint.collect([LIB_R], [], "", "")[0]
    reales = {f["name"] for f in funcs if f["motor"] == "R" and f["kind"] in ("excel", "studio")}
    alias_r = {f["name"]: f["target"] for f in funcs if f["motor"] == "R" and f["kind"] == "alias"}
    return reales, alias_r


def test_tabla_r_igual_a_aliases_json():
    assert _tabla_r() == _json()["alias_to_function"]


def test_function_to_aliases_es_la_inversa():
    j = _json()
    inversa = {}
    for a, d in j["alias_to_function"].items():
        inversa.setdefault(d, []).append(a)
    assert {k: sorted(v) for k, v in j["function_to_aliases"].items()} == {k: sorted(v) for k, v in inversa.items()}


def test_ninguna_clave_es_funcion_real():
    reales, _ = _funciones_r()
    reales_l = {x.lower() for x in reales}
    tabla = _tabla_r()
    choques = sorted(a for a in tabla if a.lower() in reales_l)
    assert choques == [], choques


def test_todo_destino_es_funcion_real_con_el_mismo_nombre():
    reales, _ = _funciones_r()
    tabla = _tabla_r()
    sin_destino = sorted({d for d in tabla.values() if d not in reales})
    assert sin_destino == [], sin_destino


def test_alias_viejos_de_la_tabla_existen_como_objeto_r():
    """Los nombres largos que quedan en la tabla (MR_Lineal...) siguen definidos como `Viejo <- Nuevo` en R."""
    _, alias_r = _funciones_r()
    tabla = _tabla_r()
    for viejo, nuevo in alias_r.items():
        if viejo in tabla:
            assert tabla[viejo] == nuevo, (viejo, tabla[viejo], nuevo)
