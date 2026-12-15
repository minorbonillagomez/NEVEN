"""simular_registro.py: reglas de texto de xlfRegister, hallazgos por funcion y corrida real por motor.
Las reglas se comprueban contra los casos dorados de tests/data/registro_reglas.json (los mismos que lee
excel_registration_tests.cc). Las corridas reales de R y Python usan el motor instalado; Julia solo si
NEVEN_TEST_JULIA=1 (arranca la sysimage de NEVEN, tarda).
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
    return sr.evaluar("R", "Buena", "Calcula medias por columna", [("SetDatosX", "Variables numericas"), ("Escala", "1:SI, 0:NO")])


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
    h = sr.evaluar("R", "F", "An\u00e1lisis de regresi\u00f3n", [("SetDatosX", "Escalar datos? 1:SI, 0:NO"), ("Escala", "Correlaci\u00f3n")])[1]
    assert "acento_corrupto" not in h


def test_resumen_cuenta_funciones_con_y_sin_hallazgos():
    res = {"R": dict(funciones=[dict(hallazgos={}), dict(hallazgos={"nombre_generico": ["x"]})],
                     errores_carga=[], faltan_en_el_motor=[])}
    r = sr.resumen(res)["R"]
    assert (r["visibles"], r["con_hallazgos"], r["sin_hallazgos"], r["motivos"]) == (2, 1, 1, {"nombre_generico": 1})


def _validar_corrida(res, motor):
    d = res[motor]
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


def test_corrida_real_de_python():
    res = sr.simular(REPO, ("P",))
    _validar_corrida(res, "P")
    assert any(f["excel"] == "P.ACP" for f in res["P"]["funciones"])


@pytest.mark.skipif(os.environ.get("NEVEN_TEST_JULIA") != "1" or not sr._buscar_julia(), reason="NEVEN_TEST_JULIA!=1 o sin Julia")
def test_corrida_real_de_julia():
    res = sr.simular(REPO, ("J",))
    _validar_corrida(res, "J")
    assert any(f["excel"] == "J.ACP" for f in res["J"]["funciones"])


def test_main_escribe_listado_y_estricto_falla_con_hallazgos(tmp_path):
    assert sr.main(["--repo-root", REPO, "--solo", "P", "--out", str(tmp_path)]) == 0
    datos = json.loads((tmp_path / "simulacion_registro.json").read_text(encoding="utf-8"))
    assert datos["resumen"]["P"]["visibles"] > 10
    assert (tmp_path / "simulacion_registro.md").read_text(encoding="utf-8").startswith("# Simulacion del registro")
    hay = datos["resumen"]["P"]["con_hallazgos"] > 0
    assert sr.main(["--repo-root", REPO, "--solo", "P", "--estricto"]) == (1 if hay else 0)


def test_main_sale_con_2_si_el_motor_no_arranca(tmp_path):
    assert sr.main(["--repo-root", REPO, "--solo", "P", "--python", str(tmp_path / "no_existe.exe")]) == 2
