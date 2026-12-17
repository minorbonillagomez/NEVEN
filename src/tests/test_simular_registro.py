"""simular_registro.py: reglas de texto de xlfRegister, hallazgos por funcion y corrida real por motor.
Las reglas se comprueban contra los casos dorados de tests/data/registro_reglas.json (los mismos que lee
excel_registration_tests.cc). Las corridas reales de R y Python usan el motor instalado; Julia solo si
NEVEN_TEST_JULIA=1 (arranca Julia, con -J neven_julia.dll solo si esa imagen opcional existe; tarda).
Ejecutar: python -m pytest src/tests/test_simular_registro.py"""
import json
import os
import shutil
import sys

import pytest

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = os.path.dirname(SRC)
sys.path.insert(0, os.path.join(SRC, "scripts"))
import simular_registro as sr  # noqa: E402


def test_las_reglas_coinciden_con_los_casos_dorados():
    assert sr.verificar_casos_dorados() == []


def test_un_caso_dorado_distinto_se_detecta(tmp_path):
    ruta = tmp_path / "reglas.json"
    ruta.write_text(json.dumps({"casos": [{"id": "x", "tipo": "ayuda_funcion", "entrada": "", "nombre": "R.X",
                                           "esperado": "otra cosa"}]}), encoding="utf-8")
    assert [c[0] for c in sr.verificar_casos_dorados(str(ruta))] == ["x"]


def test_textos_de_registro_con_relleno_solo_en_el_ultimo():
    t = sr.construir_textos("R.F", "Describe F", ["A", "B"], ["Ayuda A", ""])
    assert t["argumentos"] == "A, B"
    assert t["ayuda_argumentos"] == ["Ayuda A", "B  "]
    assert sr.construir_textos("J.G", "", [], [])["ayuda_funcion"] == "J.G"


def test_texto_largo_se_recorta_a_253_en_unidades_utf16():
    t = sr.ayuda_funcion("\U0001F600" * 200, "R.X")
    assert sr.largo_ancho(t) <= 253 and t.endswith("...")


def _ok():
    return sr.evaluar("R", "Buena", "Calcula medias por columna", [("SetDatosX", "Variables num\u00e9ricas"), ("Escala", "1:S\u00cd, 0:NO")])


def test_funcion_correcta_no_tiene_hallazgos():
    textos, h = _ok()
    assert h == {}
    assert textos["argumentos"] == "SetDatosX, Escala" and textos["ayuda_argumentos"][-1].endswith("  ")


@pytest.mark.parametrize("nombre", ["a", "x", "x3", "args", "...", "Parametro", "Parametro2", "a..."])
def test_nombre_generico_es_hallazgo(nombre):
    _, h = sr.evaluar("J", "F", "Calcula algo util", [("SetDatosX", "Rango"), (nombre, "Ayuda")])
    assert h["nombre_generico"] == [nombre]


@pytest.mark.parametrize("desc", ["", "   ", "Exported Function", "Funcion"])
def test_ayuda_de_funcion_vacia_o_generica(desc):
    assert "ayuda_funcion_vacia_o_generica" in sr.evaluar("R", "F", desc, [("SetDatosX", "Rango")])[1]


@pytest.mark.parametrize("ayuda", ["", " ", "Argument", "SetDatosX"])
def test_ayuda_de_argumento_vacia_o_generica(ayuda):
    h = sr.evaluar("R", "F", "Calcula algo util", [("SetDatosX", ayuda), ("Escala", "1:SI, 0:NO")])[1]
    assert h["ayuda_argumento_vacia_o_generica"] == ["SetDatosX"]


def test_texto_de_mas_de_255_es_hallazgo():
    h = sr.evaluar("R", "F", "Calcula algo util", [("SetDatosX", "x" * 256)])[1]
    assert h["texto_mayor_255"] == ["SetDatosX:256"]
    assert "texto_mayor_255" not in sr.evaluar("R", "F", "Calcula algo util", [("SetDatosX", "x" * 255)])[1]


def test_mas_de_16_argumentos_es_hallazgo():
    args = [("Arg%d" % i, "Ayuda %d" % i) for i in range(17)]
    textos, h = sr.evaluar("R", "F", "Calcula algo util", args)
    assert h["mas_de_16_argumentos"] == 17 and len(textos["ayuda_argumentos"]) == 16


@pytest.mark.parametrize("texto", ["Correlaci?n", "Informaci\u00c3\u00b3n", "texto \ufffd roto", "an\u00e2\u20acs"])
def test_acento_corrupto_es_hallazgo(texto):
    assert "acento_corrupto" in sr.evaluar("R", "F", "Calcula algo util", [("SetDatosX", texto)])[1]


def test_acentos_correctos_y_signos_de_pregunta_normales_no_son_hallazgo():
    h = sr.evaluar("R", "F", "An\u00e1lisis de regresi\u00f3n", [("SetDatosX", "\u00bfEscalar datos? 1:S\u00cd, 0:NO"), ("Escala", "Correlaci\u00f3n")])[1]
    assert "acento_corrupto" not in h


def test_resumen_cuenta_funciones_con_y_sin_hallazgos():
    res = {"R": dict(funciones=[dict(hallazgos={}), dict(hallazgos={"nombre_generico": ["x"]})],
                     errores_carga=[], faltan_en_el_motor=[])}
    r = sr.resumen(res)["R"]
    assert (r["visibles"], r["con_hallazgos"], r["sin_hallazgos"], r["motivos"]) == (2, 1, 1, {"nombre_generico": 1})


def test_resumen_no_cuenta_alias_ocultos_como_visibles():
    res = {"R": dict(funciones=[dict(macro_type=1, hallazgos={}), dict(macro_type=0, hallazgos={}),
                                dict(macro_type=0, hallazgos={})], errores_carga=[], faltan_en_el_motor=[])}
    r = sr.resumen(res)["R"]
    assert (r["visibles"], r["alias_ocultos"], r["registradas"]) == (1, 2, 3)


def test_visibles_da_el_tipo_de_macro_por_funcion():
    vis = sr.visibles(REPO)
    assert vis["R"]["RegresionLineal"] == 1 and vis["R"]["MR_Lineal"] == 0
    assert vis["J"]["Clasificacion"] == 0 and vis["J"]["JML_Clasificacion"] == 0 and vis["J"]["KNN"] == 1
    assert vis["P"]["LogisticRegression"] == 0 and vis["P"]["RegresionBinaria"] == 1
    for motor, nombre in (("J", "JC_Archivos"), ("J", "JC_Utilidades"), ("J", "JM_Algebra"), ("J", "JM_Calculo"),
                          ("R", "MM_Algebra.C")):
        assert vis[motor][nombre] == 0, (motor, nombre)
    assert vis["J"]["Archivos"] == 1 and vis["J"]["Utilidades"] == 1


def test_los_nombres_visibles_del_registro_cumplen_cf16():
    # CF-16 aplicada al registro que el simulador usa: prefijo de familia, sufijo o minuscula inicial dejan hallazgo
    vis = sr.visibles(REPO)
    for motor, nombres in vis.items():
        for nombre, macro in nombres.items():
            if macro == 1 and (motor, nombre) not in sr.listar_funciones_excel.INTERNAS_REGISTRADAS:  # vacio: ver el generador
                assert sr.neven_lint.cf16_ok(nombre) and not nombre.endswith((".C", ".D", ".Studio")), (motor, nombre)
    total_visibles = sum(1 for nombres in vis.values() for macro in nombres.values() if macro == 1)
    assert total_visibles > 100


PALABRAS_SIN_TILDE = ["asignacion", "metodo", "numerica", "simetrica", "regresion", "funcion", "parametro", "numero",
                      "analisis", "simulacion", "descripcion", "informacion", "codigo", "prediccion", "clasificacion",
                      "estadistica", "Factorizacion", "algebra", "grafico", "titulo", "maximo", "minimo", "version"]
@pytest.mark.parametrize("palabra", PALABRAS_SIN_TILDE)
def test_palabra_comun_sin_tilde_en_la_ayuda_visible_es_hallazgo(palabra):
    _, h = sr.evaluar("J", "F", "Texto con " + palabra + " en la descripcion", [("SetDatosX", "Rango")])
    assert "palabra_sin_tilde" in h and any(palabra.lower() in x.lower() for x in h["palabra_sin_tilde"])
    _, h = sr.evaluar("P", "F", "Calcula algo", [("SetDatosX", "Valor de " + palabra)])
    assert "palabra_sin_tilde" in h
def test_ayuda_con_tildes_y_enies_no_es_hallazgo():
    textos = ["An\u00e1lisis de regresi\u00f3n con transformaci\u00f3n", "Matriz sim\u00e9trica definida positiva",
              "N\u00famero de per\u00edodos", "Espa\u00f1ol o ingl\u00e9s", "Eval\u00faa el polinomio", "1:S\u00cd, 0:NO",
              "Verifica si un paquete est\u00e1 instalado", "Regresi\u00f3n lineal m\u00faltiple", "Ping\u00fcino \u00fanico"]
    for t in textos:
        assert sr.evaluar("J", "F", t, [("SetDatosX", t)])[1].get("palabra_sin_tilde") is None, t
def test_si_en_mayusculas_y_esta_instalado_sin_tilde_son_hallazgo():
    h = sr.evaluar("R", "F", "Verifica si esta instalado", [("Escala", "1:SI, 0:NO")])[1]
    assert sorted(h["palabra_sin_tilde"]) == ["SI->S\u00cd", "esta instalado->est\u00e1 + participio"]
def test_signo_de_apertura_faltante_es_hallazgo():
    assert "signo_sin_apertura" in sr.evaluar("R", "F", "Calcula algo", [("Escala", "Escalar datos? 1:S\u00cd, 0:NO")])[1]
    assert "signo_sin_apertura" in sr.evaluar("R", "F", "Calcula algo", [("Escala", "Cuidado!")])[1]
    assert "signo_sin_apertura" not in sr.evaluar("R", "F", "Calcula algo", [("Escala", "\u00bfEscalar datos? \u00a1Si!")])[1]
def test_textos_con_todos_los_acentos_llegan_intactos_a_los_textos_de_registro():
    t = "\u00e1 \u00e9 \u00ed \u00f3 \u00fa \u00f1 \u00fc \u00bf \u00a1"
    r = sr.construir_textos("J.X", t, ["A"], [t])
    assert r["ayuda_funcion"] == t and r["ayuda_argumentos"] == [t + "  "]
    assert sr.largo_ancho(t) == len(t)
@pytest.mark.parametrize("sub,ext", [("JULIA", ".jl"), ("PYTHON", ".py")])
def test_fuentes_de_la_libreria_son_utf8_sin_bom(sub, ext):
    carpeta = os.path.join(SRC, "libreria", sub)
    for nombre in sorted(os.listdir(carpeta)):
        if nombre.endswith(ext):
            datos = open(os.path.join(carpeta, nombre), "rb").read()
            assert not datos.startswith(b"\xef\xbb\xbf"), nombre + " tiene BOM"
            datos.decode("utf-8")

def _validar_corrida(res, motor):
    d = res[motor]
    for f in d["funciones"]:
        assert "palabra_sin_tilde" not in f["hallazgos"], (f["excel"], f["hallazgos"])
        assert "signo_sin_apertura" not in f["hallazgos"], (f["excel"], f["hallazgos"])
    assert d["errores_carga"] == [] or motor == "P"
    assert len(d["funciones"]) > 10
    for f in d["funciones"]:
        assert f["pxFunctionHelp"] and len(f["pxArgumentHelp"]) == f["n_argumentos"]
        assert sr.largo_ancho(f["pxArgumentText"]) <= 255
        if f["pxArgumentHelp"]:
            assert f["pxArgumentHelp"][-1].endswith("  ")


@pytest.mark.skipif(not sr._buscar_rscript(), reason="Rscript no esta instalado")
def test_corrida_real_de_r():
    res = sr.simular(REPO, ("R",))
    _validar_corrida(res, "R")
    assert any(f["excel"] == "R.ACP" for f in res["R"]["funciones"])
    acp = next(f for f in res["R"]["funciones"] if f["excel"] == "R.ACP")
    assert "\u00c1nalisis" not in acp["pxFunctionHelp"] and "An\u00e1lisis" in acp["pxFunctionHelp"]


def test_corrida_real_de_python():
    res = sr.simular(REPO, ("P",))
    _validar_corrida(res, "P")
    assert any(f["excel"] == "P.ACP" for f in res["P"]["funciones"])
    acp = next(f for f in res["P"]["funciones"] if f["excel"] == "P.ACP")
    assert acp["pxFunctionHelp"].startswith("An\u00e1lisis") and "\u00bfEscalar datos?" in " ".join(acp["pxArgumentHelp"])


@pytest.mark.skipif(os.environ.get("NEVEN_TEST_JULIA") != "1" or not sr._buscar_julia(), reason="NEVEN_TEST_JULIA!=1 o sin Julia")
def test_corrida_real_de_julia():
    res = sr.simular(REPO, ("J",))
    _validar_corrida(res, "J")
    assert any(f["excel"] == "J.ACP" for f in res["J"]["funciones"])
    acp = next(f for f in res["J"]["funciones"] if f["excel"] == "J.ACP")
    assert acp["pxFunctionHelp"].startswith("An\u00e1lisis") and "num\u00e9ricas" in acp["pxFunctionHelp"]


def test_main_escribe_listado_y_estricto_falla_con_hallazgos(tmp_path):
    assert sr.main(["--repo-root", REPO, "--solo", "P", "--out", str(tmp_path)]) == 0
    datos = json.loads((tmp_path / "simulacion_registro.json").read_text(encoding="utf-8"))
    assert datos["resumen"]["P"]["visibles"] > 10
    assert datos["resumen"]["P"]["alias_ocultos"] > 0
    assert all(f["macro_type"] in (0, 1) for f in datos["motores"]["P"]["funciones"])
    assert (tmp_path / "simulacion_registro.md").read_text(encoding="utf-8").startswith("# Simulacion del registro")
    hay = datos["resumen"]["P"]["con_hallazgos"] > 0
    assert sr.main(["--repo-root", REPO, "--solo", "P", "--estricto"]) == (1 if hay else 0)


def test_main_sale_con_2_si_el_motor_no_arranca(tmp_path):
    assert sr.main(["--repo-root", REPO, "--solo", "P", "--python", str(tmp_path / "no_existe.exe")]) == 2
