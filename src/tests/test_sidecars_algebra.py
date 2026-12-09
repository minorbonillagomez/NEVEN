"""Integridad de los sidecars y aliases de algebra lineal (Descomposicion, PropiedadesMatriz, ResolverSistema)."""
import json
import os
import re
import pytest

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FUNCS = os.path.join(SRC, "Install", "functions")
LIBS = {"r": "R", "julia": "JULIA"}
CATEGORIA = "\u00c1lgebra lineal"
FUNCIONES = ["Descomposicion", "PropiedadesMatriz", "ResolverSistema"]
MOTORES = [("R", "r"), ("Julia", "julia")]
ARCHIVOS = {"r": "R4XCL-MT-AlgebraLineal.R", "julia": "J4XCL-MT-AlgebraLineal.jl"}
NOMBRES = [f"MT_{fn}_{m}.json" for fn in FUNCIONES for m, _ in MOTORES]
CATALOGOS = {"Descomposicion": 12, "PropiedadesMatriz": 9, "ResolverSistema": 3}


def _load(name):
    with open(os.path.join(FUNCS, name), encoding="utf-8-sig") as f:
        return json.load(f)


@pytest.mark.parametrize("name", NOMBRES)
def test_sidecar_algebra_campos(name):
    j = _load(name)
    assert j["id"] == name[:-5]
    fn = name.split("_")[1]
    assert j["function_name"] == fn
    assert j["function_name_xll"] == fn
    lang = j["languages"][0]
    assert j["file"] == os.path.basename(j["file"]) == ARCHIVOS[lang]
    assert j["categoria"] == CATEGORIA
    assert j["nevenx_positions"]
    assert 0 in [t["id"] for t in j["tipo_outputs"]]
    path = os.path.join(SRC, "libreria", LIBS[lang], j["file"])
    assert os.path.isfile(path)
    text = open(path, encoding="utf-8-sig").read()
    if lang == "r":
        assert re.search(r"^" + re.escape(fn) + r" <- function", text, re.M)
    else:
        assert re.search(r"^function " + re.escape(fn) + r"\(", text, re.M)


@pytest.mark.parametrize("fn", FUNCIONES)
def test_catalogos_r_y_julia_iguales(fn):
    r = _load(f"MT_{fn}_R.json")["tipo_outputs"]
    j = _load(f"MT_{fn}_Julia.json")["tipo_outputs"]
    assert [t["id"] for t in r] == [t["id"] for t in j] == list(range(CATALOGOS[fn]))


@pytest.mark.parametrize("m", ["R", "Julia", "Python"])
def test_cholesky_categoria(m):
    assert _load(f"MT_Cholesky_{m}.json")["categoria"] == CATEGORIA


def test_alias_algebra():
    a = _load("aliases.json")
    assert a["alias_to_function"]["Algebra"] == "MM_Algebra.C"
    assert a["function_to_aliases"]["MM_Algebra.C"] == ["Algebra"]
    text = open(os.path.join(SRC, "libreria", "R", "R4XCL-MT-AlgebraLineal.R"), encoding="ascii").read()
    assert re.search(r"^MM_Algebra\.C <- function", text, re.M)
    disp = open(os.path.join(SRC, "libreria", "R", "R4XCL-0-NevenX.R"), encoding="ascii").read()
    assert re.search(r'"Algebra"\s*=\s*"MM_Algebra\.C"', disp)
