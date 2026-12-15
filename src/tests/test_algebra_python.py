"""Paridad de P.Descomposicion, P.PropiedadesMatriz, P.ResolverSistema y P.Cholesky con R y Julia.
Compara contra los valores de referencia de tests/data/algebra (generados por R con tests/algebra_golden.R) y comprueba
los sidecars MT_*_Python.json. Sin Excel ni Python embebido. Ejecutar: python -m pytest src/tests/test_algebra_python.py"""
import csv
import json
import os
import sys

import numpy as np
import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_SRC, "libreria", "PYTHON"))
import neven_algebra as al  # noqa: E402
import neven_linalg_functions as lf  # noqa: E402
from neven_algebra import Descomposicion, PropiedadesMatriz, ResolverSistema  # noqa: E402

_DAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "algebra")
_FUNCS = os.path.join(_SRC, "Install", "functions")


def leer_csv(f):
    with open(os.path.join(_DAT, f), encoding="utf-8", newline="") as fh:
        return [r for r in csv.reader(fh)]


def rango(f):
    m = leer_csv(f)
    return [m[0]] + [[float(c) for c in r] for r in m[1:]]


def columna_b(f):
    m = leer_csv(f)
    return [m[0]] + [[float(c) for c in r] for r in m[1:]]


MATRICES = {n: rango(n + ".csv") for n in ("A1", "A2", "H6", "R1", "ROT")}
B = {"A1": columna_b("A1_b.csv"), "A2": columna_b("A2_b.csv"), "H6": columna_b("H6_b.csv")}
CASOS = leer_csv("casos.csv")[1:]
# H6 (Hilbert 6x6) tiene condicion ~1.5e7: la inversa y la pseudoinversa pierden digitos en cualquier motor
TOL_H6 = 1e-6
TOL = 1e-9


def _esperado(archivo):
    return np.array([[float(c) for c in r] for r in leer_csv(archivo)])


@pytest.mark.parametrize("mat,fn,sal,arch", CASOS, ids=[c[3] for c in CASOS])
def test_reproduce_valores_de_referencia_de_r(mat, fn, sal, arch):
    X = MATRICES[mat]
    to = float(sal)
    if fn == "desc":
        r = Descomposicion(X, None, 0, 0, None, to)
    elif fn == "prop":
        r = PropiedadesMatriz(X, None, 0, 0, None, to)
    else:
        r = ResolverSistema(X, B[mat] if sal == "1" else None, 0, 0, None, to)
    assert not isinstance(r, str), r
    obt = np.array(r, dtype=float).reshape(np.array(_esperado(arch)).shape)
    esp = _esperado(arch)
    tol = (TOL_H6 if mat == "H6" else TOL) * max(1.0, float(np.max(np.abs(esp[np.isfinite(esp)]))) if np.isfinite(esp).any() else 1.0)
    assert np.allclose(obt, esp, rtol=0, atol=tol, equal_nan=True), (obt, esp)


def test_escalares_son_float():
    assert isinstance(PropiedadesMatriz(MATRICES["A1"], None, 0, 0, None, 1.0), float)
    assert isinstance(PropiedadesMatriz(MATRICES["A1"], None, 0, 0, None, 2.0), float)


def test_ayuda_y_argumentos_omitidos():
    assert len(Descomposicion()) == 11
    assert len(PropiedadesMatriz(TipoOutput=0.0)) == 8
    assert len(ResolverSistema()) == 2
    assert Descomposicion()[0] == ["[01] L (triangular inferior, LU con pivoteo parcial)"]


def test_ayuda_igual_que_julia():
    """Los textos del catalogo son los de J4XCL-MT-AlgebraLineal.jl (mismo orden, misma numeracion)."""
    ruta = os.path.join(_SRC, "libreria", "JULIA", "J4XCL-MT-AlgebraLineal.jl")
    with open(ruta, encoding="utf-8") as f:
        src = f.read()
    for lista in (al._ALG_AYUDA_DESC, al._ALG_AYUDA_PROP, al._ALG_AYUDA_RESOL):
        for linea in lista:
            assert '"%s"' % linea in src, linea


def test_errores_de_entrada():
    assert Descomposicion(None, None, 0, 0, None, 1.0).startswith("#NEVEN! P.Descomposicion: SetDatosX es obligatorio")
    assert Descomposicion([[1.0, 2.0], [3.0, 4.0]], None, 0, 0, None, 1.0).startswith("#NEVEN! P.Descomposicion:")
    assert Descomposicion(MATRICES["A1"], None, 0, 0, None, 12.0) == "#NEVEN! P.Descomposicion: TipoOutput debe estar entre 0 y 11"
    assert PropiedadesMatriz(MATRICES["R1"], None, 0, 0, None, 1.0).startswith("#NEVEN! P.PropiedadesMatriz: El determinante exige")
    sing = [["C1", "C2"], [1.0, 2.0], [2.0, 4.0]]
    assert ResolverSistema(sing, [["b"], [1.0], [2.0]], 0, 0, None, 1.0).startswith("#NEVEN! P.ResolverSistema: la matriz es singular")
    assert ResolverSistema(MATRICES["A1"], None, 0, 0, None, 1.0).startswith("#NEVEN! P.ResolverSistema: SetDatosY es obligatorio")
    assert ResolverSistema(MATRICES["A1"], [["b"], [1.0]], 0, 0, None, 1.0).startswith("#NEVEN! P.ResolverSistema: b tiene 1 filas")


def test_entrada_sin_encabezado_es_error():
    assert PropiedadesMatriz([[1.0, 2.0], [3.0, 4.0]], None, 0, 0, None, 3.0).startswith("#NEVEN! P.PropiedadesMatriz:")


# ---------------------------------------------------------------- Cholesky
A = [[4, 12, -16], [12, 37, -43], [-16, -43, 98]]
L0 = [[2, 0, 0], [6, 1, 0], [-8, 5, 3]]


def test_cholesky_y_alias_pm_cholesky():
    assert lf.PM_Cholesky is lf.Cholesky
    r = lf.Cholesky(A, 1)
    assert np.allclose(r, L0, atol=1e-12)
    assert np.allclose(lf.Cholesky(A, 3), A, atol=1e-12)
    assert len(lf.Cholesky(A, 0)) == 4


def test_cholesky_igual_que_descomposicion_de_a2():
    """L de Cholesky de A2 (simetrica definida positiva) cumple L*L' = A2 con el mismo A2 del golden."""
    A2 = np.array([r for r in MATRICES["A2"][1:]], dtype=float)
    L = np.array(lf.Cholesky(A2.tolist(), 1))
    assert np.allclose(L @ L.T, A2, atol=1e-12)


# ---------------------------------------------------------------- sidecars
FUNCIONES = {"Descomposicion": 12, "PropiedadesMatriz": 9, "ResolverSistema": 3}


def _sidecar(nombre):
    with open(os.path.join(_FUNCS, nombre), encoding="utf-8-sig") as f:
        return json.load(f)


@pytest.mark.parametrize("fn,n", sorted(FUNCIONES.items()))
def test_sidecar_python_campos(fn, n):
    j = _sidecar("MT_%s_Python.json" % fn)
    assert j["id"] == "MT_%s_Python" % fn
    assert j["function_name"] == fn
    assert j["function_name_xll"] == fn
    assert j["languages"] == ["python"]
    assert j["file"] == "neven_algebra.py"
    assert j["categoria"] == "\u00c1lgebra lineal"
    assert len(j["tipo_outputs"]) == n
    assert [t["id"] for t in j["tipo_outputs"]] == list(range(n))
    julia = _sidecar("MT_%s_Julia.json" % fn)
    assert [t["label"] for t in j["tipo_outputs"]] == [t["label"] for t in julia["tipo_outputs"]]


def test_sidecar_cholesky_python():
    j = _sidecar("MT_Cholesky_Python.json")
    assert j["function_name"] == "Cholesky" and j["function_name_xll"] == "Cholesky"
    assert j["file"] == "neven_linalg_functions.py"
