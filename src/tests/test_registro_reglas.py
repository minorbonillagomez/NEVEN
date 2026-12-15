"""Casos dorados de las reglas de texto de xlfRegister (tests/data/registro_reglas.json).
El mismo archivo lo lee excel_registration_tests.cc (GTest), que compara contra excel_registration_text.h.
Aqui se comprueban las invariantes que Excel exige, medidas en unidades UTF-16.
Ejecutar: python -m pytest src/tests/test_registro_reglas.py"""
import json
import os
import pytest
_RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "registro_reglas.json")
with open(_RUTA, "r", encoding="utf-8") as fh:
    CASOS = json.load(fh)["casos"]
def _largo(texto):
    return len(texto.encode("utf-16-le")) // 2
def _textos(caso):
    esp = caso["esperado"]
    if isinstance(esp, str):
        return [esp]
    return [esp["argumentos"], esp["ayuda_funcion"]] + esp["ayuda_argumentos"]
def test_el_archivo_tiene_casos_con_acentos_y_pares_sustitutos():
    ids = {c["id"] for c in CASOS}
    assert {"ayuda_acentos", "ayuda_larga_acentos", "ayuda_pares_sustitutos", "arg_vacio_usa_nombre"} <= ids
@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_ningun_texto_pasa_de_255_caracteres_anchos(caso):
    assert all(_largo(t) <= 255 for t in _textos(caso))
@pytest.mark.parametrize("caso", [c for c in CASOS if c["tipo"] != "texto_argumentos" and c["tipo"] != "completo"],
                         ids=lambda c: c["id"])
def test_ayuda_sin_saltos_de_linea_y_con_maximo_253(caso):
    assert "\n" not in caso["esperado"] and "\r" not in caso["esperado"]
    assert _largo(caso["esperado"]) <= 253
@pytest.mark.parametrize("caso", [c for c in CASOS if c["tipo"] == "completo" and c["esperado"]["ayuda_argumentos"]],
                         ids=lambda c: c["id"])
def test_solo_el_ultimo_argumento_lleva_relleno(caso):
    ayudas = caso["esperado"]["ayuda_argumentos"]
    assert ayudas[-1].endswith("  ")
    assert all(not a.endswith("  ") for a in ayudas[:-1])
    assert all(_largo(a) <= 255 for a in ayudas)
