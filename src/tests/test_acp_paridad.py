"""Paridad de P.ACP con R.ACP: compara contra los valores de referencia de tests/data/acp
(generados por R con tests/acp_golden.R). Sin Excel ni Python embebido. Ejecutar: python -m pytest src/tests/test_acp_paridad.py"""
import csv
import os
import sys
import numpy as np
import pytest
_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_SRC, "libreria", "PYTHON"))
import ad_acp  # noqa: E402
import neven_contrato as nc  # noqa: E402
from ad_acp import ACP  # noqa: E402
_DAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "acp")
TOL = 1e-8
def leer_csv(f):
    with open(os.path.join(_DAT, f), encoding="utf-8", newline="") as fh:
        return [r for r in csv.reader(fh)]
def rango(f):
    m = leer_csv(f)
    return [m[0]] + [[float(c) for c in r] for r in m[1:]]
def _num(s):
    try:
        return float(s)
    except ValueError:
        return None
def comparar(obt, esp):
    if len(obt) != len(esp) or any(len(a) != len(b) for a, b in zip(obt, esp)):
        return "dimensiones {} vs {}".format((len(obt), len(obt[0])), (len(esp), len(esp[0])))
    for i, (fo, fe) in enumerate(zip(obt, esp)):
        for j, (o, e) in enumerate(zip(fo, fe)):
            ne = _num(e)
            if ne is not None and isinstance(o, (int, float)):
                if abs(o - ne) > TOL:
                    return "celda [{},{}]: {} vs {}".format(i, j, o, e)
            elif str(o) != e:
                return "celda [{},{}]: '{}' vs '{}'".format(i, j, o, e)
    return None
MAN = leer_csv("casos.csv")[1:]
XS = {"iris": rango("iris.csv"), "sint": rango("sint.csv")}
@pytest.mark.parametrize("d,caso,esc,fil,pred,sal,arch", MAN, ids=[m[6] for m in MAN])
def test_reproduce_valores_de_referencia_de_r(d, caso, esc, fil, pred, sal, arch):
    Fl = rango(d + "_filtro.csv") if fil == "1" else None
    Nw = rango(d + "_nuevo.csv") if pred == "1" else None
    r = ACP(XS[d], None, float(esc), 0.0, Fl, float(sal), Nw)
    assert not isinstance(r, str), r
    assert comparar(r, leer_csv(arch)) is None
def test_ayuda_y_argumentos_omitidos():
    ayuda = [r[0] for r in leer_csv("ayuda_t0.csv")]
    assert [r[0] for r in ACP()] == ayuda
    assert len(ACP(TipoOutput=0.0)) == 14
    assert ACP(None, None, None, None, None, None, None) == ACP()
    esp = leer_csv("iris_esc0_t1.csv")
    assert comparar(ACP(XS["iris"], None, None, None, None, 1.0), esp) is None
def test_firma_de_siete_posiciones():
    import inspect
    p = inspect.signature(ACP).parameters
    assert list(p) == ["SetDatosX", "SetDatosY", "Escala", "Categorica", "Filtro", "TipoOutput", "SetDatosPredecir"]
    assert p["TipoOutput"].default == 0
def test_propiedades():
    X = XS["iris"]
    cos2 = np.array(ACP(X, None, 0.0, 0.0, None, 6.0)[1:])
    assert np.allclose(cos2.sum(axis=1), 1.0, atol=1e-12)
    contrib = np.array(ACP(X, None, 0.0, 0.0, None, 7.0)[1:])
    assert np.allclose(contrib.sum(axis=0), 100.0, atol=1e-9)
    assert ACP(X, None, 0.0, 0.0, None, 11.0)[1:] == ACP(X, None, 0.0, 0.0, None, 5.0)[1:]
def _e(*a):
    return ACP(*a)
def test_errores_de_entrada():
    X = XS["iris"]
    P = "#NEVEN! P.ACP: "
    assert _e(X, None, 0.0, 0.0, None, 17.0) == P + "TipoOutput 17 no existe; use 0 para ver las salidas"
    assert _e(X, None, 0.0, 0.0, None, -1.0) == P + "TipoOutput -1 no existe; use 0 para ver las salidas"
    assert _e(X, None, 0.0, 0.0, None, 99.0) == P + "TipoOutput 99 no existe; use 0 para ver las salidas"
    assert _e(X, None, 0.0, 0.0, None, 1.5) == P + "TipoOutput debe ser un numero entero"
    assert _e(X, None, 2.0, 0.0, None, 1.0) == P + "Escala debe ser 0 o 1"
    assert _e(X, None, 0.0, 3.0, None, 1.0) == P + "Categorica debe estar entre 0 y 2"
    assert _e(None, None, 0.0, 0.0, None, 1.0) == P + "SetDatosX es obligatorio"
    assert _e(X[1:], None, 0.0, 0.0, None, 1.0) == P + "SetDatosX debe incluir el encabezado en la primera fila (D4)"
    assert _e(X[:1], None, 0.0, 0.0, None, 1.0) == P + "SetDatosX debe incluir el encabezado en la primera fila (D4) y al menos una fila de datos"
    assert _e("texto", None, 0.0, 0.0, None, 1.0) == P + "SetDatosX debe ser un rango de celdas con el encabezado en la primera fila (D4)"
    Xt = [list(r) for r in X]; Xt[2][1] = "abc"
    assert _e(Xt, None, 0.0, 0.0, None, 1.0) == P + "Categorica aun no esta disponible en P.ACP; use solo columnas numericas"
    Xv = [list(r) for r in X]; Xv[3][2] = None
    assert _e(Xv, None, 0.0, 0.0, None, 1.0) == P + "SetDatosX fila 4, variable 'Petal.Length': valor no numerico"
    Xn = [list(r) for r in X]; Xn[4][0] = float("nan")
    assert "valor no numerico" in _e(Xn, None, 0.0, 0.0, None, 1.0)
    assert _e(X, None, 0.0, 0.0, [["Filtro"]] * 10, 1.0) == P + "Filtro debe tener la misma cantidad de filas que SetDatosX (con encabezado)"
    assert _e(X, None, 0.0, 0.0, [r[:2] for r in X], 1.0) == P + "Filtro debe ser una sola columna"
    assert _e(X, None, 0.0, 0.0, None, 11.0, [r[:3] for r in X[:4]]) == P + "SetDatosPredecir debe tener las mismas columnas que SetDatosX"
    Xc = [list(r) for r in X]
    for r in Xc[1:]:
        r[1] = 3.0
    assert _e(Xc, None, 0.0, 0.0, None, 1.0) == P + "la variable 'Sepal.Width' es constante"
    assert _e(X, None, 0.0, 0.0, [["Filtro"]] + [[1.0]] * 150, 1.0).startswith(P + "quedan 0 filas y 4 variables")
    assert _e(X[:4], None, 0.0, 0.0, None, 1.0).startswith(P + "quedan 3 filas y 4 variables")
    assert len(_e(X, None, 0.0, 0.0, None, 17.0)) <= 300
def test_filtro_celdas_vacias_texto_y_numeros_como_texto():
    X = XS["iris"]
    base = ACP(X, None, 0.0, 0.0, None, 5.0)
    F = [["Filtro"]] + [[0.0] for _ in range(150)]
    F[1][0] = None; F[2][0] = ""; F[3][0] = float("nan"); F[4][0] = "x"
    assert ACP(X, None, 0.0, 0.0, F, 5.0) == base
    F[5][0] = "1"
    assert len(ACP(X, None, 0.0, 0.0, F, 5.0)) == 150
    F2 = [["Filtro"]] + [[0.0] for _ in range(150)]; F2[6][0] = 2.0
    assert len(ACP(X, None, 0.0, 0.0, F2, 5.0)) == 150
def test_acepta_arreglos_de_numpy_y_enteros():
    X = np.array(XS["iris"], dtype=object)
    assert comparar(ACP(X, None, 0, 0, None, 1), leer_csv("iris_esc0_t1.csv")) is None
def test_datos_de_los_graficos_3_y_12():
    nombres, Xd = nc._matriz_con_encabezado(XS["iris"], "SetDatosX")
    a = ad_acp._acp_ajustar(Xd, nombres)
    assert np.array_equal(ad_acp._acp_datos_correlaciones(a), a.R)
    b = ad_acp._acp_datos_biplot(a)
    assert b["coordenadas"].shape == (150, 2) and b["cargas"].shape == (4, 2)
    assert list(b["varianza_pct"]) == [73.0, 22.9]
    assert abs(np.abs(b["cargas"]).max() - np.abs(b["coordenadas"]).max() * 0.8) < 1e-12
def test_salidas_3_y_12_publican_en_el_visor(tmp_path, monkeypatch):
    monkeypatch.setenv("NEVEN_HOME", str(tmp_path))
    X = XS["iris"]
    assert ACP(X, None, 0.0, 0.0, None, 3.0) == "Grafico en el visor: Grafico de correlaciones"
    assert ACP(X, None, 0.0, 0.0, None, 12.0) == "Grafico en el visor: Biplot ACP"
    assert len(list((tmp_path / "bridge" / "visor").glob("P.ACP.*.json"))) == 2
    assert _e(X, None, 0.0, 0.0, None, 17.0).startswith("#NEVEN! P.ACP: TipoOutput 17 no existe")
def test_salida_14_informe_con_los_mismos_datos_que_r(tmp_path, monkeypatch):
    ruta = str(tmp_path / "ml-report.html")
    monkeypatch.setattr(ad_acp, "_ACP_RUTA_INFORME", ruta)
    assert ACP(XS["iris"], None, 0.0, 0.0, None, 14.0) == ruta
    html = open(ruta, encoding="utf-8").read()
    assert '"Componentes": 4' in html and '"N": 150' in html and '"VarPC1": 72.96' in html
    assert '["PC1", 0.7296]' in html and "Python / numpy" in html
def test_salida_14_error_si_no_se_puede_escribir(tmp_path, monkeypatch):
    monkeypatch.setattr(ad_acp, "_ACP_RUTA_INFORME", str(tmp_path / "no_existe" / "r.html"))
    r = ACP(XS["iris"], None, 0.0, 0.0, None, 14.0)
    assert r.startswith("#NEVEN! P.ACP: no se pudo escribir el informe en ")
def test_ayudantes_del_contrato():
    assert nc._def(None, 3) == 3 and nc._def(0, 3) == 0
    assert nc._entero(None, 7, "x") == 7 and nc._entero(5.0, 0, "x") == 5
    with pytest.raises(nc.NevenError):
        nc._entero("a", 0, "x")
    with pytest.raises(nc.NevenError):
        nc._entero(2.0, 0, "x", minimo=0, maximo=1)
    def malo():
        raise nc.NevenError("malo")
    assert nc._ejecutar("P", "T", malo) == "#NEVEN! P.T: malo"
    def interno():
        raise ValueError("fallo\nsegunda linea")
    r = nc._ejecutar("P", "T", interno)
    assert r == "#NEVEN! P.T: error interno: fallo"
    assert len(nc._err("P", "T", "x" * 500)) == 300
def test_error_interno_va_a_stderr(capsys):
    def interno():
        raise ValueError("boom")
    nc._ejecutar("P", "T", interno)
    assert "ValueError: boom" in capsys.readouterr().err
def test_registro_de_la_funcion_con_ayudas_de_255_caracteres_como_maximo():
    import ast
    src = open(os.path.join(_SRC, "libreria", "PYTHON", "ad_acp.py"), encoding="utf-8").read()
    reg = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "register_function"]
    assert len(reg) == 1
    a = reg[0].args
    assert a[0].value == "ACP" and len(a[1].value) <= 255
    nombres = [d.keys[0].value and d.values[0].value for d in a[3].elts]
    assert nombres == ["SetDatosX", "SetDatosY", "Escala", "Categorica", "Filtro", "TipoOutput", "SetDatosPredecir"]
    assert all(len(d.values[1].value) <= 255 for d in a[3].elts)
def test_forma_antigua_da_error_claro():
    Xn = np.array(XS["iris"][1:], dtype=float)
    msg = "#NEVEN! P.ACP: la posicion 2 es SetDatosY (rango); use =P.ACP(Datos,,Escala,,,TipoOutput)"
    assert ACP(Xn, 2.0, 0.0) == msg
    assert ACP(Xn, 2, 1) == msg
    assert len(ACP(XS["iris"], None, 0.0, 0.0, None, 0.0)) == 14
